from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError

from app.application.feedback import SubmitRecommendationFeedback
from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader


def test_read_preserves_identity_time_semantics_and_verified_metadata():
    owner, product, saved_id = uuid4(), uuid4(), uuid4()
    seen = datetime(2025, 1, 1, tzinfo=timezone.utc)
    event = dict(
        user_id=owner, event_type="product_click", client_occurred_at=seen,
        received_at=seen + timedelta(seconds=2), target_type="product",
        target_id=str(product), surface="for_you_grid",
        metadata_={"color": "untrusted"},
    )
    session = Mock()
    session.execute.side_effect = [
        [
            (SimpleNamespace(id=uuid4(), product_id=product, **event),
             "tops", "shirts", False, " Navy ", "probably cotton"),
            (SimpleNamespace(id=uuid4(), product_id=None, **event), None, None, None, None, None),
        ],
        [
            (SimpleNamespace(id=uuid4(), user_id=owner, occurred_at=seen,
                             rating="like", target_look_id=None,
                             target_saved_look_id=saved_id), None),
        ],
    ]
    session.scalars.return_value = [
        SimpleNamespace(id=saved_id, user_id=owner, created_at=seen + timedelta(days=1),
                        look_id=None, source_context="grooming")
    ]
    rows = BehavioralEvidenceReader(session).list_for_owner(owner_id=owner, limit=4)
    assert len({(row.source, row.id) for row in rows}) == 4
    assert all(row.owner_id == owner for row in rows)
    assert rows[0].event_type == "look_saved"
    by_status = {row.target_status: row for row in rows[1:]}
    resolved = by_status["resolved"]
    assert resolved.meaning == "observation"
    assert resolved.observed_at == seen
    assert resolved.recorded_at == seen + timedelta(seconds=2)
    assert resolved.current_product_category == "tops"
    assert resolved.current_product_subcategory == "shirts"
    assert resolved.current_product_available is False
    assert resolved.current_product_color_id == "navy"
    assert resolved.current_product_material_id is None
    assert by_status["unavailable"].target_id == str(product)
    assert by_status["unavailable"].current_product_category is None
    assert by_status["unknown"].meaning == "explicit_feedback"
    assert by_status["unknown"].rating == "like"
    assert by_status["unknown"].target_id is None

    queries = [call.args[0].compile(dialect=postgresql.dialect())
               for call in (*session.execute.call_args_list, *session.scalars.call_args_list)]
    for query in queries:
        assert owner in query.params.values()
        assert "WHERE " in str(query) and "LIMIT " in str(query)
    assert "discovery_events.guest_session_id IS NULL" in str(queries[0])
    assert "saved_looks.user_id = " in str(queries[1])
    session.commit.assert_not_called()
    session.add.assert_not_called()


def test_missing_owner_and_unbounded_reads_fail_before_query():
    session = Mock()
    reader = BehavioralEvidenceReader(session)
    with pytest.raises(ValueError):
        reader.list_for_owner(owner_id=None)
    with pytest.raises(ValueError):
        reader.list_for_owner(owner_id=uuid4(), limit=101)
    session.execute.assert_not_called()


@pytest.mark.parametrize("winner_rating, status", [("like", None), ("dislike", 409), (None, 500)])
def test_feedback_concurrent_replay_compares_the_winning_payload(winner_rating, status):
    owner = uuid4()
    feedback = Mock()
    winner = None if winner_rating is None else SimpleNamespace(
        rating=winner_rating, reason=None, target_look_id=None, target_saved_look_id=None
    )
    feedback.get_by_idempotency.side_effect = [None, winner]
    feedback.insert.side_effect = IntegrityError("INSERT", {}, Exception())
    submit = SubmitRecommendationFeedback(feedback=feedback, saved_looks=Mock(), looks=Mock())
    if status is None:
        assert submit(user_id=owner, rating="like", idempotency_key="one") is winner
    else:
        from app.api.errors import ApiError

        with pytest.raises(ApiError) as error:
            submit(user_id=owner, rating="like", idempotency_key="one")
        assert error.value.status_code == status
    feedback.rollback.assert_called_once()
    feedback.get_by_idempotency.assert_called_with(user_id=owner, idempotency_key="one")
    feedback.commit.assert_not_called()
