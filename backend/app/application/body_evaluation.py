"""Internal / Test-Only Application Composition for Body Appearance Intelligence (D2.6).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_body_appearance_intelligence` (D2.6).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- K10 `garment_guidance.py` and `garment_intelligence.py` remain separate.
- `POL-13`, `POL-14`, `POL-15`, and `POL-19` remain inactive/blocked.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.services.body_evaluation import (
    BodyAppearanceResult,
    GarmentCandidateQuery,
    SyntheticBodyGarmentConstraintSpec,
    evaluate_body_appearance_intelligence,
)
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_D26_BODY_GARMENT_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(
        domain="garment",
        rule_id="rule-body-to-garment-relationship",
        subject="body_garment",
    ),
    KnowledgeQuery(
        domain="garment",
        rule_id="rule-size-physical-fit-evidence",
        subject="size_fit",
    ),
    KnowledgeQuery(
        domain="garment",
        rule_id="rule-silhouette-and-proportion",
        subject="silhouette",
    ),
)


def evaluate_body_appearance_internal(
    context_result: ContextBuildResult,
    *,
    decision_task: str = "body_appearance_evaluation",
    queries: Sequence[KnowledgeQuery] = DEFAULT_D26_BODY_GARMENT_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    garment_queries: Sequence[GarmentCandidateQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticBodyGarmentConstraintSpec] | None = None,
) -> BodyAppearanceResult:
    """Internal-only application entry point for D2.6 Body Appearance Intelligence."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task=decision_task,
        domain="garment",
        queries=queries,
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
    return evaluate_body_appearance_intelligence(
        combined_input,
        garment_queries=garment_queries,
        synthetic_constraints=synthetic_constraints,
    )
