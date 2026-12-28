"""Unit tests for DEC-061-bounded wear_observations evidence projection (IMP-03 M2.04/M2.10)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.domain.learning_controls import LearningControls
from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _FakeSession:
    def __init__(self, rows):
        self._rows = rows
        self.execute_calls = 0

    def execute(self, stmt):
        self.execute_calls += 1
        return _FakeResult(self._rows)


def test_wear_observations_disabled_learning_returns_empty_without_query() -> None:
    session = _FakeSession([])
    reader = BehavioralEvidenceReader(session)  # type: ignore[arg-type]
    result = reader.wear_observations(
        owner_id=uuid4(),
        controls=LearningControls(enabled=False),
    )
    assert result == []
    assert session.execute_calls == 0


def test_wear_observations_validates_owner_and_limit() -> None:
    reader = BehavioralEvidenceReader(_FakeSession([]))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="owner UUID"):
        reader.wear_observations(owner_id="not-a-uuid", controls=LearningControls())  # type: ignore[arg-type]
    for bad_limit in (0, 101, True, False, "10"):
        with pytest.raises(ValueError, match="limit"):
            reader.wear_observations(
                owner_id=uuid4(),
                controls=LearningControls(),
                limit=bad_limit,  # type: ignore[arg-type]
            )


def test_wear_observations_respects_cutoff_and_classifies_as_observation_only() -> None:
    owner = uuid4()
    saved_look_id = uuid4()
    now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
    cutoff = now - timedelta(days=2)

    pre_cutoff_row = (uuid4(), owner, ["b", "a"], saved_look_id, now - timedelta(days=5), now - timedelta(days=5))
    attributed_row = (uuid4(), owner, ["item-2", "item-1"], saved_look_id, now - timedelta(hours=4), now - timedelta(hours=4))
    plain_group_id = uuid4()
    plain_row = (plain_group_id, owner, ["item-3", "item-1"], None, now - timedelta(hours=1), now - timedelta(hours=1))

    reader = BehavioralEvidenceReader(_FakeSession([pre_cutoff_row, attributed_row, plain_row]))  # type: ignore[arg-type]
    evidence = reader.wear_observations(
        owner_id=owner,
        controls=LearningControls(enabled=True, cutoff=cutoff),
    )

    assert len(evidence) == 2
    first, second = evidence
    assert first.source == "wear"
    assert first.event_type == "outfit_worn"
    assert first.meaning == "observation"
    assert first.target_type == "saved_look"
    assert first.target_id == str(saved_look_id)
    assert first.saved_look_id == saved_look_id
    assert first.item_ids == ("item-1", "item-2")
    assert first.rating is None

    assert second.source == "wear"
    assert second.event_type == "items_worn"
    assert second.meaning == "observation"
    assert second.target_type == "wardrobe_group"
    assert second.target_id == str(plain_group_id)
    assert second.saved_look_id is None
    assert second.item_ids == ("item-1", "item-3")
    assert second.rating is None


def test_wear_observations_postgresql_owner_isolation_and_cutoff(db) -> None:
    from app.infrastructure.db.models import SavedLooks, Users, WardrobeWearGroups

    owner_a = uuid4()
    owner_b = uuid4()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=2)
    item_1, item_2 = uuid4(), uuid4()
    look_id = uuid4()

    with db() as session:
        session.add_all([
            Users(id=owner_a, auth_provider="test", auth_subject=f"m2-a-{owner_a}", display_name="Owner A"),
            Users(id=owner_b, auth_provider="test", auth_subject=f"m2-b-{owner_b}", display_name="Owner B"),
        ])
        session.flush()
        session.add(
            SavedLooks(
                id=look_id,
                user_id=owner_a,
                look_id=None,
                title="M2 Test Look",
                source_context="outfit",
                idempotency_key=f"look-{uuid4()}",
                snapshot={"selectedItemIds": [str(item_1), str(item_2)]},
            )
        )
        session.flush()
        pre_cutoff = WardrobeWearGroups(
            id=uuid4(),
            user_id=owner_a,
            idempotency_key=f"pre-{uuid4()}",
            item_ids=[str(item_1)],
            saved_look_id=None,
            worn_at=now - timedelta(days=5),
            created_at=now - timedelta(days=5),
        )
        post_outfit = WardrobeWearGroups(
            id=uuid4(),
            user_id=owner_a,
            idempotency_key=f"out-{uuid4()}",
            item_ids=[str(item_2), str(item_1)],
            saved_look_id=look_id,
            worn_at=now - timedelta(hours=3),
            created_at=now - timedelta(hours=3),
        )
        post_items = WardrobeWearGroups(
            id=uuid4(),
            user_id=owner_a,
            idempotency_key=f"itm-{uuid4()}",
            item_ids=[str(item_1)],
            saved_look_id=None,
            worn_at=now - timedelta(hours=1),
            created_at=now - timedelta(hours=1),
        )
        other_owner = WardrobeWearGroups(
            id=uuid4(),
            user_id=owner_b,
            idempotency_key=f"oth-{uuid4()}",
            item_ids=[str(item_2)],
            saved_look_id=None,
            worn_at=now - timedelta(minutes=30),
            created_at=now - timedelta(minutes=30),
        )
        session.add_all([pre_cutoff, post_outfit, post_items, other_owner])
        session.commit()

    with db() as session:
        reader = BehavioralEvidenceReader(session)
        assert reader.wear_observations(owner_id=owner_a, controls=LearningControls(enabled=False)) == []

        rows_a = reader.wear_observations(
            owner_id=owner_a,
            controls=LearningControls(enabled=True, cutoff=cutoff),
        )
        assert [r.id for r in rows_a] == [post_items.id, post_outfit.id]
        assert rows_a[0].event_type == "items_worn"
        assert rows_a[0].meaning == "observation"
        assert rows_a[1].event_type == "outfit_worn"
        assert rows_a[1].meaning == "observation"
        assert rows_a[1].saved_look_id == look_id
        assert rows_a[1].item_ids == tuple(sorted([str(item_1), str(item_2)]))

        rows_b = reader.wear_observations(owner_id=owner_b, controls=LearningControls())
        assert [r.id for r in rows_b] == [other_owner.id]
