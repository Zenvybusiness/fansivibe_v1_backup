"""Read-only User Model inputs and temporary observations for the grooming pilot."""

from dataclasses import asdict, dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from app.application.facial_profile import FacialProfileService
from app.domain.current_hair_beard import CHOICES, FIELDS, manual_length
from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.lifestyle import STORAGE_KEY
from app.domain.owner_context import OwnerContext
from app.domain.style_scalars import _STYLE_SCALARS

Region = Literal["overall", "cheeks", "jawline", "chin", "moustache", "connectors",
                 "sideburns", "under_lip", "neckline", "brows"]
Activity = Literal["clean_shaven", "retained_stubble", "selective_removal",
                   "eyebrow_refinement", "sideburn_refinement", "neckline_refinement"]
Cadence = Literal["daily", "periodic", "as_needed", "one_time", "unresolved"]
Product = Literal["shave_prep", "post_grooming_product"]
Tool = Literal["manual_razor", "electric_shaver", "guarded_trimmer", "detail_trimmer",
               "brow_brush", "comb", "shave_prep", "post_grooming_product"]
Protection = Literal["moustache", "chin_length", "brow_arch", "sideburn_endpoints", "beard", "hairstyle"]
Preference = Literal["jaw_definition", "fuller_appearance", "natural_outline", "reversible", "chin_focus",
                     "hair_beard_coordination"]


class RegionalObservation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    coverage: Literal["full", "partial", "none"] | None = None
    length: Literal["stubble", "short", "medium", "long"] | None = None
    connection: Literal["connected", "disconnected"] | None = None
    edge: Literal["defined", "natural"] | None = None
    clear_view: bool | None = Field(None, strict=True)
    asymmetry: Literal["visible", "not_observed"] | None = None


class GroomingContext(BaseModel):
    """Explicit request-only observations, preferences and restrictions."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    regions: dict[Region, RegionalObservation] = Field(default_factory=dict)
    clear_regions: frozenset[Region] | None = None
    protected: frozenset[Protection] = frozenset()
    desired: frozenset[Preference] = frozenset()
    preferred_profiles: frozenset[str] = frozenset()
    excluded_profiles: frozenset[str] = frozenset()
    no_cutting: bool | None = Field(None, strict=True)
    recently_shaved: bool | None = Field(None, strict=True)
    tools: frozenset[Tool] | None = None
    electric_mode: Literal["dry", "wet", "both"] | None = None
    reported_discomfort: Literal["none", "occasional", "recurring"] | None = None
    product_tolerance: Literal["tolerated", "reaction"] | None = None
    desired_finish: Literal["natural", "defined", "close", "stubble", "arrange_only"] | None = None
    technique_scope_confirmed: bool | None = Field(None, strict=True)
    boundary_confirmations: dict[str, StrictBool] = Field(default_factory=dict)
    cadence: Cadence | None = None
    current_routine: tuple[Cadence, ...] | None = None
    immediate_minutes: int | None = Field(None, strict=True, ge=0, le=1440)
    daily_styling_minutes: int | None = Field(None, strict=True, ge=0, le=1440)
    weekly_maintenance_minutes: int | None = Field(None, strict=True, ge=0, le=10080)
    workplace: Literal["clean_shaven_only", "no_restriction"] | None = None
    activities: tuple[Activity, ...] = ()
    requested_activity: Activity | None = None
    existing_products: frozenset[Product] | None = None
    avoid_purchases: bool | None = Field(None, strict=True)


_FIELDS = {
    "face_shape": "faceShape",
    **{stored: wire for wire, stored in FIELDS.items() if wire.startswith("beard") or wire in (
        "currentBeardStyleId", "jawlineShape", "chinShape", "cheekboneProminence",
    )},
}
_COARSE = frozenset(("beardDensity", "beardCoveragePattern", "beardLengthCategory", "beardGrowthDirection", "beardLengthCm"))
_GOALS = {
    "jaw definition": "jaw_definition", "fuller visual appearance": "fuller_appearance",
    "natural outline": "natural_outline", "avoid sharp outlines": "natural_outline",
    "reversible refinement": "reversible", "chin focus": "chin_focus",
    "hair-and-beard coordination": "hair_beard_coordination",
}
_PRESERVE = {
    "preserve moustache": "moustache", "preserve chin length": "chin_length",
    "preserve natural arch": "brow_arch", "preserve sideburn endpoints": "sideburn_endpoints",
    "preserve beard": "beard", "preserve hairstyle": "hairstyle",
}
_BOUNDARIES = {"no cutting": "no_cutting", "clean shaven only": "clean_shaven_only"}


_OWNER_PREFERENCES = {
    "structured_goals", "appearance_goals", "appearance_boundaries", "practical_restrictions",
    "dislikes", "maintenance_preference", "min_budget", "max_budget", "budget_currency",
    "daily_styling_minutes", "weekly_maintenance_minutes", STORAGE_KEY,
}


def owner_grooming_fields(style_profile: dict, preferences: dict) -> tuple[dict, dict]:
    """Select the existing owner fields accepted by the grooming resolver."""
    keys = {*_FIELDS, *("_provenance_" + key for key in _FIELDS)}
    style = {key: style_profile[key] for key in keys if key in style_profile}
    shared = FacialProfileService.profile_from_style_dict(style_profile, hydrate_scalar=False)
    style["facial_profile"] = {"subjects": {"face_shape": shared.to_wire_dict()["subjects"]["face_shape"]}}
    return style, {key: preferences[key] for key in _OWNER_PREFERENCES if key in preferences}


def _appearance_value(stored, wire, value):
    if wire == "beardPresent":
        return value if type(value) is bool else None
    if wire == "beardLengthCm":
        return manual_length(wire, value)
    if not isinstance(value, str) or not value.strip():
        return None
    if wire in CHOICES:
        return value if value in CHOICES[wire] else None
    if stored in _STYLE_SCALARS:
        scalar = _STYLE_SCALARS[stored]
        normalized = scalar.aliases.get(value, value)
        return normalized if normalized in scalar.choices else None
    return value


def _appearance(profile: dict, observations: dict) -> dict:
    result = {}
    shared = FacialProfileService.profile_from_style_dict(profile)
    shared_shape = shared.canonical_face_shape() if shared.face_shape.is_usable() else None
    for key, wire in _FIELDS.items():
        stored = _appearance_value(key, wire, profile.get(key))
        provenance = profile.get("_provenance_" + key) or {}
        if not isinstance(provenance, dict) or provenance.get("value") != stored:
            provenance = {}
        observed = FacialAttributeEvidence.from_dict(observations.get(wire))
        using_shared_shape = (
            key == "face_shape" and shared_shape is not None
            and (stored is None or (provenance.get("source") != "user"
                                     and provenance.get("confirmed_by_user") is not True))
        )
        if using_shared_shape:
            # Shared face-shape resolution has already applied its scalar precedence.
            stored, provenance = shared_shape, shared.face_shape.to_dict()
        elif key == "face_shape" and wire not in observations:
            observed = shared.face_shape
        reported = _appearance_value(key, wire, observed.value) if observed.is_usable() else None
        alternate = None
        if reported is not None:
            alternate = {"value": reported, "state": observed.status, "source": observed.source,
                         "limitations": list(observed.limitations), "source_run_id": observed.source_run_id}
        if stored is not None:
            provenance_status = provenance.get("status")
            confirmed = provenance.get("confirmed_by_user") is True and provenance_status in (None, "confirmed")
            state = ("confirmed" if confirmed else provenance_status if using_shared_shape and provenance_status == "estimated"
                     else "accepted_estimate" if provenance_status == "estimated"
                     else provenance_status if provenance_status in ("inferred", "outdated", "insufficient_evidence")
                     else "manual" if provenance.get("source") == "user" else "unverified")
            item = {"value": stored, "state": state, "source": provenance.get("source", "stored_unspecified"),
                    "source_run_id": provenance.get("source_run_id"), "limitations": provenance.get("limitations") or []}
            if alternate and reported != stored:
                item["conflict"] = alternate
        else:
            state = observed.status if observed.status in ("outdated", "insufficient_evidence") else "unknown"
            item = alternate or {"value": None, "state": state}
        result[wire] = {**item, "coarse": wire in _COARSE}
    return result


@dataclass(frozen=True)
class GroomingInputs:
    owner: OwnerContext
    appearance: dict
    context: GroomingContext
    goals: tuple[dict, ...]
    desired: frozenset[str]
    protected: frozenset[str]
    unmapped: dict
    no_cutting: bool
    workplace: str | None

    def snapshot(self) -> dict:
        return {"appearance": self.appearance, "practical": asdict(self.owner),
                "goals": self.goals, "desired": sorted(self.desired), "protected": sorted(self.protected),
                "no_cutting": self.no_cutting, "workplace": self.workplace,
                "unmapped_requirements": self.unmapped,
                "temporary": self.context.model_dump(mode="json", exclude_none=True)}


def resolve_inputs(
    style_profile: dict, preferences: dict, observations: dict, context: GroomingContext,
) -> GroomingInputs:
    goals = tuple(
        {key: item[key] for key in ("desiredOutcome", "desiredChanges", "preserveCharacteristics", "acceptableTradeoffs")
         if item.get(key)}
        for item in preferences.get("structured_goals", ()) or ()
        if isinstance(item, dict) and item.get("category") in ("beard", "skin_appearance", "other")
        and item.get("status") in ("planned", "in_progress")
    )
    desired, protected, boundaries = set(context.desired), set(context.protected), set()
    unmapped = {}
    names = {
        "desiredOutcome": (_GOALS, desired), "desiredChanges": (_GOALS, desired),
        "preserveCharacteristics": (_PRESERVE, protected), "acceptableTradeoffs": ({}, set()),
        "appearance_goals": (_GOALS, desired), "appearance_boundaries": (_PRESERVE | _BOUNDARIES, boundaries),
        "practical_restrictions": (_BOUNDARIES, boundaries),
        "dislikes": ({"sharp outlines": "natural_outline"}, desired), "maintenance_preference": ({}, set()),
    }
    for field, (mapping, target) in names.items():
        for container in (*goals, preferences):
            if isinstance(text := container.get(field), str) and text.strip():
                if mapped := mapping.get(text.strip().casefold()):
                    target.add(mapped)
                else:
                    unmapped.setdefault(field, []).append(text)
    protected.update(boundaries & set(_PRESERVE.values()))
    return GroomingInputs(
        OwnerContext.from_preferences(preferences), _appearance(style_profile, observations), context,
        goals, frozenset(desired), frozenset(protected), unmapped,
        context.no_cutting is True or "no_cutting" in boundaries,
        "clean_shaven_only" if "clean_shaven_only" in boundaries else context.workplace,
    )
