"""Internal / Test-Only Application Composition for Face Intelligence (D2.2).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_facial_relationships_pilot` (D2.2).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- APP-01..04 remain inactive and fail closed.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.face_evaluation import (
    FacialEvaluationPilotResult,
    FacialRelationshipQuery,
    SyntheticFacialRelationshipSpec,
    evaluate_facial_relationships_pilot,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_FACE_KNOWLEDGE_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="face", concept="face_shape", subject="face_harmony"),
    KnowledgeQuery(
        domain="hair",
        rule_id="rule-hair-fringe-brow-coverage",
        subject="hair_forehead_relationship",
    ),
    KnowledgeQuery(
        domain="grooming",
        rule_id="rule-grooming-facial-visual-effects",
        subject="grooming_facial_relationship",
    ),
)

DEFAULT_FACIAL_RELATIONSHIP_QUERIES: tuple[FacialRelationshipQuery, ...] = (
    FacialRelationshipQuery(
        relationship_category="face_hairstyle_construction",
        candidate_id="textured_quiff",
        target_facial_attribute="forehead_height_category",
        rule_id="rule-hair-fringe-brow-coverage",
        requires_app_policies=("APP-01", "APP-04"),
    ),
    FacialRelationshipQuery(
        relationship_category="face_beard_construction",
        candidate_id="full_beard",
        target_facial_attribute="jawline_shape",
        rule_id="rule-grooming-facial-visual-effects",
        requires_app_policies=("APP-03", "APP-04"),
    ),
    FacialRelationshipQuery(
        relationship_category="facial_contour_visual_balance",
        candidate_id="textured_quiff",
        target_facial_attribute="cheekbone_prominence",
        rule_id=None,
        requires_app_policies=("APP-02", "APP-04"),
    ),
)


def evaluate_face_relationships_internal(
    context_result: ContextBuildResult,
    *,
    decision_task: str = "facial_relationship_evaluation",
    domain: str = "face",
    knowledge_queries: Sequence[KnowledgeQuery] = DEFAULT_FACE_KNOWLEDGE_QUERIES,
    relationship_queries: Sequence[FacialRelationshipQuery] = DEFAULT_FACIAL_RELATIONSHIP_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    synthetic_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
) -> FacialEvaluationPilotResult:
    """Internal-only application entry point for D2.2 facial relationship evaluation."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task=decision_task,
        domain=domain,
        queries=knowledge_queries,
        corpus_documents=corpus_documents,
        operational_source=source,
        receipt_bundle=receipt_bundle,
        allow_test_only=allow_test_only,
        isolated_inspection=isolated_inspection,
        expected_corpus_digest=expected_corpus_digest,
        expected_doc_version=expected_doc_version,
        usage_purpose=usage_purpose,
        evaluation_time=evaluation_time,
    )
    authorized_test_k6 = bool(
        receipt_bundle is not None
        and receipt_bundle.bundle_status == "verified"
        and receipt_bundle.is_trusted
        and (not receipt_bundle.test_only or allow_test_only)
    )
    return evaluate_facial_relationships_pilot(
        combined_input,
        queries=relationship_queries,
        synthetic_specs=synthetic_specs,
        allow_authorized_k6_test_eval=authorized_test_k6,
    )
