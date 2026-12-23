"""Application use cases for the wardrobe surface (Step 4D).

Each use case is a thin orchestration unit that composes the repository ports
and raises typed `ApiError`s on failure. Business rules live here, not in the
routers (BA-7).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.errors import ApiError, conflict, database_failure, not_found, validation
from app.api.schemas.wardrobe import WardrobeInsight
from app.application.media import (
    find_wardrobe_media_authorization,
    has_live_wardrobe_media_reference,
    parse_media_upload_id,
    validate_media_association,
)
from app.domain.garment_attributes import (
    AttributeEnvelopeError,
    merge_attribute_envelopes,
    validate_attribute_envelope,
)
from app.domain.garment_classification import (
    ClassificationError,
    reconcile_primary_change,
    validate_secondary_categories,
)
from app.domain.ports.storage import (
    ObjectStoragePort,
    StorageError,
    resolve_wardrobe_image_key,
)

from app.domain.ports.repositories import (
    LearningSignalRepository,
    SavedLookRepository,
    UserStateRepository,
    WardrobeItemRepository,
    WearEventRecord,
    WearEventRepository,
    WearGroupRecord,
    WearGroupRepository,
    WearSummary,
)


# `wardrobe_items` FK constraint name → wire field, for mapping vocabulary
# violations (PG error 23503) to the 422 contract. Unknown 23503s fall back# to flagging every supplied vocab field (see `_vocab_validation_error`).
_VOCAB_FK_CONSTRAINT_FIELDS = {
    "wardrobe_items_category_id_fkey": "category",
    "wardrobe_items_color_id_fkey": "color",
    "wardrobe_items_material_id_fkey": "material",
}


def _vocab_validation_error(
    exc: IntegrityError, supplied: dict[str, str | None]
) -> ApiError | None:
    """Map a vocab FK violation to a 422 `ApiError`, else None.

    Only PostgreSQL foreign-key violations (23503) are mapped; every other
    database error returns None so callers re-raise it unchanged.
    """
    orig = getattr(exc, "orig", None)
    pgcode = getattr(orig, "pgcode", None)
    if pgcode is not None and pgcode != "23503":
        return None
    haystack = str(orig) if orig is not None else str(exc)
    if pgcode is None and "foreign key" not in haystack.lower():
        return None
    fields = [
        field
        for constraint, field in _VOCAB_FK_CONSTRAINT_FIELDS.items()
        if constraint in haystack
    ]
    if not fields:
        # Constraint name unrecognized — the violation must still come from
        # one of the caller-supplied vocab codes (user_id is server-set).
        fields = [field for field, value in supplied.items() if value is not None]
    if not fields:
        return None
    return validation(
        [
            {"field": field, "error": f"unknown {field} code"}
            for field in fields
        ]
    )


class ListWardrobeItems:
    """UC-10-ish — `GET /v1/wardrobe/items` (W-1).

    Returns the authenticated user's wardrobe items with filtering, sorting,
    and pagination. Owner-scoping (OW-1) enforced by repository.
    """

    def __init__(self, *, wardrobe: WardrobeItemRepository) -> None:
        self._wardrobe = wardrobe

    def __call__(
        self,
        *,
        user_id: UUID,
        category: str | None,
        color: str | None,
        sort: str | None,
        order: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[WardrobeItemRecord], int]:
        # Validate sort key
        valid_sort_keys = {"created_at", "updated_at", "name"}
        if sort is not None and sort not in valid_sort_keys:
            raise validation(
                [{"field": "sort", "error": f"invalid sort key; must be one of {valid_sort_keys}"}]
            )

        # Validate order
        if order is not None and order not in ("asc", "desc"):
            raise validation(
                [{"field": "order", "error": f"invalid order; must be one of (asc, desc)"}]
            )

        # Validate page_size
        if page_size < 1 or page_size > 100:
            raise validation(
                [{"field": "page_size", "error": "page_size must be between 1 and 100"}]
            )

        return self._wardrobe.get_for_user(
            user_id=user_id,
            page=page,
            page_size=page_size,
            category=category,
            color=color,
            sort=sort,
            order=order or "desc",
        )


def _validated_attributes(
    value: Any | None, *, allow_ai_provenance: bool
) -> dict[str, Any] | None:
    """Validate the envelope at the trust boundary.

    Client-supplied AI provenance is not independently verified evidence, so
    only the server extraction path may submit ``ai_estimated`` values.
    """
    try:
        envelope = validate_attribute_envelope(value)
    except AttributeEnvelopeError as exc:
        raise validation([{"field": "attributes", "error": str(exc)}]) from exc
    if envelope and not allow_ai_provenance:
        has_ai = any(
            entry["source"] == "ai_estimated"
            for key, entry in envelope.items()
            if key != "version"
        )
        if has_ai:
            raise validation(
                [
                    {
                        "field": "attributes",
                        "error": "ai_estimated provenance requires server extraction",
                    }
                ]
            )
    return envelope


def _validated_secondary(
    primary: str, value: list[str] | None
) -> list[str] | None:
    try:
        return validate_secondary_categories(primary, value)
    except ClassificationError as exc:
        raise validation(
            [{"field": "secondaryCategories", "error": str(exc)}]
        ) from exc


class AddWardrobeItem:
    """UC-10 — `POST /v1/wardrobe/items` (W-3).

    Creates a new wardrobe item with vocab-validated category/color/material.
    Server-generated id and timestamps. Emits one `item_added` learning
    signal (C-07 history fact, no recommendation effect) in a separate
    sequential unit AFTER the item commit (TRX-7 precedent): the item 201
    stands even if the signal write fails. `signals=None` (tests, callers
    without a ledger) preserves the exact pre-C-07 behavior.
    """

    def __init__(
        self,
        *,
        wardrobe: WardrobeItemRepository,
        signals: LearningSignalRepository | None = None,
        db: Session | None = None,
    ) -> None:
        self._wardrobe = wardrobe
        self._signals = signals
        self._db = db

    def __call__(
        self,
        *,
        user_id: UUID,
        name: str,
        category: str,
        color: str,
        material: str | None,
        isFavorite: bool,
        image_ref: Any | None = None,
        fit: str | None = None,
        fit_confidence: float | None = None,
        extraction_provenance: dict[str, Any] | None = None,
        attributes: dict[str, Any] | None = None,
        secondary_categories: list[str] | None = None,
        allow_ai_provenance: bool = False,
    ) -> WardrobeItemRecord:
        if len(name) < 1 or len(name) > 100:
            raise validation(
                [{"field": "name", "error": "name must be between 1 and 100 characters"}]
            )

        validated_attributes = _validated_attributes(
            attributes, allow_ai_provenance=allow_ai_provenance
        )
        validated_secondary = _validated_secondary(category, secondary_categories)

        trusted_image_ref = image_ref
        if self._db is not None and image_ref is not None:
            trusted_image_ref = validate_media_association(
                db=self._db,
                user_id=user_id,
                image_ref=image_ref,
            )
        if trusted_image_ref is not None and isinstance(trusted_image_ref, dict) and extraction_provenance:
            trusted_image_ref = {
                **trusted_image_ref,
                **{k: v for k, v in extraction_provenance.items() if v is not None},
            }

        try:
            create_kwargs: dict[str, Any] = {
                "user_id": user_id,
                "name": name,
                "category": category,
                "color": color,
                "material": material,
                "isFavorite": isFavorite,
                "image_ref": trusted_image_ref,
                "fit": fit,
                "fit_confidence": fit_confidence,
            }
            if validated_attributes is not None:
                create_kwargs["attributes"] = validated_attributes
            if validated_secondary is not None:
                create_kwargs["secondary_categories"] = validated_secondary
            record = self._wardrobe.create(**create_kwargs)
            self._wardrobe.commit()
        except IntegrityError as exc:
            self._wardrobe.rollback()
            mapped = _vocab_validation_error(
                exc, {"category": category, "color": color, "material": material}
            )
            if mapped is None:
                raise
            raise mapped from exc
        if self._signals is not None:
            # C-07: exactly one history row per successful server-side
            # create. Post-commit by design — failures above raise before
            # reaching here (no signal on failed/422 saves); a signal-write
            # failure degrades to rollback of the signal unit only.
            try:
                self._signals.insert_look_saved(
                    user_id=user_id,
                    signal_type="item_added",
                    label=name,
                    context={"wardrobe_item_id": str(record.id)},
                )
                self._signals.commit()
            except Exception:
                self._signals.rollback()
        return record


class GetWardrobeItem:
    """UC-W2 — `GET /v1/wardrobe/items/{item_id}` (W-2).

    Returns the authenticated user's wardrobe item.
    Owner-scoped lookup; foreign/non-existent item → 404 NOT_FOUND.
    """

    def __init__(self, *, wardrobe: WardrobeItemRepository) -> None:
        self._wardrobe = wardrobe

    def __call__(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
    ) -> WardrobeItemRecord:
        record = self._wardrobe.get_by_id(user_id=user_id, item_id=item_id)
        if record is None:
            raise not_found()
        return record


_EXTRACTION_PROVENANCE_KEYS: tuple[str, ...] = (
    "sourceRunId",
    "candidateId",
    "extractionConfidence",
    "source_run_id",
    "candidate_id",
    "extraction_confidence",
)


def _extract_media_ref_identity(
    image_ref: Any, *, user_id: UUID
) -> tuple[str | None, UUID | None]:
    """Extract validated storage object key and uploadId from an image_ref dict."""
    if not isinstance(image_ref, dict):
        return None, None
    key: str | None = None
    try:
        key = resolve_wardrobe_image_key(image_ref, user_id=user_id).key
    except StorageError:
        key = None
    upload_id = parse_media_upload_id(image_ref)
    return key, upload_id


def _merge_extraction_provenance(
    new_image_ref: Any, old_image_ref: Any
) -> Any:
    """Preserve extraction provenance fields across image replacement."""
    if not isinstance(new_image_ref, dict) or not isinstance(old_image_ref, dict):
        return new_image_ref
    merged = dict(new_image_ref)
    for field in _EXTRACTION_PROVENANCE_KEYS:
        if field in old_image_ref and old_image_ref[field] is not None and field not in merged:
            merged[field] = old_image_ref[field]
    return merged


async def _cleanup_unreferenced_wardrobe_media(
    *,
    db: Session | None,
    storage: ObjectStoragePort | None,
    user_id: UUID,
    old_image_ref: Any,
    new_image_ref: Any = None,
) -> None:
    """Safely delete old wardrobe storage object and MediaUploadAuthorization if unreferenced.

    Must only be called AFTER the wardrobe item DB delete/update has committed.
    """
    old_key, old_upload_id = _extract_media_ref_identity(old_image_ref, user_id=user_id)
    if old_key is None and old_upload_id is None:
        return

    if new_image_ref is not None:
        new_key, new_upload_id = _extract_media_ref_identity(new_image_ref, user_id=user_id)
        if old_key is not None and new_key == old_key:
            return
        if old_upload_id is not None and new_upload_id == old_upload_id:
            return

    if db is None:
        if storage is not None and old_key is not None:
            await storage.delete_object(old_key)
        return

    auth = find_wardrobe_media_authorization(
        db,
        user_id=user_id,
        object_key=old_key,
        upload_id=old_upload_id,
        for_update=True,
    )
    if has_live_wardrobe_media_reference(
        db,
        user_id=user_id,
        object_key=old_key,
        upload_id=old_upload_id,
    ):
        db.rollback()
        return

    if auth is not None and auth.canonical_key and auth.canonical_key != old_key:
        if has_live_wardrobe_media_reference(
            db,
            user_id=user_id,
            object_key=auth.canonical_key,
            upload_id=auth.upload_id,
        ):
            db.rollback()
            return

    if auth is not None:
        auth.status = "delete_pending"
        db.commit()

    if storage is not None and old_key is not None:
        try:
            await storage.delete_object(old_key)
        except Exception as exc:
            if auth is not None:
                auth.status = "delete_pending"
                auth.failure_reason = "STORAGE_DELETE_FAILED"
                auth.processing_attempts = (auth.processing_attempts or 0) + 1
                db.commit()
                return
            raise ApiError(
                status_code=503,
                code="STORAGE_ERROR",
                message="Wardrobe media deletion failed in storage.",
            ) from exc

    if auth is not None:
        db.delete(auth)
        db.commit()


class UpdateWardrobeItem:
    """UC-W4 — `PATCH /v1/wardrobe/items/{item_id}` (W-4).

    Partial merge update. name optional (1–100 chars when supplied),
    category/color must be valid vocabulary codes,
    material optional; null clears material,
    isFavorite optional,
    imageRef optional; explicit null clears it (M11 photo reference),
    server updates updatedAt.
    Foreign/non-existent item → 404.
    """

    def __init__(
        self,
        *,
        wardrobe: WardrobeItemRepository,
        db: Session | None = None,
    ) -> None:
        self._wardrobe = wardrobe
        self._db = db

    def _update_sync(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
        name: str | None,
        category: str | None,
        color: str | None,
        material: str | None,
        material_set: bool = False,
        isFavorite: bool | None,
        image_ref: Any | None = None,
        image_ref_set: bool = False,
        fit: str | None = None,
        fit_set: bool = False,
        fit_confidence: float | None = None,
        fit_confidence_set: bool = False,
        attributes: dict[str, Any] | None = None,
        attributes_set: bool = False,
        secondary_categories: list[str] | None = None,
        secondary_categories_set: bool = False,
        allow_ai_provenance: bool = False,
    ) -> tuple[WardrobeItemRecord, Any]:
        # SQL adapters lock before reading so concurrent partial merges use
        # the latest committed metadata. In-memory adapters have no DB lock.
        get_record = getattr(self._wardrobe, "get_by_id_for_update", self._wardrobe.get_by_id)
        record = get_record(user_id=user_id, item_id=item_id)
        if record is None:
            raise not_found()

        old_image_ref = record.image_ref

        if name is not None and (len(name) < 1 or len(name) > 100):
            raise validation(
                [{"field": "name", "error": "name must be between 1 and 100 characters"}]
            )

        attributes_changed = False
        merged_attributes: dict[str, Any] | None = None
        if attributes_set:
            attributes_changed = True
            if attributes is None:
                merged_attributes = None
            else:
                try:
                    merged_attributes = merge_attribute_envelopes(
                        record.attributes, attributes
                    )
                except AttributeEnvelopeError as exc:
                    raise validation(
                        [{"field": "attributes", "error": str(exc)}]
                    ) from exc
            if not allow_ai_provenance and attributes:
                has_ai = any(
                    entry["source"] == "ai_estimated"
                    for key, entry in attributes.items()
                    if key != "version"
                )
                if has_ai:
                    raise validation(
                        [
                            {
                                "field": "attributes",
                                "error": "ai_estimated provenance requires server extraction",
                            }
                        ]
                    )

        secondary_changed = False
        merged_secondary: list[str] | None = None
        effective_primary = category or record.category
        if secondary_categories_set:
            secondary_changed = True
            merged_secondary = _validated_secondary(
                effective_primary, secondary_categories
            )
        elif (
            category is not None
            and category != record.category
            and record.secondary_categories
        ):
            secondary_changed = True
            merged_secondary = reconcile_primary_change(
                category, record.secondary_categories, record.category
            )

        trusted_image_ref = image_ref
        if image_ref_set and image_ref is not None:
            if self._db is not None:
                trusted_image_ref = validate_media_association(
                    db=self._db,
                    user_id=user_id,
                    image_ref=image_ref,
                )
            trusted_image_ref = _merge_extraction_provenance(
                trusted_image_ref, old_image_ref
            )

        try:
            update_kwargs: dict[str, Any] = {
                "user_id": user_id,
                "item_id": item_id,
                "name": name,
                "category": category,
                "color": color,
                "material": material,
                "material_set": material_set,
                "isFavorite": isFavorite,
                "image_ref": trusted_image_ref,
                "image_ref_set": image_ref_set,
                "fit": fit,
                "fit_set": fit_set,
                "fit_confidence": fit_confidence,
                "fit_confidence_set": fit_confidence_set,
            }
            if attributes_changed:
                update_kwargs["attributes"] = merged_attributes
                update_kwargs["attributes_set"] = True
            if secondary_changed:
                update_kwargs["secondary_categories"] = merged_secondary
                update_kwargs["secondary_categories_set"] = True
            updated = self._wardrobe.update(**update_kwargs)
            self._wardrobe.commit()

        except IntegrityError as exc:
            self._wardrobe.rollback()
            mapped = _vocab_validation_error(
                exc, {"category": category, "color": color, "material": material}
            )
            if mapped is None:
                raise
            raise mapped from exc
        if updated is None:
            # Lost a race with a concurrent delete after the owner check.
            raise not_found()
        return updated, old_image_ref

    def __call__(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
        name: str | None,
        category: str | None,
        color: str | None,
        material: str | None,
        material_set: bool = False,
        isFavorite: bool | None,
        image_ref: Any | None = None,
        image_ref_set: bool = False,
        fit: str | None = None,
        fit_set: bool = False,
        fit_confidence: float | None = None,
        fit_confidence_set: bool = False,
        attributes: dict[str, Any] | None = None,
        attributes_set: bool = False,
        secondary_categories: list[str] | None = None,
        secondary_categories_set: bool = False,
        allow_ai_provenance: bool = False,
    ) -> WardrobeItemRecord:
        updated, _ = self._update_sync(
            user_id=user_id,
            item_id=item_id,
            name=name,
            category=category,
            color=color,
            material=material,
            material_set=material_set,
            isFavorite=isFavorite,
            image_ref=image_ref,
            image_ref_set=image_ref_set,
            fit=fit,
            fit_set=fit_set,
            fit_confidence=fit_confidence,
            fit_confidence_set=fit_confidence_set,
            attributes=attributes,
            attributes_set=attributes_set,
            secondary_categories=secondary_categories,
            secondary_categories_set=secondary_categories_set,
            allow_ai_provenance=allow_ai_provenance,
        )
        return updated

    async def execute(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
        name: str | None,
        category: str | None,
        color: str | None,
        material: str | None,
        material_set: bool = False,
        isFavorite: bool | None,
        image_ref: Any | None = None,
        image_ref_set: bool = False,
        fit: str | None = None,
        fit_set: bool = False,
        fit_confidence: float | None = None,
        fit_confidence_set: bool = False,
        attributes: dict[str, Any] | None = None,
        attributes_set: bool = False,
        secondary_categories: list[str] | None = None,
        secondary_categories_set: bool = False,
        allow_ai_provenance: bool = False,
        storage: ObjectStoragePort | None = None,
    ) -> WardrobeItemRecord:
        updated, old_image_ref = self._update_sync(
            user_id=user_id,
            item_id=item_id,
            name=name,
            category=category,
            color=color,
            material=material,
            material_set=material_set,
            isFavorite=isFavorite,
            image_ref=image_ref,
            image_ref_set=image_ref_set,
            fit=fit,
            fit_set=fit_set,
            fit_confidence=fit_confidence,
            fit_confidence_set=fit_confidence_set,
            attributes=attributes,
            attributes_set=attributes_set,
            secondary_categories=secondary_categories,
            secondary_categories_set=secondary_categories_set,
            allow_ai_provenance=allow_ai_provenance,
        )
        if image_ref_set and old_image_ref is not None:
            await _cleanup_unreferenced_wardrobe_media(
                db=self._db,
                storage=storage,
                user_id=user_id,
                old_image_ref=old_image_ref,
                new_image_ref=updated.image_ref,
            )
        return updated


class DeleteWardrobeItem:
    """UC-W5 — `DELETE /v1/wardrobe/items/{item_id}` (W-5).

    Owner-scoped delete.
    Foreign/non-existent item → 404.
    Successful delete → 204 No Content.
    """

    def __init__(
        self,
        *,
        wardrobe: WardrobeItemRepository,
        db: Session | None = None,
    ) -> None:
        self._wardrobe = wardrobe
        self._db = db

    def _delete_sync(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
    ) -> Any:
        record = self._wardrobe.get_by_id(user_id=user_id, item_id=item_id)
        if record is None:
            raise not_found()
        old_image_ref = record.image_ref
        self._wardrobe.delete(user_id=user_id, item_id=item_id)
        self._wardrobe.commit()
        return old_image_ref

    def __call__(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
    ) -> None:
        self._delete_sync(user_id=user_id, item_id=item_id)

    async def execute(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
        storage: ObjectStoragePort | None = None,
    ) -> None:
        old_image_ref = self._delete_sync(user_id=user_id, item_id=item_id)
        if old_image_ref is not None:
            await _cleanup_unreferenced_wardrobe_media(
                db=self._db,
                storage=storage,
                user_id=user_id,
                old_image_ref=old_image_ref,
            )


class GetWardrobeDeletionImpact:
    """GAP-07 - owner-scoped impact preview before deleting a garment.

    Reports only what can be established from owner-scoped records:
    saved-outfit snapshots that still reference the garment and recorded
    wear events. Each source is independently marked available or
    unavailable; an unavailable source is never reported as zero.
    """

    _MAX_PAGES = 100

    def __init__(
        self,
        *,
        wardrobe: WardrobeItemRepository,
        saved_looks: SavedLookRepository | None = None,
        wears: WearEventRepository | None = None,
    ) -> None:
        self._wardrobe = wardrobe
        self._saved_looks = saved_looks
        self._wears = wears

    @staticmethod
    def _snapshot_item_ids(snapshot: Any) -> set[str]:
        ids: set[str] = set()
        if not isinstance(snapshot, dict):
            return ids
        for component in snapshot.get("components") or []:
            if isinstance(component, dict) and component.get("id") is not None:
                ids.add(str(component["id"]).lower())
        for raw in snapshot.get("selectedItemIds") or []:
            ids.add(str(raw).lower())
        return ids

    def execute(self, *, user_id: UUID, item_id: UUID) -> dict:
        record = self._wardrobe.get_by_id(user_id=user_id, item_id=item_id)
        if record is None:
            raise not_found()
        target = str(item_id).lower()

        saved_count: int | None = None
        references: list[dict] = []
        if self._saved_looks is not None:
            try:
                page, complete = 1, False
                while page <= self._MAX_PAGES:
                    rows, total = self._saved_looks.list_for_user(
                        user_id=user_id, page=page, page_size=100
                    )
                    for row in rows:
                        if target in self._snapshot_item_ids(row.snapshot):
                            references.append({"id": str(row.id), "title": row.title})
                    if not rows or page * 100 >= total:
                        complete = True
                        break
                    page += 1
                if complete:
                    saved_count = len(references)
                else:
                    references = []
            except Exception:
                saved_count, references = None, []

        wear_count: int | None = None
        if self._wears is not None:
            try:
                _, total = self._wears.list_for_user(
                    user_id=user_id, page=1, page_size=1, item_id=item_id
                )
                wear_count = int(total)
            except Exception:
                wear_count = None

        return {
            "itemId": str(item_id),
            "itemName": record.name,
            "savedOutfitCount": saved_count,
            "savedOutfitReferences": references,
            "savedOutfitsAvailable": saved_count is not None,
            "wearRecordCount": wear_count,
            "wearHistoryAvailable": wear_count is not None,
        }


class GetWardrobeInsight:
    """UC-14 — `GET /v1/wardrobe/insight` (W-7).

    Read-only derived insight. Wardrobe coverage (the owner's
    `wardrobe_items` counts) is authoritative: the title and the base
    sentence come from it exactly as before. Saved outfits
    (`saved_looks.source_context == "outfit"`, `snapshot.selectedItemIds`
    resolved against the owner's current items) add one grounded,
    deterministic follow-up when — and only when — at least one saved
    reference resolves: which covered categories are represented in saved
    looks, and which covered categories are not. A saved look means
    presence in a saved look only — never wear, need-to-buy, popularity,
    compatibility, color, season, or duplicate claims. Returns None when
    the wardrobe is empty so the router can answer 204 with no fabricated
    insight (saved looks never fabricate one either).
    """

    def __init__(
        self,
        *,
        wardrobe: WardrobeItemRepository,
        saved_looks: SavedLookRepository,
        user_state: UserStateRepository,
    ) -> None:
        self._wardrobe = wardrobe
        self._saved_looks = saved_looks
        self._user_state = user_state

    def __call__(self, *, user_id: UUID) -> WardrobeInsight | None:
        summary = self._wardrobe.get_insight_summary(user_id=user_id)
        if summary.total == 0:
            return None
        counts = summary.counts_by_category
        covered = sorted(code for code, n in counts.items() if n > 0)
        missing = sorted(code for code, n in counts.items() if n == 0)
        item_word = "item" if summary.total == 1 else "items"
        fav_word = "favorite" if summary.favorite_count == 1 else "favorites"
        from app.domain.privacy_controls import owner_allows_shared_context
        suffix = (self._saved_look_suffix(user_id=user_id, covered=covered)
                  if owner_allows_shared_context(self._user_state, user_id) else "")
        if not missing:
            return WardrobeInsight(
                title="Wardrobe Health",
                insight=(
                    f"You have {summary.total} {item_word} covering all "
                    f"{len(counts)} wardrobe categories "
                    f"({', '.join(covered)}), with {summary.favorite_count} "
                    f"marked as {fav_word}.{suffix}"
                ),
            )
        return WardrobeInsight(
            title="Wardrobe Gaps",
            insight=(
                f"You have {summary.total} {item_word} across {len(covered)} "
                f"of {len(counts)} categories ({', '.join(covered)}), with "
                f"{summary.favorite_count} marked as {fav_word}. "
                f"Missing: {', '.join(missing)}.{suffix}"
            ),
        )

    def _saved_look_suffix(self, *, user_id: UUID, covered: list[str]) -> str:
        """Grounded saved-outfit follow-up, or "" when nothing resolves.

        Only categories that resolve to the owner's current wardrobe items
        count, intersected with the covered set so the fraction always
        refers to the same universe the base sentence reports. Empty when
        there are no outfit saves, when saves reference nothing current
        (stale/deleted IDs, item-less snapshots, hairstyle/grooming/legacy
        rows) — no claim is better than an ungrounded one.
        """
        coverage = self._saved_looks.get_outfit_coverage(user_id=user_id)
        covered_set = set(covered)
        represented = sorted(
            code
            for code in coverage.represented_categories
            if code in covered_set
        )
        if not represented:
            return ""
        suffix = (
            f" Saved looks include items from {len(represented)} of your "
            f"{len(covered)} covered categories ({', '.join(represented)})."
        )
        unrepresented = [code for code in covered if code not in set(represented)]
        if unrepresented:
            suffix += (
                f" Not represented in saved looks: "
                f"{', '.join(unrepresented)}."
            )
        return suffix


# Maximum canonical item IDs per wear-logging action (STEP 15.2: an outfit
# spans at most the 5 generator categories, plus margin; bounds mass-inserts).
_MAX_WEAR_ITEMS = 10

# Clock-skew leeway for the future-`worn_at` guard below.
_WORN_AT_FUTURE_LEEWAY = timedelta(seconds=60)


def _normalize_worn_at(worn_at: datetime | None) -> datetime:
    """Resolve the effective `worn_at`: omitted → server now; naive → UTC."""
    if worn_at is None:
        return datetime.now(timezone.utc)
    if worn_at.tzinfo is None:
        return worn_at.replace(tzinfo=timezone.utc)
    return worn_at


class LogWearEvents:
    """Log a wear event — `POST /v1/wardrobe/wears` (STEP 15.4B).

    One logging action writes ONE durable ledger row
    (`wardrobe_wear_groups`) plus one flat event row per canonical wardrobe
    item ID; all rows share the ledger row's `id` as `wear_group_id` and one
    `worn_at`, committed once. The ledger's `UNIQUE(user_id,
    idempotency_key)` is the authoritative whole-request arbiter (15.4A):
    same key + same canonical payload replays the group's rows
    (`created=False`); same key + changed payload is a 409 — and concurrent
    same-key writers serialize on the ledger index instead of fusing groups.
    The per-row UNIQUE (migration 0013) remains as defense-in-depth.
    Ownership of every item is validated owner-scoped BEFORE the ledger
    write (unknown/foreign IDs → 404, never 403); already-persisted history
    is never mutated. Append-only: no update/delete surface.
    """

    def __init__(
        self,
        *,
        wardrobe: WardrobeItemRepository,
        wears: WearEventRepository,
        groups: WearGroupRepository,
        saved_looks: SavedLookRepository | None = None,
    ) -> None:
        self._wardrobe = wardrobe
        self._wears = wears
        self._groups = groups
        self._saved_looks = saved_looks

    def __call__(
        self,
        *,
        user_id: UUID,
        item_ids: list[UUID],
        worn_at: datetime | None,
        idempotency_key: str,
        saved_look_id: UUID | None = None,
    ) -> tuple[list[WearEventRecord], bool]:
        """Returns (wear records in canonical order, created)."""
        canonical_ids = sorted(set(item_ids))
        if not canonical_ids:
            raise validation(
                [{"field": "itemIds", "error": "at least one item ID is required"}]
            )
        if len(canonical_ids) > _MAX_WEAR_ITEMS:
            raise validation(
                [
                    {
                        "field": "itemIds",
                        "error": f"at most {_MAX_WEAR_ITEMS} items per wear event",
                    }
                ]
            )
        effective_worn_at = _normalize_worn_at(worn_at)
        if effective_worn_at > datetime.now(timezone.utc) + _WORN_AT_FUTURE_LEEWAY:
            raise validation(
                [{"field": "wornAt", "error": "worn time cannot be in the future"}]
            )
        # A replay belongs to the original owner-scoped group even when a
        # garment has since been removed. New writes still check ownership.
        compare_worn_at = effective_worn_at if worn_at is not None else None
        existing = self._groups.get_by_idempotency(user_id=user_id, idempotency_key=idempotency_key)
        if existing is not None:
            return self._replay_or_conflict(existing, canonical_ids=canonical_ids,
                                            compare_worn_at=compare_worn_at,
                                            compare_saved_look_id=saved_look_id)
        canonical_strs = [str(item_id) for item_id in canonical_ids]
        if saved_look_id is not None:
            self._validate_saved_outfit(
                user_id=user_id,
                saved_look_id=saved_look_id,
                canonical_strs=canonical_strs,
            )
        for item_id in canonical_ids:
            if self._wardrobe.get_by_id(user_id=user_id, item_id=item_id) is None:
                # Owner-scoped lookup: nonexistent and foreign IDs are
                # indistinguishable by design (OW-1, 404-not-403). A deleted
                # item therefore cannot be newly logged — while rows written
                # before its deletion remain readable history.
                raise not_found()

        try:
            group = self._groups.create_group(
                user_id=user_id,
                idempotency_key=idempotency_key,
                item_ids=canonical_strs,
                worn_at=effective_worn_at,
                saved_look_id=saved_look_id,
            )
        except IntegrityError:
            # Another action owns this key: either a committed group (plain
            # replay/409) or a concurrent writer whose transaction PostgreSQL
            # held ours behind — by the time we observe the violation their
            # outcome is durable, so the re-read below always decides on
            # committed state. Roll back first: the session is unusable
            # until the failed transaction is cleared.
            self._groups.rollback()
            group = self._groups.get_by_idempotency(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if group is None:
                raise database_failure()
            return self._replay_or_conflict(
                group,
                canonical_ids=canonical_ids,
                compare_worn_at=compare_worn_at,
                compare_saved_look_id=saved_look_id,
            )

        try:
            records = [
                self._wears.log(
                    user_id=user_id,
                    wardrobe_item_id=item_id,
                    worn_at=effective_worn_at,
                    wear_group_id=group.id,
                    idempotency_key=idempotency_key,
                )
                for item_id in canonical_ids
            ]
            # One commit covers the ledger row AND every event row: a
            # mid-batch failure rolls back both, never a group without rows.
            self._groups.commit()
        except Exception:
            self._groups.rollback()
            raise database_failure()
        return records, True

    def _validate_saved_outfit(
        self, *, user_id: UUID, saved_look_id: UUID, canonical_strs: list[str]
    ) -> None:
        if self._saved_looks is None:
            raise database_failure()
        record = self._saved_looks.get_for_user(
            user_id=user_id, saved_look_id=saved_look_id
        )
        if record is None:
            raise not_found()
        if record.source_context not in ("outfit", "daily"):
            raise validation(
                [{"field": "savedLookId", "error": "only saved outfits can be attributed as worn"}]
            )
        raw_ids = (
            record.snapshot.get("selectedItemIds")
            if isinstance(record.snapshot, dict)
            else None
        )
        if not isinstance(raw_ids, list) or not raw_ids:
            raise validation(
                [{"field": "savedLookId", "error": "saved outfit has no valid garment set"}]
            )
        try:
            outfit_ids = sorted({str(UUID(str(raw))) for raw in raw_ids})
        except (ValueError, TypeError):
            raise validation(
                [{"field": "savedLookId", "error": "saved outfit has no valid garment set"}]
            )
        if outfit_ids != canonical_strs:
            raise validation(
                [{"field": "savedLookId", "error": "itemIds do not match the saved outfit"}]
            )

    def _replay_or_conflict(
        self,
        group: WearGroupRecord,
        *,
        canonical_ids: list[UUID],
        compare_worn_at: datetime | None,
        compare_saved_look_id: UUID | None = None,
    ) -> tuple[list[WearEventRecord], bool]:
        """Replay the durable group's rows, or 409 on payload mismatch."""
        if group.item_ids != [str(item_id) for item_id in canonical_ids]:
            raise conflict("duplicate")
        if compare_worn_at is not None and group.worn_at != compare_worn_at:
            raise conflict("duplicate")
        if group.saved_look_id != compare_saved_look_id:
            raise conflict("duplicate")
        rows = self._wears.get_by_idempotency(
            user_id=group.user_id, idempotency_key=group.idempotency_key
        )
        member_rows = [row for row in rows if row.wear_group_id == group.id]
        return member_rows, False


class ListWearEvents:
    """List the owner's wear events — `GET /v1/wardrobe/wears` (STEP 15.4).

    Individual rows (never grouped objects), `worn_at` desc with `id` asc
    tiebreak, optional `item_id` filter, offset envelope. Empty history is
    an empty page — never fabricated, never 204.
    """

    def __init__(self, *, wears: WearEventRepository) -> None:
        self._wears = wears

    def __call__(
        self,
        *,
        user_id: UUID,
        item_id: UUID | None,
        page: int,
        page_size: int,
    ) -> tuple[list[WearEventRecord], int]:
        if page_size < 1 or page_size > 100:
            raise validation(
                [{"field": "page_size", "error": "page_size must be between 1 and 100"}]
            )
        return self._wears.list_for_user(
            user_id=user_id,
            page=page,
            page_size=page_size,
            item_id=item_id,
        )


class GetWearSummary:
    """Read-only wear intelligence — W-9 (`GET /v1/wardrobe/wear-summary`,
    STEP 17.3, DEC-012).

    Computes grounded wear statistics from flat `wardrobe_wear_events`
    only (see `WearSummary`): total/per-item counts, last-worn instants,
    most/least-worn groups, unworn items, recently-worn items, and
    per-category frequency. Favorites, saved looks, recommendations, and
    created/updated timestamps are NEVER read. SELECT-only: no commit,
    no rollback, no mutation.

    Definitions owned here (the repository only executes them):
    - Recent-wear window: `RECENT_WEAR_WINDOW` (30 days); an item is
      recent when its last wear is at/after `now - window` (inclusive).
    - `now` defaults to server time; naive values are read as UTC (the
      `_normalize_worn_at` convention), so tests can pin time.
    """

    RECENT_WEAR_WINDOW = timedelta(days=30)

    def __init__(self, *, wears: WearEventRepository) -> None:
        self._wears = wears

    def __call__(self, *, user_id: UUID, now: datetime | None = None) -> WearSummary:
        effective_now = _normalize_worn_at(now)
        return self._wears.get_wear_summary(
            user_id=user_id,
            recent_since=effective_now - self.RECENT_WEAR_WINDOW,
        )
