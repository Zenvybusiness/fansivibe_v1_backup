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
