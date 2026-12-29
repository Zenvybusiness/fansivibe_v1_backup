"""Looks API router — M9 Today's Look (#31 `GET /v1/looks/today`, #32
`POST /v1/looks/today`, #33 `POST /v1/looks/today/save`) plus endpoints
#23 (`POST /v1/looks/saved`), #24 (`GET /v1/looks/saved`), and #25
(`DELETE /v1/looks/saved/{saved_look_id}`, DEC-013), and M14 Discover (#43 `GET /v1/looks`, #44 `GET /v1/looks/{look_id}`, UC-31).

The `/today` routes are registered BEFORE `/saved*` (DEC-017 §7 guard —
no generic route may shadow them; the M14 `/` feed and `/{look_id}` detail are registered last).

Requires the contract's `Idempotency-Key` header (C-12/API-33). On replay
returns the original save; on a conflicting replay returns 409.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Header, Path, Query, UploadFile
from sqlalchemy.orm import Session
from uuid import UUID

from app.api.deps import get_current_user_id, get_storage_adapter, get_weather_provider
from app.api.errors import not_found, validation
from app.api.schemas.discover import ForYouFeed, LookDetail, LookFeed, LookSummary
from app.api.schemas.saved_looks import (
    HydratedGarmentItem,
    SaveLookRequest,
    SavedLook,
    SavedLookList,
    SavedLookWearStats,
)
from app.api.schemas.today import (
    TodayLook,
    TodayLookAlternative,
    TodayLookComponent,
    TodayLookStyleDna,
    TodayLookWardrobeContext,
    TodayLookWeather,
)
from app.application.saved_looks import (
    DeleteSavedLook,
    GetSavedLook,
    HydrateSavedLookGarments,
    ListSavedLooks,
    SaveRecommendation,
)
from app.application.discover import GetForYouFeed, GetLookDetail, GetLookFeed
from app.application.today import GetTodayLook, RegenerateTodayLook
from app.domain.ports.external import WeatherProvider
from app.domain.ports.repositories import TodayLookRecommendation
from app.domain.facial_profile import project_facial_result
from app.domain.ports.storage import ObjectStoragePort
from app.config.settings import get_settings
from app.infrastructure.db.repositories import (
    AnalysisRunRepositorySQL,
    ActivityDayRepositorySQL,
    EventTypeRepositorySQL,
    LearningSignalRepositorySQL,
    LookRepositorySQL,
    SavedLookRepositorySQL,
    UserEventRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
    WearGroupRepositorySQL,
)
from app.infrastructure.db.session import get_db
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

router = APIRouter(prefix="/v1/looks", tags=["looks"])


def _resolve_published_catalogue(db: Session, code: str) -> dict | None:
    """Resolve a catalogue code strictly if currently approved, published, and rights-cleared."""
    from sqlalchemy import select
    from app.application.catalogue_service import is_entry_customer_eligible
    from app.infrastructure.db.models import CatalogueEntry

    entry = db.execute(
        select(CatalogueEntry).where(CatalogueEntry.collection_code == code)
    ).scalar_one_or_none()
    if entry is None or not is_entry_customer_eligible(db, entry):
        return None
    return {
        "id": str(entry.id),
        "collection_code": entry.collection_code,
        "content_family": entry.content_family,
        "primary_category": entry.primary_category,
        "primary_subcategory": entry.primary_subcategory,
        "title": entry.title,
    }


_STRIPPED_UNAVAILABLE_SNAPSHOT_KEYS = frozenset(
    {
        "imageUrl",
        "image_url",
        "thumbnailUrl",
        "thumbnail_url",
        "url",
        "media",
        "offers",
        "links",
        "scanImageUrl",
    }
)


def _catalogue_ref_from_snapshot(snapshot: dict) -> tuple[str | None, str | None] | None:
    if not isinstance(snapshot, dict):
        return None
    raw_look_id = snapshot.get("look_id")
    is_cat = (
        snapshot.get("kind") == "unified_catalogue"
        or (isinstance(raw_look_id, str) and raw_look_id.startswith("catalogue:"))
    )
    if not is_cat:
        return None
    cat_id = snapshot.get("catalogue_id")
    code = snapshot.get("collection_code")
    if not code and isinstance(raw_look_id, str) and raw_look_id.startswith("catalogue:"):
        code = raw_look_id.removeprefix("catalogue:")
    norm_code = str(code).strip().upper() if code else None
    return (str(cat_id) if cat_id else None, norm_code)


def _record_to_schema(
    record,
    items: list[HydratedGarmentItem] | None = None,
    wear: SavedLookWearStats | None = None,
    *,
    db: Session | None = None,
) -> SavedLook:
    title = record.title
    snapshot = project_facial_result(record.snapshot)
    availability_status: str | None = None
    unavailable_reason: str | None = None

    ref = _catalogue_ref_from_snapshot(record.snapshot)
    if db is not None and ref is not None:
        from sqlalchemy import select
        from app.application.catalogue_service import (
            has_rights_takedown,
            is_entry_customer_eligible,
        )
        from app.infrastructure.db.models import CatalogueEntry

        cat_id_str, code = ref
        entry = None
        if cat_id_str:
            try:
                entry = db.get(CatalogueEntry, UUID(cat_id_str))
            except (ValueError, TypeError):
                entry = None
        if entry is None and code:
            entry = db.execute(
                select(CatalogueEntry).where(CatalogueEntry.collection_code == code)
            ).scalar_one_or_none()

        canonical_code = entry.collection_code if entry is not None else code
        canonical_ref = f"catalogue:{canonical_code}" if canonical_code else record.snapshot.get("look_id")

        if entry is None:
            availability_status = "unavailable"
            unavailable_reason = "not_found"
            snapshot = {
                k: v
                for k, v in snapshot.items()
                if k not in _STRIPPED_UNAVAILABLE_SNAPSHOT_KEYS
            }
            snapshot["availability_status"] = "unavailable"
            snapshot["unavailable_reason"] = "not_found"
        elif has_rights_takedown(db, entry):
            # Rights-related takedown: suppress restricted title, images, links and content.
            availability_status = "unavailable"
            unavailable_reason = "rights_takedown"
            title = "Removed due to rights review"
            snapshot = {
                "kind": "unified_catalogue",
                "look_id": canonical_ref,
                "catalogue_id": str(entry.id),
                "collection_code": entry.collection_code,
                "content_family": entry.content_family,
                "availability_status": "unavailable",
                "unavailable_reason": "rights_takedown",
                "content_suppressed": True,
            }
        elif not is_entry_customer_eligible(db, entry):
            availability_status = "unavailable"
            unavailable_reason = (
                entry.publication_status
                if entry.publication_status != "published"
                else (
                    entry.review_status
                    if entry.review_status != "approved"
                    else "media_unavailable"
                )
            )
            snapshot = {
                k: v
                for k, v in snapshot.items()
                if k not in _STRIPPED_UNAVAILABLE_SNAPSHOT_KEYS
            }
            snapshot["availability_status"] = "unavailable"
            snapshot["unavailable_reason"] = unavailable_reason
        else:
            availability_status = "available"
            snapshot = {
                **snapshot,
                "availability_status": "available",
            }
            snapshot.pop("unavailable_reason", None)
            snapshot.pop("content_suppressed", None)

    return SavedLook(
        id=record.id,
        lookId=record.look_id,
        title=title,
        sourceContext=record.source_context,
        snapshot=snapshot,
        sourceRunId=record.source_run_id,
        createdAt=record.created_at,
        items=items,
        wear=wear,
        availabilityStatus=availability_status,
        unavailableReason=unavailable_reason,
    )


def _outfit_wear_map(db: Session, user_id: UUID, records) -> dict[UUID, SavedLookWearStats]:
    stats = WearGroupRepositorySQL(db).outfit_wear_stats(
        user_id=user_id,
        saved_look_ids=[record.id for record in records],
    )
    return {
        saved_look_id: SavedLookWearStats(
            wearCount=count,
            lastWornAt=last_worn_at,
            hasRecordedWear=count > 0,
        )
        for saved_look_id, (count, last_worn_at) in stats.items()
    }



def _today_to_schema(record: TodayLookRecommendation) -> TodayLook:
    style_dna = None
    if record.style_dna:
        style_dna = TodayLookStyleDna(
            styleType=record.style_dna.get("styleType"),
            bodyType=record.style_dna.get("bodyType"),
            skinTone=record.style_dna.get("skinTone"),
            faceShape=record.style_dna.get("faceShape"),
        )
    weather_dto = None
    if getattr(record, "weather", None):
        w = record.weather
        if isinstance(w, TodayLookWeather):
            weather_dto = w
        elif isinstance(w, dict):
            weather_dto = TodayLookWeather(**w)

    return TodayLook(
        title=record.title,
        occasion=record.occasion,
        weather=weather_dto,
        description=record.description,
        matchScore=record.match_score,
        styleScore=record.style_score,
        components=[
            TodayLookComponent(
                id=item.id,
                name=item.name,
                category=item.category,
                color=item.color,
                material=item.material,
                imageUrl=getattr(item, "image_url", None),
            )
            for item in record.components
        ],
        reasons=list(record.reasons),
        styleDna=style_dna,
        wardrobeContext=TodayLookWardrobeContext(
            totalItems=record.total_items,
            matchingItems=record.matching_items,
        ),
        alternatives=[
            TodayLookAlternative(id=alt.id, matchScore=alt.match_score)
            for alt in record.alternatives
        ],
        selectedItemIds=list(record.selected_item_ids),
        recommendationId=getattr(record, "recommendation_id", None) or None,
        sourceType=getattr(record, "source_type", "wardrobe_derived"),
        selectedVibe=getattr(record, "selected_vibe", None),
        isPersonalized=getattr(record, "is_personalized", True),
        imageUrl=getattr(record, "image_url", None),
    )


@router.get(
    "/today",
    response_model=TodayLook,
    response_model_exclude_none=True,
    responses={401: {"model": dict}, 404: {"model": dict}, 422: {"model": dict}},
)
async def get_today_look(
    variant: str | None = Query(default=None, min_length=1, max_length=200),
    vibe: str | None = Query(default=None, min_length=1, max_length=100),
    city: str | None = Query(default=None, max_length=100),
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    latitude: float | None = Query(default=None, ge=-90.0, le=90.0),
    longitude: float | None = Query(default=None, ge=-180.0, le=180.0),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    weather_provider: WeatherProvider | None = Depends(get_weather_provider),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> TodayLook:
    """Derive today's look (TRX-2 read/derive only, UC-17).

    Empty wardrobe or no legal candidate → 404 ("none found"). No side
    effects; repeated calls over unchanged inputs are deterministic.
    """
    resolved_lat = latitude if latitude is not None else lat
    resolved_lon = longitude if longitude is not None else lon
    use_case = GetTodayLook(
        events=UserEventRepositorySQL(db),
        event_types=EventTypeRepositorySQL(db),
        wardrobe_items=WardrobeItemRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        weather_provider=weather_provider,
        storage=storage,
    )
    record = await use_case(
        user_id=user_id,
        variant=variant,
        vibe=vibe,
        city=city,
        latitude=resolved_lat,
        longitude=resolved_lon,
    )
    if record is None:
        raise not_found()
    return _today_to_schema(record)


@router.post(
    "/today",
    response_model=TodayLook,
    response_model_exclude_none=True,
    responses={
        401: {"model": dict},
        404: {"model": dict},
        422: {"model": dict},
        503: {"model": dict},
    },
)
async def regenerate_today_look(
    seed: str | None = Query(default=None, min_length=1, max_length=200),
    vibe: str | None = Query(default=None, min_length=1, max_length=100),
    city: str | None = Query(default=None, max_length=100),
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    latitude: float | None = Query(default=None, ge=-90.0, le=90.0),
    longitude: float | None = Query(default=None, ge=-180.0, le=180.0),
    occasion: str | None = Query(default=None, min_length=1, max_length=100),
    keep_ids: list[UUID] | None = Query(default=None, alias="keepId", max_length=12),
    rank: int | None = Query(default=None, ge=0, le=2),
    replace_id: UUID | None = Query(default=None, alias="replaceId"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    weather_provider: WeatherProvider | None = Depends(get_weather_provider),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> TodayLook:
    """Derive a fresh today's look (UC-16).

    `seed` selects the ranked derivation variant (absent → the winner).
    Persists nothing, never keyed. No legal candidate → 404.
    """
    resolved_lat = latitude if latitude is not None else lat
    resolved_lon = longitude if longitude is not None else lon
    use_case = RegenerateTodayLook(
        events=UserEventRepositorySQL(db),
        event_types=EventTypeRepositorySQL(db),
        wardrobe_items=WardrobeItemRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        weather_provider=weather_provider,
        storage=storage,
    )
    record = await use_case(
        user_id=user_id,
        seed=seed,
        vibe=vibe,
        occasion=occasion,
        keep_ids=tuple(keep_ids or ()),
        replace_id=replace_id,
        rank=rank,
        city=city,
        latitude=resolved_lat,
        longitude=resolved_lon,
    )
    if record is None:
        raise not_found()
    return _today_to_schema(record)


@router.post(
    "/today/save",
    response_model=SavedLook,
    status_code=201,
    responses={404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}, 401: {"model": dict}},
)
def save_today_look(
    request: SaveLookRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> SavedLook:
    """Save a derived TodayLook via M7 (endpoint #33, DEC-018 §8).

    Delegates verbatim to `SaveRecommendation`: one `saved_looks` row +
    one `look_saved` signal (TRX-3). `sourceContext` must be `"daily"`;
    `snapshot` is the TodayLook verbatim (incl. `selectedItemIds`, which
    M7 validates for outfit-family saves). No wear logging.
    """
    if not idempotency_key:
        raise validation(
            [{"field": "Idempotency-Key", "error": "required header"}]
        )
    if request.sourceContext != "daily":
        raise validation(
            [
                {
                    "field": "sourceContext",
                    "error": "must be daily for today's look saves",
                    "allowed": ["daily"],
                }
            ]
        )

    use_case = SaveRecommendation(
        saved_looks=SavedLookRepositorySQL(db),
        signals=LearningSignalRepositorySQL(db),
        knowledge=CatalogKnowledgeSource(),
        wardrobe_items=WardrobeItemRepositorySQL(db),
        activity_days=ActivityDayRepositorySQL(db),
        catalogue_resolver=lambda code: _resolve_published_catalogue(db, code),
    )
    record, created = use_case(
        user_id=user_id,
        look_id=request.lookId,
        title=request.title,
        snapshot=request.snapshot,
        source_context=request.sourceContext,
        idempotency_key=idempotency_key,
    )
    return _record_to_schema(record, db=db)


@router.post(
    "/saved",
    response_model=SavedLook,
    status_code=201,
    responses={404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}, 401: {"model": dict}},
)
def save_look(
    request: SaveLookRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> SavedLook:
    """Save a recommendation (TRX-3: saved look + `look_saved` signal)."""
    if not idempotency_key:
        raise validation(
            [{"field": "Idempotency-Key", "error": "required header"}]
        )

    use_case = SaveRecommendation(
        saved_looks=SavedLookRepositorySQL(db),
        signals=LearningSignalRepositorySQL(db),
        knowledge=CatalogKnowledgeSource(),
        wardrobe_items=WardrobeItemRepositorySQL(db),
        activity_days=ActivityDayRepositorySQL(db),
        catalogue_resolver=lambda code: _resolve_published_catalogue(db, code),
    )
    record, created = use_case(
        user_id=user_id,
        look_id=request.lookId,
        title=request.title,
        snapshot=request.snapshot,
        source_context=request.sourceContext,
        idempotency_key=idempotency_key,
    )
    return _record_to_schema(record, db=db)


@router.post("/saved/scan", response_model=SavedLook, status_code=201)
async def save_scanned_look(
    run_id: UUID = Form(...),
    image: UploadFile = File(...),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> SavedLook:
    """Save a completed owned scan and its original image with one stable key."""
    import hashlib
    from app.api.errors import ApiError

    run = AnalysisRunRepositorySQL(db).get_for_user(user_id=user_id, run_id=run_id)
    if run is None or run.run_type != "outfit":
        raise not_found()
    if (run.status != "completed" or not run.result or not run.input_media
            or run.engine_version == "body-appearance-v1"):
        raise validation([{"field": "run_id", "error": "completed scan required"}])
    media = run.input_media
    content_type = media.get("mediaType")
    extension = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(content_type)
    if extension is None:
        raise validation([{"field": "image", "error": "unsupported image type"}])
    content = await image.read(20 * 1024 * 1024 + 1)
    if not content or len(content) > 20 * 1024 * 1024 or hashlib.sha256(content).hexdigest() != media.get("contentHash"):
        raise validation([{"field": "image", "error": "image must match the original scan"}])

    repo = SavedLookRepositorySQL(db)
    key = f"scan:{run_id}"
    repo.lock_idempotency(user_id=user_id, idempotency_key=key)
    existing = repo.get_by_idempotency(user_id=user_id, idempotency_key=key)
    if existing is not None:
        if (existing.snapshot.get("scanRunId") != str(run_id)
                or not existing.snapshot.get("scanImageKey")):
            from app.api.errors import conflict
            raise conflict("duplicate")
        return _record_to_schema(existing)
    image_key = f"users/{user_id}/saved-scans/{run_id}/input.{extension}"
    try:
        await storage.put_object(image_key, content, content_type=content_type)
    except Exception:
        db.rollback()
        raise ApiError(status_code=503, code="STORAGE_UNAVAILABLE",
                       message="Could not save the outfit image. Please try again.")
    use_case = SaveRecommendation(
        saved_looks=repo, signals=LearningSignalRepositorySQL(db),
        knowledge=CatalogKnowledgeSource(), wardrobe_items=WardrobeItemRepositorySQL(db),
        activity_days=ActivityDayRepositorySQL(db),
    )
    from app.infrastructure.db.models import ScanStylistContext
    context = db.get(ScanStylistContext, run_id)
    snapshot = {
        "scanRunId": str(run.id), "analysis": project_facial_result(run.result),
        "stylistAnswers": dict(context.answers) if context and context.user_id == user_id else {},
        "scanImageKey": image_key, "createdAt": run.created_at.isoformat(),
        "appearance": {"sourceRunId": str(run.id)},
    }
    try:
        record, _ = use_case(user_id=user_id, look_id=None, title="Scanned outfit",
                             snapshot=snapshot, source_context="outfit", idempotency_key=key)
    except Exception:
        try:
            await storage.delete_object(image_key)
        except Exception:
            pass  # Account erasure also scans the owner namespace.
        raise
    return _record_to_schema(record)


@router.get(
    "/saved",
    response_model=SavedLookList,
    responses={422: {"model": dict}, 401: {"model": dict}},
)
async def list_saved_looks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    include_items: bool = Query(default=True),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> SavedLookList:
    """Paged saved-look list for the owner (createdAt desc; OW-1)."""
    use_case = ListSavedLooks(saved_looks=SavedLookRepositorySQL(db))
    items, total = use_case(user_id=user_id, page=page, page_size=page_size)
    hydrated_map: dict[UUID, list[HydratedGarmentItem]] = {}
    if include_items and items:
        hydrator = HydrateSavedLookGarments(
            wardrobe_items=WardrobeItemRepositorySQL(db),
            storage=storage,
        )
        hydrated_map = await hydrator(user_id=user_id, records=items)
    wear_map = _outfit_wear_map(db, user_id, items)
    zero_wear = SavedLookWearStats(wearCount=0, lastWornAt=None, hasRecordedWear=False)

    return SavedLookList(
        items=[
            _record_to_schema(
                item,
                items=hydrated_map.get(item.id) if include_items else None,
                wear=wear_map.get(item.id, zero_wear),
                db=db,
            )
            for item in items
        ],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get(
    "/saved/{saved_look_id}",
    response_model=SavedLook,
    responses={401: {"model": dict}, 404: {"model": dict}, 422: {"model": dict}},
)
async def get_saved_look(
    saved_look_id: UUID = Path(..., description="UUID of the saved look to retrieve"),
    include_items: bool = Query(default=True),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> SavedLook:
    """Retrieve one owned saved look (OW-1)."""
    use_case = GetSavedLook(saved_looks=SavedLookRepositorySQL(db))
    record = use_case(user_id=user_id, saved_look_id=saved_look_id)
    hydrated_items: list[HydratedGarmentItem] | None = None
    if include_items:
        hydrator = HydrateSavedLookGarments(
            wardrobe_items=WardrobeItemRepositorySQL(db),
            storage=storage,
        )
        hydrated_map = await hydrator(user_id=user_id, records=[record])
        hydrated_items = hydrated_map.get(record.id, [])
    wear_map = _outfit_wear_map(db, user_id, [record])
    response = _record_to_schema(
        record,
        items=hydrated_items,
        wear=wear_map.get(
            record.id,
            SavedLookWearStats(wearCount=0, lastWornAt=None, hasRecordedWear=False),
        ),
        db=db,
    )
    image_key = record.snapshot.get("scanImageKey")
    run_id = record.snapshot.get("scanRunId")
    if isinstance(run_id, str) and isinstance(image_key, str) and image_key in {
        f"users/{user_id}/saved-scans/{run_id}/input.{ext}" for ext in ("jpg", "png", "webp")
    }:
        try:
            response.snapshot["scanImageUrl"] = await storage.generate_presigned_get_url(key=image_key)
        except Exception:
            pass
    return response



@router.delete(
    "/saved/{saved_look_id}",
    status_code=204,
    responses={401: {"model": dict}, 404: {"model": dict}, 422: {"model": dict}},
)
async def delete_saved_look(
    saved_look_id: UUID = Path(..., description="UUID of the saved look to delete"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> None:
    """Delete one owned saved look (DEC-013).

    Owner-scoped delete. Foreign/non-existent id → 404 (OW-1, 404-not-403).
    Successful delete → 204 No Content. The row (snapshot included) is
    physically removed; learning signals are preserved.
    """
    repo = SavedLookRepositorySQL(db)
    record = repo.get_for_user(user_id=user_id, saved_look_id=saved_look_id)
    if record is None:
        raise not_found()
    image_key = record.snapshot.get("scanImageKey")
    run_id = record.snapshot.get("scanRunId")
    if isinstance(run_id, str) and isinstance(image_key, str) and image_key in {
        f"users/{user_id}/saved-scans/{run_id}/input.{ext}" for ext in ("jpg", "png", "webp")
    }:
        from app.api.errors import ApiError
        try:
            await storage.delete_object(image_key)
        except Exception:
            raise ApiError(status_code=503, code="STORAGE_UNAVAILABLE",
                           message="Could not delete the saved image. Please try again.")
    use_case = DeleteSavedLook(saved_looks=repo)
    use_case(user_id=user_id, saved_look_id=saved_look_id)
    return None


@router.get(
    "",
    response_model=LookFeed,
    responses={401: {"model": dict}, 422: {"model": dict}},
)
def get_look_feed(
    occasion: str | None = Query(
        default=None,
        description="Not supported by the current catalog; any value -> 422.",
    ),
    style: str | None = Query(
        default=None,
        description="Not supported by the current catalog; any value -> 422.",
    ),
    fit: str | None = Query(
        default=None,
        description="Not supported by the current catalog; any value -> 422.",
    ),
    cursor: str | None = Query(
        default=None,
        description="Opaque page cursor from a previous feed response.",
    ),
    limit: int = Query(default=20, ge=1, le=50, description="Items per page, max 50"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> LookFeed:
    """Serve the ranked look feed (TRX read-only, UC-31).

    Registered AFTER `/today*` and `/saved*` (route-ordering guard).
    Engine-ranked catalog order (API-27, no `sort` param); cursor page
    `{items, next_cursor, has_more}` with no `total`. Empty catalog →
    200 with `items: []`. No side effects.
    """
    settings = get_settings()
    use_case = GetLookFeed(
        knowledge=CatalogKnowledgeSource(),
        looks_repo=LookRepositorySQL(db),
        allow_dev_assets=not (settings.is_production or settings.is_staging),
    )
    items, next_cursor, has_more = use_case(
        user_id=user_id,
        occasion=occasion,
        style=style,
        fit=fit,
        cursor=cursor,
        limit=limit,
    )
    return LookFeed(
        items=[LookSummary(**item) for item in items],
        next_cursor=next_cursor,
        has_more=has_more,
    )


@router.get(
    "/for-you",
    response_model=ForYouFeed,
    responses={401: {"model": dict}, 422: {"model": dict}},
)
def get_for_you_feed(
    cursor: str | None = Query(
        default=None,
        description="Opaque page cursor from a previous for-you response.",
    ),
    limit: int = Query(default=20, ge=1, le=50, description="Items per page, max 50"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ForYouFeed:
    """Serve the personalized look feed (M12 P1, read-only).

    Registered BEFORE `/{look_id}` (route-ordering guard): the param
    route must never shadow this fixed path. Catalog-grounded reorder
    of the owner's saved-look signal (+0.03 precedent); `personalized`
    is False on cold start (honest catalog order). Cursor envelope
    `{items, next_cursor, has_more}` with no `total`, paged
    identically to `GET /v1/looks`. No side effects.
    """
    settings = get_settings()
    use_case = GetForYouFeed(
        knowledge=CatalogKnowledgeSource(),
        saved_looks=SavedLookRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        looks_repo=LookRepositorySQL(db),
        allow_dev_assets=not (settings.is_production or settings.is_staging),
    )
    items, next_cursor, has_more, personalized = use_case(
        user_id=user_id,
        cursor=cursor,
        limit=limit,
    )
    return ForYouFeed(
        items=[LookSummary(**item) for item in items],
        next_cursor=next_cursor,
        has_more=has_more,
        personalized=personalized,
    )


@router.get(
    "/{look_id}",
    response_model=LookDetail,
    response_model_exclude_none=True,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_look_detail(
    look_id: str = Path(..., description="Stable catalog look code (PR-3)"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> LookDetail:
    """Serve one catalog look (endpoint #44).

    Registered last (route-ordering guard): the `/{look_id}` param route
    must never shadow `/today*` or `/saved*`. Unknown code → 404.
    Read-only.
    """
    settings = get_settings()
    use_case = GetLookDetail(
        knowledge=CatalogKnowledgeSource(),
        looks_repo=LookRepositorySQL(db),
        allow_dev_assets=not (settings.is_production or settings.is_staging),
    )
    record = use_case(user_id=user_id, look_id=look_id)
    if record is None:
        raise not_found()
    return LookDetail(**record)
