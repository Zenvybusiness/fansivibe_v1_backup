"""Database-independent attribute history access, projection and privacy tests.

These exercise the owner-scoped read contract, allowlisted projection,
rejected/cleared fail-closed behavior, deterministic pagination, retention
eligibility and no-mutation guarantees using constructed records and a fake session.
Actual PostgreSQL execution is deferred to the external batch (EXT-09).
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.domain.attribute_history import (
    AttributeEventKind,
    AttributeHistoryEvent,
    AttributeHistoryEvidence,
    AttributeHistoryRecord,
    AttributeOutcome,
    AttributeReason,
    AttributeHistoryView,
    project_attribute_history,
    query_owner_history,
    retention_eligible,
)
from app.infrastructure.db.repositories import AttributeHistoryRepositorySQL

OWNER = uuid4()
OTHER = uuid4()
BASE = datetime(2026, 12, 1, tzinfo=timezone.utc)


def _record(
    *,
    attribute_key="face_shape",
    event_kind=AttributeEventKind.OBSERVATION,
    outcome=AttributeOutcome.ACCEPTED,
    previous_value="oval",
    candidate_value="oval",
    accepted_value="oval",
    recorded_at=BASE,
    user_id=OWNER,
    evidence=None,
    reason_code=None,
    version_before=0,
    version_after=1,
):
    return AttributeHistoryRecord(
        id=uuid4(),
        user_id=user_id,
        attribute_key=attribute_key,
        event_kind=event_kind,
        outcome=outcome,
        reason_code=reason_code,
        previous_value=previous_value,
        candidate_value=candidate_value,
        accepted_value=accepted_value,
        profile_version_before=version_before,
        profile_version_after=version_after,
        operation_key=uuid4(),
        event_ordinal=0,
        recorded_at=recorded_at,
        source_run_id=None,
        evidence=evidence,
    )


def test_owner_scoped_retrieval_excludes_foreign_owner():
    mine = _record(recorded_at=BASE)
    theirs = _record(recorded_at=BASE, user_id=OTHER)
    views = query_owner_history([mine, theirs], user_id=OWNER)
    assert len(views) == 1
    assert views[0].id == mine.id


def test_sql_repository_materializes_history_rows_for_writes_and_reads():
    record = _record(evidence=AttributeHistoryEvidence(confidence=0.8))
    row = record.model_dump(mode="json")
    row.update(id=record.id, user_id=record.user_id, recorded_at=record.recorded_at)
    session = Mock()
    mappings = session.execute.return_value.mappings
    mappings.return_value.one_or_none.return_value = row
    repo = AttributeHistoryRepositorySQL(session)

    event = AttributeHistoryEvent.model_validate(
        record.model_dump(exclude={"id", "user_id", "recorded_at"})
    )
    assert repo.append(user_id=OWNER, event=event) == (record, True)
    mappings.return_value = iter([row])
    assert repo.list_for_owner(user_id=OWNER) == [record]
    mappings.return_value = iter([row])
    assert repo.list_for_attribute(user_id=OWNER, attribute_key="face_shape") == [record]


def test_canonical_attribute_filter():
    face = _record(attribute_key="face_shape", recorded_at=BASE)
    skin = _record(attribute_key="skin_tone", recorded_at=BASE + timedelta(seconds=1))
    views = query_owner_history([face, skin], user_id=OWNER, attribute_key="skin_tone")
    assert [view.attribute_key for view in views] == ["skin_tone"]


def test_invalid_attribute_rejected():
    with pytest.raises(ValueError):
        query_owner_history([], user_id=OWNER, attribute_key="forehead")


def test_bounded_pagination_and_limit_validation():
    records = [_record(recorded_at=BASE + timedelta(seconds=i)) for i in range(5)]
    page = query_owner_history(records, user_id=OWNER, limit=2, offset=1)
    assert len(page) == 2
    with pytest.raises(ValueError):
        query_owner_history(records, user_id=OWNER, limit=0)
    with pytest.raises(ValueError):
        query_owner_history(records, user_id=OWNER, limit=101)
    with pytest.raises(ValueError):
        query_owner_history(records, user_id=OWNER, offset=-1)


def test_deterministic_newest_first_ordering_with_ties():
    same = BASE
    a = _record(recorded_at=same)
    b = _record(recorded_at=same)
    views = query_owner_history([a, b], user_id=OWNER)
    assert [view.id for view in views] == sorted(
        [a.id, b.id], key=lambda ident: ident, reverse=True
    )


def test_empty_history():
    assert query_owner_history([], user_id=OWNER) == []


def test_typed_evidence_projection_allowlisted():
    evidence = AttributeHistoryEvidence(source="scan", confidence=0.8)
    record = _record(evidence=evidence)
    view = project_attribute_history(record)
    assert isinstance(view, AttributeHistoryView)
    assert view.evidence == evidence
    dumped = view.model_dump()
    assert "operation_key" not in dumped
    assert "event_ordinal" not in dumped
    assert "user_id" not in dumped


def test_unknown_confidence_and_timestamps_not_fabricated():
    record = _record(evidence=AttributeHistoryEvidence(source="legacy"))
    view = project_attribute_history(record)
    assert view.evidence.confidence is None
    assert view.evidence.observed_at is None
    assert view.evidence.confirmed_at is None


def test_historical_confirmation_ambiguity_preserved():
    evidence = AttributeHistoryEvidence(source="user", confirmed_by_user=True)
    view = project_attribute_history(_record(evidence=evidence))
    assert view.evidence.confirmed_by_user is True
    assert view.evidence.confirmed_at is None


def test_rejected_candidates_excluded_by_default():
    rejected = _record(
        outcome=AttributeOutcome.REJECTED,
        reason_code=AttributeReason.USER_PROTECTED,
        candidate_value="square",
        accepted_value="oval",
        version_after=0,
    )
    accepted = _record(recorded_at=BASE + timedelta(seconds=1))
    assert project_attribute_history(rejected) is None
    views = query_owner_history([rejected, accepted], user_id=OWNER)
    assert [view.id for view in views] == [accepted.id]


def test_cleared_attribute_visibility_fails_closed():
    cleared = _record(
        attribute_key="face_shape",
        event_kind=AttributeEventKind.CLEAR,
        previous_value="oval",
        candidate_value=None,
        accepted_value=None,
    )
    prior = _record(attribute_key="face_shape", recorded_at=BASE - timedelta(seconds=1))
    assert project_attribute_history(cleared, cleared_attribute_keys={"face_shape"}) is None
    assert project_attribute_history(prior, cleared_attribute_keys={"face_shape"}) is None
    assert query_owner_history([cleared, prior], user_id=OWNER, cleared_attribute_keys={"face_shape"}) == []


def test_history_does_not_restore_current_profile_values():
    record = _record(previous_value="oval", accepted_value="square")
    view = project_attribute_history(record)
    assert view.accepted_value == "square"
    assert record.accepted_value == "square"


def test_history_reads_do_not_mutate_records():
    record = _record()
    before = record.model_dump()
    query_owner_history([record], user_id=OWNER)
    project_attribute_history(record)
    assert record.model_dump() == before


def test_disabled_history_behavior_is_default():
    from app.config.settings import get_settings

    assert get_settings().attribute_history_enabled is False


def test_account_deletion_access_safeguard_owner_mismatch():
    # A record for a deleted/foreign owner is never returned to another owner.
    deleted = _record(user_id=OTHER)
    assert query_owner_history([deleted], user_id=OWNER) == []


def test_retention_disabled_without_approved_policy():
    record = _record(recorded_at=BASE)
    now = BASE + timedelta(days=3650)
    assert retention_eligible(record, now=now, duration_days=None) is False
    assert retention_eligible(record, now=now, duration_days=0) is False


def test_retention_eligibility_is_pure_and_bounded():
    record = _record(recorded_at=BASE)
    now = BASE + timedelta(days=10)
    assert retention_eligible(record, now=now, duration_days=5) is True
    assert retention_eligible(record, now=now, duration_days=20) is False


def test_existing_event_identity_fields_preserved():
    record = _record()
    view = project_attribute_history(record)
    assert view.id == record.id
    assert view.profile_version_before == record.profile_version_before
    assert view.profile_version_after == record.profile_version_after


def test_no_raw_provider_data_exposure():
    evidence = AttributeHistoryEvidence(source="ollama-vision-v1", confidence=0.5)
    view = project_attribute_history(_record(evidence=evidence))
    dumped = view.model_dump()
    forbidden = {"image", "image_bytes", "landmarks", "measurements", "matrix", "raw"}
    assert forbidden.isdisjoint(dumped.keys())
    assert forbidden.isdisjoint((dumped.get("evidence") or {}).keys())
