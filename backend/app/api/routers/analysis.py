"""Analysis API router — endpoints #37/#39/#40/#43/#44.

Mounts the hairstyle analysis surface per `HAIRSTYLE_RECOMMENDATION_API.md`:
- `POST /v1/analysis/hairstyle` (async, accepts image or profile-only pass) → 202 {run_id}
- `POST /v1/analysis/outfit` (async, image-based pass, S-1) → 202 {run_id}
- `GET  /v1/analysis/runs/{run_id}` (owner-only, 404-not-403) → bare `AnalysisRun`
- `GET  /v1/analysis/runs` → paged summaries (no `result`)
"""

from __future__ import annotations

import hashlib
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Body, Depends, File, Header, Path, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id, get_storage_adapter
from app.api.errors import ApiError, not_found, validation
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers.aesthetic_guidance import router as aesthetic_guidance_router
from app.api.routers.color_guidance import router as color_guidance_router
from app.api.routers.garment_guidance import router as garment_guidance_router
from app.api.routers.grooming_guidance import router as grooming_guidance_router
from app.api.routers.occasion_guidance import router as occasion_guidance_router
from app.api.routers.outfit_guidance import router as outfit_guidance_router
from app.api.routers.scan_stylist import router as scan_stylist_router
from app.api.routers.wardrobe import _to_wire as wardrobe_item_to_wire
from app.api.schemas.analysis import (
    AnalysisRun,
    AnalysisRunList,
    AnalysisRunSummary,
    AsyncAccepted,
    CleanupExtractionAssetsResponse,
    CreateGroomingRunRequest,
    EphemeralGroomingProfile,
    SavedExtractedWardrobeItem,
    SaveExtractedGarmentFailure,
    SaveExtractedGarmentsRequest,
    SaveExtractedGarmentsResponse,
)
from app.application.analysis import (
    CreateBodyAppearanceRun,
    CreateGarmentRun,
    CreateGroomingRun,
    CreateHairstyleImageRun,
    CreateHairstyleRun,
    CreateOutfitRun,
    EphemeralGarmentAnalysis,
    EphemeralGroomingAnalysis,
    EphemeralHairstyleAnalysis,
    EphemeralOutfitAnalysis,
    GetAnalysisRun,
    ListAnalysisRuns,
)
from app.application.appearance_references import get_customer_appearance_reference_for_recommendation
from app.data.ffo.approval_receipts import ReceiptBundleResult
from app.application.garment_extraction import (
    CleanupExtractionAssets,
    MAX_CROP_BYTES,
    SaveExtractedGarments,
)
from app.ai.vision_appearance_adapter import OllamaVisionAppearanceAdapter
from app.ai.vision_garment_adapter import OllamaVisionGarmentAdapter
from app.domain.facial_profile import project_facial_result
from app.domain.ports.appearance_analysis import AppearanceAnalysisPort
from app.ai.appearance_adapter import DevelopmentAppearanceAnalysisAdapter
from app.domain.ports.repositories import AnalysisRunRecord, LearningSignalRepository
from app.domain.ports.storage import (
    ObjectStoragePort,
    StorageError,
    StorageNotFoundError,
    validate_scoped_object_key,
)
from app.infrastructure.db.repositories import (
    ActivityDayRepositorySQL,
    AnalysisRunRepositorySQL,
    UserStateRepositorySQL,
    SavedLookRepositorySQL,
    LearningSignalRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

router = APIRouter(prefix="/v1/analysis", tags=["analysis"])
router.include_router(grooming_guidance_router)
router.include_router(color_guidance_router)
router.include_router(garment_guidance_router)
router.include_router(outfit_guidance_router)
router.include_router(scan_stylist_router)


def get_hairstyle_conditional_bundle() -> ReceiptBundleResult | None:
    """No production FFO trust configuration is installed."""
    return None


def get_hairstyle_conditional_documents() -> list[dict] | None:
    """Use the authoritative FFO corpus unless an isolated test supplies a snapshot."""
    return None
from app.api.routers.guest_outfit_jobs import router as guest_outfit_jobs_router
router.include_router(guest_outfit_jobs_router)
router.include_router(aesthetic_guidance_router)
router.include_router(occasion_guidance_router)


@router.delete('/runs/{run_id}/assessment')
def remove_appearance_assessment(
    run_id: UUID, expected_version: int = Query(ge=0),
    user_id: UUID = Depends(get_current_user_id), db: Session = Depends(get_db),
) -> dict:
    from app.infrastructure.db.assessment_removal import remove_assessment
    return remove_assessment(db, user_id, run_id, expected_version)


def _run_record_to_schema(record: AnalysisRunRecord) -> AnalysisRun:
    return AnalysisRun(
        run_id=record.id,
        run_type=record.run_type,
        status=record.status,
        created_at=record.created_at,
        completed_at=record.completed_at,
        engine_version=record.engine_version,
        knowledge_version=record.knowledge_version,
        input_media=record.input_media,
        result=project_facial_result(record.result),
        error=record.error,
    )


def _run_summary_to_schema(record) -> AnalysisRunSummary:
    return AnalysisRunSummary(
        run_id=record.id,
        run_type=record.run_type,
        status=record.status,
        created_at=record.created_at,
        completed_at=record.completed_at,
        engine_version=record.engine_version,
        knowledge_version=getattr(record, "knowledge_version", None),
        input_media=record.input_media,
    )


@router.post(
    "/hairstyle",
    response_model=AsyncAccepted,
    status_code=202,
    responses={422: {"model": dict}, 401: {"model": dict}, 409: {"model": dict}},
)
def create_hairstyle_run(
    image: UploadFile | None = File(default=None),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AsyncAccepted:
    """Submit a hairstyle analysis (image-based or profile-only pass). Returns `run_id`.

    Profile-only pass uses the authenticated user's stored `style_profile`
    (resolved by `user_id`); no face-profile reference exists (Phase 28).
    """
    if image is not None:
        from app.domain.appearance_collection import require_persistent_appearance_collection
        require_persistent_appearance_collection()
        if image.content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise validation(
                [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
            )
        if image.size is not None and image.size > 20 * 1024 * 1024:
            raise validation(
                [{"field": "image", "error": f"image too large ({image.size} bytes), max 20 MB"}]
            )
        # STEP 10.5: production wiring. The image branch runs the
        # hairstyle-typed `CreateHairstyleImageRun` with the production
        # `OllamaVisionAppearanceAdapter` (settings-driven, never the
        # development/hash adapter). Analyzer failures surface as honest
        # terminal `failed` runs via the use case — no fallback, no
        # fabrication. Adapter construction is inline, matching the
        # established outfit-branch seam (no new DI framework).
        use_case = CreateHairstyleImageRun(
            runs=AnalysisRunRepositorySQL(db),
            knowledge=CatalogKnowledgeSource(),
            appearance_port=OllamaVisionAppearanceAdapter(),
            user_state=UserStateRepositorySQL(db),
            learning_signal=LearningSignalRepositorySQL(db),
            activity_days=ActivityDayRepositorySQL(db),
        )
        run_id = use_case(user_id=user_id, image=image, idempotency_key=idempotency_key)
        return AsyncAccepted(run_id=run_id)
    use_case = CreateHairstyleRun(
        runs=AnalysisRunRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        knowledge=CatalogKnowledgeSource(),
        saved_looks=SavedLookRepositorySQL(db),
    )
    run_id = use_case(user_id=user_id, idempotency_key=idempotency_key)
    return AsyncAccepted(run_id=run_id)


@router.get("/runs/{run_id}/scan-image")
async def get_scan_image(
    run_id: UUID, user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db), storage: ObjectStoragePort = Depends(get_storage_adapter),
):
    from app.api.errors import not_found
    from app.domain.ports.storage import StorageNotFoundError
    import re
    run = AnalysisRunRepositorySQL(db).get_for_user(user_id=user_id, run_id=run_id)
    media = run.input_media if run and run.run_type == "outfit" else None
    key = (media or {}).get("key")
    if (not media or not media.get("storedPrivate") or not isinstance(key, str)
        or not re.fullmatch(rf"users/{user_id}/scans/[0-9a-f-]{{36}}/input\.(jpg|png|webp)", key)):
        raise not_found()
    try:
        content = await storage.read_object(key, max_bytes=20 * 1024 * 1024)
    except StorageNotFoundError:
        raise not_found()
    except Exception:
        raise ApiError(status_code=503, code="SERVICE_UNAVAILABLE", message="Scan image unavailable.")
    return Response(content, media_type=media["mediaType"], headers={"Cache-Control": "private, no-store"})


@router.delete("/runs/{run_id}/scan", status_code=204)
async def delete_outfit_scan(
    run_id: UUID, user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db), storage: ObjectStoragePort = Depends(get_storage_adapter),
):
    """Remove an owned scan and its private original. Saved looks remain independent."""
    from sqlalchemy import select
    from app.infrastructure.db.models import AnalysisRuns
    from app.api.errors import not_found
    row = db.execute(
        select(AnalysisRuns).where(
            AnalysisRuns.id == run_id, AnalysisRuns.user_id == user_id
        ).with_for_update()
    ).scalar_one_or_none()
    if row is None or row.run_type != "outfit" or not (row.input_media or {}).get("storedPrivate"):
        raise not_found()
    key = row.input_media.get("key")
    import re
    if not isinstance(key, str) or not re.fullmatch(
        rf"users/{user_id}/scans/[0-9a-f-]{{36}}/input\.(jpg|png|webp)", key
    ):
        raise not_found()
    try:
        await storage.delete_object(key)
    except Exception:
        raise ApiError(status_code=503, code="SERVICE_UNAVAILABLE", message="Could not remove the scan image. Please retry.")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


@router.get(
    "/runs/{run_id}",
    response_model=AnalysisRun,
    responses={404: {"model": dict}, 422: {"model": dict}, 401: {"model": dict}},
)
def get_analysis_run(
    run_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AnalysisRun:
    """Read one run (owner-only; foreign/missing run → 404, OW-1)."""
    use_case = GetAnalysisRun(runs=AnalysisRunRepositorySQL(db))
    record = use_case(user_id=user_id, run_id=run_id)
    response = _run_record_to_schema(record)
    result = response.result
    recommendations = result.get("recommendations") if result else None
    if record.run_type in ("hairstyle", "grooming") and isinstance(recommendations, dict):
        items = [recommendations.get("top"), *recommendations.get("alternatives", ())]
        for item in items:
            if not isinstance(item, dict):
                continue
            reference = get_customer_appearance_reference_for_recommendation(
                db, str(item.get("id") or "")
            )
            if reference is not None:
                item["appearance_reference"] = reference
    return response


@router.get(
    "/runs",
    response_model=AnalysisRunList,
    responses={422: {"model": dict}, 401: {"model": dict}},
)
def list_analysis_runs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AnalysisRunList:
    """Paged run-history summaries (no `result`, PR-5)."""
    use_case = ListAnalysisRuns(runs=AnalysisRunRepositorySQL(db))
    items, total = use_case(user_id=user_id, page=page, page_size=page_size)
    return AnalysisRunList(
        items=[_run_summary_to_schema(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.post(
    "/grooming",
    response_model=AsyncAccepted,
    status_code=202,
    responses={422: {"model": dict}, 401: {"model": dict}, 409: {"model": dict}},
)
def create_grooming_run(
    payload: Optional[CreateGroomingRunRequest] = Body(default=None),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AsyncAccepted:
    """Submit a grooming analysis (profile-only pass). Returns `run_id`.

    Uses the authenticated user's stored `style_profile` (resolved by
    `user_id`) or user-entered manual grooming preferences from `payload`.
    """
    use_case = CreateGroomingRun(
        runs=AnalysisRunRepositorySQL(db),
        user_state=UserStateRepositorySQL(db),
        knowledge=CatalogKnowledgeSource(),
        saved_looks=SavedLookRepositorySQL(db),
    )
    run_id = use_case(
        user_id=user_id,
        idempotency_key=idempotency_key,
        manual_inputs=payload,
    )
    return AsyncAccepted(run_id=run_id)


@router.post("/body-appearance", response_model=AsyncAccepted, status_code=202)
def create_body_appearance_run(
    image: UploadFile = File(...),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> AsyncAccepted:
    from app.domain.appearance_collection import require_persistent_appearance_collection
    require_persistent_appearance_collection()
    adapter = OllamaVisionAppearanceAdapter()
    run_id = CreateBodyAppearanceRun(
        runs=AnalysisRunRepositorySQL(db),
        analyze_body=adapter.analyze_body,
        adapter_id=adapter.adapter_id,
    )(user_id=user_id, image=image, idempotency_key=idempotency_key)
    return AsyncAccepted(run_id=run_id)


@router.post(
    "/outfit",
    response_model=AsyncAccepted,
    status_code=202,
    responses={
        401: {"model": dict},
        409: {"model": dict},
        413: {"model": dict},
        422: {"model": dict},
        503: {"model": dict},
    },
)
async def create_outfit_run(
    background: BackgroundTasks,
    image: UploadFile = File(...),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> AsyncAccepted:
    """Create an owned job before running the existing analysis engine."""
    from sqlalchemy.exc import IntegrityError
    from app.api.errors import conflict
    from app.application.image_validation import validate_and_normalize_upload
    from app.application.media import build_media_ref
    from app.domain.services.analysis_rules import knowledge_provenance
    from app.infrastructure.db.scan_jobs import process_scan

    content, _ = validate_and_normalize_upload(image)
    runs = AnalysisRunRepositorySQL(db)
    existing = runs.get_by_idempotency(user_id=user_id, idempotency_key=idempotency_key) if idempotency_key else None
    if existing:
        if (existing.run_type != "outfit" or not existing.input_media or
            existing.input_media.get("contentHash") != hashlib.sha256(content).hexdigest()):
            raise conflict("duplicate")
        if existing.status == "pending":
            background.add_task(process_scan, existing.id, user_id, content, image.content_type, existing.input_media)
        return AsyncAccepted(run_id=existing.id)

    media = build_media_ref(user_id=user_id, content_type=image.content_type, content=content,
                            analyzer=OllamaVisionAppearanceAdapter.adapter_id)
    media["storedPrivate"] = True
    try:
        await storage.put_object(media["key"], content, content_type=image.content_type)
    except Exception:
        raise ApiError(status_code=503, code="SERVICE_UNAVAILABLE", message="Could not store the scan. Please retry.")
    try:
        run_id = runs.create(user_id=user_id, run_type="outfit", engine_version="vision-v1",
                             input_media=media, knowledge_version=knowledge_provenance(),
                             idempotency_key=idempotency_key)
    except IntegrityError:
        db.rollback()
        await storage.delete_object(media["key"])
        existing = runs.get_by_idempotency(user_id=user_id, idempotency_key=idempotency_key) if idempotency_key else None
        if not existing or existing.run_type != "outfit" or not existing.input_media or existing.input_media.get("contentHash") != media["contentHash"]:
            raise conflict("duplicate")
        run_id, media = existing.id, existing.input_media
    except Exception:
        await storage.delete_object(media["key"])
        raise
    background.add_task(process_scan, run_id, user_id, content, image.content_type, media)
    return AsyncAccepted(run_id=run_id)


@router.post(
    "/garment",
    response_model=AsyncAccepted,
    status_code=202,
    responses={
        401: {"model": dict},
        409: {"model": dict},
        413: {"model": dict},
        422: {"model": dict},
        503: {"model": dict},
    },
)
async def create_garment_run(
    image: UploadFile = File(...),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> AsyncAccepted:
    """Submit a garment analysis for a wardrobe photo (M11 / P5.1, image-based).

    Returns `run_id`; poll `GET /v1/analysis/runs/{run_id}`. A completed
    run's `result` carries extracted garment candidates with bounding-box
    crops stored privately under the owner's namespace (never auto-saved to
    the Digital Wardrobe).
    """
    if image.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise validation(
            [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
        )
    if image.size is not None and image.size > 20 * 1024 * 1024:
        raise validation(
            [{"field": "image", "error": f"image too large ({image.size} bytes), max 20 MB"}]
        )
    use_case = CreateGarmentRun(
        runs=AnalysisRunRepositorySQL(db),
        garment_port=OllamaVisionGarmentAdapter(),
        storage=storage,
    )
    run_id = await use_case.run_async(
        user_id=user_id, image=image, idempotency_key=idempotency_key
    )
    return AsyncAccepted(run_id=run_id)


@router.get(
    "/runs/{run_id}/candidates/{candidate_id}/image",
    responses={
        401: {"model": dict},
        404: {"model": dict},
        503: {"model": dict},
    },
)
async def get_garment_candidate_crop_image(
    run_id: UUID,
    candidate_id: str = Path(..., min_length=1, max_length=64),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> Response:
    """Serve an authenticated owner-scoped private garment crop image."""
    record = GetAnalysisRun(runs=AnalysisRunRepositorySQL(db))(
        user_id=user_id, run_id=run_id
    )
    if record.run_type != "garment" or not isinstance(record.result, dict):
        raise not_found()

    crop_key: str | None = None
    for cand in record.result.get("candidates") or []:
        if isinstance(cand, dict) and str(cand.get("id")) == candidate_id:
            raw_key = cand.get("crop_key")
            if isinstance(raw_key, str) and raw_key:
                crop_key = raw_key
            break

    if crop_key is None:
        raise not_found()

    validate_scoped_object_key(crop_key, user_id=str(user_id))
    try:
        data = await storage.read_object(crop_key, max_bytes=MAX_CROP_BYTES)
    except StorageNotFoundError:
        raise not_found()
    except StorageError as exc:
        raise ApiError(
            status_code=503,
            code="STORAGE_ERROR",
            message=f"Could not read candidate crop image: {exc.message}",
        ) from exc

    return Response(
        content=data,
        media_type="image/webp",
        headers={
            "Cache-Control": "private, no-store",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/garment/runs/{run_id}/save",
    response_model=SaveExtractedGarmentsResponse,
    status_code=200,
    responses={
        401: {"model": dict},
        404: {"model": dict},
        409: {"model": dict},
        422: {"model": dict},
        503: {"model": dict},
    },
)
async def save_extracted_garments(
    run_id: UUID,
    request: SaveExtractedGarmentsRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> SaveExtractedGarmentsResponse:
    """Explicitly confirm and save selected extracted garment candidates to Digital Wardrobe."""
    use_case = SaveExtractedGarments(
        runs=AnalysisRunRepositorySQL(db),
        wardrobe=WardrobeItemRepositorySQL(db),
        storage=storage,
        signals=LearningSignalRepositorySQL(db),
        db=db,
    )
    outcome = await use_case.execute(
        user_id=user_id,
        run_id=run_id,
        items=[item.model_dump() for item in request.items],
        idempotency_key=idempotency_key,
    )
    saved_wire: list[SavedExtractedWardrobeItem] = []
    for entry in outcome["saved_entries"]:
        base_item = await wardrobe_item_to_wire(entry["record"], storage=storage)
        saved_wire.append(
            SavedExtractedWardrobeItem(
                **base_item.model_dump(),
                candidateId=entry["candidate_id"],
                extractionConfidence=entry["extraction_confidence"],
            )
        )
    failed_wire = [
        SaveExtractedGarmentFailure(**f) for f in outcome["failed_items"]
    ]
    return SaveExtractedGarmentsResponse(
        runId=run_id,
        savedItems=saved_wire,
        failedItems=failed_wire,
        cleanedUpAssets=bool(outcome["cleaned_up_assets"]),
    )


@router.delete(
    "/garment/runs/{run_id}/assets",
    response_model=CleanupExtractionAssetsResponse,
    status_code=200,
    responses={
        401: {"model": dict},
        404: {"model": dict},
        422: {"model": dict},
    },
)
async def cleanup_garment_extraction_assets(
    run_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
) -> CleanupExtractionAssetsResponse:
    """Owner-scoped immediate cleanup of temporary extraction crops for a garment run."""
    use_case = CleanupExtractionAssets(
        runs=AnalysisRunRepositorySQL(db),
        storage=storage,
        db=db,
    )
    res = await use_case.execute(user_id=user_id, run_id=run_id)
    return CleanupExtractionAssetsResponse(**res)


@router.post(
    "/hairstyle/ephemeral",
    response_model=dict,
    status_code=200,
    responses={422: {"model": dict}, 429: {"model": dict}, 503: {"model": dict}},
)
def create_hairstyle_ephemeral(
    image: UploadFile = File(...),
    _: None = Depends(ephemeral_rate_limit),
    conditional_bundle: ReceiptBundleResult | None = Depends(get_hairstyle_conditional_bundle),
    conditional_documents: list[dict] | None = Depends(get_hairstyle_conditional_documents),
) -> dict:
    """Synchronous stateless guest hairstyle analysis (D-01 STEP 1, image pass).

    Unauthenticated: no ``get_current_user_id``, no ``user_id`` accepted,
    no tokens minted. Returns the engine snapshot verbatim (same shape as
    the authenticated run ``result``) with a transient ``sourceRunId``
    correlation id that is NOT an ``analysis_runs.id``. Writes zero
    database rows (no runs, no ``user_state``, no signals). Image guards
    match the async pass; analyzer failures stay honest (422 reason /
    503). Rate-limited per IP (``ephemeral:`` scope).
    """
    if image.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise validation(
            [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
        )
    if image.size is not None and image.size > 20 * 1024 * 1024:
        raise validation(
            [{"field": "image", "error": f"image too large ({image.size} bytes), max 20 MB"}]
        )
    use_case = EphemeralHairstyleAnalysis(
        knowledge=CatalogKnowledgeSource(),
        appearance_port=OllamaVisionAppearanceAdapter(),
        conditional_bundle=conditional_bundle,
        conditional_documents=conditional_documents,
    )
    return use_case(image=image)


@router.post(
    "/outfit/ephemeral",
    response_model=dict,
    status_code=200,
    responses={422: {"model": dict}, 429: {"model": dict}, 503: {"model": dict}},
)
def create_outfit_ephemeral(
    image: UploadFile = File(...),
    _: None = Depends(ephemeral_rate_limit),
) -> dict:
    """Synchronous stateless guest outfit/appearance analysis (D-01 STEP 1).

    Same contract as the hairstyle ephemeral endpoint: unauthenticated,
    request-image only (no wardrobe is read — guests own none
    server-side), engine snapshot returned verbatim, zero database rows.
    """
    if image.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise validation(
            [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
        )
    if image.size is not None and image.size > 20 * 1024 * 1024:
        raise validation(
            [{"field": "image", "error": f"image too large ({image.size} bytes), max 20 MB"}]
        )
    use_case = EphemeralOutfitAnalysis(
        knowledge=CatalogKnowledgeSource(),
        appearance_port=OllamaVisionAppearanceAdapter(),
        garment_port=OllamaVisionGarmentAdapter(),
    )
    return use_case(image=image)


@router.post(
    "/grooming/ephemeral",
    response_model=dict,
    status_code=200,
    responses={422: {"model": dict}, 429: {"model": dict}, 503: {"model": dict}},
)
def create_grooming_ephemeral(
    profile: EphemeralGroomingProfile,
    _: None = Depends(ephemeral_rate_limit),
) -> dict:
    """Synchronous stateless guest grooming analysis (D-01 STEP 1).

    The grounding profile is request-supplied (guests own no stored
    profile; the server never looks up a user). Returns the grooming
    snapshot verbatim, zero database rows.
    """
    use_case = EphemeralGroomingAnalysis(
        knowledge=CatalogKnowledgeSource(),
    )
    return use_case(
        face_shape=profile.face_shape,
        skin_tone=profile.skin_tone,
        body_type=profile.body_type,
        style_type=profile.style_type,
        beard_style=profile.beard_style,
    )


@router.post(
    "/garment/ephemeral",
    response_model=dict,
    status_code=200,
    responses={422: {"model": dict}, 429: {"model": dict}, 503: {"model": dict}},
)
def create_garment_ephemeral(
    image: UploadFile = File(...),
    _: None = Depends(ephemeral_rate_limit),
) -> dict:
    """Synchronous stateless guest garment observation (D-01 STEP 1, M11 shape).

    Observation snapshot returned verbatim (nullable attributes stay
    null — the user confirms values before any wardrobe save), zero
    database rows. The async pass already persists nothing but the run
    row; this drops exactly that.
    """
    if image.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise validation(
            [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
        )
    if image.size is not None and image.size > 20 * 1024 * 1024:
        raise validation(
            [{"field": "image", "error": f"image too large ({image.size} bytes), max 20 MB"}]
        )
    use_case = EphemeralGarmentAnalysis(
        garment_port=OllamaVisionGarmentAdapter(),
    )
    return use_case(image=image)

