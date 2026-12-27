"""Users API router — endpoint #06 (`GET /v1/users/me`, `PATCH /v1/users/me`).

Owner-only read of the caller's own profile (OW-1, 404-not-403) per
`AUTH_API.md` §5.5. The response is always the authenticated user's own
identity; a valid token whose profile projection is gone → 404.
`PATCH /me` (STEP 11.6) persists `preferred_occasions` via a JSONB merge and
returns the same `ProfileView` contract as `GET /me`.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.domain.style_preferences import STORAGE_KEY

from app.api.deps import get_current_user_id, get_storage_adapter
from app.api.rate_limit import auth_rate_limit
from app.api.schemas.preference_suggestions import (
    PreferenceSuggestionsView, PreferenceSuggestionView, ReviewPreferenceSuggestion,
)
from app.api.schemas.users import (
    AttributeActionRequest,
    AttributeEvidenceView,
    LearningControlRequest,
    LearningControlsView,
    ProfileView,
    PrivacyControlRequest,
    StyleProfile,
    UpdatePreferencesRequest,
)
from app.application.auth import EraseAccount
from app.api.errors import validation
from app.application.hair_beard_review import apply_hair_beard_review
from app.application.learning_controls import update_learning_controls
from app.application.preference_suggestions import PreferenceSuggestions
from app.application.skin_body_review import apply_skin_body_review
from app.application.facial_profile import FacialProfileService
from app.application.users import (
    ApplyAttributeAction,
    GetProfile,
    PREFERENCE_KEYS,
    STYLE_PROFILE_ALIASES,
    STYLE_PROFILE_DB_KEYS,
    STYLE_PROFILE_KEYS,
    UpdatePreferences,
)
from app.domain.facial_profile import (
    ATTRIBUTE_STATUSES,
    EVIDENCE_QUALITIES,
    SharedFacialProfile,
)
from app.domain.preference_suggestions import DISMISSALS_KEY, POLICY_VERSION
from app.domain.learning_controls import KEY as LEARNING_KEY, REMOVALS_KEY, LearningControls
from app.domain.ports.repositories import UserProfileRecord, scalar_attribute_provenance
from app.domain.ports.storage import ObjectStoragePort
from app.domain.current_hair_beard import (
    BOOLEAN_FIELDS, CHOICES, DB_TO_WIRE, FIELDS, LENGTH_LIMITS, manual_length,
)
from app.domain.hair_beard_observations import REVIEW_FIELDS
from app.domain.skin_body_observations import REVIEW_FIELDS as SKIN_BODY_REVIEW_FIELDS
from app.domain import skin_body_profile as skin_body
from app.infrastructure.db.repositories import (
    AnalysisRunRepositorySQL,
    AuthRepositorySQL,
    SavedLookRepositorySQL,
    StyleChallengeRepositorySQL,
    DiscoveryEventRepositorySQL,
    WardrobeItemRepositorySQL,
    StylePreparationTaskRepositorySQL,
    StyleRealWorldActionRepositorySQL,
    StyleRoutineRepositorySQL,
    UserStateRepositorySQL,
)
from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader
from app.infrastructure.db.session import get_db
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

router = APIRouter(prefix="/v1/users", tags=["users"])


@router.get("/me/export")
def export_my_data(
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> dict:
    from app.config.settings import get_settings
    from app.infrastructure.db.personal_data_export import export_personal_data

    response.headers["Cache-Control"] = "no-store, private"
    response.headers["Content-Disposition"] = 'attachment; filename="fansivibe-personal-data.json"'
    return export_personal_data(
        db, user_id, history_enabled=get_settings().attribute_history_enabled,
    )

# Source-run metadata is read-only and separate from the scalar registry.
_BODY_DB_TO_WIRE = {db: wire for wire, db in skin_body.FIELDS.items()}
_STYLE_PROFILE_RESPONSE_KEYS = {**STYLE_PROFILE_DB_KEYS, **DB_TO_WIRE, **_BODY_DB_TO_WIRE, "source_run_id": "sourceRunId"}
# Hair type and density are optional for the appearance summary.
_COMPLETENESS_KEYS = ("face_shape", "skin_tone", "body_type", "style_type")
_WIRE_TO_DB_PREFERENCES = {wire: db for wire, db in PREFERENCE_KEYS.items()}
_WIRE_TO_DB_PREFERENCES.update(clothingSizes="clothing_sizes", preferredFitsByCategory="preferred_fits_by_category")


def _current_appearance_options() -> dict[str, dict[str, str]]:
    catalog = CatalogKnowledgeSource()
    return {
        **{
            field: {code: code.replace("_", " ").capitalize() for code in codes}
            for field, codes in {
                **CHOICES,
                **skin_body.CHOICES,
                "garmentCategories": skin_body.CATEGORIES,
                "sizeSystems": skin_body.SIZE_SYSTEMS,
                "alphaSizes": skin_body.ALPHA_SIZES,
                "fitOptions": skin_body.FITS,
                **{wire: REVIEW_FIELDS[wire][1] for wire in ("hairType", "hairDensity")},
                **{
                    wire: SKIN_BODY_REVIEW_FIELDS[wire][1]
                    for wire in ("skinTone", "bodyType")
                },
            }.items()
        },
        "currentHairstyleId": {look.id: look.name for look in catalog.retrieve_hairstyle_looks()},
        "currentBeardStyleId": {look.id: look.name for look in catalog.retrieve_grooming_looks()},
    }


def _to_style_profile(style: dict[str, Any]) -> StyleProfile:
    mapped = {
        wire: style[db_key]
        for db_key, wire in _STYLE_PROFILE_RESPONSE_KEYS.items()
        if style.get(db_key) is not None
    }
    return StyleProfile(**mapped)


def _to_preferences(preferences: dict[str, Any]) -> dict[str, Any]:
    """Map stored snake_case keys to the contract's camelCase wire keys."""
    public = {
        next(
            (wire for wire, db in _WIRE_TO_DB_PREFERENCES.items() if db == key),
            key,
        ): value
        for key, value in preferences.items()
        if key not in {"settings", "structured_goals", STORAGE_KEY, LEARNING_KEY,
                       REMOVALS_KEY, DISMISSALS_KEY, 'removed_appearance_assessments'}
    }

    if STORAGE_KEY in preferences:
        public["stylePreferences"] = preferences[STORAGE_KEY]
    item_exclusions = preferences.get("recommendation_exclusions")
    if isinstance(item_exclusions, dict):
        public["recommendationExclusions"] = {
            "wardrobeItemIds": item_exclusions.get("wardrobe_item_ids", []),
            "catalogItemIds": item_exclusions.get("catalog_item_ids", []),
        }
        public.pop("recommendation_exclusions", None)
    return public


def _attribute_evidence(
    style: dict[str, Any], facial: SharedFacialProfile | None
) -> dict[str, AttributeEvidenceView]:
    evidence = {}
    for db_key, wire_key in {**STYLE_PROFILE_DB_KEYS, **DB_TO_WIRE, **_BODY_DB_TO_WIRE}.items():
        entry = scalar_attribute_provenance(style, db_key)
        if entry is None:
            continue
        value = entry["value"]
        if db_key in skin_body.MEASUREMENTS:
            valid = skin_body.positive_cm(value) is not None
        elif wire_key in LENGTH_LIMITS:
            valid = manual_length(wire_key, value) is not None
        elif wire_key in BOOLEAN_FIELDS:
            valid = type(value) is bool
        else:
            valid = isinstance(value, str)
        if not valid:
            continue

        def optional_text(key: str) -> str | None:
            value = entry.get(key)
            return value if isinstance(value, str) and value.strip() else None

        source = optional_text("source") or "unknown"
        confirmed = entry.get("confirmed_by_user") is True
        observation_status = optional_text("status")
        status = observation_status
        if confirmed:
            status = "confirmed"
        elif source in {"legacy", "unknown"}:
            status = "unknown"
        elif status not in ATTRIBUTE_STATUSES or status == "confirmed":
            status = None

        observed_at = optional_text("observed_at")
        run_id = optional_text("source_run_id")
        analysis_at = optional_text("analysis_timestamp")
        quality = optional_text("evidence_quality")
        face = facial.face_shape if facial is not None and db_key == "face_shape" else None
        if (
            face is not None
            and run_id is not None
            and observed_at is not None
            and (face.value, face.source, face.source_run_id, face.analysis_timestamp)
            == (entry["value"], source, run_id, observed_at)
        ):
            analysis_at = face.analysis_timestamp
            quality = face.evidence_quality
        elif observation_status == "estimated" or (
            observation_status == "inferred" and optional_text("algorithm_version") is not None
        ):
            # Typed analysis evidence stores its analysis time in observed_at.
            analysis_at = analysis_at or observed_at

        confidence = entry.get("confidence")
        limitations = entry.get("limitations")
        confirmation_method = optional_text("confirmation_method")
        evidence[wire_key] = AttributeEvidenceView(
            value=entry["value"],
            source=source,
            status=status,
            confidence=confidence
            if type(confidence) in (int, float) and 0 <= confidence <= 1
            else None,
            source_run_id=run_id,
            observed_at=observed_at,
            analysis_timestamp=analysis_at,
            capture_timestamp=optional_text("capture_timestamp"),
            accepted_at=optional_text("accepted_at"),
            measurement_method=optional_text("measurement_method"),
            confirmed_by_user=confirmed,
            confirmed_at=optional_text("confirmed_at") if confirmed else None,
            confirmation_method=(
                confirmation_method if confirmation_method == "explicit" else None
            ),
            model_version=optional_text("model_version"),
            algorithm_version=optional_text("algorithm_version"),
            evidence_quality=quality if quality in EVIDENCE_QUALITIES else None,
            limitations=[value for value in limitations if isinstance(value, str)]
            if isinstance(limitations, list)
            else [],
        )
    return evidence


def _completeness(style_profile: dict[str, Any]) -> float:
    present = sum(
        1 for key in _COMPLETENESS_KEYS if style_profile.get(key) not in (None, "")
    )
    return present / len(_COMPLETENESS_KEYS)


def _record_to_schema(record: UserProfileRecord, *, saved_looks_count: int = 0, preferred_occasions: list[str] | None = None) -> ProfileView:
    style_profile = record.style_profile or {}
    preferences = record.preferences or {}

    completeness = _completeness(style_profile)
    memory_summary: dict[str, Any] = {
        "appearanceVerified": completeness == 1.0,
        "savedLooksCount": saved_looks_count,
        "preferredOccasions": preferred_occasions or _preferred_occasions_from_db(preferences),
        "appearanceConfidence": completeness,
    }

    raw_facial = style_profile.get("facial_profile")
    facial = (
        FacialProfileService.profile_from_style_dict(style_profile)
        if isinstance(raw_facial, dict) else None
    )

    return ProfileView(
        learningControls=LearningControlsView(
            enabled=(learning := LearningControls.from_preferences(preferences, respect_privacy=False)).enabled,
            evidenceCutoffAt=learning.cutoff,
        ),
        displayName=record.display_name,
        styleProfile=_to_style_profile(record.style_profile),
        preferences=_to_preferences(record.preferences),
        settings=record.settings,
        flags=record.flags,
        version=record.version,
        memorySummary=memory_summary,
        facialProfile=facial.to_wire_dict() if facial is not None else None,
        attributeEvidence=_attribute_evidence(style_profile, facial),
        currentAppearanceOptions=_current_appearance_options(),
        bodyProportions=skin_body.body_proportions(style_profile),
        structuredGoals=preferences.get("structured_goals") or [],
    )


def _preferred_occasions_from_db(preferences: dict[str, Any]) -> list[str]:
    raw = preferences.get("preferred_occasions")
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(item) for item in raw]
    return [str(raw)]


@router.get("/me/preference-suggestions", response_model=PreferenceSuggestionsView)
def get_preference_suggestions(
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> PreferenceSuggestionsView:
    response.headers["Cache-Control"] = "no-store"
    service = PreferenceSuggestions(UserStateRepositorySQL(db), BehavioralEvidenceReader(db))
    version, items, truncated = service.list(user_id)
    return PreferenceSuggestionsView(
        profileVersion=version, policyVersion=POLICY_VERSION, evidenceLimitReached=truncated,
        suggestions=[PreferenceSuggestionView.model_validate(item) for item in items],
    )


@router.post("/me/learning-controls", response_model=ProfileView)
def apply_learning_control(
    request: LearningControlRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProfileView:
    response.headers["Cache-Control"] = "no-store"
    record = update_learning_controls(
        UserStateRepositorySQL(db), owner=user_id,
        action=request.action, expected_version=request.expectedVersion,
    )
    return build_profile_view(db, record)


@router.post("/me/privacy-controls", response_model=ProfileView)
def apply_privacy_control(
    request: PrivacyControlRequest,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProfileView:
    from app.application.privacy_controls import update_privacy_controls
    response.headers["Cache-Control"] = "no-store"
    record = update_privacy_controls(
        UserStateRepositorySQL(db), owner=user_id,
        expected_version=request.expectedVersion,
        persistent=request.persistentPersonalization,
        cross_tab=request.crossTabPersonalization,
    )
    return build_profile_view(db, record)


@router.post("/me/preference-suggestions/{suggestion_id}/review", response_model=ProfileView)
def review_preference_suggestion(
    suggestion_id: UUID,
    request: ReviewPreferenceSuggestion,
    response: Response,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProfileView:
    response.headers["Cache-Control"] = "no-store"
    service = PreferenceSuggestions(UserStateRepositorySQL(db), BehavioralEvidenceReader(db))
    record = service.review(user_id, suggestion_id, request.action, request.expectedVersion)
    return build_profile_view(db, record)


@router.get(
    "/me/facial-profile",
    response_model=dict,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_my_facial_profile(
    journey: str = Query(default="initial"),
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return the authenticated user's shared facial profile and journey reuse assessment."""
    repo = UserStateRepositorySQL(db)
    GetProfile(user_state=repo)(user_id=user_id)
    service = FacialProfileService(user_state=repo)
    profile = service.get_profile(user_id=user_id)
    assessment = service.assess(profile, journey=journey)
    return {
        "facialProfile": profile.to_wire_dict(),
        "assessment": assessment.to_dict(),
    }


@router.get(
    "/me",
    response_model=ProfileView,
    responses={401: {"model": dict}, 404: {"model": dict}},
)
def get_me(
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProfileView:
    """Return the authenticated user's profile (`ProfileView`, bare)."""
    use_case = GetProfile(user_state=UserStateRepositorySQL(db))
    record = use_case(user_id=user_id)
    return build_profile_view(db, record)


@router.post(
    "/me/attribute-actions",
    response_model=ProfileView,
    responses={401: {"model": dict}, 404: {"model": dict}, 409: {"model": dict}, 422: {"model": dict}},
)
def apply_attribute_action(
    request: AttributeActionRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProfileView:
    record = ApplyAttributeAction(user_state=UserStateRepositorySQL(db))(
        user_id=user_id,
        attribute=request.attribute,
        action=request.action,
        expected_value=request.expectedValue,
        expected_version=request.expectedVersion,
        replacement_value=request.replacementValue,
    )
    return build_profile_view(db, record)


@router.patch(
    "/me",
    response_model=ProfileView,
    responses={401: {"model": dict}, 404: {"model": dict}, 422: {"model": dict}},
)
def update_me(
    request: UpdatePreferencesRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> ProfileView:
    """Persist caller preferences (preferred occasions, style archetype, settings)
    and return the updated profile (same `ProfileView` contract as `GET /me`)."""
    if request.hairBeardReview is not None:
        if request.expectedVersion is None or request.model_fields_set - {"hairBeardReview", "expectedVersion"}:
            raise validation([{
                "field": "hairBeardReview",
                "error": "Review requires expectedVersion and must be submitted separately",
            }])
        review = request.hairBeardReview
        record = apply_hair_beard_review(
            runs=AnalysisRunRepositorySQL(db), user_state=UserStateRepositorySQL(db),
            user_id=user_id, run_id=review.runId, selections=review.selections,
            expected_version=request.expectedVersion, confirm_beard_clear=review.confirmBeardClear,
        )
        return build_profile_view(db, record)
    if request.skinBodyReview is not None:
        if request.expectedVersion is None or request.model_fields_set - {"skinBodyReview", "expectedVersion"}:
            raise validation([{
                "field": "skinBodyReview",
                "error": "Review requires expectedVersion and must be submitted separately",
            }])
        review = request.skinBodyReview
        record = apply_skin_body_review(
            runs=AnalysisRunRepositorySQL(db), user_state=UserStateRepositorySQL(db),
            user_id=user_id, run_id=review.runId, selections=review.selections,
            expected_version=request.expectedVersion,
        )
        return build_profile_view(db, record)
    use_case = UpdatePreferences(
        user_state=UserStateRepositorySQL(db),
        current_style_choices=_current_appearance_options(),
        tasks=StylePreparationTaskRepositorySQL(db) if hasattr(db, "execute") else None,
        routines=StyleRoutineRepositorySQL(db) if hasattr(db, "execute") else None,
        challenges=StyleChallengeRepositorySQL(db) if hasattr(db, "execute") else None,
        actions=StyleRealWorldActionRepositorySQL(db) if hasattr(db, "execute") else None,
        wardrobe_items=WardrobeItemRepositorySQL(db) if hasattr(db, "execute") else None,
        catalog_items=DiscoveryEventRepositorySQL(db) if hasattr(db, "execute") else None,
    )
    provided = request.model_fields_set
    kwargs: dict[str, Any] = {}
    if "stylePreferences" in provided:
        if request.stylePreferences is None:
            raise validation([{"field": "stylePreferences", "error": "Submit a preference object"}])
        kwargs["style_preferences"] = request.stylePreferences.model_dump(exclude_unset=True)
    if "recommendationExclusions" in provided:
        if request.recommendationExclusions is None:
            raise validation([{"field": "recommendationExclusions", "error": "Submit an exclusion object"}])
        kwargs["recommendation_exclusions"] = request.recommendationExclusions.model_dump(exclude_unset=True)
    if "lifestyle" in provided:
        if request.lifestyle is None:
            raise validation([{"field": "lifestyle", "error": "Submit a lifestyle object"}])
        kwargs["lifestyle"] = request.lifestyle.model_dump(exclude_unset=True)
    if "practicalConstraints" in provided:
        if request.practicalConstraints is None:
            raise validation([{"field": "practicalConstraints", "error": "Submit a constraint object"}])
        kwargs["practical_constraints"] = request.practicalConstraints.model_dump(exclude_unset=True)
    if "styleDnaDetails" in provided:
        if request.styleDnaDetails is None:
            raise validation([{"field": "styleDnaDetails", "error": "Submit a details object"}])
        kwargs["style_dna_details"] = request.styleDnaDetails.model_dump(exclude_unset=True)
    if "structuredGoalEdit" in provided:
        if request.structuredGoalEdit is None:
            raise validation([{"field": "structuredGoalEdit", "error": "submit one explicit goal operation separately"}])
        goal = request.structuredGoalEdit
        kwargs["structured_goal_edit"] = goal.model_dump(
            mode="json", exclude_unset=goal.action == "edit",
        )
    if "myPlanEdit" in provided:
        if request.myPlanEdit is None:
            raise validation([{"field": "myPlanEdit", "error": "submit one explicit plan operation"}])
        kwargs["my_plan_edit"] = request.myPlanEdit.model_dump(exclude_unset=True)
    if "preferredOccasions" in provided:
        kwargs["preferred_occasions"] = request.preferredOccasions
    if "styleType" in provided:
        kwargs["style_type"] = request.styleType
    if "styleProfile" in provided and isinstance(request.styleProfile, dict):
        filtered = {}
        for key, value in request.styleProfile.items():
            if key in STYLE_PROFILE_KEYS or key in STYLE_PROFILE_ALIASES or key in FIELDS or key in DB_TO_WIRE or key in skin_body.FIELDS:
                filtered[key] = value
        if filtered:
            kwargs["style_profile"] = filtered
    if request.expectedVersion is not None:
        kwargs["expected_version"] = request.expectedVersion
    if "clothingSizes" in provided:
        kwargs["clothing_sizes"] = (
            [edit.model_dump() for edit in request.clothingSizes]
            if request.clothingSizes is not None else None
        )
    if "preferredFits" in provided:
        kwargs["preferred_fits"] = request.preferredFits
    if "appearanceGoals" in provided:
        kwargs["appearance_goals"] = request.appearanceGoals
    if "dislikes" in provided:
        kwargs["dislikes"] = request.dislikes
    if "maintenancePreference" in provided:
        kwargs["maintenance_preference"] = request.maintenancePreference
    if "maxBudget" in provided:
        kwargs["max_budget"] = request.maxBudget
    if "settings" in provided:
        kwargs["settings"] = request.settings

    record = use_case(user_id=user_id, **kwargs)
    return build_profile_view(db, record)


@router.delete(
    "/me",
    status_code=204,
    responses={
        401: {"model": dict},
        404: {"model": dict},
        429: {"model": dict},
        503: {"model": dict},
    },
)
async def delete_me(
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    storage: ObjectStoragePort = Depends(get_storage_adapter),
    _: None = Depends(auth_rate_limit),
) -> Response:
    """Erase the caller's own account, R2 media, and Genlook references (O-6, TRX-8, 204).

    Owner-only (OW-1): only the authenticated account is deleted, never
    another's. External storage/provider cleanup runs before deleting the
    user row so transient external failures are safely retryable.
    Already-gone account → 404; a retried call whose session died with
    the account answers 401 like any dead token.
    """
    await EraseAccount(auth=AuthRepositorySQL(db), storage=storage)(user_id=user_id)
    return Response(status_code=204)


def build_profile_view(db: Session, record: UserProfileRecord) -> ProfileView:
    """Render a `ProfileView` with the saved-look count and occasions summary.

    Shared by `GET /me` and `PATCH /me` so both return the identical contract.
    The auth router reuses this (same layer, same contract) so register/login
    return byte-consistent profiles with the identity read.
    """
    user_id = record.user_id
    # Compute saved looks count from the database
    saved_looks_count = 0
    try:
        saved_looks_count = SavedLookRepositorySQL(db).count_for_user(user_id=user_id)
    except Exception:
        saved_looks_count = 0

    # Extract preferred occasions from preferences
    preferred_occasions = _preferred_occasions_from_db(record.preferences or {})

    return _record_to_schema(
        record,
        saved_looks_count=saved_looks_count,
        preferred_occasions=preferred_occasions,
    )
