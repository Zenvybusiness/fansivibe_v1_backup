"""Application use cases — user/profile surface (M2, UC-6).

Each use case is a thin orchestration unit that composes the repository ports
and raises typed `ApiError`s on failure. Business rules live here, not in the
routers (BA-7).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Literal, Optional
from uuid import UUID, uuid4

from app.api.errors import conflict, not_found, validation
from app.data.catalog import KNOWLEDGE_OCCASIONS
from app.domain.attribute_history import (
    AttributeEventKind,
    AttributeHistoryEvidence,
    AttributeHistoryOperation,
    history_evidence_from_facial,
)
from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.current_hair_beard import (
    BOOLEAN_FIELDS, CHOICES, DB_TO_WIRE, FIELDS, LENGTH_LIMITS, manual_length,
)
from app.domain import skin_body_profile as skin_body
from app.domain.structured_goals import apply_goal_edit
from app.domain.style_progress import (
    GOAL_STATUSES,
    find_goal_by_id,
    validate_goal_transition,
)
from app.domain.style_preferences import STORAGE_KEY, merge_preferences
from app.domain.learning_controls import REMOVALS_KEY
from app.domain.preference_suggestions import (
    PROVENANCE_KEY,
    reconcile_manual_preference_provenance,
    removed_preferences,
)
from app.domain.lifestyle import STORAGE_KEY as LIFESTYLE_KEY, merge_lifestyle
from app.domain import style_dna_details as dna_details
from app.domain import my_plans
from app.domain.practical_constraints import BUDGET_KEYS, validate_budget
from app.domain.ports.repositories import (
    StyleChallengeRepository,
    StylePreparationTaskRepository,
    StyleRealWorldActionRepository,
    StyleRoutineRepository,
    UserProfileRecord,
    UserStateRepository,
    scalar_attribute_provenance,
)
from app.domain.style_scalars import (
    STYLE_PROFILE_ALIASES,
    STYLE_PROFILE_DB_KEYS,
    STYLE_PROFILE_KEYS,
    _STYLE_SCALARS,
    _StyleScalar,
)


class GetProfile:
    """UC-6 — `GET /v1/users/me`.

    Returns the caller's own profile projection (owner-only, OW-1). A valid
    token whose account/profile projection is gone resolves to `404` per
    `AUTH_API.md` §5.5 — never an existence oracle on another user.
    """

    def __init__(self, *, user_state: UserStateRepository) -> None:
        self._user_state = user_state

    def __call__(self, *, user_id: UUID) -> UserProfileRecord:
        record = self._user_state.get_profile(user_id=user_id)
        if record is None:
            raise not_found()
        return record


class _Unset:
    pass


UNSET = _Unset()
_UNSET = UNSET


PREFERENCE_KEYS = {
    "preferredOccasions": "preferred_occasions",
    "appearanceGoals": "appearance_goals",
    "dislikes": "dislikes",
    "maintenancePreference": "maintenance_preference",
    "maxBudget": "max_budget",
    "minBudget": "min_budget",
    "budgetCurrency": "budget_currency",
    "dailyStylingMinutes": "daily_styling_minutes",
    "weeklyMaintenanceMinutes": "weekly_maintenance_minutes",
    "appearanceBoundaries": "appearance_boundaries",
    "practicalRestrictions": "practical_restrictions",
}
PREFERENCE_ALIASES = {snake: snake for snake in PREFERENCE_KEYS.values()}

_MAINTENANCE_CHOICES = frozenset({"low", "medium", "high"})
_TEXT_LIMITS = {"appearance_goals": 500, "dislikes": 500}


def _choice(
    field: str,
    value: Any,
    errors: list[dict[str, str]],
    *,
    choices: frozenset[str],
    aliases: dict[str, str] | None = None,
) -> Any:
    if value is None:
        return None
    if not isinstance(value, str):
        errors.append({"field": field, "error": "must be a supported value"})
        return None
    normalized = value.strip().lower().replace(" ", "_").replace("-", "_")
    if aliases:
        normalized = aliases.get(normalized, normalized)
    if normalized not in choices:
        errors.append({"field": field, "error": "must be a supported value"})
        return None
    return normalized


def _text(field: str, value: Any, errors: list[dict[str, str]]) -> Any:
    if value is None:
        return None
    if not isinstance(value, str):
        errors.append({"field": field, "error": "must be a string"})
        return None
    clean = value.strip()
    if len(clean) > _TEXT_LIMITS[field]:
        errors.append(
            {"field": field, "error": f"must be at most {_TEXT_LIMITS[field]} characters"}
        )
        return None
    return clean or None


def _budget(value: Any, errors: list[dict[str, str]]) -> Any:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append({"field": "maxBudget", "error": "must be a number"})
        return None
    if not 0 <= value <= 1_000_000:
        errors.append({"field": "maxBudget", "error": "must be between 0 and 1000000"})
        return None
    return float(value)


def _normalize_style_scalar(
    field: str, value: Any, errors: list[dict[str, str]], wire: str
) -> str | None:
    scalar = _STYLE_SCALARS[field]
    if scalar.choices is not None:
        return _choice(field, value, errors, choices=scalar.choices, aliases=scalar.aliases)
    if value is None:
        return None
    if not isinstance(value, str):
        errors.append({"field": wire, "error": "must be a string"})
        return None
    return value.strip() or None


def _explicit_face_profile(
    raw: Any, evidence: dict[str, Any]
) -> dict[str, Any]:
    # Older profiles store their subjects directly at the root.
    profile = dict(raw) if isinstance(raw, dict) else {"subjects": {}}
    subjects = profile.get("subjects")
    if isinstance(subjects, dict):
        return {**profile, "subjects": {**subjects, "face_shape": evidence}}
    return {**profile, "face_shape": evidence}


def _existing_observation(provenance: dict[str, Any]) -> FacialAttributeEvidence:
    observation = dict(provenance)
    confidence = observation.get("confidence")
    if type(confidence) not in (int, float) or not 0 <= confidence <= 1:
        observation["confidence"] = None
    if observation.get("analysis_timestamp") is None and (
        observation.get("status") == "estimated"
        or (observation.get("status") == "inferred" and observation.get("algorithm_version"))
    ):
        observation["analysis_timestamp"] = observation.get("observed_at")
    return FacialAttributeEvidence.from_dict(observation)


def _observed_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.utcoffset() is not None else None


class ApplyAttributeAction:
    """Verify or replace an accepted scalar at a locked profile version."""

    def __init__(self, *, user_state: UserStateRepository) -> None:
        self._user_state = user_state

    def __call__(
        self,
        *,
        user_id: UUID,
        attribute: str,
        action: Literal["confirm", "correct"],
        expected_value: str,
        expected_version: int,
        replacement_value: str | None,
    ) -> UserProfileRecord:
        field = STYLE_PROFILE_KEYS.get(attribute) or STYLE_PROFILE_ALIASES.get(attribute)
        if field is None:
            raise validation([{"field": "attribute", "error": "must be a canonical scalar"}])
        confirming = action == "confirm"
        errors: list[dict[str, str]] = []
        replacement = _normalize_style_scalar(field, replacement_value, errors, "replacementValue")
        if not confirming and replacement is None:
            raise validation(errors or [{"field": "replacementValue", "error": "must be nonempty"}])
        kind = AttributeEventKind.CONFIRMATION if confirming else AttributeEventKind.CORRECTION
        operation = AttributeHistoryOperation(key=uuid4())

        def prepare(version: int, style: dict) -> tuple[dict, AttributeHistoryEvidence] | None:
            if version != expected_version:
                raise conflict("stale_profile")
            provenance = scalar_attribute_provenance(style, field)
            if provenance is None:
                raise not_found()
            current = provenance["value"]
            if current != expected_value:
                raise conflict("stale_attribute")
            stamp = datetime.now(timezone.utc)
            if confirming:
                if _normalize_style_scalar(field, current, errors, "expectedValue") is None:
                    raise validation(errors or [{"field": "expectedValue", "error": "must be a supported value"}])
                if provenance.get("confirmation_method") == "explicit" and provenance.get("confirmed_by_user") is True:
                    return None
                accepted = current
                observation = _existing_observation(provenance)
                provenance.update(
                    confirmed_by_user=True, confirmed_at=stamp.isoformat(),
                    confirmation_method="explicit",
                )
                evidence = replace(observation, status="confirmed", confirmed_by_user=True)
            else:
                if replacement == current:
                    raise validation([{"field": "replacementValue", "error": "must change the accepted value"}])
                accepted = replacement
                provenance = {
                    "value": accepted, "source": "user", "status": "unknown",
                    "observed_at": stamp.isoformat(), "confirmed_by_user": False,
                    "entry_method": "explicit_correction",
                }
                evidence = FacialAttributeEvidence(value=accepted, source="user")

            patch = {field: accepted, f"_provenance_{field}": provenance}
            if field == "face_shape":
                raw = style.get("facial_profile")
                facial_evidence = evidence.to_dict()
                if confirming and isinstance(raw, dict):
                    subjects = raw.get("subjects")
                    old = (subjects if isinstance(subjects, dict) else raw).get("face_shape")
                    if isinstance(old, dict) and all(
                        old.get(key) == provenance.get(key) for key in ("value", "source", "source_run_id")
                    ):
                        # Preserve matching supporting evidence and original timestamps.
                        facial_evidence = {**old, "status": "confirmed", "confirmed_by_user": True}
                patch["facial_profile"] = _explicit_face_profile(raw, facial_evidence)

            history = history_evidence_from_facial(evidence)
            return patch, history.model_copy(update={
                "observed_at": _observed_time(provenance.get("observed_at")),
                "confirmed_at": stamp if confirming else None,
            })

        record = self._user_state.apply_attribute_action(
            user_id=user_id, attribute=field, operation=operation, kind=kind, prepare=prepare,
        )
        if record is None:
            raise not_found()
        return record


def _contextual_clothing_patch(
    current: dict, *, clothing_sizes: Any, preferred_fits: Any,
) -> dict:
    patch = {}
    if clothing_sizes is not UNSET:
        sizes = {
            skin_body.size_key(row): row
            for row in current.get("clothing_sizes") or []
        }
        seen = set()
        for edit in clothing_sizes or []:
            row = skin_body.normalize_size(edit)
            if row is None or (key := skin_body.size_key(row)) in seen:
                raise validation([{"field": "clothingSizes", "error": "Invalid size or duplicate context"}])
            seen.add(key)
            if row["sizeLabel"] is None:
                sizes.pop(key, None)
            elif key not in sizes or sizes[key]["sizeLabel"] != row["sizeLabel"]:
                sizes[key] = row
        if clothing_sizes is None or seen:
            patch["clothing_sizes"] = list(sizes.values()) if clothing_sizes is not None and sizes else None
    if preferred_fits is not UNSET:
        fits = dict(current.get("preferred_fits_by_category") or {})
        for category, fit in (preferred_fits or {}).items():
            if category not in skin_body.CATEGORIES or (fit is not None and fit not in skin_body.FITS):
                raise validation([{"field": "preferredFits", "error": "Unsupported category or fit"}])
            if fit is None:
                fits.pop(category, None)
            else:
                fits[category] = fit
        if preferred_fits is None or preferred_fits:
            patch["preferred_fits_by_category"] = fits if preferred_fits is not None and fits else None
    return patch


class UpdatePreferences:
    """PATCH /v1/users/me — validate and persist sparse profile patches.

    Omitted fields remain untouched. A field explicitly supplied as null is
    cleared. Style-profile fields, preferences, and settings merge without
    replacing sibling keys; the SQL adapter applies all three in one
    owner-scoped update.
    """

    def __init__(
        self, *, user_state: UserStateRepository,
        current_style_choices: dict[str, dict[str, str]] | None = None,
        tasks: StylePreparationTaskRepository | None = None,
        routines: StyleRoutineRepository | None = None,
        challenges: StyleChallengeRepository | None = None,
        actions: StyleRealWorldActionRepository | None = None,
        wardrobe_items: Any | None = None,
        catalog_items: Any | None = None,
    ) -> None:
        self._user_state = user_state
        self._current_style_choices = current_style_choices or {}
        self._tasks = tasks
        self._routines = routines
        self._challenges = challenges
        self._actions = actions
        self._wardrobe_items = wardrobe_items
        self._catalog_items = catalog_items

    def __call__(
        self,
        *,
        user_id: UUID,
        preferred_occasions: Any = UNSET,
        style_type: Any = UNSET,
        style_profile: Any = UNSET,
        appearance_goals: Any = UNSET,
        dislikes: Any = UNSET,
        maintenance_preference: Any = UNSET,
        max_budget: Any = UNSET,
        settings: Any = UNSET,
        expected_version: int | None = None,
        clothing_sizes: Any = UNSET,
        preferred_fits: Any = UNSET,
        structured_goal_edit: dict | None = None,
        style_preferences: dict | None = None,
        lifestyle: dict | None = None,
        practical_constraints: dict | None = None,
        style_dna_details: dict | None = None,
        recommendation_exclusions: dict | None = None,
        my_plan_edit: dict | None = None,
    ) -> UserProfileRecord:
        errors: list[dict[str, str]] = []
        style_patch: dict[str, Any] = {}
        current_appearance: dict[str, Any] = {}
        style_clear: set[str] = set()
        preferences_patch: dict[str, Any] = {}
        preferences_clear: set[str] = set()
        settings_patch: dict[str, Any] = {}
        clear_settings = False

        def apply_style(field: str, value: Any, wire: str) -> None:
            previous_errors = len(errors)
            cleaned = _normalize_style_scalar(field, value, errors, wire)
            if _STYLE_SCALARS[field].choices is None and len(errors) != previous_errors:
                return
            if cleaned is None:
                style_clear.add(field)
            else:
                style_patch[field] = cleaned

        if preferred_occasions is not UNSET:
            if preferred_occasions is None:
                pass
            elif not isinstance(preferred_occasions, list) or any(
                not isinstance(item, str) for item in preferred_occasions
            ):
                errors.append(
                    {
                        "field": "preferredOccasions",
                        "error": "must be a list of strings",
                    }
                )
            else:
                occasions = [item.strip() for item in preferred_occasions]
                if any(not item for item in occasions):
                    errors.append(
                        {"field": "preferredOccasions", "error": "must not contain blank selections"}
                    )
                else:
                    allowed_occasions = {item["code"] for item in KNOWLEDGE_OCCASIONS}
                    unknown = [item for item in occasions if item not in allowed_occasions]
                    if unknown:
                        errors.append({
                            "field": "preferredOccasions",
                            "error": "contains an unsupported occasion code",
                        })
                    elif occasions:
                        get_locked_profile = getattr(
                            self._user_state, "get_profile_for_update", None,
                        )
                        current = (
                            get_locked_profile(user_id=user_id)
                            if callable(get_locked_profile)
                            else self._user_state.get_profile(user_id=user_id)
                        )
                        if current is None:
                            raise not_found()
                        existing = current.preferences.get("preferred_occasions", [])
                        existing = (
                            [item for item in existing if isinstance(item, str)]
                            if isinstance(existing, list)
                            else []
                        )
                        merged = list(dict.fromkeys([*existing, *occasions]))
                        if merged != existing:
                            preferences_patch["preferred_occasions"] = merged

        if style_type is not UNSET:
            apply_style("style_type", style_type, "styleType")

        if style_profile is not UNSET:
            if not isinstance(style_profile, dict):
                errors.append(
                    {"field": "styleProfile", "error": "must be a dictionary"}
                )
            else:
                for wire, value in style_profile.items():
                    if wire in skin_body.FIELDS:
                        field = skin_body.FIELDS[wire]
                        if value is None:
                            current_appearance[field] = None
                        elif field in skin_body.MEASUREMENTS:
                            number = skin_body.positive_cm(value)
                            if number is None:
                                errors.append({"field": f"styleProfile.{wire}", "error": "must be a finite positive number in centimetres"})
                            else:
                                current_appearance[field] = number
                        elif isinstance(value, str) and value in skin_body.CHOICES[wire]:
                            current_appearance[field] = value
                        else:
                            errors.append({"field": f"styleProfile.{wire}", "error": "unsupported value"})
                        continue
                    canonical = DB_TO_WIRE.get(wire, wire)
                    if canonical in FIELDS:
                        field = FIELDS[canonical]
                        choices = CHOICES.get(canonical, self._current_style_choices.get(canonical, {}))
                        normalized = value
                        if canonical in LENGTH_LIMITS:
                            normalized = manual_length(canonical, value) if value is not None else None
                            valid = value is None or normalized is not None
                        elif canonical in BOOLEAN_FIELDS:
                            valid = value is None or type(value) is bool
                        else:
                            valid = value is None or (
                                isinstance(value, str) and value in choices
                            )
                        if not valid or (
                            field in current_appearance and current_appearance[field] != normalized
                        ):
                            errors.append({"field": f"styleProfile.{canonical}", "error": "invalid or conflicting value"})
                        else:
                            current_appearance[field] = normalized
                        continue
                    if wire == "sourceRunId" or wire == "source_run_id":
                        continue
                    field = STYLE_PROFILE_KEYS.get(wire) or STYLE_PROFILE_ALIASES.get(wire)
                    if field is not None:
                        apply_style(field, value, wire)

        if appearance_goals is not UNSET:
            cleaned = _text("appearance_goals", appearance_goals, errors)
            if cleaned is None:
                preferences_clear.add("appearance_goals")
            else:
                preferences_patch["appearance_goals"] = cleaned

        if dislikes is not UNSET:
            cleaned = _text("dislikes", dislikes, errors)
            if cleaned is None:
                preferences_clear.add("dislikes")
            else:
                preferences_patch["dislikes"] = cleaned

        if maintenance_preference is not UNSET:
            cleaned = _choice(
                "maintenance_preference",
                maintenance_preference,
                errors,
                choices=_MAINTENANCE_CHOICES,
            )
            if cleaned is None:
                preferences_clear.add("maintenance_preference")
            else:
                preferences_patch["maintenance_preference"] = cleaned

        if max_budget is not UNSET:
            cleaned = _budget(max_budget, errors)
            if cleaned is None:
                preferences_clear.add("max_budget")
            else:
                preferences_patch["max_budget"] = cleaned

        if settings is not UNSET:
            if settings is None:
                clear_settings = True
            elif not isinstance(settings, dict):
                errors.append(
                    {
                        "field": "settings",
                        "error": "must be a dictionary",
                    }
                )
            else:
                settings_patch = dict(settings)
                protected_identity_keys = {
                    'username', 'profilephoto', 'profilephotourl', 'avatar', 'avatarurl',
                    'profileimage', 'profileimageurl',
                }
                if any(str(key).lower().replace('_', '').replace('-', '') in protected_identity_keys
                       for key in settings_patch):
                    errors.append({'field': 'settings', 'error': 'Identity editing is temporarily unavailable.'})
                if "timezone" in settings_patch:
                    tz_val = settings_patch["timezone"]
                    if tz_val is not None:
                        if not isinstance(tz_val, str) or not tz_val.strip():
                            errors.append(
                                {
                                    "field": "settings.timezone",
                                    "error": "must be a valid IANA timezone name",
                                }
                            )
                        else:
                            from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

                            try:
                                ZoneInfo(tz_val.strip())
                                settings_patch["timezone"] = tz_val.strip()
                            except (ZoneInfoNotFoundError, KeyError, ValueError):
                                errors.append(
                                    {
                                        "field": "settings.timezone",
                                        "error": "must be a valid IANA timezone name",
                                    }
                                )
                for loc_key in ("weather_location", "weatherLocation", "location"):
                    if loc_key in settings_patch:
                        loc_val = settings_patch[loc_key]
                        if loc_val is not None and not isinstance(loc_val, dict):
                            errors.append(
                                {
                                    "field": f"settings.{loc_key}",
                                    "error": "must be a dictionary",
                                }
                            )
                        elif isinstance(loc_val, dict):
                            sanitized_loc = dict(loc_val)
                            c_val = sanitized_loc.get("city")
                            if c_val is not None:
                                if not isinstance(c_val, str) or len(c_val) > 100:
                                    errors.append(
                                        {
                                            "field": f"settings.{loc_key}.city",
                                            "error": "must be a string up to 100 characters",
                                        }
                                    )
                                else:
                                    sanitized_loc["city"] = c_val.strip()
                            lat_key = (
                                "latitude" if "latitude" in sanitized_loc else "lat"
                            )
                            lon_key = (
                                "longitude" if "longitude" in sanitized_loc else "lon"
                            )
                            for key, low, high in (
                                (lat_key, -90.0, 90.0),
                                (lon_key, -180.0, 180.0),
                            ):
                                if key not in sanitized_loc or sanitized_loc[key] is None:
                                    continue
                                coord = sanitized_loc[key]
                                if (
                                    not isinstance(coord, (int, float))
                                    or isinstance(coord, bool)
                                ):
                                    errors.append(
                                        {
                                            "field": f"settings.{loc_key}.{key}",
                                            "error": "must be a numeric coordinate",
                                        }
                                    )
                                elif not (low <= float(coord) <= high):
                                    errors.append(
                                        {
                                            "field": f"settings.{loc_key}.{key}",
                                            "error": f"must be between {low} and {high}",
                                        }
                                    )
                                else:
                                    sanitized_loc[key] = round(float(coord), 2)
                            settings_patch[loc_key] = sanitized_loc

        contextual = clothing_sizes is not UNSET or preferred_fits is not UNSET
        if (current_appearance or contextual or structured_goal_edit is not None) and expected_version is None:
            errors.append({"field": "expectedVersion", "error": "required for this profile update"})
        if style_preferences is not None and expected_version is None:
            errors.append({"field": "expectedVersion", "error": "required for style preferences"})
        if recommendation_exclusions is not None and expected_version is None:
            errors.append({"field": "expectedVersion", "error": "required for recommendation exclusions"})
        if lifestyle is not None and expected_version is None:
            errors.append({"field": "expectedVersion", "error": "required for lifestyle"})
        if practical_constraints is not None:
            if expected_version is None:
                errors.append({"field": "expectedVersion", "error": "required for practical constraints"})
            if max_budget is not UNSET:
                errors.append({"field": "maxBudget", "error": "submit maximum budget through one write path"})
            preferences_patch.update({
                PREFERENCE_KEYS[key]: value for key, value in practical_constraints.items()
            })
        if errors:
            raise validation(errors)
        if (
            contextual
            or structured_goal_edit is not None
            or style_preferences is not None
            or recommendation_exclusions is not None
            or lifestyle is not None
            or practical_constraints is not None
        ):
            if structured_goal_edit is not None:
                # Serialize goal edits/removals with concurrent preparation-task
                # creation on the same owner's UserState row.
                lock_profile = getattr(self._user_state, "get_profile_for_update", None)
                record = (
                    lock_profile(user_id=user_id)
                    if callable(lock_profile)
                    else self._user_state.get_profile(user_id=user_id)
                )
            else:
                record = self._user_state.get_profile(user_id=user_id)
            if record is None:
                raise not_found()
            if record.version != expected_version:
                raise conflict("stale_profile")
            if style_preferences:
                existing_prefs = record.preferences.get(STORAGE_KEY)
                merged_prefs = merge_preferences(
                    existing_prefs, style_preferences,
                )
                if merged_prefs != (existing_prefs or {}):
                    preferences_patch[STORAGE_KEY] = merged_prefs
                    preferences_patch[PROVENANCE_KEY] = reconcile_manual_preference_provenance(
                        record.preferences, merged_prefs, now=datetime.now(timezone.utc),
                    )
                    removed = removed_preferences(record.preferences, merged_prefs)
                    if removed:
                        preferences_patch[REMOVALS_KEY] = removed
            if recommendation_exclusions is not None:
                current_exclusions = record.preferences.get("recommendation_exclusions")
                merged_exclusions = dict(current_exclusions) if isinstance(current_exclusions, dict) else {}
                submitted_wardrobe_ids = None
                submitted_catalog_ids = None
                for wire, key in (("wardrobeItemIds", "wardrobe_item_ids"), ("catalogItemIds", "catalog_item_ids")):
                    if wire not in recommendation_exclusions:
                        continue
                    values = recommendation_exclusions[wire] or []
                    normalized = sorted({str(value) for value in values})
                    merged_exclusions[key] = normalized
                    if key == "wardrobe_item_ids":
                        submitted_wardrobe_ids = values
                    else:
                        submitted_catalog_ids = values
                if submitted_wardrobe_ids:
                    if self._wardrobe_items is None or len(self._wardrobe_items.get_by_ids(user_id=user_id, item_ids=submitted_wardrobe_ids)) != len(set(submitted_wardrobe_ids)):
                        raise validation([{"field": "recommendationExclusions.wardrobeItemIds", "error": "Use only wardrobe items owned by this account"}])
                if submitted_catalog_ids:
                    if self._catalog_items is None or self._catalog_items.get_existing_product_ids(set(submitted_catalog_ids)) != set(submitted_catalog_ids):
                        raise validation([{"field": "recommendationExclusions.catalogItemIds", "error": "Use existing catalog item identifiers"}])
                preferences_patch["recommendation_exclusions"] = merged_exclusions
            if lifestyle is not None:
                current_lifestyle = record.preferences.get(LIFESTYLE_KEY)
                merged_lifestyle = merge_lifestyle(current_lifestyle, lifestyle)
                if merged_lifestyle or current_lifestyle is not None:
                    preferences_patch[LIFESTYLE_KEY] = merged_lifestyle
            if contextual:
                preferences_patch.update(_contextual_clothing_patch(
                    record.preferences, clothing_sizes=clothing_sizes, preferred_fits=preferred_fits,
                ))
            if structured_goal_edit is not None:
                existing_goals = record.preferences.get("structured_goals") or []
                action = structured_goal_edit.get("action")
                if action == "create":
                    next_status = (structured_goal_edit.get("fields") or {}).get("status", "planned")
                    if next_status not in GOAL_STATUSES:
                        raise validation([{"field": "status", "error": "unsupported goal status"}])
                elif action == "edit":
                    fields = structured_goal_edit.get("fields") or {}
                    if "status" in fields and fields["status"] is not None:
                        target_goal = find_goal_by_id(existing_goals, structured_goal_edit["goalId"])
                        if target_goal is not None:
                            validate_goal_transition(
                                target_goal.get("status", "planned"),
                                fields["status"],
                            )
                elif action == "remove" and (
                    self._tasks is not None
                    or self._routines is not None
                    or self._challenges is not None
                    or self._actions is not None
                ):
                    goal_uuid = UUID(str(structured_goal_edit["goalId"]))
                    if find_goal_by_id(existing_goals, goal_uuid) is not None:
                        if self._tasks is not None:
                            linked_tasks = self._tasks.list_for_user(
                                user_id=user_id,
                                goal_id=goal_uuid,
                                include_archived=True,
                            )
                            if linked_tasks:
                                raise conflict("goal_has_preparation_tasks")
                        if self._routines is not None:
                            linked_routines = self._routines.list_for_user(
                                user_id=user_id,
                                include_archived=True,
                            )
                            if any(r.goal_id == goal_uuid for r in linked_routines):
                                raise conflict("goal_has_routines")
                        if self._challenges is not None:
                            linked_challenges = self._challenges.list_for_user(user_id=user_id)
                            if any(c.goal_id == goal_uuid and c.status != "withdrawn" for c in linked_challenges):
                                raise conflict("goal_has_challenges")
                        if self._actions is not None:
                            linked_actions = self._actions.list_for_user(
                                user_id=user_id, include_withdrawn=False
                            )
                            if any(a.goal_id == goal_uuid for a in linked_actions):
                                raise conflict("goal_has_actions")
                preferences_patch["structured_goals"] = apply_goal_edit(
                    existing_goals, structured_goal_edit,
                )

        now_iso = datetime.now(timezone.utc).isoformat()
        for field in list(style_clear):
            style_patch.pop(field, None)
            style_patch.pop(f"_provenance_{field}", None)
            style_patch[field] = None
            style_patch[f"_provenance_{field}"] = None
        for field, value in list(style_patch.items()):
            if field.startswith("_provenance_") or value is None:
                continue
            style_patch[f"_provenance_{field}"] = {
                "value": value,
                "source": "user",
                "source_run_id": None,
                "confidence": None,
                "observed_at": now_iso,
                "confirmed_by_user": False,
                "confirmed_at": None,
            }
        for field in preferences_clear:
            preferences_patch.pop(field, None)
            preferences_patch[field] = None
        if clear_settings:
            settings_patch = {"__clear__": True}
        if BUDGET_KEYS & preferences_patch.keys():
            current = self._user_state.get_profile(user_id=user_id)
            if current is None:
                raise not_found()
            if expected_version is not None and current.version != expected_version:
                raise conflict("stale_profile")
            validate_budget(current.preferences, preferences_patch)

        if style_dna_details is not None:
            current = self._user_state.get_profile(user_id=user_id)
            if current is None:
                raise not_found()
            if expected_version is not None and current.version != expected_version:
                raise conflict("stale_profile")
            preferences_patch[dna_details.STORAGE_KEY] = dna_details.merge_details(
                current.preferences.get(dna_details.STORAGE_KEY),
                style_dna_details,
            )

        if my_plan_edit is not None:
            current = self._user_state.get_profile(user_id=user_id)
            if current is None:
                raise not_found()
            if expected_version is not None and current.version != expected_version:
                raise conflict("stale_profile")
            existing = current.preferences.get(my_plans.STORAGE_KEY)
            preferences_patch[my_plans.STORAGE_KEY] = my_plans.apply_plan_edit(
                list(existing) if isinstance(existing, list) else [],
                my_plan_edit,
            )
            from app.domain.outcome_learning import authorize_outcomes
            preferences_patch[my_plans.STORAGE_KEY] = authorize_outcomes(
                list(existing) if isinstance(existing, list) else [],
                preferences_patch[my_plans.STORAGE_KEY], current.preferences,
            )

        atomic_update = getattr(self._user_state, "update_profile", None)
        if callable(atomic_update):
            appearance_args = {
                "current_appearance": current_appearance,
                "expected_version": expected_version,
            } if current_appearance or expected_version is not None else {}
            updated = atomic_update(
                user_id=user_id,
                style_profile=style_patch,
                preferences=preferences_patch,
                settings=settings_patch,
                **appearance_args,
            )
            if not updated:
                raise not_found()
        else:
            if (
                structured_goal_edit is not None
                or style_preferences is not None
                or recommendation_exclusions is not None
                or lifestyle is not None
                or practical_constraints is not None
            ):
                raise RuntimeError("Structured writes require a versioned profile repository")
            self._legacy_write(
                user_id=user_id,
                style_patch=style_patch,
                preferences_patch=preferences_patch,
                settings_patch=settings_patch,
            )

        record = self._user_state.get_profile(user_id=user_id)
        if record is None:
            raise not_found()
        return record

    def _legacy_write(
        self,
        *,
        user_id: UUID,
        style_patch: dict[str, Any],
        preferences_patch: dict[str, Any],
        settings_patch: dict[str, Any],
    ) -> None:
        value = style_patch.get("style_type")
        if value is not None:
            self._user_state.update_style_profile(
                user_id=user_id,
                style_type=value,
                source="user",
            )
        if preferences_patch:
            self._user_state.update_preferences(
                user_id=user_id, preferences=preferences_patch
            )
        if settings_patch and settings_patch != {"__clear__": True}:
            self._user_state.update_settings(user_id=user_id, settings=settings_patch)
