"""Focused regression tests for Batch 02 shared data & intelligence fixes."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.application.complete_looks_consumer import evaluate_complete_looks_internal
from app.application.outfits import SwapOutfitSlot
from app.application.saved_looks import SaveRecommendation
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope, RequestContext


def test_complete_looks_internal_uses_request_budget_cap_and_currency() -> None:
    """GAP-INT-02: request-scoped budget cap/currency drives catalog retrieval filter."""
    owner_id = str(uuid4())
    ctx_result = ContextBuilder.build(
        owner=OwnerScope.authenticated(owner_id),
        request_context=RequestContext(
            occasion="office",
            request_budget_cap=3000.0,
            request_budget_currency="INR",
        ),
        evaluation_time=datetime(2026, 12, 30, tzinfo=timezone.utc),
    )

    seen_criteria = []

    def fake_retrieval(*, criteria, sort_order, page, page_size):
        seen_criteria.append(criteria)
        return SimpleNamespace(items=[])

    retrieval = MagicMock(side_effect=fake_retrieval)
    retrieval._repo = MagicMock()

    with patch("app.application.complete_looks_consumer.resolve_domain_knowledge") as mock_resolve:
        mock_resolve.return_value = SimpleNamespace(
            context_result=ctx_result,
            knowledge_result=SimpleNamespace(entries=()),
        )
        with patch(
            "app.application.complete_looks_consumer.evaluate_complete_looks_from_combined_input"
        ) as mock_eval:
            mock_eval.return_value = SimpleNamespace(looks=())
            evaluate_complete_looks_internal(
                ctx_result,
                retrieval,
                max_budget=None,
                budget_currency=None,
                allow_wardrobe=False,
            )

    assert seen_criteria, "expected catalog retrieval calls per slot"
    assert all(c.currency == "INR" for c in seen_criteria)


def test_swap_outfit_slot_passes_profiles_to_build_feedback_context() -> None:
    """GAP-INT-01: SwapOutfitSlot passes user_state so outcome signals apply."""
    user_id = uuid4()
    top_old = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        name="Old Shirt",
        category="tops",
        color="white",
        material="cotton",
        fit="regular",
        fit_confidence=0.8,
        is_favorite=False,
    )
    bottom = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        name="Navy Chinos",
        category="bottoms",
        color="navy",
        material="cotton",
        fit="regular",
        fit_confidence=0.8,
        is_favorite=False,
    )
    top_new = SimpleNamespace(
        id=uuid4(),
        user_id=user_id,
        name="Blue Shirt",
        category="tops",
        color="blue",
        material="cotton",
        fit="regular",
        fit_confidence=0.8,
        is_favorite=False,
    )
    items = {i.id: i for i in (top_old, bottom, top_new)}

    wardrobe_repo = MagicMock()
    wardrobe_repo.get_by_id.side_effect = lambda *, user_id, item_id: items.get(item_id)
    wardrobe_repo.get_for_user.return_value = (list(items.values()), len(items))
    user_state_repo = MagicMock()
    user_state_repo.get_profile.return_value = SimpleNamespace(preferences={})

    use_case = SwapOutfitSlot(
        wardrobe_items=wardrobe_repo,
        user_state=user_state_repo,
        feedback=MagicMock(),
        saved_looks=MagicMock(),
        wears=MagicMock(),
    )

    with patch("app.application.outfits.build_feedback_context") as mock_fb:
        mock_fb.return_value = SimpleNamespace(
            liked_outfits=(),
            disliked_outfits=(),
            worn_combinations=(),
        )
        use_case.execute(
            user_id=user_id,
            current_garment_ids=[top_old.id, bottom.id],
            slot="tops",
            replacement_garment_id=top_new.id,
            occasion="casual",
            mood="relaxed",
            fit="regular",
            color_palette="neutral",
        )

    assert mock_fb.call_count >= 2
    for call in mock_fb.call_args_list:
        assert call.kwargs.get("profiles") is user_state_repo


def test_save_recommendation_rejects_unpublished_catalogue_ref() -> None:
    """G02: catalogue:<CODE> saves must resolve against published records."""
    use_case = SaveRecommendation(
        saved_looks=MagicMock(),
        signals=MagicMock(),
        knowledge=MagicMock(),
        wardrobe_items=MagicMock(),
        catalogue_resolver=lambda _code: None,
    )
    with pytest.raises(ApiError) as exc:
        use_case(
            user_id=uuid4(),
            look_id="catalogue:UNPUBLISHED-1",
            title="Forged Entry",
            snapshot={"title": "Forged Entry"},
            source_context="outfit",
            idempotency_key="catalogue-save-UNPUBLISHED-1",
        )
    assert exc.value.status_code == 404
