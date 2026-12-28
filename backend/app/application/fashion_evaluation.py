"""Internal / Test-Only Application Composition for Fashion Evaluation (D3.1).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
optional D2.5/D2.6 appearance evaluations + `evaluate_fashion_candidates` (D3.1).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- Existing production scoring, ranking, and candidate eligibility remain untouched.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.body_evaluation import evaluate_body_appearance_internal
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.skin_evaluation import evaluate_skin_appearance_internal
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
from app.domain.services.accessory_evaluation import (
    REL_BELT_COMPLEMENTS_TROUSERS_ID,
)
from app.domain.services.body_evaluation import BodyAppearanceResult
from app.domain.services.color_evaluation import (
    COLOR_RELATIONSHIPS_RULE_ID,
    COLOR_PERSONAL_HARMONY_RULE_ID,
    PALETTE_VOCABULARY_RULE_ID,
)
from app.domain.services.combined_appearance_evaluation import (
    CombinedAppearanceHarmonyResult,
)
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.face_evaluation import FacialEvaluationPilotResult
from app.domain.services.fashion_evaluation import (
    CATEGORY_TO_KNOWLEDGE_DOMAIN,
    FashionCandidateInput,
    FashionEvaluationResult,
    SyntheticFashionConstraintSpec,
    evaluate_fashion_candidates,
)
from app.domain.services.garment_evaluation import RULE_FITTED_WIDE_BALANCED_ID
from app.domain.services.outfit_evaluation import K11_FORMULA_RULE_ID
from app.domain.services.knowledge_resolver import (
    CombinedDecisionInput,
    KnowledgeQuery,
    KnowledgeResolutionResult,
    KnowledgeResolutionTraceEntry,
    ResolvedKnowledgeItem,
)
from app.domain.services.skin_evaluation import SkinAppearanceResult
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def build_queries_for_fashion_candidates(
    candidates: Sequence[FashionCandidateInput],
    *,
    usage_purpose: str = "decision_evaluation",
) -> dict[str, list[KnowledgeQuery]]:
    """Derive bounded KnowledgeQuery objects grouped by KnowledgeResolver domain."""
    by_domain: dict[str, list[KnowledgeQuery]] = {}
    seen: set[tuple[str, str | None, str | None, str | None]] = set()

    def _add(
        domain: str,
        concept: str | None = None,
        rule_id: str | None = None,
        entity_kind: str | None = None,
    ) -> None:
        key = (domain, concept, rule_id, entity_kind)
        if key in seen:
            return
        seen.add(key)
        by_domain.setdefault(domain, []).append(
            KnowledgeQuery(
                domain=domain,
                concept=concept,
                entity_kind=entity_kind,
                rule_id=rule_id,
                usage_purpose=usage_purpose,
            )
        )

    for cand in candidates:
        domain = CATEGORY_TO_KNOWLEDGE_DOMAIN[cand.fashion_category]
        for rule_id in cand.knowledge_rule_ids:
            _add(domain, rule_id=rule_id)
        for concept in cand.knowledge_concept_queries:
            _add(domain, concept=concept)
        if cand.canonical_id:
            _add(domain, concept=cand.canonical_id)
        elif cand.subcategory and cand.fashion_category in ("garment", "footwear", "accessory", "material"):
            _add(domain, concept=cand.subcategory)
        if cand.color:
            _add("color", concept=cand.color)
            _add("color", rule_id=COLOR_PERSONAL_HARMONY_RULE_ID)
        for col in cand.colors:
            if col:
                _add("color", concept=col)
                _add("color", rule_id=COLOR_PERSONAL_HARMONY_RULE_ID)
        if cand.requested_palette:
            _add("color", rule_id=PALETTE_VOCABULARY_RULE_ID)
        if len(cand.colors) >= 2:
            _add("color", rule_id=COLOR_RELATIONSHIPS_RULE_ID)
        if cand.material:
            _add("garment", concept=cand.material)
        if cand.upper_material and cand.upper_material != cand.material:
            _add("garment", concept=cand.upper_material)
        if cand.metal and cand.metal not in (cand.material, cand.upper_material):
            _add("garment", concept=cand.metal)
        if isinstance(cand.composition_percentages, Mapping):
            for mat_k in cand.composition_percentages:
                if mat_k:
                    _add("garment", concept=str(mat_k))
        if cand.fit:
            _add("garment", concept=cand.fit, entity_kind="fit")
        if cand.silhouette:
            _add("garment", concept=cand.silhouette, entity_kind="silhouette")
        if cand.pattern:
            _add("garment", concept=cand.pattern, entity_kind="pattern")
        if cand.top_concept:
            _add("garment", concept=cand.top_concept)
        if cand.bottom_concept:
            _add("garment", concept=cand.bottom_concept)
        if cand.fashion_category == "outfit" and (
            cand.top_concept
            or cand.bottom_concept
            or cand.outfit_components
            or (cand.top_fit and cand.bottom_silhouette)
        ):
            _add("outfit", rule_id=RULE_FITTED_WIDE_BALANCED_ID)
        if cand.requested_formula_id:
            _add("outfit", rule_id=K11_FORMULA_RULE_ID)
        if cand.fashion_category == "accessory" and cand.bottom_concept and (
            "belt" in (cand.canonical_id or "") or "belt" in (cand.subcategory or "").lower()
        ):
            _add("accessory", rule_id=REL_BELT_COMPLEMENTS_TROUSERS_ID)
        if cand.aesthetic:
            _add("aesthetic", concept=cand.aesthetic)
        for comp in cand.outfit_components:
            comp_dom = (
                "footwear"
                if comp.slot == "footwear"
                else ("accessory" if comp.slot == "accessories" else "garment")
            )
            if comp.canonical_id:
                _add(comp_dom, concept=comp.canonical_id)
            elif comp.subcategory:
                _add(comp_dom, concept=comp.subcategory)
            if comp.color:
                _add("color", concept=comp.color)
            for col in comp.colors:
                if col:
                    _add("color", concept=col)
            if comp.material:
                _add("garment", concept=comp.material)
            if comp.upper_material and comp.upper_material != comp.material:
                _add("garment", concept=comp.upper_material)
            if comp.metal and comp.metal not in (comp.material, comp.upper_material):
                _add("garment", concept=comp.metal)
            if isinstance(comp.composition_percentages, Mapping):
                for mat_k in comp.composition_percentages:
                    if mat_k:
                        _add("garment", concept=str(mat_k))
            if comp.fit:
                _add("garment", concept=comp.fit, entity_kind="fit")
            if comp.silhouette:
                _add("garment", concept=comp.silhouette, entity_kind="silhouette")
            if comp.pattern:
                _add("garment", concept=comp.pattern, entity_kind="pattern")
            if comp.aesthetic:
                _add("aesthetic", concept=comp.aesthetic)
        if len(
            {
                c
                for comp in cand.outfit_components
                for c in (comp.color, *comp.colors)
                if c
            }
        ) >= 2:
            _add("color", rule_id=COLOR_RELATIONSHIPS_RULE_ID)

    return by_domain


def evaluate_fashion_candidates_internal(
    context_result: ContextBuildResult,
    candidates: Sequence[FashionCandidateInput],
    *,
    decision_task: str = "d3_1_fashion_evaluation",
    explicit_queries: Sequence[KnowledgeQuery] | None = None,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundles_by_domain: Mapping[str, ReceiptBundleResult] | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    face_evaluation: FacialEvaluationPilotResult | None = None,
    skin_evaluation: SkinAppearanceResult | None = None,
    body_evaluation: BodyAppearanceResult | None = None,
    combined_appearance: CombinedAppearanceHarmonyResult | None = None,
    include_d2_appearance: bool = False,
    synthetic_specs: Sequence[SyntheticFashionConstraintSpec] = (),
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    dismissed_suggestions: Mapping[str, Sequence[str]] | None = None,
    removed_preferences: Mapping[str, Sequence[str]] | None = None,
) -> FashionEvaluationResult:
    """Internal-only application entry point for D3.1 Shared Fashion Evaluation."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()

    grouped: dict[str, list[KnowledgeQuery]] = {}
    if explicit_queries is not None:
        for q in explicit_queries:
            grouped.setdefault(q.domain, []).append(q)
    else:
        grouped = build_queries_for_fashion_candidates(
            candidates, usage_purpose=usage_purpose
        )
        explicit_prefs = context_result.context.preferences.explicit_style_preferences
        seen_color_concepts = {
            q.concept for q in grouped.get("color", []) if q.concept is not None
        }
        for pref_col in (
            *(explicit_prefs.preferred_colors or ()),
            *(explicit_prefs.disliked_colors or ()),
            *(explicit_prefs.excluded_colors or ()),
        ):
            if pref_col and pref_col not in seen_color_concepts:
                seen_color_concepts.add(pref_col)
                grouped.setdefault("color", []).append(
                    KnowledgeQuery(
                        domain="color",
                        concept=pref_col,
                        usage_purpose=usage_purpose,
                    )
                )
        seen_aes_concepts = {
            q.concept for q in grouped.get("aesthetic", []) if q.concept is not None
        }
        for pref_aes in (
            *(explicit_prefs.preferred_aesthetics or ()),
            *(explicit_prefs.disliked_aesthetics or ()),
            *(explicit_prefs.never_recommend_aesthetics or ()),
        ):
            if pref_aes and pref_aes not in seen_aes_concepts:
                seen_aes_concepts.add(pref_aes)
                grouped.setdefault("aesthetic", []).append(
                    KnowledgeQuery(
                        domain="aesthetic",
                        concept=pref_aes,
                        usage_purpose=usage_purpose,
                    )
                )

    all_items: list[ResolvedKnowledgeItem] = []
    all_traces: list[KnowledgeResolutionTraceEntry] = []
    all_unresolved_policies: list[str] = []
    all_missing_info: list[str] = []
    all_limitations: list[str] = []
    snapshot_digest = ""
    ffo_version = ""
    catalog_knowledge_version = ""

    for domain, domain_queries in grouped.items():
        bundle = (
            receipt_bundles_by_domain.get(domain)
            if receipt_bundles_by_domain is not None
            else None
        )
        res = resolve_domain_knowledge(
            context_result,
            decision_task=decision_task,
            domain=domain,
            queries=domain_queries,
            corpus_documents=corpus_documents,
            operational_source=source,
            receipt_bundle=bundle,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            expected_corpus_digest=expected_corpus_digest,
            expected_doc_version=expected_doc_version,
            usage_purpose=usage_purpose,
            evaluation_time=evaluation_time,
        )
        all_items.extend(res.knowledge_result.items)
        all_traces.extend(res.knowledge_result.trace)
        all_unresolved_policies.extend(res.unresolved_policies)
        all_missing_info.extend(res.missing_information)
        all_limitations.extend(res.limitations)
        if res.knowledge_result.snapshot_digest:
            snapshot_digest = res.knowledge_result.snapshot_digest
        if res.knowledge_result.ffo_version:
            ffo_version = res.knowledge_result.ffo_version
        if res.knowledge_result.catalog_knowledge_version:
            catalog_knowledge_version = res.knowledge_result.catalog_knowledge_version

    merged_knowledge = KnowledgeResolutionResult(
        decision_task=decision_task,
        domain="fashion_multi_domain",
        usage_purpose=usage_purpose,
        ffo_version=ffo_version,
        catalog_knowledge_version=catalog_knowledge_version,
        snapshot_digest=snapshot_digest,
        items=tuple(all_items),
        trace=tuple(all_traces),
    )
    combined_input = CombinedDecisionInput(
        context_result=context_result,
        knowledge_result=merged_knowledge,
        decision_task=decision_task,
        unresolved_policies=tuple(dict.fromkeys(all_unresolved_policies)),
        missing_information=tuple(dict.fromkeys(all_missing_info)),
        limitations=tuple(dict.fromkeys(all_limitations)),
    )

    resolved_skin = skin_evaluation
    resolved_body = body_evaluation
    if include_d2_appearance and combined_appearance is None:
        if resolved_skin is None:
            resolved_skin = evaluate_skin_appearance_internal(
                context_result,
                corpus_documents=corpus_documents,
                operational_source=source,
            )
        if resolved_body is None:
            resolved_body = evaluate_body_appearance_internal(
                context_result,
                corpus_documents=corpus_documents,
                operational_source=source,
            )

    return evaluate_fashion_candidates(
        combined_input,
        candidates,
        face_evaluation=face_evaluation,
        skin_evaluation=resolved_skin,
        body_evaluation=resolved_body,
        combined_appearance=combined_appearance,
        synthetic_specs=synthetic_specs,
        wardrobe_items=wardrobe_items,
        saved_look_records=saved_look_records,
        feedback_records=feedback_records,
        wear_records=wear_records,
        discovery_events=discovery_events,
        behavioral_evidence=behavioral_evidence,
        favorite_transitions=favorite_transitions,
        dismissed_suggestions=dismissed_suggestions,
        removed_preferences=removed_preferences,
        evaluation_time=evaluation_time,
    )
