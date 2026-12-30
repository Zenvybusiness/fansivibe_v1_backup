"""Internal / Test-Only Application Composition for Combined Appearance Harmony (D2.7).

Connects `SharedDecisionSession` / `ContextBuildResult` (D1.2/D1.4E/D1.5) +
`resolve_domain_knowledge` (D1.3) + `evaluate_combined_appearance_harmony` (D2.7).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- Preserves all D2.1-D2.6 policy, evidence, and authorization safeguards.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.body_evaluation import DEFAULT_D26_BODY_GARMENT_QUERIES
from app.application.decision_composition import SharedDecisionSession
from app.application.face_evaluation import DEFAULT_FACE_KNOWLEDGE_QUERIES
from app.application.grooming_evaluation import DEFAULT_D24_GROOMING_QUERIES
from app.application.hairstyle_evaluation import DEFAULT_D23_HAIRSTYLE_QUERIES
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.skin_evaluation import DEFAULT_D25_SKIN_COLOR_QUERIES
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import FavoriteTransition
from app.domain.services.body_evaluation import SyntheticBodyGarmentConstraintSpec
from app.domain.services.combined_appearance_evaluation import (
    CombinedAppearanceHarmonyResult,
    CombinedAppearanceRequest,
    SyntheticHairBeardRelationshipSpec,
    build_combined_appearance_input,
    evaluate_combined_appearance_harmony,
)
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.decision_context import RequestContext
from app.domain.services.face_evaluation import (
    FacialEvaluationPilotResult,
    SyntheticFacialRelationshipSpec,
)
from app.domain.services.grooming_evaluation import SyntheticGroomingConstraintSpec
from app.domain.services.hairstyle_evaluation import SyntheticHairstyleConstraintSpec
from app.domain.services.knowledge_resolver import CombinedDecisionInput, KnowledgeQuery
from app.domain.services.skin_evaluation import SyntheticSkinColorConstraintSpec
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def evaluate_combined_appearance_internal(
    context_or_session: ContextBuildResult | SharedDecisionSession,
    *,
    request: CombinedAppearanceRequest,
    request_context: RequestContext | None = None,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    domain_queries: Mapping[str, Sequence[KnowledgeQuery]] | None = None,
    receipt_bundles: Mapping[str, ReceiptBundleResult] | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    precomputed_face_result: FacialEvaluationPilotResult | None = None,
    synthetic_facial_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
    synthetic_hairstyle_constraints: Mapping[str, SyntheticHairstyleConstraintSpec] | None = None,
    synthetic_grooming_constraints: Mapping[str, SyntheticGroomingConstraintSpec] | None = None,
    synthetic_skin_constraints: Mapping[str, SyntheticSkinColorConstraintSpec] | None = None,
    synthetic_body_constraints: Mapping[str, SyntheticBodyGarmentConstraintSpec] | None = None,
    synthetic_hair_beard_specs: Mapping[tuple[str, str], SyntheticHairBeardRelationshipSpec] | None = None,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    dismissed_suggestions: Mapping[str, Sequence[str]] | None = None,
    removed_preferences: Mapping[str, Sequence[str]] | None = None,
) -> CombinedAppearanceHarmonyResult:
    """Internal-only application entry point for D2.7 Combined Appearance Harmony."""
    if isinstance(context_or_session, SharedDecisionSession):
        scoped_context = context_or_session.for_task_request(
            request_context, evaluation_time=evaluation_time
        )
        source = (
            operational_source
            if operational_source is not None
            else context_or_session.operational_source
        )
    else:
        scoped_context = context_or_session
        source = operational_source if operational_source is not None else CatalogKnowledgeSource()

    bundles = dict(receipt_bundles or {})
    queries_map = dict(domain_queries or {})
    if request.grooming_requested and request.hair_beard_queries:
        grooming_queries = tuple(queries_map.get("grooming") or DEFAULT_D24_GROOMING_QUERIES)
        known_rule_ids = {query.rule_id for query in grooming_queries}
        relationship_queries = tuple(
            KnowledgeQuery(domain="grooming", rule_id=rule_id)
            for rule_id in dict.fromkeys(
                query.rule_id for query in request.hair_beard_queries if query.rule_id
            )
            if rule_id not in known_rule_ids
        )
        if relationship_queries:
            queries_map["grooming"] = (*grooming_queries, *relationship_queries)
    domain_inputs: dict[str, CombinedDecisionInput] = {}

    def _resolve(domain_key: str, ffo_domain: str, default_queries: Sequence[KnowledgeQuery]) -> None:
        rb = bundles.get(domain_key) or bundles.get(ffo_domain)
        q_seq = queries_map.get(domain_key) or queries_map.get(ffo_domain) or default_queries
        domain_inputs[domain_key] = resolve_domain_knowledge(
            scoped_context,
            decision_task=request.decision_task,
            domain=ffo_domain,
            queries=q_seq,
            corpus_documents=corpus_documents,
            operational_source=source,
            receipt_bundle=rb,
            allow_test_only=allow_test_only,
            isolated_inspection=isolated_inspection,
            expected_corpus_digest=expected_corpus_digest,
            expected_doc_version=expected_doc_version,
            usage_purpose=usage_purpose,
            evaluation_time=evaluation_time,
        )

    if request.face_requested:
        _resolve("face", "hair", DEFAULT_FACE_KNOWLEDGE_QUERIES)
    if request.hairstyle_requested:
        _resolve("hair", "hair", DEFAULT_D23_HAIRSTYLE_QUERIES)
    if request.grooming_requested:
        _resolve("grooming", "grooming", DEFAULT_D24_GROOMING_QUERIES)
    if request.skin_requested:
        _resolve("color", "color", DEFAULT_D25_SKIN_COLOR_QUERIES)
    if request.body_requested:
        _resolve("garment", "garment", DEFAULT_D26_BODY_GARMENT_QUERIES)

    boundary = build_combined_appearance_input(
        scoped_context,
        request=request,
        domain_inputs=domain_inputs,
        precomputed_face_result=precomputed_face_result,
    )

    hair_rb = bundles.get("hair") or bundles.get("face")
    color_rb = bundles.get("color")
    auth_k6_test = bool(
        hair_rb is not None
        and hair_rb.bundle_status == "verified"
        and hair_rb.is_trusted
        and (not hair_rb.test_only or allow_test_only)
    )
    auth_k9_test = bool(
        color_rb is not None
        and color_rb.bundle_status == "verified"
        and color_rb.is_trusted
        and (not color_rb.test_only or allow_test_only)
    )

    return evaluate_combined_appearance_harmony(
        boundary,
        knowledge_source=source,
        precomputed_face_result=precomputed_face_result,
        synthetic_facial_specs=synthetic_facial_specs,
        synthetic_hairstyle_constraints=synthetic_hairstyle_constraints,
        synthetic_grooming_constraints=synthetic_grooming_constraints,
        synthetic_skin_constraints=synthetic_skin_constraints,
        synthetic_body_constraints=synthetic_body_constraints,
        synthetic_hair_beard_specs=synthetic_hair_beard_specs,
        allow_authorized_k6_test_eval=auth_k6_test,
        allow_authorized_k9_test_eval=auth_k9_test,
        wardrobe_items=wardrobe_items,
        feedback_records=feedback_records,
        wear_records=wear_records,
        discovery_events=discovery_events,
        behavioral_evidence=behavioral_evidence,
        favorite_transitions=favorite_transitions,
        dismissed_suggestions=dismissed_suggestions,
        removed_preferences=removed_preferences,
        evaluation_time=evaluation_time,
    )
