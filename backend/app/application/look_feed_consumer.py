"""Internal / Test-Only Application Composition for Personalized Look Feed (D1.4E).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_look_feed_from_combined_input` + `discover._paginate` using
`CatalogKnowledgeSource`.

IMPORTANT:
- This is an internal / test-only parity integration path.
- It is NOT wired into customer-facing FastAPI endpoints
  (`GET /v1/looks/for-you`, `GET /v1/looks`), `GetForYouFeed`, or Flutter.
- All 7 K8-K14 production gates remain dormant (`None`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.application.discover import _paginate
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import SavedLookRecord
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.look_feed_consumer import (
    LookFeedConsumerResult,
    evaluate_look_feed_from_combined_input,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_LOOK_FEED_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="hair", catalog_code="textured_quiff"),
    KnowledgeQuery(domain="grooming", catalog_code="classic_stubble"),
)


@dataclass(frozen=True)
class LookFeedInternalEvaluationResult:
    """Combined pure-domain look-feed result plus paginated wire payload."""

    consumer_result: LookFeedConsumerResult
    items: tuple[dict[str, Any], ...]
    next_cursor: str | None
    has_more: bool
    personalized: bool


def evaluate_look_feed_internal(
    context_result: ContextBuildResult,
    *,
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    cursor: object = None,
    limit: object = None,
    queries: Sequence[KnowledgeQuery] = DEFAULT_LOOK_FEED_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
) -> LookFeedInternalEvaluationResult:
    """Internal-only application entry point for D1.4E look-feed parity."""
    source = (
        operational_source if operational_source is not None else CatalogKnowledgeSource()
    )
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task="personalized_look_feed",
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
    consumer_result = evaluate_look_feed_from_combined_input(
        combined_input,
        knowledge_source=source,
        saved_look_records=saved_look_records,
    )
    items, next_cursor, has_more = _paginate(
        list(consumer_result.ranked_rows),
        cursor=cursor,
        limit=limit,
    )
    return LookFeedInternalEvaluationResult(
        consumer_result=consumer_result,
        items=tuple(items),
        next_cursor=next_cursor,
        has_more=has_more,
        personalized=consumer_result.personalized,
    )
