"""Exact, eligibility-gated retrieval of appearance catalogue references."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.catalogue_service import is_entry_customer_eligible
from app.data.ffo import corpus
from app.domain.catalogue_contract import load_knowledge_eligibility_index
from app.infrastructure.db.models import (
    CatalogueEntry,
    CatalogueKnowledgeMapping,
    VisualAssetRow,
    VisualProvenance,
)

_VIEWS = {
    "hair": ("front", "left", "right", "back"),
    "grooming": ("front", "left", "right", "neckline"),
}


def _resolve_term_identity(
    canonical_id: str,
    k_index: dict[str, Any],
) -> tuple[str, str] | None:
    """Resolve exact canonical term -> (doc_id, entity_kind) from authoritative corpus, falling back to eligibility index."""
    index = corpus.build_index(corpus.load_documents())
    term = index["by_canonical"].get(("term", canonical_id))
    if term is not None and term.get("entity_kind") in _VIEWS:
        return str(term["doc_id"]), str(term["entity_kind"])
    matches = [
        entry
        for entry in k_index.values()
        if getattr(entry, "doc_type", None) == "term"
        and getattr(entry, "canonical_id", None) == canonical_id
        and getattr(entry, "entity_kind", None) in _VIEWS
    ]
    if len(matches) == 1:
        return str(matches[0].doc_id), str(matches[0].entity_kind)
    return None


def get_customer_appearance_reference(db: Session, canonical_id: str) -> dict[str, Any] | None:
    """Return a published exact mapping only when authoritative knowledge and every view are eligible."""
    k_index = load_knowledge_eligibility_index()
    resolved = _resolve_term_identity(canonical_id, k_index)
    if resolved is None:
        return None
    doc_id, entity_kind = resolved
    knowledge = k_index.get(doc_id)
    if (
        knowledge is None
        or not knowledge.customer_eligible
        or getattr(knowledge, "source_layer", "authoritative") != "authoritative"
    ):
        return None

    mappings = db.execute(
        select(CatalogueKnowledgeMapping, CatalogueEntry)
        .join(CatalogueEntry, CatalogueEntry.id == CatalogueKnowledgeMapping.entry_id)
        .where(
            CatalogueKnowledgeMapping.canonical_doc_id == doc_id,
            CatalogueKnowledgeMapping.mapping_role == "primary",
            CatalogueEntry.review_status == "approved",
            CatalogueEntry.publication_status == "published",
        )
    ).all()
    eligible = [(mapping, entry) for mapping, entry in mappings if is_entry_customer_eligible(db, entry)]
    if len(eligible) != 1:
        return None
    mapping, entry = eligible[0]
    views = db.execute(
        select(VisualAssetRow)
        .where(VisualAssetRow.catalogue_entry_id == entry.id)
        .order_by(VisualAssetRow.sort_order.asc(), VisualAssetRow.created_at.asc())
    ).scalars().all()
    roles = tuple(asset.view_role for asset in views)
    if (
        roles != _VIEWS[entity_kind]
        or len({asset.sort_order for asset in views}) != 4
        or any(asset.sort_order != i or asset.pixel_width is None or asset.pixel_height is None for i, asset in enumerate(views))
        or sum(asset.asset_role == "primary" for asset in views) != 1
        or views[0].asset_role != "primary"
        or any(not asset.object_key or not asset.thumbnail_key for asset in views)
    ):
        return None

    extension = dict(entry.extension_payload or {})
    practical = {
        key: extension[source]
        for key, source in (
            ("length_band", "app_length_band"),
            ("texture_compatibility", "app_texture_compat"),
            ("density_requirement", "app_density_req"),
            ("maintenance_level", "app_maintenance_level"),
            ("barber_instructions", "app_barber_instructions"),
        )
        if source in extension
    }
    media = []
    for asset in views:
        media.append(
            {
                "id": str(asset.id),
                "view_role": asset.view_role,
                "asset_role": asset.asset_role,
                "sort_order": asset.sort_order,
                "display_order": asset.sort_order + 1,
                "alt_text": asset.alt_text,
                "pixel_width": asset.pixel_width,
                "pixel_height": asset.pixel_height,
                "url": f"/v1/catalogue/media/{asset.id}/content?variant=original",
                "thumbnail_url": f"/v1/catalogue/media/{asset.id}/content?variant=thumbnail",
            }
        )
    return {
        "canonical_id": canonical_id,
        "canonical_doc_id": doc_id,
        "catalogue_entry_id": str(entry.id),
        "collection_code": entry.collection_code,
        "name": entry.title,
        "description": entry.short_description,
        "primary_image": media[0],
        "gallery": media,
        "practical_information": practical,
        "general_suitability": extension.get("app_general_suitability"),
        "limitations": extension.get("app_limitations", []),
        "evidence": {
            "canonical_doc_id": doc_id,
            "label": knowledge.label,
            "effective_status": knowledge.effective_status,
            "customer_eligible": True,
            "mapping_role": mapping.mapping_role,
            "version": getattr(knowledge, "version", None),
            "source_layer": getattr(knowledge, "source_layer", "authoritative"),
        },
        "eligibility": {
            "customer_eligible": True,
            "review_status": entry.review_status,
            "publication_status": entry.publication_status,
            "rights_status": "approved_for_public",
        },
    }


def get_customer_appearance_reference_for_recommendation(
    db: Session, recommendation_id: str,
) -> dict[str, Any] | None:
    """Bridge an M4 look code only through an exact unified-catalogue target."""
    if not recommendation_id:
        return None
    entries = db.execute(
        select(CatalogueEntry).where(
            CatalogueEntry.target_look_code == recommendation_id,
            CatalogueEntry.review_status == "approved",
            CatalogueEntry.publication_status == "published",
        )
    ).scalars().all()
    matches = []
    index = corpus.build_index(corpus.load_documents())
    k_index = load_knowledge_eligibility_index()
    for entry in entries:
        mapped = db.execute(
            select(CatalogueKnowledgeMapping.canonical_doc_id).where(
                CatalogueKnowledgeMapping.entry_id == entry.id,
                CatalogueKnowledgeMapping.mapping_role == "primary",
            )
        ).scalars().all()
        if len(mapped) == 1:
            canonical = next(
                (key[1] for key, term in index["by_canonical"].items()
                 if key[0] == "term" and term.get("doc_id") == mapped[0]),
                None,
            )
            if canonical is None:
                ke = k_index.get(mapped[0])
                canonical = getattr(ke, "canonical_id", None) if ke is not None else None
            reference = get_customer_appearance_reference(db, canonical) if canonical else None
            if reference is not None:
                matches.append(reference)
    return matches[0] if len(matches) == 1 else None
