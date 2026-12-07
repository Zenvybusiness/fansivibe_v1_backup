"""Offline internal evaluation of the seven K7 hairstyle profiles."""

from dataclasses import dataclass, replace
from typing import Literal

from app.data.ffo.visual_references import LocalVisualReferences
from app.domain.current_hair_beard import CHOICES, FIELDS, manual_length
from app.domain.facial_profile import FacialAttributeEvidence
from app.domain.owner_context import OwnerContext
from app.domain.style_scalars import _STYLE_SCALARS
from app.domain.value_objects import HairstylePreferences
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


@dataclass(frozen=True)
class Interpretation:
    construction: str
    feasibility: str
    practical: str
    transformation: str
    features: tuple[str, ...]
    visual_effect: str
    check: str
    question: str
    task: str
    change: str
    alternative: str
    change_type: str | None = None


# These interpretations are for revision 1 of the named pins. Functional checks
# are direct request observations, never proxies derived from profile photo or length.
INTERPRETATIONS = {
    "hair-textured-quiff": Interpretation(
        "lifted-quiff-construction", "lifted-style-dry-hold-check",
        "daily-direction-reset-and-lift", "crop-to-quiff-to-backward-lift",
        ("front lift", "forehead exposure"),
        "Front-local lift can expose more forehead; separation is an optional finish.",
        "dry_front_lift_holds", "Can the dry front reach a modest lift and hold it after release?",
        "Check the front reset and hold with the technique you are willing to use.",
        "Trial a reversible finger-set front lift if the dry front holds.",
        "Try a smaller diagonal lift if backward reach is limited.",
    ),
    "hair-classic-pompadour": Interpretation(
        "lifted-pompadour-construction", "lifted-style-dry-hold-check",
        "daily-direction-reset-and-lift", "crop-to-quiff-to-backward-lift",
        ("front lift", "forehead exposure", "backward sweep"),
        "The raised front continues into a backward sweep across the top.",
        "dry_backward_sweep_holds", "Can the dry front and mid-top carry a backward sweep after release?",
        "Check directed reset and hold through the top as well as at the front.",
        "Preserve front and mid-top reach; a fuller sweep may need grow-out if a region falls short.",
        "A localized quiff can preserve front lift while reducing the extent of the backward sweep.",
    ),
    "hair-french-crop": Interpretation(
        "french-crop-caesar-differentiation", "crop-fringe-length-edge-feasibility",
        "outline-transition-and-top-upkeep", "crop-to-quiff-to-backward-lift",
        ("forehead coverage",),
        "A compact forward top places its fringe over part of the forehead where the ends reach.",
        "dry_fringe_reaches_target", "Where does the fringe land when released dry?",
        "Check upkeep of the fringe edge and transitions separately.",
        "Test dry forward fall before a conditional haircut or fringe change.",
        "If forehead exposure becomes the goal, preview a small reversible front lift where reach allows.",
    ),
    "hair-graduated-bob": Interpretation(
        "bob-graduation-nape-weight", "bob-lob-curly-dry-endpoint",
        "dry-fringe-perimeter-and-layer-upkeep", "bob-to-lob-and-perimeter-preserving-layers",
        ("face framing", "nape weight"),
        "A connected perimeter can frame the face while the graduated example retains visible nape weight.",
        "dry_bob_endpoint_matches", "Where do the dry ends sit, and what perimeter should a stylist preserve?",
        "Assess perimeter upkeep and restoration of internal graduation as separate tasks.",
        "A cut change depends on the nape guide and the perimeter; shorter regions may need grow-out for a longer line.",
        "For movement while retaining the outside line, compare a styled finish or ask about perimeter-preserving layers.",
    ),
    "hair-cornrows": Interpretation(
        "braided-cornrow-feed-in", "braid-cornrow-path-and-tail",
        "installed-style-work-and-wear-cycle", "loose-hair-to-braids-or-removable-twists",
        ("scalp-following rows",),
        "Attached braids follow visible section paths; a free tail and feed-in are separate choices.",
        "cornrow_path_reachable", "Can a braider assess a reachable row endpoint and a comfortable installation?",
        "Check installation, care, drying and removal separately; added material changes the tasks.",
        "A short attached trial row may preserve the row goal where its endpoint is reachable.",
        "Compare removable individual twists if compact definition matters and visible rows can be traded off.",
    ),
    "hair-two-strand-twists": Interpretation(
        "twist-row-versus-free-hanging", "twists-and-starter-loc-distinction",
        "installed-style-work-and-wear-cycle", "temporary-twist-or-loc-commitment",
        ("hanging twists",),
        "Individually sectioned twists can hang freely with a rope-like finish.",
        "individual_twist_holds", "Can a small individual section hold a removable two-strand twist?",
        "Check preparation, drying and removal for the actual planned set.",
        "A removable trial section can test the finish before committing to the full set.",
        "Compare a removable twist trial with a deliberately planned loc start only if ongoing loc maintenance is wanted.",
    ),
    "hair-ponytail": Interpretation(
        "arranged-ponytail-and-bun", "ponytail-anchor-and-regional-reach",
        "reversible-anchor-and-restyling-plan", "partial-up-to-whole-anchor-or-bun",
        ("gathered hair", "free tail"),
        "One anchor gathers hair and leaves a free tail; the outline depends on anchor placement.",
        "sections_reach_anchor", "Can each required section reach the selected anchor with a free tail?",
        "Check gathering, securing, release and daily resetting at the selected anchor.",
        "An anchor trial is reversible when the required sections reach it.",
        "Try a reachable partial or lower anchor if some sections fall short.",
    ),
}

def _short_cut(construction, features, effect, check, question, change, alternative=""):
    return Interpretation(
        construction, "short-crown-whorl-assessment", "outline-transition-and-top-upkeep",
        "short-top-retention-and-side-reconnection", features, effect, check, question,
        "Check top upkeep separately from the side transition and neckline.",
        change, alternative, "conditional_construction_change",
    )


SHORT_CROP_INTERPRETATIONS = {
    "hair-induction-cut": _short_cut(
        "short-buzz-crew-construction", ("very short all over",),
        "An even close cut follows the head outline and leaves the hairline visible.",
        "even_short_outline_confirmed", "Has a barber checked the proposed even outline against the crown whorl?",
        "Confirm the regions to retain before removing length across the head.",
    ),
    "hair-crew-cut": _short_cut(
        "short-buzz-crew-construction", ("retained front",),
        "The graduated crew example retains its front above a shorter crown.",
        "crew_front_length_retained", "Can the planned cut retain the desired front while shortening the crown?",
        "Agree on the front length and side blend before changing the cut.",
        "Compare the longer Ivy League example if a partable front is wanted.",
    ),
    "hair-ivy-league": _short_cut(
        "ivy-league-partable-top", ("retained front", "partable top"),
        "Retained upper length can be combed to one side over a shorter taper.",
        "ivy_top_reaches_part", "Can the dry top reach the chosen part or direction?",
        "If the top falls short, retain length before planning the partable version.",
    ),
    "hair-brush-cut": _short_cut(
        "brush-cut-upright-top", ("upright top",),
        "The example has an upright or slightly forward top above shorter sides and back.",
        "brush_top_holds", "Can the short dry top stand or brush forward in the intended direction?",
        "Check the dry standing shape before choosing the cut and transition.",
    ),
    "hair-flat-top": _short_cut(
        "flat-top-plane", ("upright top", "flat top plane"),
        "The raised top can present a visible plane across the silhouette.",
        "flat_top_holds_plane", "Can the dry top stand and hold the planned flat plane?",
        "Check upright hold and the crown separately before cutting the plane.",
    ),
    "hair-high-and-tight": _short_cut(
        "high-and-tight-upper-transition", ("very short sides",),
        "A short retained top contrasts with very close sides and back extending high above the ears.",
        "high_transition_preserves_top", "Can the high sides-and-back transition retain the planned top?",
        "Agree on the sides-and-back boundary and top retention before clipping.",
    ),
    "hair-caesar": replace(
        INTERPRETATIONS["hair-french-crop"],
        construction="short-caesar-fringe",
        visual_effect="The documented forward, straight fringe can cover part of the forehead where it reaches.",
        change_type="conditional_construction_change",
    ),
    "hair-textured-crop": replace(
        INTERPRETATIONS["hair-french-crop"],
        construction="crop-textured-top-construction",
        visual_effect="Separated surface ends and the forward fringe can give a broken outline, with coverage dependent on dry reach.",
        change_type="conditional_construction_change",
    ),
    "hair-forward-curly-crop": replace(
        INTERPRETATIONS["hair-french-crop"],
        construction="forward-curly-crop-construction",
        visual_effect="Forward curl groups can provide coverage at their released endpoint.",
        check="dry_curly_fringe_reaches_target",
        question="Where does the curly fringe land after drying and rebounding without tension?",
        change_type="conditional_construction_change",
    ),
}

APPEARANCE = {
    **{key: _STYLE_SCALARS[key].wire for key in ("face_shape", "hair_type", "hair_density")},
    **{FIELDS[field]: field for field in (
        "hairTexture", "hairLengthCategory", "hairLengthCm", "hairCoveragePattern",
        "hairGrowthDirection", "cowlickPresent", "hairlineBoundaryShape",
        "foreheadHeightCategory", "currentHairstyleId",
    )},
}
FEATURES = frozenset(
    feature for spec in (*INTERPRETATIONS.values(), *SHORT_CROP_INTERPRETATIONS.values())
    for feature in spec.features
)
OPPOSITES = {"forehead coverage": "forehead exposure", "forehead exposure": "forehead coverage"}
DIMENSIONS = (
    "physical_feasibility", "visual_effects", "goal_alignment", "preference_alignment",
    "practical_suitability", "transformation", "information_completeness",
)
QUESTION_LIMIT = 3
GOAL_FIELDS = ("desiredOutcome", "desiredChanges")
PRESERVATION_FIELD = ("preserveCharacteristics",)
TECHNIQUE_BOUNDARIES = {"scalp-following rows": "no_scalp_attached_braids"}


@dataclass(frozen=True)
class AlternativeRequirements:
    features: tuple[str, ...]
    target: str | None = None
    follow_up: str | None = None


# Describe only the existing transformation claims' candidate variants.
# Target checks apply to the target's construction, not the originating style.
ALTERNATIVE_REQUIREMENTS = {
    "hair-textured-quiff": AlternativeRequirements(("front lift", "forehead exposure"), "hair-textured-quiff"),
    "hair-classic-pompadour": AlternativeRequirements(("front lift", "forehead exposure"), "hair-textured-quiff"),
    "hair-french-crop": AlternativeRequirements(("front lift", "forehead exposure"), "hair-textured-quiff"),
    "hair-cornrows": AlternativeRequirements(("hanging twists",), "hair-two-strand-twists"),
    "hair-ponytail": AlternativeRequirements(
        ("gathered hair",),
        follow_up="Can the sections needed for a lower or partial anchor reach that different anchor?",
    ),
    "hair-crew-cut": AlternativeRequirements(("retained front", "partable top"), "hair-ivy-league"),
}


@dataclass(frozen=True)
class RequestContext:
    """Optional observations and explicit boundaries for this evaluation only."""

    checks: tuple[tuple[str, bool], ...] = ()
    preferred_features: tuple[str, ...] = ()
    excluded_features: tuple[str, ...] = ()
    boundaries: tuple[Literal["no_scalp_attached_braids", "no_heat", "no_product"], ...] = ()

    def __post_init__(self) -> None:
        allowed_checks = {spec.check for spec in (*INTERPRETATIONS.values(), *SHORT_CROP_INTERPRETATIONS.values())}
        if (
            len(dict(self.checks)) != len(self.checks)
            or any(key not in allowed_checks or type(value) is not bool for key, value in self.checks)
        ):
            raise ValueError("Invalid or duplicate functional check")
        if (set(self.preferred_features) | set(self.excluded_features)) - FEATURES:
            raise ValueError("Unsupported pilot feature")
        if set(self.boundaries) - {"no_scalp_attached_braids", "no_heat", "no_product"}:
            raise ValueError("Unsupported pilot boundary")


def _valid_appearance(key, wire, value):
    if key in _STYLE_SCALARS:
        scalar = _STYLE_SCALARS[key]
        if isinstance(value, str):
            value = scalar.aliases.get(value, value)
            return value if value in scalar.choices else None
        return None
    if wire in CHOICES:
        return value if value in CHOICES[wire] else None
    if wire == "hairLengthCm":
        return manual_length(wire, value)
    if wire == "cowlickPresent":
        return value if type(value) is bool else None
    return value if isinstance(value, str) and value.strip() else None


def _appearance_inputs(style_profile: dict, observations: dict) -> dict:
    result = {}
    for key, wire in APPEARANCE.items():
        stored = _valid_appearance(key, wire, style_profile.get(key))
        provenance = style_profile.get(f"_provenance_{key}")
        if not isinstance(provenance, dict) or provenance.get("value") != stored:
            provenance = {}
        observed = FacialAttributeEvidence.from_dict(observations.get(wire))
        estimate = _valid_appearance(key, wire, observed.value) if observed.is_usable() else None
        if stored is not None:
            if provenance.get("confirmed_by_user") is True:
                state = "confirmed"
            elif provenance.get("source") == "user":
                state = "manual"
            else:
                state = "inferred" if provenance.get("status") == "inferred" else "unverified"
            item = {"value": stored, "state": state, "source": provenance.get("source", "stored_unspecified")}
            if estimate is not None and estimate != stored:
                item["conflict"] = {"value": estimate, "state": observed.status, "source": observed.source}
        elif estimate is not None:
            item = {"value": estimate, "state": "inferred" if observed.status == "inferred" else "image_estimate",
                    "source": observed.source, "limitations": observed.limitations}
        else:
            continue
        result[wire] = item
    return result


def _exact_goal_tags(goals: list[dict], fields: tuple[str, ...]) -> set[str]:
    # The User Model supplies free text. Match complete supported phrases only;
    # a substring match would turn "avoid front lift" into the opposite intent.
    return {
        value.strip().casefold() for goal in goals for field in fields
        if isinstance(value := goal.get(field), str) and value.strip().casefold() in FEATURES
    }


def _unmapped_goal_text(goals: list[dict], fields: tuple[str, ...]) -> bool:
    return any(
        isinstance(value := goal.get(field), str) and value.strip() and value.strip().casefold() not in FEATURES
        for goal in goals for field in fields
    )


def _assessment(status: str, reason: str, *pins: dict | None) -> dict:
    return {
        "status": status, "reason": reason,
        "claim_ids": tuple(pin["claim_id"] for pin in pins if pin is not None),
    }


def _visual_links(registry: LocalVisualReferences | None, canonical: str) -> list[dict]:
    if registry is None:
        return []
    return [
        {
            **record.model_dump(mode="json"),
            "reference_type": (
                "synthetic_matched" if record.provenance.source_type == "synthetic_illustration"
                else "real_matched" if record.matched else "real_independent"
            ),
            "customer_eligible": registry.customer_eligible(record.set_id),
            "training_eligible": registry.training_eligible(record.set_id),
        }
        for record in registry.list_internal(canonical)
    ]


def _comparison_guidance(results, goals, desired, preserved, request, interpretations):
    preferred = set(request.preferred_features)
    excluded = set(request.excluded_features)
    desired_effects = desired | preferred
    opposed = {OPPOSITES[feature] for feature in desired_effects | preserved if feature in OPPOSITES}
    unknown_goal = _unmapped_goal_text(goals, GOAL_FIELDS)
    unknown_preservation = _unmapped_goal_text(goals, PRESERVATION_FIELD)
    candidates = {}

    def offer(priority, key, question, canonical):
        entry = candidates.setdefault(key, {
            "question": question, "canonical_ids": [], "priority": priority,
        })
        entry["canonical_ids"].append(canonical)

    by_canonical = {row["canonical_id"]: row for row in results}
    for row in results:
        if row["decision_status"] == "knowledge_unavailable":
            continue
        canonical = row["canonical_id"]
        spec = interpretations[canonical]
        dimensions = row["dimensions"]
        features = set(spec.features)
        blocked = (
            dimensions["preference_alignment"]["status"] == "conflict"
            or dimensions["practical_suitability"]["status"] == "known_conflict"
            or dimensions["goal_alignment"]["status"] == "tradeoff"
            or (row["used_inputs"].get("related_look_preference") or {}).get("excluded")
        )
        relevant = (
            dimensions["goal_alignment"]["status"] in {"aligned", "partially_aligned"}
            or dimensions["preference_alignment"]["status"] == "aligned"
            or bool(features & preserved)
        )
        if not blocked:
            if unknown_preservation and (relevant or not desired_effects):
                offer(0, "preservation", "Which observable hair characteristic should stay unchanged?", canonical)
            if unknown_goal or not (desired_effects or preserved):
                offer(0, "goal", "Which visible characteristic do you want to change or preserve?", canonical)
            if relevant and spec.check in row["missing_information"] and dimensions["physical_feasibility"]["claim_ids"]:
                offer(2, spec.check, spec.question, canonical)

        requirements = ALTERNATIVE_REQUIREMENTS.get(canonical)
        transformation = dimensions["transformation"]
        pin_available = any(
            p["claim_id"] == spec.transformation and p["revision"] == 1
            and p["claim"].get("support") in {"supported", "limited"} for p in row["knowledge_claims"]
        )
        if not requirements or not pin_available:
            continue
        alternative_features = set(requirements.features)
        if alternative_features & (excluded | opposed) or any(
            TECHNIQUE_BOUNDARIES.get(feature) in request.boundaries for feature in alternative_features
        ):
            continue
        # Preserve explicit requirements when the alternative has no mapped support for them.
        if unknown_preservation or not preserved <= alternative_features:
            continue
        failed = dimensions["physical_feasibility"]["status"] == "known_conflict"
        blocked_technique = transformation["status"] == "known_conflict"
        if not (alternative_features & desired_effects or failed or blocked_technique):
            continue
        target = by_canonical.get(requirements.target)
        if requirements.target and target is None:
            continue
        unresolved = []
        if target is not None:
            target_input = target["used_inputs"].get("temporary", {})
            target_physical = target["dimensions"]["physical_feasibility"]
            if (
                target["decision_status"] in {"knowledge_unavailable", "known_conflict"}
                or not target_physical["claim_ids"]
                or (target["used_inputs"].get("related_look_preference") or {}).get("excluded")
            ):
                continue
            if target_input.get("reported_result") is None:
                unresolved.append(interpretations[requirements.target].question)
            elif target_physical["status"] == "conditional":
                unresolved.append(target_physical["reason"])
        if requirements.follow_up:
            unresolved.append(requirements.follow_up)
            if failed and relevant and not blocked:
                offer(1, "alternate:" + spec.check, requirements.follow_up, canonical)
        if other_effects := desired_effects - alternative_features:
            unresolved.append("Check whether this option also supports " + ", ".join(sorted(other_effects)) + ".")
        if unknown_goal:
            unresolved.append("Clarify the requested hair change before judging whether this option supports it.")
        techniques = sorted({"no_heat", "no_product"} & set(request.boundaries))
        if techniques:
            unresolved.append("Verify the actual routine respects " + ", ".join(t.replace("_", " ") for t in techniques) + ".")
        owner = row["used_inputs"]
        allowance = []
        for key, period in (("daily_styling_minutes", "daily styling"), ("weekly_maintenance_minutes", "weekly maintenance")):
            if owner[key] is not None:
                allowance.append(f"{owner[key]} minutes for {period}")
        unresolved.append(
            "Verify that the actual effort fits the allowance of " + " and ".join(allowance) + "."
            if allowance else "Actual styling and maintenance effort remain unknown."
        )
        row["alternatives"].append({
            "reason": spec.alternative, "claim_ids": (spec.transformation,),
            "status": "conditional", "unresolved_requirements": unresolved,
        })

    ordered = sorted(candidates.items(), key=lambda item: item[1]["priority"])
    questions = []
    for key, entry in ordered[:QUESTION_LIMIT]:
        question = {"id": key, "question": entry["question"], "canonical_ids": entry["canonical_ids"]}
        questions.append(question)
        # Keep the selected text in the originating profile for existing readers.
        by_canonical[entry["canonical_ids"][0]]["follow_up_questions"].append(entry["question"])
    return questions


def evaluate_hairstyles(
    style_profile: dict, preferences: dict, *,
    observations: dict | None = None,
    look_preferences: HairstylePreferences = HairstylePreferences(),
    request: RequestContext = RequestContext(),
    knowledge: CatalogKnowledgeSource | None = None,
    visuals: LocalVisualReferences | None = None,
    include_short_crops: bool = False,
) -> dict:
    """Compare without ranking. Inputs are read-only stored snapshots or temporary context."""
    knowledge = knowledge if knowledge is not None else CatalogKnowledgeSource()
    appearance = _appearance_inputs(style_profile, observations or {})
    owner = OwnerContext.from_preferences(preferences)
    goals = [
        {key: goal[key] for key in ("desiredOutcome", "desiredChanges", "preserveCharacteristics", "acceptableTradeoffs")
         if goal.get(key)}
        for goal in preferences.get("structured_goals", ()) or ()
        if isinstance(goal, dict) and goal.get("category") == "hair"
        and goal.get("status") in ("planned", "in_progress")
    ]
    desired = _exact_goal_tags(goals, GOAL_FIELDS)
    preserved = _exact_goal_tags(goals, PRESERVATION_FIELD)
    profiles = {profile["canonical_id"]: profile for profile in knowledge.retrieve_internal_hairstyle_profiles()}
    related_looks = {}
    explicit_looks = look_preferences.preferredLookIds | look_preferences.excludedLookIds
    for code in sorted(explicit_looks):
        link = knowledge.inspect_hairstyle_look_association(code)
        if link and link["association"] and link["association"]["qualification"] == "related":
            canonical = link["association"]["profile"]["canonical_id"]
            related_looks[canonical] = {"code": code, "preferred": code in look_preferences.preferredLookIds,
                                       "excluded": code in look_preferences.excludedLookIds}
    results = []
    interpretations = INTERPRETATIONS | SHORT_CROP_INTERPRETATIONS if include_short_crops else INTERPRETATIONS
    for canonical, spec in interpretations.items():
        record = profiles.get(canonical) or {}
        claims = record.get("claims", ())
        pins = {
            pin["claim_id"]: pin for pin in claims
            if pin["revision"] == 1 and pin["claim"].get("support") in {"supported", "limited"}
        }
        construction = pins.get(spec.construction)
        result = {
            "canonical_id": canonical, "scope": "internal_draft_pilot",
            "internal_only": True, "customer_eligible": False, "training_eligible": False,
            "profile_revision": record.get("revision"), "knowledge_claims": claims,
            "visual_references": _visual_links(visuals, canonical),
        }
        if record.get("revision") != 1 or construction is None or not construction["essential"]:
            reason = "Required revision-pinned construction knowledge is unavailable."
            result.update(
                decision_status="knowledge_unavailable",
                dimensions={name: _assessment("unavailable", reason) for name in DIMENSIONS},
                alternatives=[], explanation=[reason], conflicts=[], follow_up_questions=[],
                missing_information=["required construction claim"], used_inputs={},
            )
        else:
            result.update(_evaluate_profile(
                canonical, spec, pins, appearance, owner, goals, desired, preserved,
                request, related_looks.get(canonical),
            ))
        results.append(result)
    questions = _comparison_guidance(results, goals, desired, preserved, request, interpretations)
    return {
        "scope": "internal_draft_pilot", "customer_eligible": False,
        "evaluations": results, "follow_up_questions": questions,
    }


def _evaluate_profile(
    canonical, spec, pins, appearance, owner, goals, desired, preserved, request, related,
):
    construction = pins[spec.construction]
    feasible_pin = pins.get(spec.feasibility)
    practical_pin = pins.get(spec.practical)
    transform_pin = pins.get(spec.transformation)
    features = set(spec.features)
    if canonical == "hair-textured-quiff" and not transform_pin:
        features.discard("forehead exposure")
    effect_pins = (
        construction, transform_pin if canonical == "hair-textured-quiff" else None,
        pins.get("hair-fringe-brow-coverage") if canonical == "hair-french-crop" else None,
    )
    observed = dict(request.checks).get(spec.check)
    physical_pins = (
        (feasible_pin, construction) if spec.change_type is not None else (feasible_pin,)
    )
    history = {
        key: item for key, item in appearance.items()
        if key in {"hairType", "hairDensity", "hairTexture", "hairLengthCategory", "hairLengthCm",
                   "hairCoveragePattern", "hairGrowthDirection", "cowlickPresent", "currentHairstyleId"}
        or (key in {"hairlineBoundaryShape", "foreheadHeightCategory"} and features & OPPOSITES.keys())
        or (key == "faceShape" and canonical == "hair-graduated-bob")
    }
    protection_conflict = features & {OPPOSITES[tag] for tag in preserved if tag in OPPOSITES}
    opposing_goal = features & {OPPOSITES[tag] for tag in desired if tag in OPPOSITES}
    unparsed_preservation = _unmapped_goal_text(goals, PRESERVATION_FIELD)
    scope_conflict = features & set(request.excluded_features)
    requested_features = features & set(request.preferred_features)
    conflicts = [f"Stored and run observations differ for {key}." for key, item in history.items() if "conflict" in item]
    if not feasible_pin:
        physical = _assessment("insufficient_information", "The applicable feasibility pin is unavailable.")
    elif observed is False:
        physical = _assessment("known_conflict", "The requested functional check failed for the selected variation.", *physical_pins)
        conflicts.append(f"The request reports {spec.check} as false.")
    elif canonical in {"hair-cornrows", "hair-graduated-bob"}:
        physical = _assessment("professional_assessment_required", spec.question, feasible_pin, construction)
    elif observed is True and canonical != "hair-two-strand-twists":
        physical = _assessment("supported_by_available_evidence", "The request reports a positive direct check for the selected construction; the complete outcome remains unverified.", *physical_pins)
    elif observed is True:
        physical = _assessment("conditional", "One test section supports a reversible trial; whole-head preparation and hold remain unknown.", feasible_pin)
    else:
        physical = _assessment("insufficient_information", spec.question, *physical_pins)

    if protection_conflict or opposing_goal:
        goal = _assessment("tradeoff", "The selected effect conflicts with a stated goal or preservation preference.", *effect_pins)
        conflicts.append(goal["reason"])
    elif features & desired:
        reason = "The construction supports " + ", ".join(sorted(features & desired)) + " where feasible."
        if unparsed_preservation:
            reason += " The requested preservation still needs clarification."
        goal = _assessment("partially_aligned" if unparsed_preservation else "aligned", reason, *effect_pins)
    else:
        goal = _assessment("unknown", "No supported feature was matched to a stated hair goal.")
    if scope_conflict:
        preference = _assessment("conflict", "The request excludes " + ", ".join(sorted(scope_conflict)) + ".", *effect_pins)
        conflicts.append(preference["reason"])
    elif requested_features:
        preference = _assessment("aligned", "The request prefers " + ", ".join(sorted(requested_features)) + ".", *effect_pins)
    elif related:
        preference = _assessment("related_only", "The look preference applies to the operational look; its related canonical profile requires separate confirmation.")
    else:
        preference = _assessment("unknown", "There is no explicit preference applicable to this construction.")

    technique_conflict = any(TECHNIQUE_BOUNDARIES.get(feature) in request.boundaries for feature in features)
    daily = owner.daily_styling_minutes
    weekly = owner.weekly_maintenance_minutes
    allowance = f"Daily allowance: {daily if daily is not None else 'unknown'}; weekly allowance: {weekly if weekly is not None else 'unknown'} minutes."
    if technique_conflict:
        practical = _assessment("known_conflict", "Scalp attachment is essential and the request excludes it.", construction)
        conflicts.append(practical["reason"])
    elif practical_pin:
        technique_note = " Check a permitted routine; heat and product are not assumed essential." if (
            {"no_heat", "no_product"} & set(request.boundaries)
        ) else ""
        practical = _assessment(
            "uncertain_effort", f"{spec.task} {allowance} The claim supplies no task duration.{technique_note}", practical_pin,
        )
    else:
        practical = _assessment("insufficient_information", "The practical guidance pin is unavailable.")

    if not transform_pin:
        transformation = _assessment("insufficient_information", "The transformation pin is unavailable.")
    elif technique_conflict or (spec.change_type is not None and scope_conflict):
        reason = practical["reason"] if technique_conflict else preference["reason"]
        transformation = _assessment("known_conflict", reason, construction)
    else:
        category = spec.change_type or {
            "hair-textured-quiff": "reversible_styling", "hair-two-strand-twists": "reversible_styling",
            "hair-ponytail": "reversible_styling", "hair-classic-pompadour": "intermediate_or_grow_out",
            "hair-graduated-bob": "conditional_construction_change", "hair-french-crop": "conditional_construction_change",
            "hair-cornrows": "conditional_construction_change",
        }[canonical]
        if category == "reversible_styling" and observed is not True:
            category = "insufficient_information"
        transformation = _assessment(category, spec.change, transform_pin, feasible_pin, construction)
    missing = [spec.check] if observed is None else []
    if practical_pin:
        missing.append("effort of the actual routine")
    if canonical == "hair-cornrows":
        missing.append("tension tolerance and installation assessment")
    if canonical == "hair-graduated-bob":
        missing.append("internal graduation and dry perimeter assessment")
    has_open_assessment = (
        observed is not True or not feasible_pin or unparsed_preservation
        or goal["status"] == "unknown" or canonical in {"hair-classic-pompadour", "hair-cornrows", "hair-graduated-bob"}
    )
    effect = spec.visual_effect
    if canonical == "hair-textured-quiff" and not transform_pin:
        effect = "The quiff concentrates lift at the front; separation is an optional finish."
    visual = _assessment("conditional", effect, *effect_pins)
    dimensions = {
        "physical_feasibility": physical, "visual_effects": visual, "goal_alignment": goal,
        "preference_alignment": preference, "practical_suitability": practical,
        "transformation": transformation,
        "information_completeness": _assessment("follow_up" if has_open_assessment else "bounded", "Assess only material gaps."),
    }
    if technique_conflict or scope_conflict or observed is False:
        status = "known_conflict"
    elif observed is None or not feasible_pin:
        status = "needs_information"
    else:
        status = "conditional"
    explanation = [value["reason"] for key, value in dimensions.items() if key != "information_completeness"]
    if canonical in {"hair-textured-quiff", "hair-classic-pompadour", "hair-french-crop"} and feasible_pin:
        direction = history.get("hairGrowthDirection")
        if direction and "conflict" not in direction:
            explanation.append(
                f"Recorded growth direction is {direction['value']} ({direction['state']}). "
                "Use it as context for the dry reach and direction check."
            )
    return {
        "decision_status": status, "dimensions": dimensions,
        "used_inputs": {
            "appearance_context": history, "hair_goals": goals, "related_look_preference": related,
            "daily_styling_minutes": daily, "weekly_maintenance_minutes": weekly,
            "temporary": {"check": spec.check, "reported_result": observed, "boundaries": request.boundaries,
                          "preferred_features": sorted(requested_features), "excluded_features": sorted(scope_conflict)},
        },
        "conflicts": conflicts, "missing_information": missing, "follow_up_questions": [],
        "explanation": explanation,
        "alternatives": [],
    }
