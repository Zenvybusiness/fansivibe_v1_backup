"""Internal / Test-Only Application Composition for Complete Looks (D1.4D).

Connects `ContextBuildResult` (D1.2) + `resolve_domain_knowledge` (D1.3) +
`evaluate_complete_looks_from_combined_input` (D1.4D) +
`format_complete_look_explanation` using `CatalogKnowledgeSource` and
`RetrieveProductCandidates`.

IMPORTANT:
- This is an internal / test-only parity integration path.
- It is NOT wired into customer-facing FastAPI endpoints
  (`GET /v1/discovery/looks/complete`), `AssembleCompleteLooks`, or Flutter.
- All 7 K8-K14 production gates remain dormant (`None`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.knowledge_resolution import resolve_domain_knowledge
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.domain.ports.external import KnowledgeSource
from app.domain.ports.repositories import (
    ProductFilterCriteria,
    WardrobeItemRepository,
)
from app.domain.services.complete_looks_consumer import (
    CompleteLooksConsumerResult,
    evaluate_complete_looks_from_combined_input,
)
from app.domain.services.context_builder import ContextBuildResult
from app.domain.services.ffo_bridge import map_product_attributes_to_ffo
from app.domain.services.grounded_explanations import (
    GroundedLookExplanation,
    format_complete_look_explanation,
)
from app.domain.services.knowledge_resolver import KnowledgeQuery
from app.domain.services.outfit_compatibility import (
    DEFAULT_DIVERSITY_WEIGHT,
    DEFAULT_OUTFIT_SLOTS,
    LookItem,
    LookSlotDefinition,
    catalog_product_to_look_item,
    wardrobe_item_to_look_item,
)
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

DEFAULT_COMPLETE_LOOKS_QUERIES: tuple[KnowledgeQuery, ...] = (
    KnowledgeQuery(domain="color", concept="navy"),
    KnowledgeQuery(domain="garment", concept="dark-denim-jeans"),
    KnowledgeQuery(domain="footwear", concept="loafers"),
    KnowledgeQuery(domain="accessory", concept="leather-belt"),
    KnowledgeQuery(domain="outfit", concept="complete-appearance-look"),
    KnowledgeQuery(domain="aesthetic", concept="classic"),
    KnowledgeQuery(domain="occasion", concept="office"),
)


@dataclass(frozen=True)
class CompleteLooksInternalEvaluationResult:
    """Combined Complete Looks consumer result plus grounded explanations."""

    consumer_result: CompleteLooksConsumerResult
    explanations: tuple[GroundedLookExplanation, ...]


def evaluate_complete_looks_internal(
    context_result: ContextBuildResult,
    candidate_retrieval: RetrieveProductCandidates,
    *,
    wardrobe_repo: WardrobeItemRepository | None = None,
    anchor_wardrobe_item_id: UUID | None = None,
    anchor_product_id: UUID | None = None,
    target_occasion: str | None = None,
    target_aesthetic: str | None = None,
    max_budget: float | None = None,
    budget_currency: str | None = None,
    slot_definitions: Sequence[LookSlotDefinition] = DEFAULT_OUTFIT_SLOTS,
    limit: int = 10,
    allow_wardrobe: bool = True,
    include_synthetic: bool = True,
    candidates_per_slot: int = 10,
    diversity_weight: float = DEFAULT_DIVERSITY_WEIGHT,
    queries: Sequence[KnowledgeQuery] = DEFAULT_COMPLETE_LOOKS_QUERIES,
    operational_source: KnowledgeSource | None = None,
    corpus_documents: list[dict[str, Any]] | None = None,
    receipt_bundle: ReceiptBundleResult | None = None,
    allow_test_only: bool = False,
    isolated_inspection: bool = False,
    expected_corpus_digest: str | None = None,
    expected_doc_version: int | None = None,
    usage_purpose: str = "decision_evaluation",
    evaluation_time: datetime | None = None,
) -> CompleteLooksInternalEvaluationResult:
    """Internal-only application entry point for D1.4D Complete Looks parity."""
    if limit < 1:
        raise ValueError("limit must be >= 1")
    if max_budget is not None and max_budget < 0:
        raise ValueError("max_budget must be non-negative")

    source = (
        operational_source if operational_source is not None else CatalogKnowledgeSource()
    )
    combined_input = resolve_domain_knowledge(
        context_result,
        decision_task="complete_looks",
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

    ctx = context_result.context
    effective_slots = tuple(slot_definitions or DEFAULT_OUTFIT_SLOTS)
    owner_uuid = UUID(ctx.owner.owner_id) if (ctx.owner.is_authenticated and ctx.owner.owner_id) else None

    resolved_anchor_item: LookItem | None = None
    anchor_slot_name: str | None = None
    anchor_wardrobe_uid: UUID | None = None

    if anchor_wardrobe_item_id is not None:
        if owner_uuid is None:
            raise ValueError(
                "Cannot anchor to a wardrobe item without an authenticated user_id"
            )
        if wardrobe_repo is None:
            raise ValueError("Wardrobe repository is not configured")
        wardrobe_record = wardrobe_repo.get_by_id(
            user_id=owner_uuid, item_id=anchor_wardrobe_item_id
        )
        if wardrobe_record is None:
            raise ValueError(
                f"Wardrobe item {anchor_wardrobe_item_id} not found in user's wardrobe"
            )
        anchor_wardrobe_uid = getattr(wardrobe_record, "user_id", None)
        w_bridge = map_product_attributes_to_ffo(
            {
                "id": wardrobe_record.id,
                "title": wardrobe_record.name,
                "category": wardrobe_record.category,
                "attributes": {
                    "color": wardrobe_record.color,
                    "material": wardrobe_record.material,
                    "fit": wardrobe_record.fit,
                },
            }
        )
        resolved_anchor_item = wardrobe_item_to_look_item(wardrobe_record, bridge=w_bridge)
        for s_def in effective_slots:
            if s_def.category == resolved_anchor_item.category:
                anchor_slot_name = s_def.name
                break
    elif anchor_product_id is not None:
        prod_record = candidate_retrieval._repo.get_by_id(anchor_product_id)
        if prod_record is None:
            raise ValueError(f"Catalog product {anchor_product_id} not found")
        p_bridge = map_product_attributes_to_ffo(prod_record)
        resolved_anchor_item = catalog_product_to_look_item(prod_record, bridge=p_bridge)
        for s_def in effective_slots:
            if s_def.category == (prod_record.category or "").strip().lower():
                anchor_slot_name = s_def.name
                break

    owned_records: list[Any] = []
    if allow_wardrobe and owner_uuid is not None and wardrobe_repo is not None:
        seen_ids: set[Any] = set()
        w_page = 1
        while w_page <= 100:
            batch, total = wardrobe_repo.get_for_user(
                user_id=owner_uuid, page=w_page, page_size=100
            )
            for rec in batch:
                rid = getattr(rec, "id", None)
                if rid not in seen_ids:
                    seen_ids.add(rid)
                    owned_records.append(rec)
            if len(owned_records) >= int(total or 0) or not batch:
                break
            w_page += 1

    effective_max_budget = (
        max_budget if max_budget is not None else ctx.request.request_budget_cap
    )
    effective_budget_currency = (
        budget_currency
        if budget_currency is not None
        else (ctx.request.request_budget_currency if max_budget is None else None)
    )
    catalog_by_slot: dict[str, list[tuple[Any, Any]]] = {}
    for slot_def in effective_slots:
        catalog_criteria = ProductFilterCriteria(
            categories=(slot_def.category,),
            in_stock_only=True,
            include_synthetic=include_synthetic,
            has_price=True,
            currency=(
                effective_budget_currency or "INR"
                if effective_max_budget is not None
                else None
            ),
        )
        catalog_result = candidate_retrieval(
            criteria=catalog_criteria,
            sort_order="newest",
            page=1,
            page_size=candidates_per_slot,
        )
        catalog_by_slot[slot_def.name] = [
            (cand.product, cand.ffo_bridge) for cand in catalog_result.items
        ]

    consumer_result = evaluate_complete_looks_from_combined_input(
        combined_input,
        catalog_candidates_by_slot=catalog_by_slot,
        wardrobe_items=owned_records,
        anchor_slot=anchor_slot_name,
        anchor_item=resolved_anchor_item,
        anchor_wardrobe_user_id=anchor_wardrobe_uid,
        target_occasion=target_occasion,
        target_aesthetic=target_aesthetic,
        max_budget=max_budget,
        budget_currency=budget_currency,
        slot_definitions=effective_slots,
        limit=limit,
        allow_wardrobe=allow_wardrobe,
        diversity_weight=diversity_weight,
    )

    explanations = tuple(
        format_complete_look_explanation(look) for look in consumer_result.looks
    )

    return CompleteLooksInternalEvaluationResult(
        consumer_result=consumer_result,
        explanations=explanations,
    )
