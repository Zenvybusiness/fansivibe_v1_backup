"""Application use cases — analysis surface (UC-25/26, run reads).

Each use case is a thin orchestration unit: it composes the repositories, the
decision engine, and the knowledge source, and raises typed `ApiError`s on
failure. Business rules live here, not in the routers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import asyncio
from dataclasses import replace
from typing import Callable, Optional
from uuid import UUID, uuid4

from app.api.errors import ApiError, ai_failure, conflict, not_found, validation
from app.application.enrichment import enrich_hairstyle_result
from app.application.knowledge_resolution import resolve_conditional_guidance
from app.application.facial_profile import FacialProfileService
from app.application.garment_extraction import (
    GarmentImageValidationError,
    detect_magic_mime,
    persist_extraction_crops,
    prepare_candidate_crops,
    validate_and_normalize_garment_image,
)
from app.application.image_validation import (
    ValidatedImage,
    compute_image_quality_diagnostics,
    validate_and_normalize_upload,
    validate_upload_metadata,
)
from app.application.learning import mark_styled_today
from app.application.scan_outfit_summary import scan_outfit_summary
from app.config.settings import get_settings
from app.application.media import build_media_ref, read_image_bytes
from app.ai.vision_appearance_adapter import AppearanceAnalysisError
from app.ai.vision_garment_adapter import GarmentAnalysisError
from sqlalchemy.exc import IntegrityError
from app.domain.learning_controls import owner_learning_controls
from app.domain.privacy_controls import owner_allows_shared_context
from app.domain.facial_profile import (
    FacialAttributeEvidence,
    SharedFacialProfile,
    normalize_facial_shape,
)
from app.domain.skin_body_observations import SkinBodyObservations, approved_reference
from app.domain.style_scalars import _STYLE_SCALARS
from app.domain.ports.appearance_analysis import AppearanceAnalysisPort
from app.domain.ports.garment_analysis import GarmentAnalysisPort
from app.domain.ports.external import KnowledgeError, KnowledgeSource
from app.domain.ports.storage import ObjectStoragePort
from app.domain.ports.repositories import (
    ActivityDayRepository,
    AnalysisRunRepository,
    LearningSignalRepository,
    SavedLookRepository,
    UserStateRepository,
)
from app.domain.services.analysis_rules import build_context, recommend_hairstyle, knowledge_provenance
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.grooming_rules import recommend_grooming
from app.domain.services.image_suitability import (
    SuitabilityDomain,
    assess_cross_domain_quality,
    build_recapture_guidance,
    resolve_observation_disposition,
    resolve_observation_uncertainty,
)
from app.domain.value_objects import (
    AppearanceProfile,
    GroomingResult,
    HairstylePreferences,
    HairstyleResult,
)
from app.ai.appearance_adapter import DevelopmentAppearanceAnalysisAdapter


def insufficient_user_data(missing: str) -> ApiError:
    return ApiError(
        status_code=422,
        code="INSUFFICIENT_USER_DATA",
        message="We need a bit more from your profile to do this. Add a few items and try again.",
        details={"missing": missing},
    )


class CreateHairstyleRun:
    """UC-25/26 — submit a hairstyle analysis (profile-only pass, D2).

    The stored `style_profile` is the grounding input (honest: nothing is
    fabricated). Without stored face attributes we return
    ``INSUFFICIENT_USER_DATA`` rather than inventing a profile.

    STEP 11.2 — the owner's existing `saved_looks` rows are read (PostgreSQL
    remains the source of truth) and valid saved hairstyle look IDs are mapped
    to ``HairstylePreferences.preferredLookIds`` (soft +0.03 scoring boost via
    the existing Scoring stage). ``excludedLookIds`` is intentionally left
    empty: a save is a positive signal, and the Filtering stage treats
    exclusion as a hard drop — excluding saved looks would hide exactly what
    the user saved. When no `saved_looks` repo is wired (e.g. older callers)
    or the user has no valid saved hairstyle looks, behavior is identical to
    before (empty preferences).
    """

    def __init__(
        self,
        *,
        runs: AnalysisRunRepository,
        user_state: UserStateRepository,
        knowledge: KnowledgeSource,
        enrich: Optional[Callable[[HairstyleResult], HairstyleResult]] = None,
        saved_looks: Optional[SavedLookRepository] = None,
    ) -> None:
        self._runs = runs
        self._user_state = user_state
        self._knowledge = knowledge
        self._enrich = enrich or enrich_hairstyle_result
        self._saved_looks = saved_looks

    def _saved_hairstyle_preferences(self, *, user_id: UUID) -> HairstylePreferences:
        """Build preferences from the owner's saved hairstyle look IDs.

        Uses only the existing `SavedLookRepository.list_for_user()` (owner
        scoping enforced by the repository, OW-1). A saved row contributes
        iff its `look_id` is non-empty AND resolves in the existing hairstyle
        catalog via `lookup_hairstyle_look` — outfit saves (`look_id=None`),
        grooming IDs, unknown codes, and arbitrary titles are ignored (no
        inference from text). Failures degrade to empty preferences so the
        recommendation never breaks.
        """
        learning = owner_learning_controls(self._user_state, user_id)
        if self._saved_looks is None or not learning.enabled:
            return HairstylePreferences()
        try:
            rows, _ = self._saved_looks.list_for_user(
                user_id=user_id, page=1, page_size=100
            )
        except Exception:
            return HairstylePreferences()
        preferred: set[str] = set()
        for row in rows or []:
            if not learning.allows(getattr(row, "created_at", None)):
                continue
            look_id = row.look_id
            if not look_id:
                continue
            try:
                if self._knowledge.lookup_hairstyle_look(look_id) is None:
                    continue
            except Exception:
                continue
            preferred.add(look_id)
        return HairstylePreferences(preferredLookIds=frozenset(preferred))

    def __call__(
        self, *, user_id: UUID, idempotency_key: Optional[str] = None
    ) -> UUID:
        profile = (self._user_state.get_style_profile(user_id=user_id)
                   if owner_allows_shared_context(self._user_state, user_id) else {})
        facial_service = FacialProfileService(user_state=self._user_state)
        shared_profile = facial_service.profile_from_style_dict(profile)
        assessment = facial_service.assess(shared_profile, journey="hairstyle")
        resolved_face = (
            (profile.get("face_shape") if isinstance(profile, dict) else None)
            or shared_profile.canonical_face_shape()
        )
        if not resolved_face:
            raise insufficient_user_data("face")

        if idempotency_key is not None:
            existing = self._runs.get_by_idempotency(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing is not None:
                if existing.run_type != "hairstyle":
                    raise conflict("duplicate")
                return existing.id

        try:
            run_id = self._runs.create(
                user_id=user_id,
                run_type="hairstyle",
                input_media=None,  # profile-only pass; no image (MS10.3 sealed)
                knowledge_version=knowledge_provenance(),
                idempotency_key=idempotency_key,
            )
        except IntegrityError:
            if idempotency_key is not None:
                existing = self._runs.get_by_idempotency(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    if existing.run_type != "hairstyle":
                        raise conflict("duplicate")
                    return existing.id
            raise

        appearance = AppearanceProfile(
            faceShape=str(resolved_face),
            skinTone=str((profile or {}).get("skin_tone") or ""),
            bodyType=str((profile or {}).get("body_type") or ""),
            styleType=str((profile or {}).get("style_type") or ""),
            sourceRunId=str(run_id),
        )

        try:
            preferences = self._saved_hairstyle_preferences(user_id=user_id)
            result = recommend_hairstyle(self._knowledge, appearance, preferences)
            result = self._enrich(result)
        except Exception:
            # Pipeline failure → honest `failed` run (PROCESSING_FAILURE,
            # details.run_id) per §5.1/§7 — never a stuck pending run.
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id)},
                },
            )
            return run_id

        snapshot = result.to_snapshot()
        try:
            updated_fp = facial_service.mark_journey_completed(
                user_id=user_id,
                journey="hairstyle",
                source_run_id=str(run_id),
            )
            snapshot["facialProfile"] = updated_fp.to_wire_dict()
            snapshot["facialProfileAssessment"] = facial_service.assess(
                updated_fp, journey="hairstyle"
            ).to_dict()
        except Exception:
            snapshot["facialProfile"] = shared_profile.to_wire_dict()
            snapshot["facialProfileAssessment"] = assessment.to_dict()

        completed = self._runs.complete(
            run_id=run_id,
            user_id=user_id,
            status="completed",
            result=snapshot,
        )
        if not completed:
            raise ApiError(
                status_code=500,
                code="DATABASE_FAILURE",
                message="Something went wrong while saving your data. Please try again.",
            )
        return run_id


def _scan_observation(profile: AppearanceProfile, run_id: str) -> AppearanceProfile:
    """Normalize new observations while keeping style archetype user-provided."""
    def canonical(key: str, raw: str) -> str:
        value = raw.strip().lower() if isinstance(raw, str) else ""
        return value if value in (_STYLE_SCALARS[key].choices or ()) else ""

    shape = normalize_facial_shape(profile.faceShape)
    evidence = profile.face_shape_evidence
    if evidence is not None:
        evidence = (
            replace(evidence, value=shape)
            if shape is not None and normalize_facial_shape(evidence.value) == shape
            else None
        )
    return replace(
        profile,
        sourceRunId=run_id,
        faceShape=shape or "",
        face_shape_evidence=evidence,
        skinTone=canonical("skin_tone", profile.skinTone),
        bodyType=canonical("body_type", profile.bodyType),
        styleType="",
    )


def _assess_subject_and_mediapipe(image_bytes: bytes) -> tuple[SharedFacialProfile | None, str | None]:
    """Run MediaPipe safely once and fail closed on ambiguous multi-face images."""
    raw_mp, mp_reason = FacialProfileService().run_mediapipe_safe(image_bytes=image_bytes)
    if mp_reason == "ambiguous_subject":
        raise AppearanceAnalysisError("ambiguous_subject")
    return raw_mp, mp_reason


def _verify_single_subject(image_bytes: bytes) -> None:
    """Fail closed when MediaPipe detects multiple faces in the image.

    Zero detected faces (``no_face_detected``) does NOT reject hair/body
    analysis by itself; only ``ambiguous_subject`` (>1 face) blocks
    person-specific observations from review and persistence.
    """
    _assess_subject_and_mediapipe(image_bytes)


def _attach_quality_metadata(
    snapshot: dict,
    *,
    normalized: ValidatedImage,
    workflow_scope: SuitabilityDomain,
    raw_mp: SharedFacialProfile | None = None,
    mp_reason: str | None = None,
    appearance_profile: AppearanceProfile | None = None,
    skin_body_observations: SkinBodyObservations | None = None,
    appearance_reason: str | None = None,
) -> None:
    """Attach additive, non-authoritative quality, assessability, and disposition metadata.

    Preserves backward compatibility with legacy result payloads and never
    exposes raw facial landmarks or raw provider outputs.
    """
    diagnostics = compute_image_quality_diagnostics(normalized).to_dict()
    if mp_reason == "ambiguous_subject" or appearance_reason == "ambiguous_subject":
        mp_face_count: int | None = 2
    elif mp_reason == "no_face_detected":
        mp_face_count = 0
    elif raw_mp is not None:
        mp_face_count = 1
    else:
        mp_face_count = None

    pose_quality = None
    face_width_px = None
    upper_face_visible = None
    lower_face_visible = None
    facial_evidence: dict[str, FacialAttributeEvidence] = {}
    if isinstance(raw_mp, SharedFacialProfile):
        # The capture probe returns the current image's profile. The public
        # snapshot intentionally redacts pose and may include saved evidence.
        measurements = raw_mp.raw_measurements_snapshot or {}
        face_width_px = measurements.get("face_width_px")
        upper_face_visible = measurements.get("upper_face_in_frame")
        lower_face_visible = measurements.get("lower_face_in_frame")
        landmarks = raw_mp.facial_landmarks.value
        if isinstance(landmarks, dict):
            pose = landmarks.get("head_pose")
            if isinstance(pose, dict):
                pose_quality = pose.get("suitability")
        facial_evidence = {
            key: evidence
            for key, evidence in raw_mp.subjects_dict().items()
            if key != "face_shape"
        }

    hb_obs = (
        appearance_profile.hair_beard_observations.to_wire(appearance_profile.sourceRunId)
        if appearance_profile is not None and appearance_profile.hair_beard_observations is not None
        else snapshot.get("hairBeardObservations")
    )
    sb_obs = (
        skin_body_observations.to_wire(str(snapshot.get("sourceRunId") or ""))
        if skin_body_observations is not None
        else snapshot.get("skinBodyObservations")
    )
    beard_present_val = None
    if isinstance(hb_obs, dict) and isinstance(hb_obs.get("beardPresent"), dict):
        bp = hb_obs["beardPresent"].get("value")
        if isinstance(bp, bool):
            beard_present_val = bp

    skin_ref_ok = bool(approved_reference(get_settings().vision_skin_reference))
    vlm_face_shape = (
        getattr(appearance_profile, "faceShape", None) or None
        if appearance_profile is not None
        else None
    )

    quality = assess_cross_domain_quality(
        generic_image_valid=True,
        image_diagnostics=diagnostics,
        mediapipe_face_count=mp_face_count,
        vlm_face_shape=vlm_face_shape,
        workflow_scope=workflow_scope,
        pose_quality=pose_quality,
        face_width_px=face_width_px,
        upper_face_visible=upper_face_visible,
        lower_face_visible=lower_face_visible,
        skin_reference_available=skin_ref_ok,
        beard_present_observed=beard_present_val,
        facial_subject_statuses={key: ev.status for key, ev in facial_evidence.items()},
    )

    attr_assess = quality["attribute_assessability"]
    subject_ambig = quality["subject_association"].get("status") == "ambiguous_subject"
    runtime_unavail = appearance_reason == "analyzer_unavailable"

    dispositions: dict[str, str] = {}
    uncertainties: dict[str, dict] = {}

    def _record_obs(key: str, item: object | None, *, reviewable: bool, missing_ref: bool = False) -> None:
        assess_info = attr_assess.get(key, {})
        assess_status = assess_info.get("status", "unknown")
        blocked = assess_status == "unassessable"
        has_val = not blocked and isinstance(item, dict) and item.get("value") is not None
        is_est = isinstance(item, dict) and item.get("status") == "estimated"
        disp = resolve_observation_disposition(
            runtime_unavailable=runtime_unavail,
            subject_ambiguous=subject_ambig,
            missing_reference=missing_ref,
            insufficient_evidence=not has_val,
            eligible_for_user_review=reviewable and has_val and is_est and not subject_ambig,
            estimated=has_val and is_est,
            structurally_valid=has_val,
        )
        dispositions[key] = disp
        conf_val = item.get("confidence") if has_val and isinstance(item.get("confidence"), (int, float)) else None
        ev_qual = item.get("evidence_quality", "unknown") if isinstance(item, dict) else "unknown"
        dom_name = assess_info.get("domain", workflow_scope)
        dom_suit = quality["domain_suitability"].get(dom_name, {}).get("status", "unknown")
        uncertainties[key] = resolve_observation_uncertainty(
            model_reported_confidence=float(conf_val) if conf_val is not None else None,
            confidence_calibrated=False,
            evidence_quality=str(ev_qual),
            domain_suitability=dom_suit,
            attribute_assessability=assess_status,
            observation_disposition=disp,
        ).to_dict()

    for key, evidence in facial_evidence.items():
        _record_obs(
            key,
            {
                "value": evidence.value if evidence.is_usable() else None,
                "status": evidence.status,
                "evidence_quality": evidence.evidence_quality,
            },
            reviewable=False,
        )

    if isinstance(hb_obs, dict):
        for field_key in (
            "hairType", "hairDensity", "hairLengthCategory", "hairColor", "hairlineBoundaryShape",
            "beardPresent", "beardDensity", "beardLengthCategory", "beardColor",
        ):
            _record_obs(field_key, hb_obs.get(field_key), reviewable=True)

    if isinstance(sb_obs, dict) or workflow_scope == "body":
        sb_dict = sb_obs if isinstance(sb_obs, dict) else {}
        for field_key in ("bodyType", "bodyShape"):
            _record_obs(field_key, sb_dict.get(field_key), reviewable=True)
        _record_obs("skinTone", sb_dict.get("skinTone"), reviewable=skin_ref_ok, missing_ref=not skin_ref_ok)

    if appearance_profile is not None and appearance_profile.faceShape:
        face_ev = getattr(appearance_profile, "face_shape_evidence", None)
        face_item = {
            "value": appearance_profile.faceShape,
            "status": "estimated",
            "confidence": getattr(face_ev, "confidence", None),
            "evidence_quality": getattr(face_ev, "evidence_quality", "unknown"),
        }
        if "face_shape" in attr_assess:
            attr_assess["faceShape"] = {**attr_assess["face_shape"], "attribute": "faceShape"}
        _record_obs("faceShape", face_item, reviewable=False)

    missing_deps: list[str] = []
    if not skin_ref_ok:
        missing_deps.append("approved_calibrated_skin_reference")
    if quality["subject_association"].get("body_subject_count_status") == "dependency_unavailable":
        missing_deps.append("independent_body_person_detector")

    snapshot["suitabilityDiagnostics"] = {
        "genericImageValid": quality["generic_image_valid"],
        "imageQualityDiagnostics": quality["image_quality_diagnostics"],
        "domainSuitability": quality["domain_suitability"],
    }
    snapshot["attributeAssessability"] = attr_assess
    snapshot["observationDispositions"] = dispositions
    snapshot["observationUncertainty"] = uncertainties
    snapshot["recaptureGuidance"] = quality["recapture_guidance"]
    snapshot["subjectAssociation"] = quality["subject_association"]
    snapshot["missingDependencies"] = missing_deps


def _include_image_observations(snapshot: dict, profile: AppearanceProfile | None) -> None:
    """Attach evidence to this run only. Accepted UserState values are edited separately."""
    if profile is None:
        return
    if profile.hair_beard_observations is not None:
        snapshot["hairBeardObservations"] = profile.hair_beard_observations.to_wire(
            profile.sourceRunId
        )
    if profile.skin_body_observations is not None:
        snapshot["skinBodyObservations"] = profile.skin_body_observations.to_wire(
            profile.sourceRunId
        )


BODY_APPEARANCE_ENGINE = "body-appearance-v1"


class CreateBodyAppearanceRun:
    """The owner-only body workflow writes run evidence without profile effects."""

    def __init__(
        self, *, runs: AnalysisRunRepository,
        analyze_body: Callable[..., SkinBodyObservations | None], adapter_id: str,
    ) -> None:
        self._runs = runs
        self._analyze_body = analyze_body
        self._adapter_id = adapter_id

    def __call__(self, *, user_id: UUID, image: object, idempotency_key: str | None) -> UUID:
        content, normalized = validate_and_normalize_upload(image)
        media = build_media_ref(
            user_id=user_id, content_type=image.content_type, content=content,
            analyzer=self._adapter_id,
        )
        media["captureScope"] = "full_body"

        def replay() -> UUID | None:
            if idempotency_key is None:
                return None
            existing = self._runs.get_by_idempotency(user_id=user_id, idempotency_key=idempotency_key)
            if existing is None:
                return None
            if (
                existing.engine_version != BODY_APPEARANCE_ENGINE
                or (existing.input_media or {}).get("contentHash") != media["contentHash"]
            ):
                raise conflict("duplicate")
            return existing.id

        existing_id = replay()
        if existing_id is not None:
            return existing_id
        try:
            run_id = self._runs.create(
                user_id=user_id, run_type="outfit", engine_version=BODY_APPEARANCE_ENGINE,
                input_media=media, idempotency_key=idempotency_key,
            )
        except IntegrityError:
            existing_id = replay()
            if existing_id is not None:
                return existing_id
            raise

        try:
            raw_mp, mp_reason = _assess_subject_and_mediapipe(normalized.rgb_bytes)
            observations = self._analyze_body(image_bytes=normalized.vlm_bytes)
        except AppearanceAnalysisError as exc:
            self._runs.fail(
                run_id=run_id, user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "Could not analyze this photo. Please try again.",
                    "details": {
                        "reason": exc.reason,
                        "recaptureGuidance": build_recapture_guidance([exc.reason], domain="body"),
                    },
                },
            )
            return run_id
        evidence = observations.to_wire(str(run_id)) if observations is not None else {}
        evidence = {key: value for key, value in evidence.items() if key in {"bodyType", "bodyShape"}}
        result_payload: dict = {
            "analysisKind": "bodyAppearance",
            "observationStatus": "estimated" if evidence else "insufficient_evidence",
            "skinBodyObservations": evidence,
        }
        _attach_quality_metadata(
            result_payload,
            normalized=normalized,
            workflow_scope="body",
            raw_mp=raw_mp,
            mp_reason=mp_reason,
            skin_body_observations=observations,
        )
        if not self._runs.complete(
            run_id=run_id, user_id=user_id, status="completed",
            result=result_payload,
        ):
            raise ApiError(
                status_code=500, code="DATABASE_FAILURE",
                message="Could not save this analysis result.",
            )
        return run_id


class CreateOutfitRun:
    """UC-44 — submit an outfit/appearance analysis (image-based pass, S-1).

    Validates the uploaded image, constructs a MediaRef, creates the analysis
    run with `status=pending`, runs the appearance analysis adapter, feeds the
    result into the decision engine, completes the run with a structured result,
    and returns the run_id.

    The adapter is injected via the constructor (defaults to
    `DevelopmentAppearanceAnalysisAdapter` for development/testing). Production
    deployment should provide a production-model adapter implementing
    `AppearanceAnalysisPort`.

    After run completion, TRX-6 updates `user_state.style_profile` with the
    image-derived appearance attributes, making the profile reusable context
    for future hairstyle/grooming runs. A learning signal `analysis_updated`
    is also emitted.
    """

    def __init__(
        self,
        *,
        runs: AnalysisRunRepository,
        knowledge: KnowledgeSource,
        garment_port: GarmentAnalysisPort,
        appearance_port: Optional[AppearanceAnalysisPort] = None,
        user_state: Optional[UserStateRepository] = None,
        learning_signal: Optional[LearningSignalRepository] = None,
        activity_days: Optional[ActivityDayRepository] = None,
        persist_observations: bool = True,
    ) -> None:
        self._runs = runs
        self._knowledge = knowledge
        self._garment_port = garment_port
        self._appearance_port = appearance_port or DevelopmentAppearanceAnalysisAdapter()
        self._user_state = user_state
        self._learning_signal = learning_signal
        self._activity_days = activity_days
        self._persist_observations = persist_observations

    def __call__(
        self, *, user_id: UUID, image: any, idempotency_key: Optional[str] = None,
        prepared_run_id: UUID | None = None, prepared_media_ref: dict | None = None,
    ) -> UUID:
        content, normalized = validate_and_normalize_upload(image)
        content_type = getattr(image, "content_type", None)
        media_ref = build_media_ref(
            user_id=user_id,
            content_type=content_type,
            content=content,
            analyzer=getattr(self._appearance_port, "adapter_id", "unknown"),
        )
        garment_media_ref = build_media_ref(
            user_id=user_id,
            content_type=content_type,
            content=content,
            analyzer=getattr(self._garment_port, "adapter_id", "unknown"),
        )

        if prepared_run_id is not None:
            run_id = prepared_run_id
            if prepared_media_ref is not None:
                media_ref = prepared_media_ref
        else:
            if idempotency_key is not None:
                existing = self._runs.get_by_idempotency(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    if existing.run_type != "outfit" or existing.engine_version == BODY_APPEARANCE_ENGINE:
                        raise conflict("duplicate")
                    if existing.input_media and media_ref:
                        existing_hash = existing.input_media.get("contentHash") or existing.input_media.get("sha256")
                        incoming_hash = media_ref.get("contentHash") or media_ref.get("sha256")
                        if existing_hash and incoming_hash and existing_hash != incoming_hash:
                            raise conflict("duplicate")
                    return existing.id

            # Step 1: Create analysis run (pending)
            try:
                run_id = self._runs.create(
                    user_id=user_id,
                    run_type="outfit",
                    engine_version="vision-v1",
                    input_media=media_ref,
                    knowledge_version=knowledge_provenance(),
                    idempotency_key=idempotency_key,
                )
            except IntegrityError:
                if idempotency_key is not None:
                    existing = self._runs.get_by_idempotency(
                        user_id=user_id, idempotency_key=idempotency_key
                    )
                    if existing is not None:
                        if existing.run_type != "outfit" or existing.engine_version == BODY_APPEARANCE_ENGINE:
                            raise conflict("duplicate")
                        if existing.input_media and media_ref:
                            existing_hash = existing.input_media.get("contentHash") or existing.input_media.get("sha256")
                            incoming_hash = media_ref.get("contentHash") or media_ref.get("sha256")
                            if existing_hash and incoming_hash and existing_hash != incoming_hash:
                                raise conflict("duplicate")
                        return existing.id
                raise

        # Step 2: Run the two independent observation branches sequentially.
        appearance_profile = None
        appearance_reason = None
        hairstyle_result = None
        raw_mp = None
        mp_reason = None
        try:
            raw_mp, mp_reason = _assess_subject_and_mediapipe(normalized.rgb_bytes)
            profile = self._appearance_port.analyze(
                media_ref=media_ref, user_id=user_id, image_bytes=normalized.vlm_bytes
            )
            appearance_profile = _scan_observation(profile, str(run_id))
            if not appearance_profile.faceShape:
                raise AppearanceAnalysisError("no_face_detected")
            build_context(
                appearance=appearance_profile,
                knowledge_version=getattr(self._knowledge, "knowledge_version", ""),
            )
            hairstyle_result = recommend_hairstyle(self._knowledge, appearance_profile)
        except AppearanceAnalysisError as exc:
            appearance_reason = exc.reason
        except Exception:
            appearance_reason = "analysis_failed"

        garment_profile = None
        garment_reason = None
        try:
            garment_profile = replace(
                self._garment_port.analyze(
                    media_ref=garment_media_ref,
                    user_id=user_id,
                    image_bytes=normalized.vlm_bytes,
                ),
                sourceRunId=str(run_id),
            )
        except GarmentAnalysisError as exc:
            garment_reason = exc.reason
        except Exception:
            garment_reason = "analysis_failed"

        # A failed branch alone is a valid partial result; only an empty
        # result is terminal for the run.
        if hairstyle_result is None and garment_profile is None:
            appearance_reason = appearance_reason or "analysis_failed"
            garment_reason = garment_reason or "analysis_failed"
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {
                        "run_id": str(run_id),
                        "reason": appearance_reason,
                        "appearance_reason": appearance_reason,
                        "garment_reason": garment_reason,
                    },
                },
            )
            return run_id

        # Step 3: TRX-6 and signals require a completed appearance branch
        # (a hairstyle snapshot), not merely a measured profile.
        # Determine explicit persistence outcome:
        # - "saved": persistence succeeded
        # - "not_saved": persistence attempted but failed (e.g. CAS conflict exhausted or DB failure)
        # - "not_applicable": no appearance profile to persist (e.g. branch failed or missing)
        # - "unknown": outcome cannot be reliably established (e.g. user_state repo missing)
        profile_persistence: str = "unknown"
        history_enabled = getattr(self._user_state, "records_attribute_history", False) is True
        recorded_facial_result = None
        if self._persist_observations and hairstyle_result is not None and appearance_profile is not None:
            if history_enabled:
                try:
                    recorded_facial_result = FacialProfileService(
                        user_state=self._user_state
                    ).analyze_and_persist(
                        user_id=user_id, journey="initial", image_bytes=normalized.rgb_bytes,
                        appearance_profile=appearance_profile, source_run_id=str(run_id),
                        appearance_source=getattr(self._appearance_port, "adapter_id", "unknown"),
                        include_scalar_observations=True,
                    )
                    profile_persistence = "saved"
                except Exception:
                    profile_persistence = "not_saved"
            elif self._user_state is not None:
                provenance = {}
                if appearance_profile.face_shape_evidence is not None:
                    provenance["face_shape_evidence"] = appearance_profile.face_shape_evidence
                if source := getattr(self._appearance_port, "adapter_id", None):
                    provenance["source"] = source
                try:
                    persisted = self._user_state.update_style_profile(
                        user_id=user_id,
                        face_shape=appearance_profile.faceShape,
                        skin_tone=appearance_profile.skinTone,
                        body_type=appearance_profile.bodyType,
                        style_type=appearance_profile.styleType,
                        source_run_id=str(run_id),
                        max_retries=3,
                        **provenance,
                    )
                    profile_persistence = (
                        "saved"
                        if (persisted is True or persisted is None)
                        else "not_saved"
                    )
                except TypeError:
                    # Backward-compatible call for test fakes without max_retries parameter
                    try:
                        persisted = self._user_state.update_style_profile(
                            user_id=user_id,
                            face_shape=appearance_profile.faceShape,
                            skin_tone=appearance_profile.skinTone,
                            body_type=appearance_profile.bodyType,
                            style_type=appearance_profile.styleType,
                            source_run_id=str(run_id),
                        )
                        profile_persistence = (
                            "saved"
                            if (persisted is True or persisted is None)
                            else "not_saved"
                        )
                    except Exception:
                        profile_persistence = "not_saved"
                except Exception:
                    profile_persistence = "not_saved"
            else:
                profile_persistence = "unknown"

            # One commit covers the run's signals (never one per insert), committed
            # only after confirmed profile persistence success.
            if profile_persistence == "saved" and self._learning_signal is not None:
                self._learning_signal.insert_look_saved(
                    user_id=user_id,
                    signal_type="analysis_updated",
                    label="analysis_updated",
                    context={"run_id": str(run_id), "run_type": "outfit"},
                )
                self._learning_signal.insert_look_saved(
                    user_id=user_id,
                    signal_type="outfit_selected",
                    label="outfit_selected",
                    context={"source_context": "outfit", "run_id": str(run_id), "run_type": "outfit"},
                )
                if self._activity_days is not None:
                    mark_styled_today(activity_days=self._activity_days, user_id=user_id)
                self._learning_signal.commit()
        else:
            profile_persistence = "not_applicable"

        # Step 4: Complete with every valid branch result and explicit persistence outcome.
        # Branch failures are explicit keys, never a top-level "error".
        snapshot: dict = (
            hairstyle_result.to_snapshot() if hairstyle_result is not None else {}
        )
        _include_image_observations(snapshot, appearance_profile)
        if recorded_facial_result is not None:
            fp, fp_assessment = recorded_facial_result
            snapshot["facialProfile"] = fp.to_wire_dict()
            snapshot["facialProfileAssessment"] = fp_assessment.to_dict()
        elif appearance_profile is not None and (not history_enabled or not self._persist_observations):
            try:
                facial_service = FacialProfileService(user_state=self._user_state)
                if self._persist_observations and self._user_state is not None:
                    fp, fp_assessment = facial_service.analyze_and_persist(
                        user_id=user_id,
                        journey="initial",
                        image_bytes=normalized.rgb_bytes,
                        appearance_profile=appearance_profile,
                        source_run_id=str(run_id),
                        appearance_source=getattr(
                            self._appearance_port, "adapter_id", "unknown"
                        ),
                        mark_journey_complete=True,
                    )
                else:
                    fp = facial_service.analyze_ephemeral(
                        image_bytes=normalized.rgb_bytes,
                        appearance_profile=appearance_profile,
                        source_run_id=str(run_id),
                        appearance_source=getattr(
                            self._appearance_port, "adapter_id", "unknown"
                        ),
                    )
                    fp_assessment = facial_service.assess(fp, journey="initial")
                snapshot["facialProfile"] = fp.to_wire_dict()
                snapshot["facialProfileAssessment"] = fp_assessment.to_dict()
            except Exception:
                pass
        if garment_profile is not None:
            snapshot["garment"] = garment_profile.to_snapshot()
            snapshot["outfitSummary"] = scan_outfit_summary(snapshot["garment"])
        else:
            snapshot["garment_error"] = {"reason": garment_reason}
        if appearance_reason is not None:
            snapshot["appearance_error"] = {"reason": appearance_reason}
        _attach_quality_metadata(
            snapshot,
            normalized=normalized,
            workflow_scope="face",
            raw_mp=raw_mp,
            mp_reason=mp_reason,
            appearance_profile=appearance_profile,
            appearance_reason=appearance_reason,
        )
        snapshot["profile_persistence"] = profile_persistence

        completed = self._runs.complete(
            run_id=run_id,
            user_id=user_id,
            status="completed",
            result=snapshot,
        )
        if not completed:
            raise ApiError(
                status_code=500,
                code="DATABASE_FAILURE",
                message="Something went wrong while saving your data. Please try again.",
            )

        return run_id


class CreateHairstyleImageRun:
    """UC-43/S-2 — submit a hairstyle analysis (image-based pass).

    Hairstyle-typed run → AppearanceAnalysisPort → AppearanceProfile → TRX-6
    ``user_state.style_profile`` persistence → completed/failed run with a
    hairstyle recommendation snapshot.

    ``appearance_port`` is REQUIRED (no default): the development/hash adapter
    must never silently back this path. Until STEP 10.4 wires a production
    analyzer, the endpoint refuses image uploads honestly and this use case
    is exercised only by tests with an explicit stub port.
    """

    def __init__(
        self,
        *,
        runs: AnalysisRunRepository,
        knowledge: KnowledgeSource,
        appearance_port: AppearanceAnalysisPort,
        user_state: Optional[UserStateRepository] = None,
        learning_signal: Optional[LearningSignalRepository] = None,
        activity_days: Optional[ActivityDayRepository] = None,
        enrich: Optional[Callable[[HairstyleResult], HairstyleResult]] = None,
    ) -> None:
        self._runs = runs
        self._knowledge = knowledge
        self._appearance_port = appearance_port
        self._user_state = user_state
        self._learning_signal = learning_signal
        self._activity_days = activity_days
        self._enrich = enrich or enrich_hairstyle_result

    def __call__(
        self, *, user_id: UUID, image: any, idempotency_key: Optional[str] = None
    ) -> UUID:
        content, normalized = validate_and_normalize_upload(image)
        content_type = getattr(image, "content_type", None)
        media_ref = build_media_ref(
            user_id=user_id,
            content_type=content_type,
            content=content,
            analyzer=getattr(self._appearance_port, "adapter_id", "unknown"),
        )

        if idempotency_key is not None:
            existing = self._runs.get_by_idempotency(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing is not None:
                if existing.run_type != "hairstyle":
                    raise conflict("duplicate")
                if existing.input_media and media_ref:
                    existing_hash = existing.input_media.get("contentHash") or existing.input_media.get("sha256")
                    incoming_hash = media_ref.get("contentHash") or media_ref.get("sha256")
                    if existing_hash and incoming_hash and existing_hash != incoming_hash:
                        raise conflict("duplicate")
                return existing.id

        # Step 1: Create hairstyle-typed analysis run (pending)
        try:
            run_id = self._runs.create(
                user_id=user_id,
                run_type="hairstyle",
                engine_version="vision-v1",
                input_media=media_ref,
                knowledge_version=knowledge_provenance(),
                idempotency_key=idempotency_key,
            )
        except IntegrityError:
            if idempotency_key is not None:
                existing = self._runs.get_by_idempotency(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    if existing.run_type != "hairstyle":
                        raise conflict("duplicate")
                    if existing.input_media and media_ref:
                        existing_hash = existing.input_media.get("contentHash") or existing.input_media.get("sha256")
                        incoming_hash = media_ref.get("contentHash") or media_ref.get("sha256")
                        if existing_hash and incoming_hash and existing_hash != incoming_hash:
                            raise conflict("duplicate")
                    return existing.id
            raise

        # Step 2: Run appearance analysis through the injected port.
        # The port receives the actual image bytes (STEP 10 boundary fix);
        # typed analyzer failures carry their contract reason into the run.
        raw_mp = None
        mp_reason = None
        try:
            raw_mp, mp_reason = _assess_subject_and_mediapipe(normalized.rgb_bytes)
            appearance_profile = self._appearance_port.analyze(
                media_ref=media_ref, user_id=user_id, image_bytes=normalized.vlm_bytes
            )
        except AppearanceAnalysisError as exc:
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {
                        "run_id": str(run_id),
                        "reason": exc.reason,
                        "recaptureGuidance": build_recapture_guidance([exc.reason], domain="face"),
                    },
                },
            )
            return run_id
        except Exception:
            # Adapter failure → honest `failed` run (PROCESSING_FAILURE,
            # details.run_id) per §5.1/§7 — never a stuck pending run.
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id)},
                },
            )
            return run_id

        # A measured faceShape is required — never fall back to a default
        # shape, which would present fabrication as analysis.
        appearance_profile = _scan_observation(appearance_profile, str(run_id))
        if not appearance_profile.faceShape:
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id), "reason": "no_face_detected"},
                },
            )
            return run_id

        # Step 3: Feed the measured profile into the hairstyle decision engine
        try:
            result = recommend_hairstyle(self._knowledge, appearance_profile)
            result = self._enrich(result)
        except Exception:
            # Pipeline failure → honest `failed` run (PROCESSING_FAILURE,
            # details.run_id) per §5.1/§7 — never a stuck pending run.
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id)},
                },
            )
            return run_id

        # Step 4: Complete the run with the structured result
        snapshot = result.to_snapshot()
        _include_image_observations(snapshot, appearance_profile)
        has_shared_face = False
        history_enabled = getattr(self._user_state, "records_attribute_history", False) is True
        try:
            facial_service = FacialProfileService(user_state=self._user_state)
            if self._user_state is not None:
                fp, fp_assessment = facial_service.analyze_and_persist(
                    user_id=user_id,
                    journey="hairstyle",
                    image_bytes=normalized.rgb_bytes,
                    appearance_profile=appearance_profile,
                    source_run_id=str(run_id),
                    appearance_source=getattr(
                        self._appearance_port, "adapter_id", "unknown"
                    ),
                    mark_journey_complete=True,
                    include_scalar_observations=history_enabled,
                )
                has_shared_face = fp.face_shape.is_usable()
            else:
                fp = facial_service.analyze_ephemeral(
                    image_bytes=normalized.rgb_bytes,
                    appearance_profile=appearance_profile,
                    source_run_id=str(run_id),
                    appearance_source=getattr(
                        self._appearance_port, "adapter_id", "unknown"
                    ),
                )
                fp_assessment = facial_service.assess(fp, journey="hairstyle")
            snapshot["facialProfile"] = fp.to_wire_dict()
            snapshot["facialProfileAssessment"] = fp_assessment.to_dict()
        except Exception:
            if history_enabled:
                self._runs.fail(
                    run_id=run_id,
                    user_id=user_id,
                    error={
                        "code": "DATABASE_FAILURE",
                        "message": "Something went wrong while saving your data. Please try again.",
                    },
                )
                return run_id

        _attach_quality_metadata(
            snapshot,
            normalized=normalized,
            workflow_scope="face",
            raw_mp=raw_mp,
            mp_reason=mp_reason,
            appearance_profile=appearance_profile,
        )
        completed = self._runs.complete(
            run_id=run_id,
            user_id=user_id,
            status="completed",
            result=snapshot,
        )
        if not completed:
            raise ApiError(
                status_code=500,
                code="DATABASE_FAILURE",
                message="Something went wrong while saving your data. Please try again.",
            )

        # Step 5: TRX-6 — Update user_state.style_profile with image-derived attributes
        # This makes the appearance profile reusable context for future runs
        # (hairstyle, grooming) without needing re-capture.
        if self._user_state is not None and not history_enabled:
            self._user_state.update_style_profile(
                user_id=user_id,
                face_shape=None if has_shared_face else appearance_profile.faceShape,
                skin_tone=appearance_profile.skinTone,
                body_type=appearance_profile.bodyType,
                style_type=appearance_profile.styleType,
                source_run_id=str(run_id),
                **(
                    {"face_shape_evidence": appearance_profile.face_shape_evidence}
                    if appearance_profile.face_shape_evidence is not None and not has_shared_face
                    else {}
                ),
            )

        # Step 6 (STEP 11.13): the run's learning signal, typed verbatim and
        # committed with the run (TRX-6 above is untouched).
        if self._learning_signal is not None:
            self._learning_signal.insert_look_saved(
                user_id=user_id,
                signal_type="analysis_updated",
                label="analysis_updated",
                context={"run_id": str(run_id), "run_type": "hairstyle"},
            )
            if self._activity_days is not None:
                # M10-A: today's styled-day upsert rides this same commit
                # (TRX-6 above is untouched).
                mark_styled_today(activity_days=self._activity_days, user_id=user_id)
            self._learning_signal.commit()

        return run_id


_BEARD_STYLE_LOOK_MAP: dict[str, str] = {
    "full_beard": "full_beard",
    "classic_stubble": "classic_stubble",
    "stubble": "classic_stubble",
    "goatee": "structured_goatee",
    "structured_goatee": "structured_goatee",
    "circle_beard": "structured_goatee",
    "van_dyke": "goatee_with_mustache",
    "goatee_with_mustache": "goatee_with_mustache",
    "moustache": "goatee_with_mustache",
}


def _with_beard_style(
    knowledge: KnowledgeSource, preferences: HairstylePreferences, requested_style: str
) -> HairstylePreferences:
    label = requested_style.strip().lower()
    if not label:
        return preferences
    look_id = _BEARD_STYLE_LOOK_MAP.get(label, label)
    try:
        if knowledge.lookup_grooming_look(look_id) is not None:
            return replace(preferences, preferredLookIds=preferences.preferredLookIds | {look_id})
    except KnowledgeError:
        pass
    return preferences


class CreateGroomingRun:
    """UC-?? — submit a grooming analysis (profile-only pass).

    The stored `style_profile` or valid manual grooming inputs ground the
    analysis. Without stored face attributes and without valid manual inputs
    we return ``INSUFFICIENT_USER_DATA`` rather than inventing a profile.

    STEP 11.3 — mirrors STEP 11.2 (hairstyle): the owner's existing
    `saved_looks` rows are read (PostgreSQL remains the source of truth) and
    valid saved *grooming* look IDs are mapped to
    ``HairstylePreferences.preferredLookIds`` (the existing shared preference
    type the canonical grooming engine already consumes; soft +0.03 scoring
    boost via the existing Scoring stage). ``excludedLookIds`` is
    intentionally left empty: a save is a positive signal, and the Filtering
    stage treats exclusion as a hard drop. When no `saved_looks` repo is wired
    (e.g. older callers) or the user has no valid saved grooming looks,
    behavior is identical to before (empty preferences).
    """

    def __init__(
        self,
        *,
        runs: AnalysisRunRepository,
        user_state: UserStateRepository,
        knowledge: KnowledgeSource,
        enrich: Optional[Callable[[GroomingResult], GroomingResult]] = None,
        saved_looks: Optional[SavedLookRepository] = None,
    ) -> None:
        self._runs = runs
        self._user_state = user_state
        self._knowledge = knowledge
        self._enrich = enrich
        self._saved_looks = saved_looks

    def _saved_grooming_preferences(self, *, user_id: UUID) -> HairstylePreferences:
        """Build preferences from the owner's saved grooming look IDs.

        Uses only the existing `SavedLookRepository.list_for_user()` (owner
        scoping enforced by the repository, OW-1). A saved row contributes
        iff its `look_id` is non-empty AND resolves in the existing grooming
        catalog via `lookup_grooming_look` — outfit saves (`look_id=None`),
        hairstyle IDs, unknown codes, and arbitrary titles are ignored (no
        inference from text). Failures degrade to empty preferences so the
        recommendation never breaks.
        """
        learning = owner_learning_controls(self._user_state, user_id)
        if self._saved_looks is None or not learning.enabled:
            return HairstylePreferences()
        try:
            rows, _ = self._saved_looks.list_for_user(
                user_id=user_id, page=1, page_size=100
            )
        except Exception:
            return HairstylePreferences()
        preferred: set[str] = set()
        for row in rows or []:
            if not learning.allows(getattr(row, "created_at", None)):
                continue
            look_id = row.look_id
            if not look_id:
                continue
            try:
                if self._knowledge.lookup_grooming_look(look_id) is None:
                    continue
            except Exception:
                continue
            preferred.add(look_id)
        return HairstylePreferences(preferredLookIds=frozenset(preferred))

    def __call__(
        self,
        *,
        user_id: UUID,
        idempotency_key: Optional[str] = None,
        manual_inputs: Optional[Any] = None,
    ) -> UUID:
        inputs: dict[str, Any] = {}
        if manual_inputs is not None:
            if hasattr(manual_inputs, "model_dump"):
                inputs = manual_inputs.model_dump(exclude_unset=True)
            elif isinstance(manual_inputs, dict):
                inputs = manual_inputs

        manual_face = str(inputs.get("face_shape") or inputs.get("faceShape") or "").strip()
        manual_beard = str(inputs.get("beard_style") or inputs.get("beardStyle") or "").strip()
        manual_density = str(inputs.get("beard_density") or inputs.get("beardDensity") or "").strip()
        manual_color = str(inputs.get("beard_color") or inputs.get("beardColor") or "").strip()
        manual_skin = str(inputs.get("skin_tone") or inputs.get("skinTone") or "").strip()
        manual_body = str(inputs.get("body_type") or inputs.get("bodyType") or "").strip()
        manual_style = str(inputs.get("style_type") or inputs.get("styleType") or "").strip()

        profile = (self._user_state.get_style_profile(user_id=user_id)
                   if owner_allows_shared_context(self._user_state, user_id) else {}) or {}
        facial_service = FacialProfileService(user_state=self._user_state)
        shared_profile = facial_service.profile_from_style_dict(profile)
        requested_journey = str(inputs.get("journey") or "").strip().lower()
        if requested_journey not in {"beard", "grooming"}:
            requested_journey = "beard" if (manual_beard or manual_density or manual_color) else "grooming"

        server_face = str(
            profile.get("face_shape") or shared_profile.canonical_face_shape() or ""
        ).strip()
        server_skin = str(profile.get("skin_tone") or "").strip()
        server_body = str(profile.get("body_type") or "").strip()
        server_style = str(profile.get("style_type") or "").strip()

        has_server_face = bool(server_face)
        has_manual_face = bool(manual_face)
        has_manual_grooming = requested_journey == "beard" and bool(
            manual_beard or manual_density or manual_color
        )

        if not has_server_face and not has_manual_face and not has_manual_grooming:
            raise insufficient_user_data("face")

        # Authoritative precedence: confirmed server attributes take priority;
        # transient manual inputs ground when server attributes are unmeasured.
        effective_face_shape = server_face if has_server_face else manual_face
        effective_skin_tone = server_skin if bool(server_skin) else manual_skin
        effective_body_type = server_body if bool(server_body) else manual_body
        effective_style_type = server_style if bool(server_style) else manual_style

        if idempotency_key is not None:
            existing = self._runs.get_by_idempotency(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing is not None:
                if existing.run_type != "grooming":
                    raise conflict("duplicate")
                return existing.id

        try:
            run_id = self._runs.create(
                user_id=user_id,
                run_type="grooming",
                engine_version="rules-v1",
                input_media=None,  # profile-only pass; no image (MS10.3 sealed)
                knowledge_version=knowledge_provenance(),
                idempotency_key=idempotency_key,
            )
        except IntegrityError:
            if idempotency_key is not None:
                existing = self._runs.get_by_idempotency(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    if existing.run_type != "grooming":
                        raise conflict("duplicate")
                    return existing.id
            raise

        appearance = AppearanceProfile(
            faceShape=effective_face_shape,
            skinTone=effective_skin_tone,
            bodyType=effective_body_type,
            styleType=effective_style_type,
            sourceRunId=str(run_id),
        )

        try:
            preferences = self._saved_grooming_preferences(user_id=user_id)
            if requested_journey == "beard":
                preferences = _with_beard_style(self._knowledge, preferences, manual_beard)

            result = recommend_grooming(self._knowledge, appearance, preferences)
            enrich = self._enrich or (lambda r: r)
            result = enrich(result)
        except Exception:
            # Pipeline failure → honest `failed` run (PROCESSING_FAILURE,
            # details.run_id) per §5.1/§7 — never a stuck pending run.
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id)},
                },
            )
            return run_id

        snapshot = result.to_snapshot()
        try:
            updated_fp = facial_service.mark_journey_completed(
                user_id=user_id,
                journey=requested_journey,
                source_run_id=str(run_id),
            )
            snapshot["facialProfile"] = updated_fp.to_wire_dict()
            snapshot["facialProfileAssessment"] = facial_service.assess(
                updated_fp, journey=requested_journey
            ).to_dict()
        except Exception:
            snapshot["facialProfile"] = shared_profile.to_wire_dict()
            snapshot["facialProfileAssessment"] = facial_service.assess(
                shared_profile, journey=requested_journey
            ).to_dict()

        completed = self._runs.complete(
            run_id=run_id,
            user_id=user_id,
            status="completed",
            result=snapshot,
        )
        if not completed:
            raise ApiError(
                status_code=500,
                code="DATABASE_FAILURE",
                message="Something went wrong while saving your data. Please try again.",
            )
        return run_id


class CreateGarmentRun:
    """M11 / P5.1 — submit a garment analysis (wardrobe image pass).

    Garment-typed run → image validation & EXIF normalization →
    GarmentAnalysisPort → bounding-box crop extraction → private storage →
    completed / failed run whose ``result`` is the observation snapshot.
    There is deliberately NO decision-engine step and nothing is written to
    ``user_state`` or ``wardrobe_items`` here — persisting selected wardrobe
    items happens only after explicit user confirmation.

    ``garment_port`` is REQUIRED (no default): the development/hash adapter
    must never silently back this path.
    """

    def __init__(
        self,
        *,
        runs: AnalysisRunRepository,
        garment_port: GarmentAnalysisPort,
        storage: ObjectStoragePort | None = None,
    ) -> None:
        self._runs = runs
        self._garment_port = garment_port
        self._storage = storage

    def _prepare_run(
        self, *, user_id: UUID, image: any, idempotency_key: Optional[str] = None
    ) -> tuple[UUID, bool, bytes, str, dict]:
        # Validate image content-type
        content_type = getattr(image, "content_type", None)
        if content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise validation(
                [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
            )

        # Size validation uses the declared size so oversized payloads are
        # rejected before their bytes are read into memory.
        size_bytes = getattr(image, "size", None)
        if size_bytes is not None and size_bytes > 20 * 1024 * 1024:
            raise validation(
                [{"field": "image", "error": f"image too large ({size_bytes} bytes), max 20 MB"}]
            )

        # Construct MediaRef from the actual received bytes (real SHA-256).
        content = read_image_bytes(image)
        if len(content) > 20 * 1024 * 1024:
            raise validation(
                [{"field": "image", "error": f"image too large ({len(content)} bytes), max 20 MB"}]
            )

        media_ref = build_media_ref(
            user_id=user_id,
            content_type=content_type,
            content=content,
            analyzer=getattr(self._garment_port, "adapter_id", "unknown"),
        )

        if idempotency_key is not None:
            existing = self._runs.get_by_idempotency(
                user_id=user_id, idempotency_key=idempotency_key
            )
            if existing is not None:
                if existing.run_type != "garment":
                    raise conflict("duplicate")
                if existing.input_media and media_ref:
                    existing_hash = existing.input_media.get("contentHash") or existing.input_media.get("sha256")
                    incoming_hash = media_ref.get("contentHash") or media_ref.get("sha256")
                    if existing_hash and incoming_hash and existing_hash != incoming_hash:
                        raise conflict("duplicate")
                return existing.id, True, content, content_type, media_ref

        if getattr(self._garment_port, "validates_image_signature", False):
            detected_mime = detect_magic_mime(content)
            if detected_mime is None or detected_mime != content_type:
                raise validation(
                    [{"field": "image", "error": "invalid or corrupted image file signature"}]
                )

        # Step 1: Create analysis run (pending)
        try:
            run_id = self._runs.create(
                user_id=user_id,
                run_type="garment",
                engine_version="vision-v1",
                input_media=media_ref,
                knowledge_version=knowledge_provenance(),
                idempotency_key=idempotency_key,
            )
        except IntegrityError:
            if idempotency_key is not None:
                existing = self._runs.get_by_idempotency(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    if existing.run_type != "garment":
                        raise conflict("duplicate")
                    if existing.input_media and media_ref:
                        existing_hash = existing.input_media.get("contentHash") or existing.input_media.get("sha256")
                        incoming_hash = media_ref.get("contentHash") or media_ref.get("sha256")
                        if existing_hash and incoming_hash and existing_hash != incoming_hash:
                            raise conflict("duplicate")
                    return existing.id, True, content, content_type, media_ref
            raise

        return run_id, False, content, content_type, media_ref

    def _run_analysis_and_crop(
        self,
        *,
        run_id: UUID,
        user_id: UUID,
        content: bytes,
        content_type: str,
        media_ref: dict,
    ) -> tuple[dict | None, list[tuple[str, str, bytes, dict[str, str]]]]:
        validated = None
        vlm_bytes = content
        if getattr(self._garment_port, "validates_image_signature", False):
            try:
                validated = validate_and_normalize_garment_image(content, content_type)
                vlm_bytes = validated.vlm_bytes
            except GarmentImageValidationError as exc:
                self._runs.fail(
                    run_id=run_id,
                    user_id=user_id,
                    error={
                        "code": "PROCESSING_FAILURE",
                        "message": exc.message,
                        "details": {"run_id": str(run_id), "reason": exc.reason},
                    },
                )
                return None, []

        try:
            garment_profile = self._garment_port.analyze(
                media_ref=media_ref, user_id=user_id, image_bytes=vlm_bytes
            )
        except GarmentAnalysisError as exc:
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id), "reason": exc.reason},
                },
            )
            return None, []
        except Exception:
            self._runs.fail(
                run_id=run_id,
                user_id=user_id,
                error={
                    "code": "PROCESSING_FAILURE",
                    "message": "We couldn't finish this request. Please try again.",
                    "details": {"run_id": str(run_id)},
                },
            )
            return None, []

        snapshot = replace(garment_profile, sourceRunId=str(run_id)).to_snapshot()
        crop_blobs: list[tuple[str, str, bytes, dict[str, str]]] = []
        if validated is not None and self._storage is not None:
            snapshot, crop_blobs = prepare_candidate_crops(
                validated.pil_image,
                snapshot,
                run_id=run_id,
                user_id=user_id,
            )
        return snapshot, crop_blobs

    def __call__(
        self, *, user_id: UUID, image: any, idempotency_key: Optional[str] = None
    ) -> UUID:
        run_id, is_replay, content, content_type, media_ref = self._prepare_run(
            user_id=user_id, image=image, idempotency_key=idempotency_key
        )
        if is_replay:
            return run_id

        snapshot, _ = self._run_analysis_and_crop(
            run_id=run_id,
            user_id=user_id,
            content=content,
            content_type=content_type,
            media_ref=media_ref,
        )
        if snapshot is None:
            return run_id

        completed = self._runs.complete(
            run_id=run_id,
            user_id=user_id,
            status="completed",
            result=snapshot,
        )
        if not completed:
            raise ApiError(
                status_code=500,
                code="DATABASE_FAILURE",
                message="Something went wrong while saving your data. Please try again.",
            )
        return run_id

    async def run_async(
        self, *, user_id: UUID, image: any, idempotency_key: Optional[str] = None
    ) -> UUID:
        """Async execution: runs VLM inference in a worker thread and stores private crops."""
        run_id, is_replay, content, content_type, media_ref = self._prepare_run(
            user_id=user_id, image=image, idempotency_key=idempotency_key
        )
        if is_replay:
            return run_id

        snapshot, crop_blobs = await asyncio.to_thread(
            self._run_analysis_and_crop,
            run_id=run_id,
            user_id=user_id,
            content=content,
            content_type=content_type,
            media_ref=media_ref,
        )
        if snapshot is None:
            return run_id

        if self._storage is not None and crop_blobs:
            snapshot = await persist_extraction_crops(
                self._storage, snapshot, crop_blobs
            )

        completed = self._runs.complete(
            run_id=run_id,
            user_id=user_id,
            status="completed",
            result=snapshot,
        )
        if not completed:
            raise ApiError(
                status_code=500,
                code="DATABASE_FAILURE",
                message="Something went wrong while saving your data. Please try again.",
            )
        return run_id


_EPHEMERAL_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
_EPHEMERAL_MAX_IMAGE_BYTES = 20 * 1024 * 1024
_EPHEMERAL_MAX_PROFILE_CHARS = 200


def _ephemeral_correlation_id() -> str:
    """Transient per-request correlation id for ephemeral snapshots.

    A random v4 UUID string carried as ``sourceRunId`` so the snapshot
    keeps its existing shape. It is NEVER a ``users.id`` (no users row is
    created or read), NEVER an ``analysis_runs.id`` (no run row exists),
    never persisted, and never enumerable. Clients must strip it before
    any authenticated save (the save path validates ownership itself).
    """
    return str(uuid4())


def _validate_ephemeral_image(image: any) -> None:
    """Image guards for ephemeral passes — same rules as the async passes.

    Runs before any AI work: unsupported media type or oversized payload
    → 422; unreadable/empty bytes → 422 via ``read_image_bytes``. Bytes
    are hashed and discarded by the caller, never stored or logged.
    """
    validate_upload_metadata(image, max_file_bytes=_EPHEMERAL_MAX_IMAGE_BYTES)


def _ephemeral_analyzer_failure(reason: object) -> ApiError:
    """Honest typed analyzer failure for synchronous ephemeral passes.

    The async passes record the analyzer ``reason`` on a terminal failed
    run; with no run row the reason travels as a 422 field error instead
    (INSUFFICIENT_USER_DATA precedent: semantic analysis failures stay
    422, provider crashes stay 503 via ``ai_failure``). Never a fake
    successful result.
    """
    return validation([{"field": "image", "error": str(reason or "analysis_failed")}])


class EphemeralHairstyleAnalysis:
    """D-01 STEP 1 — stateless guest hairstyle analysis (image pass only).

    Reuses the production vision port + ``recommend_hairstyle`` + enrich
    path of ``CreateHairstyleImageRun`` and returns the identical snapshot
    shape synchronously. Writes ZERO database rows: no ``analysis_runs``,
    no ``user_state`` (TRX-6 skipped), no learning signals, no activity
    days. Preferences stay empty (guests own no ``saved_looks``) —
    identical to the authenticated no-saves behavior.
    """

    def __init__(
        self,
        *,
        knowledge: KnowledgeSource,
        appearance_port: AppearanceAnalysisPort,
        enrich: Optional[Callable[[HairstyleResult], HairstyleResult]] = None,
        conditional_bundle=None,
        conditional_documents: list[dict] | None = None,
    ) -> None:
        self._knowledge = knowledge
        self._appearance_port = appearance_port
        self._enrich = enrich or enrich_hairstyle_result
        self._conditional_bundle = conditional_bundle
        self._conditional_documents = conditional_documents

    def __call__(self, *, image: any) -> dict:
        content, normalized = validate_and_normalize_upload(image)
        ephemeral_id = _ephemeral_correlation_id()
        media_ref = build_media_ref(
            user_id=UUID(ephemeral_id),
            content_type=getattr(image, "content_type"),
            content=content,
            analyzer=getattr(self._appearance_port, "adapter_id", "unknown"),
        )
        raw_mp = None
        mp_reason = None
        try:
            raw_mp, mp_reason = _assess_subject_and_mediapipe(normalized.rgb_bytes)
            appearance_profile = self._appearance_port.analyze(
                media_ref=media_ref,
                user_id=UUID(ephemeral_id),
                image_bytes=normalized.vlm_bytes,
            )
        except AppearanceAnalysisError as exc:
            raise _ephemeral_analyzer_failure(exc.reason)
        except Exception:
            raise ai_failure()
        # A measured faceShape is required — same honesty rule as the
        # async pass (which fails the run with no_face_detected).
        appearance_profile = _scan_observation(appearance_profile, ephemeral_id)
        if not appearance_profile.faceShape:
            raise _ephemeral_analyzer_failure("no_face_detected")
        try:
            result = recommend_hairstyle(self._knowledge, appearance_profile)
            result = self._enrich(result)
        except Exception:
            raise ai_failure()
        snapshot = result.to_snapshot()
        if self._conditional_bundle is not None:
            claims = resolve_conditional_guidance(
                ContextBuilder.build(legacy_appearance=appearance_profile),
                domain="hair",
                rule_ids=(
                    "rule-hairstyle-french-crop-caesar-differentiation",
                    "rule-hairstyle-natural-texture-dry-shape",
                    "rule-hairstyle-crop-fringe-length-edge-feasibility",
                ),
                receipt_bundle=self._conditional_bundle,
                corpus_documents=self._conditional_documents,
                allow_test_only=self._conditional_bundle.test_only,
            )
            if claims:
                snapshot["appearanceGuidance"] = {
                    "purpose": "conditional_guidance",
                    "customerEligible": not self._conditional_bundle.test_only,
                    "claims": claims,
                    "unknownInformation": [
                        "relaxed_dry_fall",
                        "natural_front_direction",
                        "front_cowlick_behavior",
                        "curl_pattern_and_shrinkage",
                        "desired_fringe_length_and_edge",
                    ],
                }
        _include_image_observations(snapshot, appearance_profile)
        try:
            fp = FacialProfileService().analyze_ephemeral(
                image_bytes=normalized.rgb_bytes,
                appearance_profile=appearance_profile,
                source_run_id=ephemeral_id,
                appearance_source=getattr(
                    self._appearance_port, "adapter_id", "unknown"
                ),
            )
            snapshot["facialProfile"] = fp.to_wire_dict()
        except Exception:
            pass
        _attach_quality_metadata(
            snapshot,
            normalized=normalized,
            workflow_scope="face",
            raw_mp=raw_mp,
            mp_reason=mp_reason,
            appearance_profile=appearance_profile,
        )
        return snapshot


class EphemeralOutfitAnalysis:
    """D-01 STEP 1 — stateless guest outfit/appearance analysis (S-1).

    Mirrors ``CreateOutfitRun`` steps 1–4 (validate → vision → engine →
    snapshot) without steps 5–7: no run row, no TRX-6 profile update, no
    signals, no activity day. Operates only on the request image — no
    wardrobe is read (guests own none server-side). Same snapshot shape
    as the authenticated outfit run (hairstyle-typed engine snapshot).
    """

    def __init__(
        self,
        *,
        knowledge: KnowledgeSource,
        appearance_port: AppearanceAnalysisPort,
        garment_port: GarmentAnalysisPort,
    ) -> None:
        self._knowledge = knowledge
        self._appearance_port = appearance_port
        self._garment_port = garment_port

    def __call__(self, *, image: any) -> dict:
        content, normalized = validate_and_normalize_upload(image)
        ephemeral_id = _ephemeral_correlation_id()
        user_id = UUID(ephemeral_id)
        media_ref = build_media_ref(
            user_id=user_id,
            content_type=getattr(image, "content_type"),
            content=content,
            analyzer=getattr(self._appearance_port, "adapter_id", "unknown"),
        )
        garment_media_ref = build_media_ref(
            user_id=user_id,
            content_type=getattr(image, "content_type"),
            content=content,
            analyzer=getattr(self._garment_port, "adapter_id", "unknown"),
        )

        appearance_profile = None
        appearance_reason = None
        hairstyle_result = None
        raw_mp = None
        mp_reason = None
        try:
            raw_mp, mp_reason = _assess_subject_and_mediapipe(normalized.rgb_bytes)
            analyzed_profile = self._appearance_port.analyze(
                media_ref=media_ref,
                user_id=user_id,
                image_bytes=normalized.vlm_bytes,
            )
            appearance_profile = _scan_observation(
                analyzed_profile,
                ephemeral_id,
            )
            if not (getattr(appearance_profile, "faceShape", "") or "").strip():
                raise AppearanceAnalysisError("no_face_detected")
            build_context(
                appearance=appearance_profile,
                knowledge_version=getattr(self._knowledge, "knowledge_version", ""),
            )
            hairstyle_result = recommend_hairstyle(self._knowledge, appearance_profile)
        except AppearanceAnalysisError as exc:
            appearance_reason = exc.reason
        except Exception:
            appearance_reason = "analysis_failed"

        garment_profile = None
        garment_reason = None
        try:
            garment_profile = replace(
                self._garment_port.analyze(
                    media_ref=garment_media_ref,
                    user_id=user_id,
                    image_bytes=normalized.vlm_bytes,
                ),
                sourceRunId=ephemeral_id,
            )
        except GarmentAnalysisError as exc:
            garment_reason = exc.reason
        except Exception:
            garment_reason = "analysis_failed"

        if hairstyle_result is None and garment_profile is None:
            if "analysis_failed" in (appearance_reason, garment_reason):
                raise ai_failure()
            errors = []
            if appearance_reason:
                errors.append({"field": "image", "error": appearance_reason})
            if garment_reason:
                errors.append({"field": "image", "error": garment_reason})
            raise validation(errors)

        snapshot = (
            hairstyle_result.to_snapshot() if hairstyle_result is not None else {}
        )
        _include_image_observations(snapshot, appearance_profile)
        if appearance_profile is not None:
            try:
                fp = FacialProfileService().analyze_ephemeral(
                    image_bytes=normalized.rgb_bytes,
                    appearance_profile=appearance_profile,
                    source_run_id=ephemeral_id,
                    appearance_source=getattr(
                        self._appearance_port, "adapter_id", "unknown"
                    ),
                )
                snapshot["facialProfile"] = fp.to_wire_dict()
            except Exception:
                pass
        if garment_profile is not None:
            snapshot["garment"] = garment_profile.to_snapshot()
            snapshot["outfitSummary"] = scan_outfit_summary(snapshot["garment"])
        else:
            snapshot["garment_error"] = {"reason": garment_reason}
        if appearance_reason is not None:
            snapshot["appearance_error"] = {"reason": appearance_reason}
        _attach_quality_metadata(
            snapshot,
            normalized=normalized,
            workflow_scope="face",
            raw_mp=raw_mp,
            mp_reason=mp_reason,
            appearance_profile=appearance_profile,
            appearance_reason=appearance_reason,
        )
        snapshot["profile_persistence"] = "not_applicable"
        return snapshot

class EphemeralGroomingAnalysis:
    """D-01 STEP 1 — stateless guest grooming analysis (request profile).

    Guests own no stored ``style_profile``, so the grounding profile is
    request-supplied (validated below; ``face_shape`` required, nothing
    defaulted or invented). Reuses ``recommend_grooming`` with empty
    saved-look preferences. An optional request style uses the same catalog
    mapping as authenticated Beard. The server never looks up a user. Zero rows.
    """

    def __init__(self, *, knowledge: KnowledgeSource) -> None:
        self._knowledge = knowledge

    def __call__(
        self,
        *,
        face_shape: object,
        skin_tone: object = "",
        body_type: object = "",
        style_type: object = "",
        beard_style: str = "",
    ) -> dict:
        shape = face_shape.strip() if isinstance(face_shape, str) else ""
        if not shape:
            raise validation(
                [{"field": "face_shape", "error": "face_shape is required"}]
            )
        fields = {"face_shape": shape}
        for name, value in (
            ("skin_tone", skin_tone),
            ("body_type", body_type),
            ("style_type", style_type),
        ):
            text = value.strip() if isinstance(value, str) else ""
            if len(text) > _EPHEMERAL_MAX_PROFILE_CHARS:
                raise validation(
                    [{"field": name, "error": "must be at most 200 characters"}]
                )
            fields[name] = text
        if len(shape) > _EPHEMERAL_MAX_PROFILE_CHARS:
            raise validation(
                [{"field": "face_shape", "error": "must be at most 200 characters"}]
            )
        ephemeral_id = _ephemeral_correlation_id()
        appearance = AppearanceProfile(
            faceShape=shape,
            skinTone=fields["skin_tone"],
            bodyType=fields["body_type"],
            styleType=fields["style_type"],
            sourceRunId=ephemeral_id,
            face_shape_evidence=FacialAttributeEvidence(
                value=normalize_facial_shape(shape), source="user",
            ),
        )
        try:
            result = recommend_grooming(
                self._knowledge, appearance,
                _with_beard_style(self._knowledge, HairstylePreferences(), beard_style),
            )
        except KnowledgeError:
            raise ai_failure()
        except Exception:
            raise ai_failure()
        snapshot = result.to_snapshot()
        try:
            fp = FacialProfileService().analyze_ephemeral(
                appearance_profile=appearance,
                source_run_id=ephemeral_id,
            )
            snapshot["facialProfile"] = fp.to_wire_dict()
        except Exception:
            pass
        return snapshot


class EphemeralGarmentAnalysis:
    """D-01 STEP 1 — stateless guest garment observation (M11 shape).

    Reuses the ``CreateGarmentRun`` vision + verbatim-snapshot path. The
    async pass already writes nothing but the run row, so the ephemeral
    variant drops exactly that: observation snapshot returned directly,
    zero rows (no ``user_state``, no wardrobe, no signals — unchanged).
    """

    def __init__(self, *, garment_port: GarmentAnalysisPort) -> None:
        self._garment_port = garment_port

    def __call__(self, *, image: any) -> dict:
        _validate_ephemeral_image(image)
        content = read_image_bytes(image)
        ephemeral_id = _ephemeral_correlation_id()
        media_ref = build_media_ref(
            user_id=UUID(ephemeral_id),
            content_type=getattr(image, "content_type"),
            content=content,
            analyzer=getattr(self._garment_port, "adapter_id", "unknown"),
        )
        try:
            garment_profile = self._garment_port.analyze(
                media_ref=media_ref,
                user_id=UUID(ephemeral_id),
                image_bytes=content,
            )
        except GarmentAnalysisError as exc:
            raise _ephemeral_analyzer_failure(exc.reason)
        except Exception:
            raise ai_failure()
        return replace(
            garment_profile, sourceRunId=ephemeral_id
        ).to_snapshot()


class GetAnalysisRun:
    """Read one run (owner-only; foreign/missing → 404, OW-1)."""

    def __init__(self, *, runs: AnalysisRunRepository) -> None:
        self._runs = runs

    def __call__(self, *, user_id: UUID, run_id: UUID) -> AnalysisRunRecord:
        record = self._runs.get_for_user(user_id=user_id, run_id=run_id)
        if record is None:
            raise not_found()
        return record


class ListAnalysisRuns:
    """Paged run-history summaries (no `result`/`error`)."""

    def __init__(self, *, runs: AnalysisRunRepository) -> None:
        self._runs = runs

    def __call__(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[object], int]:
        return self._runs.list_for_user(user_id=user_id, page=page, page_size=page_size)
