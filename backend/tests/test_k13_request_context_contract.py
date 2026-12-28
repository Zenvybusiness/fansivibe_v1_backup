"""Contract tests connecting K13 decision_request_context to RequestContext/ContextBuilder."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.application import occasion_practical_intelligence as k13
from app.data.ffo import corpus
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope, RequestContext


def _index() -> dict:
    return corpus.build_index(corpus.load_documents())


def test_k13_projection_round_trips_into_request_context_and_builder() -> None:
    interaction = k13.OccasionPracticalInteraction.create(
        k13.OccasionPracticalRequest(
            evaluation_index=_index(),
            knowledge_eligibility=k13.OccasionKnowledgeEligibility.internal(),
        )
    )
    occasion_q = next(
        q for q in interaction.evaluation.clarification_questions if q.question_id == "specify_occasion"
    )
    clarified = interaction.answer(occasion_q.question_id, "office")
    budget_q = next(
        q for q in clarified.evaluation.clarification_questions if q.question_id == "clarify_budget"
    )
    clarified = clarified.answer(budget_q.question_id, "5000 INR")

    projection = k13.decision_request_context(clarified.request)
    req_ctx = RequestContext.from_k13_projection(projection)

    assert req_ctx.occasion == "office"
    assert req_ctx.request_budget_cap == 5000.0
    assert req_ctx.request_budget_currency == "INR"
    assert len(req_ctx.answer_provenance) == 2
    assert dict(req_ctx.answer_provenance[0]) == {
        "question_id": "specify_occasion",
        "value": "office",
        "source": "temporary_clarification",
    }
    assert dict(req_ctx.answer_provenance[1]) == {
        "question_id": "clarify_budget",
        "value": "5000 INR",
        "source": "temporary_clarification",
    }

    profile_prefs = {
        "explicit_style_preferences": {
            "excludedColors": ["neon_green"],
            "neverRecommendAesthetics": ["goth"],
        }
    }
    snapshot_before = dict(profile_prefs["explicit_style_preferences"])

    result = ContextBuilder.build(
        owner=OwnerScope.authenticated(str(uuid4())),
        preferences=profile_prefs,
        request_context=req_ctx,
        evaluation_time=datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc),
    )

    assert result.context.request.occasion == "office"
    assert result.context.request.request_budget_cap == 5000.0
    assert result.context.request.request_budget_currency == "INR"
    assert result.context.request.answer_provenance == req_ctx.answer_provenance

    # Trace includes temporary clarification provenance without mutating persistent profile
    prov_trace = result.trace.fields["request.answer_provenance"]
    assert prov_trace.selected_source == "request_context"
    assert prov_trace.precedence_rule == "temporary_clarification_provenance"
    assert prov_trace.is_unknown is False

    # Permanent exclusions remain intact and untouched
    assert profile_prefs["explicit_style_preferences"] == snapshot_before
    assert result.context.preferences.explicit_style_preferences.excluded_colors == ("neon_green",)
    assert result.context.preferences.explicit_style_preferences.never_recommend_aesthetics == ("goth",)


def test_empty_answer_provenance_is_omitted_from_trace() -> None:
    req_ctx = RequestContext.from_k13_projection({"occasion": "casual"})
    assert req_ctx.answer_provenance == ()
    result = ContextBuilder.build(
        owner=OwnerScope.guest(),
        request_context=req_ctx,
        evaluation_time=datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc),
    )
    assert "request.answer_provenance" not in result.trace.fields


def test_invalid_k13_projection_and_provenance_fail_closed() -> None:
    with pytest.raises(ValueError, match="projection must be a mapping"):
        RequestContext.from_k13_projection("not-a-mapping")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="sequence of provenance mappings"):
        RequestContext.from_k13_projection({"answer_provenance": {"question_id": "x", "source": "y"}})

    with pytest.raises(ValueError, match="non-empty question_id"):
        RequestContext.from_k13_projection({"answer_provenance": [{"question_id": "", "source": "temporary_clarification"}]})

    with pytest.raises(ValueError, match="non-empty source"):
        RequestContext.from_k13_projection({"answer_provenance": [{"question_id": "specify_occasion", "value": "office", "source": ""}]})
