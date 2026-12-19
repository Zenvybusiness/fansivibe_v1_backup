"""Internal / Test-Only Application Composition for Outfit Consumer (D1.4C).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_outfit_from_combined_input` (D1.4C) + `_to_recommendation` (existing
explanation builder) using `CatalogKnowledgeSource`.

IMPORTANT:
- This is an internal / test-only parity integration path.
- It is NOT wired into customer-facing FastAPI endpoints (`POST /v1/outfits/generate`,
  `POST /v1/outfits/compose`, `POST /v1/outfits/swap`, `POST /v1/outfits/saved`,
  `POST /v1/assistant/chat`), `GenerateOutfit`, `ComposeOutfits`, `SwapOutfitSlot`,
  `SaveOutfit`, or `AssembleCompleteLooks`.
- All 7 K8-K14 production gates remain dormant (`None`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from types import SimpleNamespace
from typing import Any

from app.application.knowledge_resolution import resolve_domain_knowledge
from app.application.outfits import _to_recommendation
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    FeedbackEventRecord,
    OutfitRecommendation,
    SavedLookRecord,
    WearEventRecord,
)
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.outfit_consumer import (
    OutfitConsumerResult,
    evaluate_outfit_from_combined_input,
)
from app.domain.value_objects import WeatherContext
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_OUTFIT_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="color", concept="navy"),
    KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),
    KnowledgeQuery(domain="footwear", concept="loafers"),
    KnowledgeQuery(domain="accessory", concept="leather-belt"),
    KnowledgeQuery(domain="outfit", concept="complete-appearance-look"),
    KnowledgeQuery(domain="aesthetic", concept="classic"),
    KnowledgeQuery(domain="occasion", concept="office"),
)


@dataclass(frozen=True)
class OutfitInternalEvaluationResult:
    """Combined pure-domain consumer result plus legacy `OutfitRecommendation`."""

    consumer_result: OutfitConsumerResult
    recommendation: OutfitRecommendation | None


def evaluate_outfit_internal(
    context_result: ContextBuildResult,
    *,
    wardrobe_items: Sequence[Any] = (),
    explicit_occasion: str | None = None,
    explicit_mood: str | None = None,
    explicit_fit: str | None = None,
    explicit_color_palette: str | None = None,
    preferred_item_ids: Sequence[str] | None = None,
    preferred_item_ids_source: str = "explicit",
    weather_context: WeatherContext | None = None,
    feedback_records: Sequence[FeedbackEventRecord] = (),
    saved_look_records: Sequence[SavedLookRecord] = (),
    wear_records: Sequence[WearEventRecord] = (),
    required_ids: frozenset[str] = frozenset(),
    queries: Sequence[KnowledgeQuery] = DEFAULT_OUTFIT_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
) -> OutfitInternalEvaluationResult:
    """Internal-only application entry point for D1.4C outfit parity evaluation."""
    source = (
        operational_source if operational_source is not None else CatalogKnowledgeSource()
    )
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task="outfit_recommendation",
        domain="outfit",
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
    consumer_result = evaluate_outfit_from_combined_input(
        combined_input,
        wardrobe_items=wardrobe_items,
        explicit_occasion=explicit_occasion,
        explicit_mood=explicit_mood,
        explicit_fit=explicit_fit,
        explicit_color_palette=explicit_color_palette,
        preferred_item_ids=preferred_item_ids,
        preferred_item_ids_source=preferred_item_ids_source,
        weather_context=weather_context,
        feedback_records=feedback_records,
        saved_look_records=saved_look_records,
        wear_records=wear_records,
        required_ids=required_ids,
    )
    recommendation: OutfitRecommendation | None = None
    if consumer_result.winner is not None:
        by_record = {
            str(getattr(record, "id")): SimpleNamespace(
                id=str(getattr(record, "id")),
                name=getattr(record, "name", str(getattr(record, "id"))),
                category=getattr(record, "category", ""),
                color=getattr(record, "color", ""),
                material=getattr(record, "material", None),
                is_favorite=item.is_favorite,
                fit=getattr(record, "fit", None),
                fit_confidence=getattr(record, "fit_confidence", None),
            )
            for record, item in zip(wardrobe_items, consumer_result.adapted_items)
        }
        ctx = context_result.context
        supplied_occasion = explicit_occasion if explicit_occasion is not None else ctx.request.occasion
        is_request = (
            isinstance(supplied_occasion, str)
            and supplied_occasion.strip().lower() not in {"", "today"}
            and supplied_occasion.strip().lower() == consumer_result.resolved_occasion
        )
        preferences = list(ctx.preferences.preferred_occasions or ())
        recommendation = _to_recommendation(
            occasion=consumer_result.resolved_occasion,
            mood=consumer_result.resolved_mood,
            fit=consumer_result.resolved_fit,
            color_palette=consumer_result.resolved_palette,
            winner=consumer_result.winner,
            by_record=by_record,
            occasion_source="request" if is_request else None,
            confirmed_occasions=preferences if ctx.owner.is_authenticated else None,
            temporary_occasions=preferences if not ctx.owner.is_authenticated else None,
        )
    return OutfitInternalEvaluationResult(
        consumer_result=consumer_result,
        recommendation=recommendation,
    )
