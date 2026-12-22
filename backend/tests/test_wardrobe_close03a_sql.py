"""PostgreSQL regressions for nullable metadata and concurrent wardrobe edits."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic, sleep
from uuid import uuid4

import pytest
from sqlalchemy import select, text

from app.application.wardrobe import UpdateWardrobeItem
from app.infrastructure.db.models import Users, WardrobeItems
from app.infrastructure.db.repositories import WardrobeItemRepositorySQL

pytestmark = pytest.mark.usefixtures("db")


def _seed(db):
    with db() as session:
        user = Users(auth_provider="test", auth_subject=str(uuid4()), display_name="Synthetic")
        session.add(user)
        session.flush()
        item = WardrobeItems(user_id=user.id, name="Synthetic top", category_id="tops",
                             color_id="brown")
        session.add(item)
        session.commit()
        return user.id, item.id


def _update(session, user_id, item_id, **kwargs):
    return UpdateWardrobeItem(wardrobe=WardrobeItemRepositorySQL(session))(
        user_id=user_id, item_id=item_id, name=None, category=None,
        color=None, material=None, isFavorite=None, **kwargs
    )


def test_nullable_metadata_and_customer_correction(db):
    user_id, item_id = _seed(db)
    with db() as session:
        row = session.get(WardrobeItems, item_id)
        assert row.attributes is None and row.secondary_categories is None
        assert session.execute(text(
            "select attributes is null and secondary_categories is null "
            "from wardrobe_items where id=:id"
        ), {"id": item_id}).scalar_one()
        _update(session, user_id, item_id, attributes_set=True, allow_ai_provenance=True,
                attributes={"version": 1, "pattern": {"value": "solid", "source": "ai_estimated"},
                            "length": {"value": "long", "source": "ai_estimated"}})
        _update(session, user_id, item_id, attributes_set=True,
                attributes={"version": 1, "pattern": {"value": "striped", "source": "customer_confirmed"}})
        session.expire_all()
        row = session.get(WardrobeItems, item_id)
        assert row.attributes["pattern"]["source"] == "customer_confirmed"
        assert row.attributes["length"]["source"] == "ai_estimated"
        _update(session, user_id, item_id, attributes_set=True,
                attributes={"version": 1, "pattern": {"value": None, "source": "unknown"}})
        session.expire_all()
        assert "pattern" not in session.get(WardrobeItems, item_id).attributes
        _update(session, user_id, item_id, attributes_set=True, attributes=None,
                secondary_categories_set=True, secondary_categories=None)
        assert session.execute(text(
            "select attributes is null and secondary_categories is null "
            "from wardrobe_items where id=:id"
        ), {"id": item_id}).scalar_one()


def test_concurrent_partial_metadata_updates_preserve_both(db):
    user_id, item_id = _seed(db)
    with db() as first:
        row = first.execute(select(WardrobeItems).where(WardrobeItems.id == item_id)
                            .with_for_update()).scalar_one()
        row.attributes = {"version": 1, "pattern": {"value": "striped", "source": "customer_confirmed"}}
        first.flush()
        started = Event()
        marker = "wardrobe-test-" + str(uuid4())

        def edit():
            with db() as second:
                second.execute(text("select set_config('application_name', :name, true)"), {"name": marker})
                started.set()
                return _update(second, user_id, item_id, attributes_set=True,
                               attributes={"version": 1, "length": {"value": "long", "source": "customer_confirmed"}},
                               secondary_categories_set=True, secondary_categories=["outerwear"])

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(edit)
            try:
                assert started.wait(5)
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    waiting = first.execute(text(
                        "select exists(select 1 from pg_stat_activity "
                        "where application_name=:name and wait_event_type='Lock')"
                    ), {"name": marker}).scalar_one()
                    if waiting:
                        break
                    sleep(0.02)
                else:
                    pytest.fail("Concurrent update did not wait for the row lock")
            finally:
                first.commit()
            future.result(timeout=10)
    with db() as session:
        row = session.get(WardrobeItems, item_id)
        assert row.attributes["pattern"]["value"] == "striped"
        assert row.attributes["length"]["value"] == "long"
        assert row.secondary_categories == ["outerwear"]


def test_concurrent_saved_look_waits_and_replays(db):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.infrastructure.db.repositories import SavedLookRepositorySQL
    from tests.test_saved_looks import _make_user, _payload

    user_id = _make_user()
    payload = _payload()
    key = "concurrent-wardrobe-save"
    started = Event()

    def replay():
        with TestClient(app) as client:
            started.set()
            return client.post("/v1/looks/saved", json=payload,
                               headers={"Authorization": "Bearer dev", "Idempotency-Key": key})

    with db() as first:
        repo = SavedLookRepositorySQL(first)
        repo.lock_idempotency(user_id=user_id, idempotency_key=key)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(replay)
            try:
                assert started.wait(5)
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    if first.execute(text(
                        "select exists(select 1 from pg_locks "
                        "where locktype='advisory' and not granted)"
                    )).scalar_one():
                        break
                    sleep(0.02)
                else:
                    pytest.fail("Concurrent save did not wait for the idempotency lock")
                original = repo.insert(user_id=user_id, look_id=payload["lookId"],
                                       title=payload["title"], source_context=payload["sourceContext"],
                                       snapshot=payload["snapshot"], idempotency_key=key,
                                       source_run_id=None)
                first.commit()
            finally:
                first.rollback()
            response = future.result(timeout=10)
    assert response.status_code == 201
    assert response.json()["id"] == str(original.id)
