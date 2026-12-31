"""Fansivibe backend AI service.

Runs the "own AI" assistant engine. The Flutter app never talks to an AI
provider directly — it calls this service, which returns typed structured
replies. See `backend/README.md`.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
import inspect
import logging
from pathlib import Path
import uuid
from typing import List, Optional
from uuid import UUID

from fastapi import Depends, FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai import engine
from app.ai.ollama_probe import OllamaProbe
from app.api import errors
from app.api.deps import (
    get_current_user_id,
    get_ollama_probe,
    get_weather_provider,
)
from app.api.errors import ApiError, database_failure
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import (
    admin_catalogue,
    analysis,
    assistant,
    auth,
    discovery,
    events,
    feedback,
    knowledge,
    learning,
    looks,
    media,
    outfits,
    production_visual_catalogue,
    published_catalogue,
    reasoning,
    style_progress,
    trend_analysis,
    trending,
    tryon,
    users,
    visual_catalogue,
    wardrobe,
)
from app.application.outfits import GenerateOutfit
from app.config.image import configure_pillow_limits
from app.config.settings import get_settings, validate_production_startup
from app.domain.ports.repositories import (
    SavedLookRepository,
    UserProfileRecord,
    WardrobeItemRepository,
)
from app.domain.services.analysis_rules import resolve_preferred_item_ids
from app.domain.style_preferences import ExplicitStylePreferences
from app.domain.owner_context import OwnerContext
from app.domain.learning_controls import LearningControls
from app.domain.privacy_controls import PrivacyControls, recommendation_profile
from app.domain.value_objects import WeatherContext
from app.infrastructure.db.repositories import (
    SavedLookRepositorySQL,
    UserEventRepositorySQL,
    UserStateRepositorySQL,
    WardrobeItemRepositorySQL,
)
from app.infrastructure.db.session import get_db
from app.models.schemas import (
    AssistantReply,
    AssistantRequest,
    FaceData,
    ProfilePreferences,
    UserContext,
    WardrobeItem,
)

logger = logging.getLogger("fansivibe.main")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: validate configuration, recover interrupted jobs."""
    configure_pillow_limits()
    current_settings = get_settings()
    validate_production_startup(current_settings)

    # Recover interrupted try-on jobs on startup to ensure durability invariants
    try:
        from app.application.tryon import get_worker_id, recover_interrupted_jobs
        from app.infrastructure.db.repositories import TryOnJobRepositorySQL
        from app.infrastructure.db.session import SessionLocal

        with SessionLocal() as db_session:
            job_sql_repo = TryOnJobRepositorySQL(db_session)
            recovered_count = recover_interrupted_jobs(
                job_sql_repo, worker_id=get_worker_id()
            )
            if recovered_count > 0:
                logger.info(
                    "Recovered %d interrupted try-on jobs on startup.",
                    recovered_count,
                )
    except Exception as exc:
        logger.warning(
            "Try-on startup recovery failed [event=tryon_startup_recovery_failed, err=%s]",
            type(exc).__name__,
        )

    # Resume interrupted outfit scans from their private originals. Recovery
    # runs off the event loop and uses per-run PostgreSQL advisory locks.
    import asyncio
    from app.api.deps import get_storage_adapter
    from app.infrastructure.db.scan_jobs import recover_pending_scans

    scan_recovery = None
    try:
        storage = app.dependency_overrides.get(get_storage_adapter, get_storage_adapter)()
        scan_recovery = asyncio.create_task(asyncio.to_thread(recover_pending_scans, storage))
        scan_recovery.add_done_callback(
            lambda task: task.exception() if not task.cancelled() else None
        )
    except Exception:
        logger.warning("Scan recovery could not be started.")

    guest_scan_recovery = None
    try:
        from app.infrastructure.db.guest_outfit_jobs import recover_pending_guest_outfits
        guest_scan_recovery = asyncio.create_task(
            asyncio.to_thread(recover_pending_guest_outfits)
        )
        guest_scan_recovery.add_done_callback(
            lambda task: task.exception() if not task.cancelled() else None
        )
    except Exception:
        logger.warning("Guest scan recovery could not be started.")

    async def prune_guest_scans_periodically():
        from app.infrastructure.db.guest_outfit_jobs import prune_expired
        from app.infrastructure.db.session import SessionLocal
        while True:
            await asyncio.sleep(900)
            def prune_once():
                with SessionLocal() as db_session:
                    prune_expired(db_session)
            try:
                await asyncio.to_thread(prune_once)
            except Exception:
                logger.warning("Expired guest scan cleanup failed.")

    guest_scan_cleanup = asyncio.create_task(prune_guest_scans_periodically())

    if not current_settings.disable_reasoning:
        try:
            probe_provider = app.dependency_overrides.get(
                get_ollama_probe, OllamaProbe
            )
            probe = probe_provider()
            status = probe.check_availability(timeout_s=2.0)
            if status.available and status.model_present:
                logger.info(
                    "Ollama model '%s' available.",
                    status.model_name,
                )
            else:
                logger.warning(
                    "Ollama probe on startup: %s",
                    status.error or f"Model '{status.model_name}' missing",
                )
        except Exception as exc:
            logger.warning("Ollama startup probe failed: %s", exc)

    yield
    guest_scan_cleanup.cancel()
    if scan_recovery is not None and not scan_recovery.done():
        scan_recovery.cancel()
    if guest_scan_recovery is not None and not guest_scan_recovery.done():
        guest_scan_recovery.cancel()



configure_pillow_limits()

app = FastAPI(
    title="Fansivibe AI",
    version="0.1.0",
    docs_url="/docs" if settings.is_docs_enabled else None,
    redoc_url="/redoc" if settings.is_docs_enabled else None,
    openapi_url="/openapi.json" if settings.is_docs_enabled else None,
    lifespan=lifespan,
)


@app.middleware("http")
async def security_and_correlation_headers(request: Request, call_next):
    """Add correlation ID, security headers, and record operational telemetry."""
    import time
    from app.telemetry.metrics import get_metrics_collector

    req_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    request.state.request_id = req_id
    t0 = time.monotonic()

    response = await call_next(request)
    duration_s = time.monotonic() - t0

    response.headers["X-Request-Id"] = req_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'"
    )

    if request.url.path.startswith(("/v1/auth", "/v1/users", "/v1/media", "/v1/tryon")):
        response.headers.setdefault("Cache-Control", "private, no-store")
        response.headers.setdefault("Pragma", "no-cache")

    current_settings = get_settings()
    if current_settings.is_production:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )

    # Operational metrics (Objective 4)
    get_metrics_collector().record_http_request(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_s=duration_s,
    )

    return response


_CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
_CORS_ALLOW_HEADERS = [
    "Authorization",
    "Content-Type",
    "Idempotency-Key",
    "X-Guest-Scan-Token",
    "X-Request-Id",
    "Accept",
    "Origin",
]

_cors_allow_origins = list(settings.cors_origins)
_cors_allow_origin_regex = settings.effective_cors_origin_regex
if _cors_allow_origins or _cors_allow_origin_regex:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_allow_origins,
        allow_origin_regex=_cors_allow_origin_regex,
        # Bearer-token auth needs no cookies; credentials stay False unless
        # explicitly enabled with non-wildcard origins (see settings).
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=_CORS_ALLOW_METHODS,
        allow_headers=_CORS_ALLOW_HEADERS,
    )

errors.register_error_handlers(app)
app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(assistant.router)
app.include_router(discovery.router)
app.include_router(events.router)
app.include_router(feedback.router)
app.include_router(knowledge.router)
app.include_router(learning.router)
app.include_router(style_progress.router)
app.include_router(looks.router)
app.include_router(media.router)
app.include_router(outfits.router)
app.include_router(production_visual_catalogue.router)
app.include_router(admin_catalogue.router)
app.include_router(published_catalogue.router)
app.include_router(reasoning.router)
app.include_router(trend_analysis.router)
app.include_router(trending.router)
app.include_router(tryon.router)
app.include_router(users.router)
app.include_router(wardrobe.router)
if settings.environment.strip().lower() == "development":
    app.include_router(visual_catalogue.router)

# Mount static asset directory for development fixtures and media assets
_static_dir = Path(__file__).resolve().parent / "static"
if _static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


@app.get("/health")
def health() -> dict:
    """Liveness probe: verifies process responsiveness."""
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    """Prometheus-compatible operational metrics endpoint (Objective 4)."""
    from fastapi.responses import Response
    from app.telemetry.metrics import get_metrics_collector

    content = get_metrics_collector().format_prometheus()
    return Response(
        content=content,
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


_corpus_ready_cached: bool | None = None


def _check_corpus() -> bool:
    global _corpus_ready_cached
    if _corpus_ready_cached is not None:
        return _corpus_ready_cached
    try:
        from app.data.ffo import corpus

        docs = corpus.load_documents()
        corpus.build_index(docs)
        _corpus_ready_cached = bool(corpus.content_digest(docs))
    except Exception:
        _corpus_ready_cached = False
    return _corpus_ready_cached


@app.get("/ready")
@app.get("/health/ready")
def ready(
    detailed: bool = False,
    db: Session = Depends(get_db),
    probe: OllamaProbe = Depends(get_ollama_probe),
) -> dict:
    """Readiness probe: validates dependencies before routing traffic.

    When `detailed=False` (default): returns truthful DB readiness
    `{"status": "ready", "database": "connected"}` or 503 `{"status": "not_ready", "database": "disconnected"}`.

    When `detailed=True`: reports structured checks across Database, FFO Corpus,
    and Ollama Reasoning subsystem.
    """
    from app.telemetry.metrics import get_metrics_collector
    collector = get_metrics_collector()

    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    if not detailed:
        collector.set_readiness_status(db_ok)
        if db_ok:
            return {"status": "ready", "database": "connected"}
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "disconnected"},
        )

    current_settings = get_settings()
    corpus_ok = _check_corpus()

    if current_settings.disable_reasoning:
        ai_ok = True
        reasoning_status = "disabled"
    else:
        ai_status = probe.check_availability(timeout_s=1.5)
        ai_ok = ai_status.available and ai_status.model_present
        reasoning_status = (
            "ok"
            if ai_ok
            else ("unavailable" if not ai_status.available else "model_missing")
        )

    all_ready = db_ok and corpus_ok
    status_str = (
        "ready"
        if (all_ready and ai_ok)
        else ("ready_degraded" if all_ready else "not_ready")
    )
    status_code = 200 if all_ready else 503

    collector.set_readiness_status(status_code == 200)
    collector.set_ollama_availability(ai_ok if not current_settings.disable_reasoning else True)

    payload = {
        "status": status_str,
        "database": "connected" if db_ok else "disconnected",
        "checks": {
            "database": "ok" if db_ok else "disconnected",
            "ffo_corpus": "ok" if corpus_ok else "error",
            "reasoning": reasoning_status,
            "reasoning_model": probe.model,
        },
    }
    return JSONResponse(status_code=status_code, content=payload)


def _resolve_assistant_face(
    record: Optional[UserProfileRecord],
    client_face: Optional[FaceData],
) -> Optional[FaceData]:
    """Resolve authoritative face data.

    Server `style_profile` is authoritative for authenticated users.
    Missing physical attributes may use the existing transient client fallback.
    The archetype preference comes from the authenticated profile.
    Never persists, never writes, never throws.
    """
    style = (
        record.style_profile
        if record is not None and isinstance(record.style_profile, dict)
        else {}
    )
    server_face = style.get("face_shape")
    server_skin = style.get("skin_tone")
    server_body = style.get("body_type")
    server_hair_type = style.get("hair_type")
    server_hair_density = style.get("hair_density")
    server_style = style.get("style_type")

    def _pick(key: str, client_value: Optional[str]) -> Optional[str]:
        if key in style:
            raw = style.get(key)
            cleaned = str(raw).strip() if raw is not None else ""
            return cleaned or None
        return client_value

    face_shape = _pick("face_shape", client_face.faceShape if client_face else None)
    skin_tone = _pick("skin_tone", client_face.skinTone if client_face else None)
    body_type = _pick("body_type", client_face.bodyType if client_face else None)
    hair_type = _pick("hair_type", client_face.hairType if client_face else None)
    hair_density = _pick(
        "hair_density", client_face.hairDensity if client_face else None
    )
    style_type = server_style.strip() if isinstance(server_style, str) else None

    if not any((face_shape, skin_tone, body_type, hair_type, hair_density, style_type)):
        return None

    return FaceData(
        faceShape=face_shape or None,
        skinTone=skin_tone or None,
        bodyType=body_type or None,
        hairType=hair_type or None,
        hairDensity=hair_density or None,
        styleType=style_type or None,
    )


def _resolve_assistant_profile_preferences(
    record: Optional[UserProfileRecord], owner_context: OwnerContext | None = None,
) -> Optional[ProfilePreferences]:
    prefs = (
        record.preferences
        if record is not None and isinstance(record.preferences, dict)
        else {}
    )
    explicit = ExplicitStylePreferences.from_preferences(prefs)
    item_exclusions = prefs.get("recommendation_exclusions", {})
    item_exclusions = item_exclusions if isinstance(item_exclusions, dict) else {}

    def wire(values: tuple[str, ...] | None) -> Optional[List[str]]:
        return list(values) if values is not None else None

    resolved = ProfilePreferences(
        appearanceGoals=prefs.get("appearance_goals"),
        dislikes=prefs.get("dislikes"),
        maintenancePreference=prefs.get("maintenance_preference"),
        maxBudget=(owner_context or OwnerContext.from_preferences(prefs)).max_budget,
        preferredAesthetics=wire(explicit.preferred_aesthetics),
        dislikedAesthetics=wire(explicit.disliked_aesthetics),
        preferredColors=wire(explicit.preferred_colors),
        dislikedColors=wire(explicit.disliked_colors),
        preferredMaterials=wire(explicit.preferred_materials),
        excludedMaterials=wire(explicit.excluded_materials),
        excludedWardrobeItemIds=item_exclusions.get("wardrobe_item_ids"),
        excludedCatalogItemIds=item_exclusions.get("catalog_item_ids"),
    )
    return resolved if resolved.model_dump(exclude_none=True) else None


class _CachedSavedLooksWrapper:
    def __init__(self, rows: list, total: int) -> None:
        self._rows = rows
        self._total = total

    def list_for_user(self, *, user_id: UUID, page: int = 1, page_size: int = 100):
        return self._rows, self._total


def _load_authoritative_wardrobe(
    repo: WardrobeItemRepository, user_id: UUID, db: Session
) -> list[WardrobeItem]:
    """Load authoritative wardrobe from PostgreSQL for an authenticated user.

    Preserves garment IDs, names, categories, colors, materials, and favorite flags.
    Never merges unverified client snapshot items into authenticated wardrobe.
    Distinguishes an empty wardrobe (returns empty list) from a repository failure (raises database_failure).
    """
    if hasattr(repo, "_session") and not hasattr(getattr(repo, "_session"), "execute"):
        return []

    items: list[WardrobeItem] = []
    page = 1
    while True:
        try:
            batch, total = repo.get_for_user(
                user_id=user_id, page=page, page_size=100
            )
        except Exception as exc:
            logger.exception(
                "Authoritative wardrobe lookup failed for user %s: %s", user_id, exc
            )
            raise database_failure() from exc

        for record in batch or []:
            item_id = str(getattr(record, "id", ""))
            name = getattr(record, "name", "")
            category = getattr(record, "category", getattr(record, "category_id", ""))
            color = getattr(record, "color", getattr(record, "color_id", ""))
            material = getattr(record, "material", getattr(record, "material_id", None))
            is_fav = bool(getattr(record, "is_favorite", getattr(record, "isFavorite", False)))
            items.append(
                WardrobeItem(
                    id=item_id,
                    name=name,
                    category=category,
                    color=color,
                    material=material,
                    isFavorite=is_fav,
                )
            )
        if len(items) >= total or not batch:
            break
        page += 1

    return items


def _load_authoritative_saved_looks(
    repo: SavedLookRepository, user_id: UUID, db: Session,
    learning: LearningControls = LearningControls(),
) -> tuple[list[str], list[str]]:
    """Load authoritative saved looks and resolve preferred item IDs in a single query.

    Returns (saved_looks_strings, preferred_item_ids).
    Missing saved-look data degrades safely to empty lists.
    """
    if not learning.enabled or (
        hasattr(repo, "_session") and not hasattr(getattr(repo, "_session"), "execute")
    ):
        return [], []

    saved_looks_list: list[str] = []
    preferred_item_ids: list[str] = []

    try:
        rows, total = repo.list_for_user(user_id=user_id, page=1, page_size=100)
    except Exception as exc:
        logger.warning(
            "Saved look listing failed for user %s (degrading safely): %s",
            user_id,
            exc,
        )
        return [], []

    rows = [row for row in rows or [] if learning.allows(getattr(row, "created_at", None))]
    for r in rows:
        look_id = getattr(r, "look_id", None)
        title = getattr(r, "title", None)
        if look_id and str(look_id) not in saved_looks_list:
            saved_looks_list.append(str(look_id))
        if title and str(title) not in saved_looks_list:
            saved_looks_list.append(str(title))

    try:
        pref_set = resolve_preferred_item_ids(
            saved_looks=_CachedSavedLooksWrapper(rows or [], total),
            user_id=user_id,
        )
        preferred_item_ids = sorted(list(pref_set))
    except Exception:
        preferred_item_ids = []

    return saved_looks_list, preferred_item_ids


@app.post(
    "/v1/assistant/chat",
    response_model=AssistantReply,
    dependencies=[Depends(ephemeral_rate_limit)],
)
async def assistant_chat(
    request: AssistantRequest,
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    weather_provider = Depends(get_weather_provider),
) -> AssistantReply:
    """Chat with the assistant.

    Stage 1D Batch 4B.2: Authenticated Wardrobe & Profile Data Authority.
    - Authenticated users derive wardrobe, preferences, style profile, and saved looks
      strictly from PostgreSQL repositories (never from volatile client snapshots).
    - Invalid/expired Authorization headers fail closed with 401 (never downgraded to guest).
    - Unauthenticated guest requests (no Authorization header) strictly preserve client
      context without database lookups, invented UUIDs, or persistence (D10 Option A).
    """
    user_id: UUID | None = None
    if authorization and authorization.strip():
        user_id = get_current_user_id(authorization, db)

    reference_context = None
    if request.catalogueReferenceCode is not None:
        if request.homeTask is not None:
            raise ApiError(
                status_code=422,
                code="INVALID_REFERENCE_CONTEXT",
                message="Catalogue references cannot be combined with explicit Home tasks.",
            )
        question = next(
            (message.content for message in reversed(request.messages) if message.role == "user"),
            "",
        )
        reference_context = published_catalogue.resolve_stylist_context(
            request.catalogueReferenceCode,
            payload={"question": question},
            db=db,
        )
        if reference_context.get("collection_code") != request.catalogueReferenceCode:
            raise ApiError(
                status_code=404,
                code="NOT_FOUND",
                message="Published catalogue reference not found.",
            )

    if request.homeTask:
        if user_id is None:
            raise errors.authentication_error()
        # Explicit Home sends never accept profile or inventory snapshots.
        request = request.model_copy(update={"user": None})

    client_occasions = (
        list(request.user.preferredOccasions) if request.user else []
    )

    if user_id is None:
        # Guest request: zero DB access, preserve client context, zero persistence
        return engine.handle(
            request,
            preferred_occasions=client_occasions,
            catalogue_reference_context=reference_context,
        )

    # Authenticated user: load authoritative data from PostgreSQL
    user_state_repo = UserStateRepositorySQL(db)
    wardrobe_repo = WardrobeItemRepositorySQL(db)
    saved_looks_repo = SavedLookRepositorySQL(db)
    events_repo = UserEventRepositorySQL(db)

    try:
        record = recommendation_profile(user_state_repo.get_profile(user_id=user_id))
        learning = LearningControls.from_preferences(record.preferences or {}) if record else LearningControls()
    except Exception:
        record = None
        learning = LearningControls(enabled=False)

    if request.homeTask and record is None:
        raise database_failure()
    task = request.homeTask
    if task == "ask" and request.messages:
        from app.ai import intent
        if intent.classify(request.messages[-1].content) in (intent.INTENT_OUTFIT, intent.INTENT_WARDROBE):
            # The ordinary conversation tool sources owned pieces.
            task = "wardrobe"
    if task in ("outfit", "wardrobe"):
        from app.application.assistant import home_outfit_guard, general_outfit
        from app.api.deps import get_candidate_repository

        blocked = home_outfit_guard(record, task)
        if blocked:
            return blocked
        if request.homeTask == "outfit":
            return general_outfit(record, request.homeOccasion, get_candidate_repository(db))

    shared_context = record is not None and PrivacyControls.from_preferences(
        record.preferences
    ).allows_shared_context
    occasions = _resolve_assistant_occasions(record, client_occasions if shared_context else [])
    face = _resolve_assistant_face(record, request.user.face if request.user and shared_context else None)
    if request.homeTask == "hair":
        from app.application.assistant import hairstyle_ideas
        return hairstyle_ideas(record, face)
    wardrobe = (
        _load_authoritative_wardrobe(wardrobe_repo, user_id=user_id, db=db)
        if shared_context or task == "wardrobe" else []
    )
    if not learning.allows_undated:
        wardrobe = [item.model_copy(update={"isFavorite": False}) for item in wardrobe]
    saved_looks, preferred_item_ids = (
        _load_authoritative_saved_looks(
            saved_looks_repo, user_id=user_id, db=db, learning=learning,
        ) if shared_context else ([], [])
    )

    weather_context: Optional[WeatherContext] = None
    if weather_provider is not None:
        try:
            from app.application.today import resolve_weather_location
            weather_loc = resolve_weather_location(
                user_state=user_state_repo,
                user_id=user_id,
                profile=record,
            )
            if weather_loc is not None:
                raw_weather = weather_provider.get_weather(
                    latitude=weather_loc.latitude,
                    longitude=weather_loc.longitude,
                    city=weather_loc.city,
                    country=weather_loc.country,
                )
                if inspect.isawaitable(raw_weather):
                    raw_weather = await raw_weather
                if isinstance(raw_weather, WeatherContext):
                    weather_context = raw_weather
        except Exception as exc:
            logger.debug("Weather resolution fail-open in assistant_chat: %s", exc)
            weather_context = None

    owner_context = OwnerContext.from_preferences(record.preferences or {}) if record is not None else None
    auth_context = UserContext(
        wardrobe=wardrobe,
        face=face,
        savedLooks=saved_looks,
        preferredOccasions=occasions,
        profilePreferences=_resolve_assistant_profile_preferences(record, owner_context),
    )
    auth_context._owner_context = owner_context
    auth_request = AssistantRequest(
        messages=request.messages,
        user=auth_context,
        catalogueReferenceCode=request.catalogueReferenceCode,
    )

    generate_outfit = GenerateOutfit(
        wardrobe_items=wardrobe_repo,
        user_state=user_state_repo,
        saved_looks=saved_looks_repo,
    )

    if request.homeTask == "wardrobe":
        from app.ai.tools import derive_canonical_outfit_recommendation
        cards, result = derive_canonical_outfit_recommendation(
            request.homeOccasion or "today", auth_context, user_id=user_id,
            preferred_occasions=occasions, preferred_item_ids=preferred_item_ids,
            generate_outfit=generate_outfit, wardrobe_items=wardrobe_repo,
            user_state=user_state_repo, events=events_repo,
        )
        if result.status != "success":
            return AssistantReply(intent="outfit", text=cards[0].subtitle, cards=cards)
        owned = {row.id for row in wardrobe}
        if not result.selectedItemIds or not set(result.selectedItemIds) <= owned:
            return AssistantReply(intent="outfit", text="Your wardrobe changed. Refresh it and try again.")
        cards[0].componentIds = result.selectedItemIds
        return AssistantReply(intent="outfit", text="From your recorded wardrobe: " + cards[0].title,
                              cards=cards, outfitIntelligence=result)

    return engine.handle(
        auth_request,
        user_id=user_id,
        preferred_occasions=occasions,
        preferred_item_ids=preferred_item_ids,
        generate_outfit=generate_outfit,
        wardrobe_items=wardrobe_repo,
        user_state=user_state_repo,
        events=events_repo,
        weather_context=weather_context,
        catalogue_reference_context=reference_context,
    )


def _resolve_assistant_occasions(
    record: Optional[UserProfileRecord], client_occasions: list[str]
) -> list[str]:
    """Use a valid stored list, including an explicit clear, else client.

    Never merges, never normalizes, never throws, never writes.
    """
    preferences = record.preferences if record is not None else None
    if isinstance(preferences, dict):
        raw = preferences.get("preferred_occasions")
        if (
            isinstance(raw, list)
            and all(isinstance(item, str) for item in raw)
        ):
            return list(raw)
    return list(client_occasions)
