"""Internal / Test-Only Application Composition for Grooming Consumer (D1.4B).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_grooming_from_combined_input` (D1.4B) using `CatalogKnowledgeSource`.

IMPORTANT:
- This is an internal / test-only parity integration path.
- It is NOT wired into customer-facing FastAPI endpoints (`POST /v1/analysis/grooming`,
  `POST /v1/analysis/grooming/ephemeral`), `CreateGroomingRun`,
  `EphemeralGroomingAnalysis`, or `grooming_guidance.py`.
- All 7 K8-K14 production gates remain dormant (`None`).
- K8 `grooming_pilot.py` and `grooming_guidance.py` remain dormant and separate.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.grooming_consumer import (
    GroomingConsumerResult,
    GroomingJourney,
    evaluate_grooming_from_combined_input,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_GROOMING_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="grooming", catalog_code="structured_goatee"),
    KnowledgeQuery(domain="grooming", catalog_code="classic_stubble"),
    KnowledgeQuery(domain="grooming", catalog_code="full_beard"),
    KnowledgeQuery(domain="grooming", catalog_code="goatee_with_mustache"),
    KnowledgeQuery(domain="grooming", concept="grooming-full-beard"),
    KnowledgeQuery(domain="grooming", concept="grooming-classic-goatee"),
    KnowledgeQuery(domain="grooming", concept="grooming-stubble"),
    KnowledgeQuery(domain="grooming", concept="grooming-goatee-with-moustache"),
)


def evaluate_grooming_internal(
    context_result: ContextBuildResult,
    *,
    journey: GroomingJourney = "beard",
    requested_beard_style: str = "",
    queries: Sequence[KnowledgeQuery] = DEFAULT_GROOMING_QUERIES,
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
) -> GroomingConsumerResult:
    """Internal-only application entry point for D1.4B grooming parity evaluation.

    Customer-scoped invocations must never supply `allow_test_only=True` or
    `isolated_inspection=True` (enforced fail-closed when `receipt_bundle` is
    absent or untrusted, and isolated flags are restricted to internal/test callers).
    """
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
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
    return evaluate_grooming_from_combined_input(
        combined_input,
        knowledge_source=source,
        journey=journey,
        requested_beard_style=requested_beard_style,
        saved_look_records=saved_look_records,
    )
