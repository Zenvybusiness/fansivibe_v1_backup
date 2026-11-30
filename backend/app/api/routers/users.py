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

from app.api.deps import get_current_user_id, get_storage_adapter
from app.api.rate_limit import auth_rate_limit
from app.api.schemas.users import ProfileView, StyleProfile, UpdatePreferencesRequest
from app.application.auth import EraseAccount
from app.application.facial_profile import FacialProfileService
from app.application.users import (
    GetProfile,
    PREFERENCE_KEYS,
    STYLE_PROFILE_ALIASES,
    STYLE_PROFILE_KEYS,
    UpdatePreferences,
)
from app.domain.ports.repositories import UserProfileRecord
from app.domain.ports.storage import ObjectStoragePort
from app.infrastructure.db.repositories import AuthRepositorySQL, SavedLookRepositorySQL, UserStateRepositorySQL
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/v1/users", tags=["users"])

_STYLE_PROFILE_KEYS = {
    "face_shape": "faceShape",
    "skin_tone": "skinTone",
    "body_type": "bodyType",
    "hair_type": "hairType",
    "hair_density": "hairDensity",
    "style_type": "styleType",
    "source_run_id": "sourceRunId",
}
_WIRE_TO_DB_PREFERENCES = {wire: db for wire, db in PREFERENCE_KEYS.items()}


def _to_style_profile(style: dict[str, Any]) -> StyleProfile:
    mapped = {
        wire: style[db_key]
        for db_key, wire in _STYLE_PROFILE_KEYS.items()
        if style.get(db_key) is not None
    }
    return StyleProfile(**mapped)


def _to_preferences(preferences: dict[str, Any]) -> dict[str, Any]:
    """Map stored snake_case keys to the contract's camelCase wire keys."""
    return {
        next(
            (wire for wire, db in _WIRE_TO_DB_PREFERENCES.items() if db == key),
            key,
        ): value
        for key, value in preferences.items()
        if key != "settings"
    }


def _completeness(style_profile: dict[str, Any]) -> float:
    keys = ["face_shape", "skin_tone", "body_type", "style_type"]
    present = sum(1 for k in keys if style_profile.get(k) not in (None, ""))
    return present / len(keys)


def _record_to_schema(record: UserProfileRecord, *, saved_looks_count: int = 0, preferred_occasions: list[str] | None = None) -> ProfileView:
    style_profile = record.style_profile or {}
    preferences = record.preferences or {}

    memory_summary: dict[str, Any] = {
        "appearanceVerified": all(
            style_profile.get(k) not in (None, "") for k in
            ["face_shape", "skin_tone", "body_type", "style_type"]
        ),
        "savedLooksCount": saved_looks_count,
        "preferredOccasions": preferred_occasions or _preferred_occasions_from_db(preferences),
        "appearanceConfidence": _completeness(style_profile),
    }

    facial_profile_wire: dict[str, Any] | None = None
    if isinstance(style_profile.get("facial_profile"), dict):
        from app.domain.facial_profile import SharedFacialProfile

        facial_profile_wire = SharedFacialProfile.from_dict(
            style_profile["facial_profile"]
        ).to_wire_dict()

    return ProfileView(
        displayName=record.display_name,
        styleProfile=_to_style_profile(record.style_profile),
        preferences=_to_preferences(record.preferences),
        settings=record.settings,
        flags=record.flags,
        version=record.version,
        memorySummary=memory_summary,
        facialProfile=facial_profile_wire,
    )


def _preferred_occasions_from_db(preferences: dict[str, Any]) -> list[str]:
    raw = preferences.get("preferred_occasions")
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(item) for item in raw]
    return [str(raw)]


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
    use_case = UpdatePreferences(user_state=UserStateRepositorySQL(db))
    provided = request.model_fields_set
    kwargs: dict[str, Any] = {}
    if "preferredOccasions" in provided:
        kwargs["preferred_occasions"] = request.preferredOccasions
    if "styleType" in provided:
        kwargs["style_type"] = request.styleType
    if "styleProfile" in provided and isinstance(request.styleProfile, dict):
        filtered = {}
        for key, value in request.styleProfile.items():
            if key in STYLE_PROFILE_KEYS or key in STYLE_PROFILE_ALIASES:
                filtered[key] = value
        if filtered:
            kwargs["style_profile"] = filtered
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