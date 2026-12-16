"""WP-U5 regression tests for attribute history readiness, behavioral learning, and privacy."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.application.users import ApplyAttributeAction, UpdatePreferences
from app.config.settings import get_settings
from app.domain.attribute_history import (
    AttributeEventKind,
    AttributeHistoryCollision,
    AttributeHistoryEvent,
    AttributeHistoryOperation,
    AttributeOutcome,
    query_owner_history,
)
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.domain.preference_suggestions import candidate_id
from app.infrastructure.db.models import (
    AnalysisRuns,
    DiscoveryEvent,
    Product,
    UserAttributeHistory,
    Users,
    UserState,
)
from app.infrastructure.db.repositories import (
    AttributeHistoryRepositorySQL,
    AuthRepositorySQL,
    UserStateRepositorySQL,
)
from tests.test_users_api import HEADERS, _seed_state, client


@pytest.fixture
def history_recording(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "test")
    monkeypatch.setenv("FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _create_owner(session, *, face_shape: str | None = None) -> tuple[object, object]:
    user = Users(auth_provider="dev", auth_subject=str(uuid4()), display_name="WP-U5 Owner")
    session.add(user)
    session.flush()
    style = {"face_shape": face_shape} if face_shape else {}
    session.add(UserState(user_id=user.id, style_profile=style))
    session.flush()
    return user.id, user


def test_history_disabled_by_default_records_zero_rows(db):
    assert get_settings().attribute_history_enabled is False
    owner = _seed_state(db)
    resp = client.patch(
        "/v1/users/me",
        headers=HEADERS,
        json={"styleProfile": {"faceShape": "oval", "skinTone": "w02"}},
    )
    assert resp.status_code == 200
    version = resp.json()["version"]
    confirm = client.post(
        "/v1/users/me/attribute-actions",
        headers=HEADERS,
        json={
            "attribute": "faceShape",
            "action": "confirm",
            "expectedValue": "oval",
            "expectedVersion": version,
        },
    )
    assert confirm.status_code == 200
    with db() as session:
        rows = session.execute(
            select(UserAttributeHistory).where(UserAttributeHistory.user_id == owner)
        ).scalars().all()
        assert rows == []


def test_no_customer_facing_attribute_history_endpoint(db):
    _seed_state(db)
    resp = client.get("/v1/users/me/attribute-history", headers=HEADERS)
    assert resp.status_code == 404


def test_unauthorized_requests_rejected_fail_closed(db):
    assert client.get("/v1/users/me").status_code == 401
    assert client.post(
        "/v1/users/me/attribute-actions",
        json={"attribute": "faceShape", "action": "confirm", "expectedValue": "oval", "expectedVersion": 0},
    ).status_code == 401
    assert client.post(
        "/v1/users/me/learning-controls",
        json={"action": "disable", "expectedVersion": 0},
    ).status_code == 401
    assert client.get("/v1/users/me/preference-suggestions").status_code == 401


def test_current_state_authority_stale_rejection_clear_and_owner_isolation(db, history_recording):
    with db() as session:
        owner_a, _ = _create_owner(session)
        owner_b, _ = _create_owner(session, face_shape="round")
        run_a = AnalysisRuns(user_id=owner_a, run_type="hairstyle", engine_version="test")
        session.add(run_a)
        session.commit()

        repo = UserStateRepositorySQL(session)
        history_repo = AttributeHistoryRepositorySQL(session)

        # 1. Manual submission -> confirm -> correct
        UpdatePreferences(user_state=repo)(
            user_id=owner_a,
            style_profile={"face_shape": "oval"},
        )
        profile_v1 = repo.get_profile(user_id=owner_a)
        assert profile_v1.style_profile["face_shape"] == "oval"

        ApplyAttributeAction(user_state=repo)(
            user_id=owner_a,
            attribute="faceShape",
            action="confirm",
            expected_value="oval",
            expected_version=profile_v1.version,
            replacement_value=None,
        )
        profile_v2 = repo.get_profile(user_id=owner_a)
        assert profile_v2.style_profile["_provenance_face_shape"]["confirmed_by_user"] is True

        # 2. Stale/unconfirmed observation cannot overwrite confirmed user truth
        updated = repo.update_style_profile(
            user_id=owner_a,
            face_shape="square",
            source_run_id=str(run_a.id),
            confidence=0.95,
            confirmed_by_user=False,
            source="scan",
        )
        assert updated is True
        assert repo.get_profile(user_id=owner_a).style_profile["face_shape"] == "oval"

        # 3. Manual correction updates current value
        ApplyAttributeAction(user_state=repo)(
            user_id=owner_a,
            attribute="faceShape",
            action="correct",
            expected_value="oval",
            expected_version=repo.get_profile(user_id=owner_a).version,
            replacement_value="heart",
        )
        assert repo.get_profile(user_id=owner_a).style_profile["face_shape"] == "heart"

        # 4. Explicit clear removes current value; history preserves audit without restoring it
        UpdatePreferences(user_state=repo)(
            user_id=owner_a,
            style_profile={"face_shape": None},
        )
        cleared_profile = repo.get_profile(user_id=owner_a)
        assert "face_shape" not in cleared_profile.style_profile

        # 5. Owner isolation & cleared-attribute visibility fail-closed
        owner_b_rows = history_repo.list_for_owner(user_id=owner_b)
        assert all(r.user_id == owner_b for r in owner_b_rows)
        owner_a_rows = history_repo.list_for_owner(user_id=owner_a)
        assert len(owner_a_rows) >= 4
        # Cleared attribute history is withheld by project_attribute_history / query_owner_history
        visible_a = query_owner_history(
            owner_a_rows,
            user_id=owner_a,
            cleared_attribute_keys=("face_shape",),
        )
        assert visible_a == []
        # Cross-owner query returns empty
        assert query_owner_history(owner_a_rows, user_id=owner_b) == []


def test_duplicate_retry_and_collision_and_rollback(db, history_recording):
    with db() as session:
        owner_a, _ = _create_owner(session, face_shape="oval")
        session.commit()
        history_repo = AttributeHistoryRepositorySQL(session)
        op_key = uuid4()
        event = AttributeHistoryEvent(
            attribute_key="face_shape",
            event_kind=AttributeEventKind.SUBMISSION,
            outcome=AttributeOutcome.ACCEPTED,
            previous_value=None,
            candidate_value="oval",
            accepted_value="oval",
            profile_version_before=0,
            profile_version_after=1,
            operation_key=op_key,
            event_ordinal=0,
        )
        rec1, created1 = history_repo.append(user_id=owner_a, event=event)
        session.commit()
        assert created1 is True
        rec2, created2 = history_repo.append(user_id=owner_a, event=event)
        assert created2 is False
        assert rec2.id == rec1.id

        conflicting = AttributeHistoryEvent(
            attribute_key="face_shape",
            event_kind=AttributeEventKind.SUBMISSION,
            outcome=AttributeOutcome.ACCEPTED,
            previous_value=None,
            candidate_value="square",
            accepted_value="square",
            profile_version_before=0,
            profile_version_after=1,
            operation_key=op_key,
            event_ordinal=0,
        )
        with pytest.raises(AttributeHistoryCollision):
            history_repo.append(user_id=owner_a, event=conflicting)
        session.rollback()


def test_account_deletion_cascades_history_and_behavioral_data(db, history_recording):
    with db() as session:
        owner_a, _ = _create_owner(session, face_shape="oval")
        owner_b, _ = _create_owner(session, face_shape="square")
        history_repo = AttributeHistoryRepositorySQL(session)
        for uid, shape in ((owner_a, "oval"), (owner_b, "square")):
            history_repo.append(
                user_id=uid,
                event=AttributeHistoryEvent(
                    attribute_key="face_shape",
                    event_kind=AttributeEventKind.SUBMISSION,
                    outcome=AttributeOutcome.ACCEPTED,
                    previous_value=None,
                    candidate_value=shape,
                    accepted_value=shape,
                    profile_version_before=0,
                    profile_version_after=1,
                    operation_key=uuid4(),
                    event_ordinal=0,
                ),
            )
        session.commit()

        assert AuthRepositorySQL(session).delete_account(user_id=owner_a) is True
        session.commit()

        assert history_repo.list_for_owner(user_id=owner_a) == []
        assert len(history_repo.list_for_owner(user_id=owner_b)) == 1


def test_e7b_accepted_suggestion_survives_learning_disable_and_reset(db):
    owner = _seed_state(db)
    now = datetime.now(timezone.utc)
    with db() as session:
        for i in range(3):
            pid = uuid4()
            session.add(Product(
                id=pid, title=f"WP-U5 Navy Coat {i}", category="outerwear",
                availability=True, attributes={"color": "navy"}, price=100, currency="USD",
            ))
            session.flush()
            session.add(DiscoveryEvent(
                user_id=owner,
                event_type="product_save",
                target_type="product",
                target_id=str(pid),
                product_id=pid,
                surface="for_you_hero",
                client_event_id=uuid4(),
                payload_hash=f"hash-{i}",
                client_occurred_at=now - timedelta(days=1),
                received_at=now - timedelta(days=1),
            ))
        session.commit()

    # 1. Fetch suggestions and accept 'navy'
    sugg_resp = client.get("/v1/users/me/preference-suggestions", headers=HEADERS)
    assert sugg_resp.status_code == 200
    body = sugg_resp.json()
    navy = next(s for s in body["suggestions"] if s["value"] == "navy")
    assert navy["id"] == str(candidate_id(owner, "preferredColors", "navy"))

    accept = client.post(
        f"/v1/users/me/preference-suggestions/{navy['id']}/review",
        headers=HEADERS,
        json={"action": "accept", "expectedVersion": body["profileVersion"]},
    )
    assert accept.status_code == 200
    assert "navy" in accept.json()["preferences"]["stylePreferences"]["preferredColors"]
    v = accept.json()["version"]

    # 2. Duplicate acceptance returns 409 suggestion_unavailable
    dup = client.post(
        f"/v1/users/me/preference-suggestions/{navy['id']}/review",
        headers=HEADERS,
        json={"action": "accept", "expectedVersion": v},
    )
    assert dup.status_code == 409

    # 3. Disable learning and reset evidence -> accepted explicit preference survives
    dis = client.post(
        "/v1/users/me/learning-controls",
        headers=HEADERS,
        json={"action": "disable", "expectedVersion": v},
    )
    assert dis.status_code == 200
    assert dis.json()["learningControls"]["enabled"] is False
    assert "navy" in dis.json()["preferences"]["stylePreferences"]["preferredColors"]

    rst = client.post(
        "/v1/users/me/learning-controls",
        headers=HEADERS,
        json={"action": "resetEvidence", "expectedVersion": dis.json()["version"]},
    )
    assert rst.status_code == 200
    assert rst.json()["learningControls"]["evidenceCutoffAt"] is not None
    assert "navy" in rst.json()["preferences"]["stylePreferences"]["preferredColors"]
