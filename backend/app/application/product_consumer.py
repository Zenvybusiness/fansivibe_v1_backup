"""Internal / Test-Only Application Composition for Product Personalization (D1.4D).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_product_personalization_from_combined_input` (D1.4D) +
`format_product_recommendation_explanation` using `CatalogKnowledgeSource`
and `RetrieveProductCandidates`.

IMPORTANT:
- This is an internal / test-only parity integration path.
- It is NOT wired into customer-facing FastAPI endpoints
  (`GET /v1/discovery/for-you`, `GET /v1/looks/for-you`, `GET /v1/trending`,
  `GET /v1/discovery/trending`), `PersonalizeForYou`, or Flutter.
- All 7 K8-K14 production gates remain dormant (`None`).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    ProductFilterCriteria,
    WardrobeItemRecord,
)
from app.domain.services.candidate_filters import validate_criteria, validate_pagination
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.grounded_explanations import (
    GroundedProductExplanation,
    format_product_recommendation_explanation,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.personalization import (
    PersonalizationPreferences,
    normalize_preferences,
)
from app.domain.services.product_consumer import (
    ProductConsumerResult,
    evaluate_product_personalization_from_combined_input,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_PRODUCT_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="color", concept="navy"),
    KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),
    KnowledgeQuery(domain="footwear", concept="loafers"),
    KnowledgeQuery(domain="accessory", concept="leather-belt"),
    KnowledgeQuery(domain="aesthetic", concept="classic"),
    KnowledgeQuery(domain="occasion", concept="office"),
)


@dataclass(frozen=True)
class ProductInternalEvaluationResult:
    """Combined pure-domain product consumer result plus grounded explanations."""

    consumer_result: ProductConsumerResult
    explanations: tuple[GroundedProductExplanation, ...]


def evaluate_product_personalization_internal(
    context_result: ContextBuildResult,
    candidate_retrieval: RetrieveProductCandidates,
    *,
    wardrobe_items: Sequence[WardrobeItemRecord] = (),
    criteria: ProductFilterCriteria | None = None,
    explicit_preferences: PersonalizationPreferences | Mapping[str, Any] | None = None,
    stored_product_preferences: PersonalizationPreferences | Mapping[str, Any] | None = None,
    display_name: str | None = None,
    page: int = 1,
    page_size: int = 20,
    queries: Sequence[KnowledgeQuery] = DEFAULT_PRODUCT_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
    operational_candidates_only: bool = False,
) -> ProductInternalEvaluationResult:
    """Internal-only application entry point for D1.4D product parity evaluation."""
    validate_pagination(page, page_size)

    source = (
        operational_source if operational_source is not None else CatalogKnowledgeSource()
    )
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task="product_personalization",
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

    # Mirror PersonalizeForYou candidate retrieval (bounded up to 500 candidates)
    explicit_prefs = (
        normalize_preferences(explicit_preferences)
        if isinstance(explicit_preferences, Mapping)
        else explicit_preferences
    )
    stored_prefs = (
        normalize_preferences(stored_product_preferences)
        if isinstance(stored_product_preferences, Mapping)
        else stored_product_preferences
    )
    ctx = context_result.context
    retrieval_criteria = ProductFilterCriteria(
        categories=criteria.categories if criteria else None,
        exclude_categories=(
            criteria.exclude_categories
            if (criteria and criteria.exclude_categories)
            else (
                explicit_prefs.excluded_categories
                if (explicit_prefs and explicit_prefs.excluded_categories)
                else (
                    stored_prefs.excluded_categories
                    if (stored_prefs and stored_prefs.excluded_categories)
                    else None
                )
            )
        ),
        subcategories=criteria.subcategories if criteria else None,
        exclude_subcategories=criteria.exclude_subcategories if criteria else None,
        brands=criteria.brands if criteria else None,
        exclude_brands=(
            criteria.exclude_brands
            if (criteria and criteria.exclude_brands)
            else (
                explicit_prefs.excluded_brands
                if (explicit_prefs and explicit_prefs.excluded_brands)
                else (
                    stored_prefs.excluded_brands
                    if (stored_prefs and stored_prefs.excluded_brands)
                    else None
                )
            )
        ),
        min_price=(
            criteria.min_price
            if (criteria and criteria.min_price is not None)
            else (
                explicit_prefs.min_price
                if (explicit_prefs and explicit_prefs.min_price is not None)
                else (stored_prefs.min_price if stored_prefs else None)
            )
        ),
        max_price=(
            criteria.max_price
            if (criteria and criteria.max_price is not None)
            else (
                explicit_prefs.max_price
                if (explicit_prefs and explicit_prefs.max_price is not None)
                else (stored_prefs.max_price if stored_prefs else None)
            )
        ),
        currency=(
            criteria.currency
            if (criteria and criteria.currency is not None)
            else (
                explicit_prefs.currency
                if (explicit_prefs and explicit_prefs.currency is not None)
                else (stored_prefs.currency if stored_prefs else None)
            )
        ),
        materials=criteria.materials if criteria else None,
        colors=criteria.colors if criteria else None,
        fits=criteria.fits if criteria else None,
        silhouettes=criteria.silhouettes if criteria else None,
        in_stock_only=criteria.in_stock_only if criteria else None,
        include_synthetic=criteria.include_synthetic if criteria else True,
        has_price=criteria.has_price if criteria else None,
        has_images=criteria.has_images if criteria else None,
        ffo_concepts=criteria.ffo_concepts if criteria else None,
        q=criteria.q if criteria else None,
    )
    if not ctx.owner.is_authenticated and criteria is None and explicit_prefs is None:
        retrieval_criteria = ProductFilterCriteria()
    validate_criteria(retrieval_criteria)

    items_accum: list[tuple[Any, Any]] = []
    first_page = candidate_retrieval(
        criteria=retrieval_criteria,
        sort_order="newest",
        page=1,
        page_size=100,
    )
    items_accum.extend((c.product, c.ffo_bridge) for c in first_page.items)
    if first_page.total_count > 100:
        max_pages = min(first_page.total_pages, 5)
        for p in range(2, max_pages + 1):
            next_page = candidate_retrieval(
                criteria=retrieval_criteria,
                sort_order="newest",
                page=p,
                page_size=100,
            )
            items_accum.extend((c.product, c.ffo_bridge) for c in next_page.items)

    if operational_candidates_only:
        unique_operational = {}
        for product, bridge in items_accum:
            if product.is_synthetic or product.is_fixture:
                continue
            prior = unique_operational.get(product.id)
            if prior is not None and prior[0] != product:
                raise ValueError("conflicting records for the same catalog product")
            unique_operational.setdefault(product.id, (product, bridge))
        items_accum = list(unique_operational.values())

    consumer_result = evaluate_product_personalization_from_combined_input(
        combined_input,
        candidates=items_accum,
        wardrobe_items=wardrobe_items,
        criteria=criteria,
        explicit_preferences=explicit_preferences,
        stored_product_preferences=stored_product_preferences,
        display_name=display_name,
        page=page,
        page_size=page_size,
    )

    explanations = tuple(
        format_product_recommendation_explanation(cand, consumer_result.applied_context)
        for cand in consumer_result.items
    )

    return ProductInternalEvaluationResult(
        consumer_result=consumer_result,
        explanations=explanations,
    )
