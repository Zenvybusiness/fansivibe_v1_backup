from __future__ import annotations

from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.application.skin_evaluation import evaluate_skin_appearance_internal
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope
from app.domain.services.fashion_evaluation import FashionCandidateInput
from scripts import dev_knowledge as dk


def test_r9e1bd_color_guidance_is_consumed_without_suitability_or_score_inflation():
    base, overlay, merged, _index, _base_ids = dk.merged(dk.DEFAULT_ROOT)
    owner = OwnerScope(is_authenticated=True, owner_id="r9e1bd-test")
    neutral = FashionCandidateInput(
        candidate_id="neutral-accent", fashion_category="color_palette", colors=("navy", "beige")
    )
    navy = FashionCandidateInput(candidate_id="navy", fashion_category="color_palette", color="navy")
    white = FashionCandidateInput(candidate_id="white", fashion_category="color_palette", color="white")

    def evaluate(documents, preferences=None, candidates=(neutral,), skin=False):
        ctx = ContextBuilder.build(owner=owner, preferences=preferences or {})
        skin_result = evaluate_skin_appearance_internal(ctx) if skin else None
        return evaluate_fashion_candidates_internal(
            ctx, candidates, corpus_documents=documents, isolated_inspection=True,
            usage_purpose="internal_inspection", skin_evaluation=skin_result,
        )

    # 1. Neutral anchor and accent: same bounded D3 finding before and after update.
    before_neutral = evaluate(base)
    after_neutral = evaluate(merged)
    before_dimension = before_neutral.evaluations[0].color_evaluation.outfit_color_compatibility
    after_dimension = after_neutral.evaluations[0].color_evaluation.outfit_color_compatibility
    assert before_dimension.status == after_dimension.status
    assert any(field.startswith("rule-color-relationships-and-combinations.claims.draft-r9e1bd-") for field in after_dimension.consumed_knowledge_fields)

    # 2. Explicit preference remains a distinct D5 signal; it is not complexion suitability.
    pref = {"explicit_style_preferences": {"preferredColors": ["navy"]}}
    before_pref = evaluate(base, pref, (navy, white))
    after_pref = evaluate(merged, pref, (navy, white))
    assert [e.personal_preference_alignment.status for e in before_pref.evaluations] == [e.personal_preference_alignment.status for e in after_pref.evaluations]

    # 3. Missing appearance evidence remains blocked; development claims are traced to abstention.
    before_skin = evaluate(base, candidates=(navy,), skin=True)
    after_skin = evaluate(merged, candidates=(navy,), skin=True)
    skin_dim = after_skin.evaluations[0].color_evaluation.skin_color_relationship
    assert skin_dim.status in {"policy_blocked", "ineligible_knowledge"}
    assert any(field.startswith("rule-color-personal-harmony.claims.") for field in skin_dim.consumed_knowledge_fields)
    assert before_skin.evaluations[0].color_evaluation.skin_color_relationship.status == skin_dim.status

    # 4. Evaluator contract has no lighting/observation input; do not infer one from the color label.
    lighting_inputs = getattr(navy, "lighting_condition", None)
    assert lighting_inputs is None

