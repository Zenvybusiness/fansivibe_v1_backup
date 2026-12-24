"""Internal / Test-Only Application Composition for Hairstyle Consumer (D1.4A).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_hairstyle_from_combined_input` (D1.4A) using `CatalogKnowledgeSource`.

IMPORTANT:
- This is an internal / test-only parity integration path.
- It is NOT wired into customer-facing FastAPI endpoints (`POST /v1/analysis/hairstyle`,
  `POST /v1/analysis/hairstyle/ephemeral`), `CreateHairstyleRun`, `CreateHairstyleImageRun`,
  or `EphemeralHairstyleAnalysis`.
- All 7 K8-K14 production gates remain dormant (`None`).
- K7 `hairstyle_pilot.py` remains internal-only and separate.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.hairstyle_consumer import (
    HairstyleConsumerResult,
    evaluate_hairstyle_from_combined_input,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_HAIRSTYLE_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="hair", catalog_code="textured_quiff"),
    KnowledgeQuery(domain="hair", catalog_code="classic_pompadour"),
    KnowledgeQuery(domain="hair", catalog_code="side_part"),
    KnowledgeQuery(domain="hair", catalog_code="brushed_up_undercut"),
    KnowledgeQuery(domain="hair", concept="hair-textured-quiff"),
    KnowledgeQuery(domain="hair", concept="hair-classic-pompadour"),
)


def evaluate_hairstyle_internal(
    context_result: ContextBuildResult,
    *,
    queries: Sequence[KnowledgeQuery] = DEFAULT_HAIRSTYLE_QUERIES,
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
    knowledge_signals: Mapping[str, Mapping[str, Any]] | None = None,
) -> HairstyleConsumerResult:
    """Internal-only application entry point for D1.4A hairstyle parity evaluation.

    Customer-scoped invocations must never supply `allow_test_only=True` or
    `isolated_inspection=True` (enforced fail-closed when `receipt_bundle` is
    absent or untrusted, and isolated flags are restricted to internal/test callers).
    """
    source = operational_source if operational_source is not None else CatalogKnowledgeSource()
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task="hairstyle_recommendation",
        domain="hair",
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
    return evaluate_hairstyle_from_combined_input(
        combined_input,
        knowledge_source=source,
        saved_look_records=saved_look_records,
        knowledge_signals=knowledge_signals,
    )
