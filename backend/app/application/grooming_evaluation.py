"""Internal / Test-Only Application Composition for Beard & Grooming Intelligence (D2.4).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_grooming_intelligence` (D2.4).

IMPORTANT:
- Internal / test-only boundary.
- NOT wired to any FastAPI router or customer-facing endpoint.
- All 7 K8-K14 production gates remain dormant (`None`).
- K8 `grooming_pilot.py` and `grooming_guidance.py` remain dormant/separate.
- APP-03..08, POL-15, POL-18, and POL-19 remain inactive/blocked.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.grooming_consumer import DEFAULT_GROOMING_QUERIES
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.face_evaluation import (
    FacialRelationshipQuery,
    SyntheticFacialRelationshipSpec,
)
from app.domain.services.grooming_consumer import GroomingJourney
from app.domain.services.grooming_evaluation import (
    GroomingIntelligenceResult,
    SyntheticGroomingConstraintSpec,
    evaluate_grooming_intelligence,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_D24_GROOMING_QUERIES: tuple[KnowledgeQuery, ...] = (
    *DEFAULT_GROOMING_QUERIES,
    KnowledgeQuery(
        domain="grooming",
        rule_id="rule-grooming-facial-visual-effects",
        subject="face_beard_construction",
    ),
)

_D24_PRACTICAL_RULE_IDS = (
    "rule-grooming-beard-construction",
    "rule-grooming-maintenance-routine",
    "rule-grooming-growth-requirements",
    "rule-grooming-growth-uncertainty",
    "rule-grooming-constrained-alternatives",
    "rule-grooming-maintenance-practicality",
    "rule-grooming-trim-technique-and-tools",
)


def evaluate_grooming_intelligence_internal(
    context_result: ContextBuildResult,
    *,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    queries: Sequence[KnowledgeQuery] = DEFAULT_D24_GROOMING_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    available_daily_minutes: int | None = None,
    available_weekly_minutes: int | None = None,
    facial_queries: Sequence[FacialRelationshipQuery] | None = None,
    synthetic_constraints: Mapping[str, SyntheticGroomingConstraintSpec] | None = None,
    synthetic_facial_specs: Mapping[str, SyntheticFacialRelationshipSpec] | None = None,
) -> GroomingIntelligenceResult:
    """Internal-only application entry point for D2.4 Beard & Grooming Intelligence."""
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    if isolated_inspection and usage_purpose == "internal_inspection":
        queries = (*queries, *(KnowledgeQuery(domain="grooming", rule_id=rule_id,
                                               usage_purpose="internal_inspection")
                               for rule_id in _D24_PRACTICAL_RULE_IDS))
    decision_task = (
        "beard_recommendation" if journey == "beard" else "general_grooming_recommendation"
    )
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task=decision_task,
        domain="grooming",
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
    authorized_test_k6 = bool(
        receipt_bundle is not None
        and receipt_bundle.bundle_status == "verified"
        and receipt_bundle.is_trusted
        and (not receipt_bundle.test_only or allow_test_only)
    )
    return evaluate_grooming_intelligence(
        combined_input,
        knowledge_source=source,
        journey=journey,
        requested_beard_style=requested_beard_style,
        saved_look_records=saved_look_records,
        available_daily_minutes=available_daily_minutes,
        available_weekly_minutes=available_weekly_minutes,
        facial_queries=facial_queries,
        synthetic_constraints=synthetic_constraints,
        synthetic_facial_specs=synthetic_facial_specs,
        allow_authorized_k6_test_eval=authorized_test_k6,
    )
