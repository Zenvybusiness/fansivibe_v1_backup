"""Internal, exact grooming projections over the validated FFO catalog."""

from copy import deepcopy
from typing import NamedTuple

from app.data.ffo import corpus


class ClaimPin(NamedTuple):
    doc_id: str
    revision: int
    claim_id: str
    role: str


def _pins(doc_id: str, role: str, *claim_ids: str, revision: int = 1) -> tuple[ClaimPin, ...]:
    return tuple(ClaimPin(doc_id, revision, claim_id, role) for claim_id in claim_ids)


def _grooming(document: str, role: str, *claim_ids: str, revision: int = 1) -> tuple[ClaimPin, ...]:
    return _pins(f"rule-grooming-{document}", role, *claim_ids, revision=revision)


def _general(document: str, role: str, *claim_ids: str) -> tuple[ClaimPin, ...]:
    return _pins(f"rule-general-grooming-{document}", role, *claim_ids)


# These are evidence selectors, not canonical identities or recommendation options.
# Every contextual association is pinned to a reviewed-for-scope source revision.
_GROWTH = {
    "clean_shaven": "clean-shaven", "stubble": "stubble", "goatee": "goatee",
    "full_beard": "full-beard", "moustache": "moustache", "mutton_chops": "sideburns-and-mutton-chops",
    "sideburns": "sideburns-and-mutton-chops", "soul_patch": "soul-patch",
}
_PRESERVATION = _grooming("transformations", "transformation",
    "cutting-is-immediate-regrowth-is-not", "transformation-must-respect-boundaries", revision=2)
_PRACTICAL = _grooming("maintenance-practicality", "practicality",
    "daily-and-weekly-time-are-separate", "zero-budget-is-known-zero", "workplace-acceptance-is-context-specific",
    "professional-service-is-a-tradeoff", "service-price-requires-local-quote")
_ALTERNATIVES = _grooming("constrained-alternatives", "alternative",
    "alternative-must-preserve-goal-and-boundary", "unknown-tools-not-no-tools",
    "zero-budget-excludes-new-purchases", "professional-help-when-tools-or-skill-unknown")
_MAINTENANCE = _grooming("maintenance-routine", "maintenance",
    "maintenance-routine-is-customer-specific", "cleanse-gentle-and-rinse",
    "maintenance-time-is-customer-specific", "zero-maintenance-is-known-zero")
_SHAVE = _general("practice-face-and-neck", "technique",
    "manual-shave-for-close-finish", "electric-shave-by-device-mode")
_STUBBLE = _general("practice-face-and-neck", "technique", "guarded-shortening-retains-stubble")
_SELECTIVE = _general("practice-face-and-neck", "technique", "clear-outside-protected-outline")
_NECK = _general("practice-face-and-neck", "technique", "neck-edge-refine-with-beard-preserved")
_ROUTINE = _general("practice-routines-and-constraints", "routine", "compose-only-needed-activities")
_CONSTRAINTS = _general("practice-routines-and-constraints", "practicality",
    "zero-daily-time-keeps-periodic-separate", "zero-budget-and-tool-inventory",
    "confirm-workplace-and-skill-constraints")
_REVERSIBLE = _general("practice-routines-and-constraints", "alternative", "reversible-or-protected-alternatives")
_MISSING = _general("practice-routines-and-constraints", "evidence_limit", "missing-evidence-blocks-specific-guidance")
_BROWS = _general("practice-brows-and-sideburns", "technique",
    "arrange-brows-without-removal", "brow-trim-or-removal-is-precision-work")
_SIDEBURNS = _general("practice-brows-and-sideburns", "technique",
    "sideburn-edge-keep-endpoint", "maintain-join-or-gap")

_GENERAL = {
    "clean_shaven": (
        _general("appearance-and-objectives", "appearance", "clean-shaven-and-stubble",
                 "visible-hair-and-growth-capacity") + _SHAVE
    ),
    "retained_stubble": _general("appearance-and-objectives", "appearance", "clean-shaven-and-stubble") + _STUBBLE,
    "selective_removal": _general("appearance-and-objectives", "objective", "retain-or-clear-by-region") + _SELECTIVE,
    "eyebrow_refinement": (
        _general("brows", "appearance", "observe-each-brow", "preserve-arch-while-tidying",
                 "asymmetry-and-professional-scope") + _BROWS + _REVERSIBLE
    ),
    "sideburn_refinement": _general("sideburns", "appearance",
        "sideburn-outline-with-preserved-length", "sideburn-joins-and-separation") + _SIDEBURNS,
    "neckline_refinement": _general("facial-and-neck-boundaries", "appearance",
        "neckline-placement-is-individual", "boundary-continuity-and-minimal-change") + _NECK,
    "skin_comfort": (
        _general("skin-comfort", "comfort", "reported-discomfort-and-repeated-contact",
                 "unknown-sensitivity-and-product-tolerance", "medical-referral-boundary")
        + _general("practice-products-and-comfort", "comfort",
                   "unknown-tolerance-keeps-product-optional", "recurring-discomfort-limits-contact")
    ),
    "combined_minimal": (
        _general("combined-appearance", "visual_effect", "compare-local-framing",
                 "conflicting-observations-stay-open", "combined-effect-without-support")
        + _ROUTINE + _CONSTRAINTS + _REVERSIBLE + _MISSING
    ),
    "tools": _general("practice-tools", "tool",
        "cutting-tools-by-selected-task", "arrangement-and-precision-tools", "tool-care-follows-model-and-use"),
    "products": _general("practice-products-and-comfort", "product",
        "cleansing-and-shaving-preparation", "moisturizer-and-retained-hair-conditioning",
        "unknown-tolerance-keeps-product-optional"),
    "routine": _ROUTINE + _REVERSIBLE,
    "practical_constraints": _CONSTRAINTS + _REVERSIBLE + _MISSING,
}
_FACE_REGIONS = ("cheeks", "jawline", "chin", "upper_lip", "under_lip")
_REGIONAL_OBJECTIVES = {
    "face": ("clean_shaven", "retained_stubble", "selective_removal"),
    **dict.fromkeys(_FACE_REGIONS, ("clean_shaven", "retained_stubble", "selective_removal")),
    "brows": ("eyebrow_refinement",),
    "sideburns": ("sideburn_refinement",),
    "neckline": ("neckline_refinement", "selective_removal"),
}
_GENERAL_CONTEXT = (
    _general("appearance-and-objectives", "taxonomy", "grooming-taxonomy")
    + _GENERAL["practical_constraints"]
)
_CROSS_REGION = ("skin_comfort", "combined_minimal", "tools", "products", "routine", "practical_constraints")

# Exact, unambiguous constraints in the pinned named constructions. Ambiguous
# terminology (e.g. classic goatee) stays in the source profile and its evidence.
_EXACT_REGIONS = {
    "friendly-mutton-chops-construction": {"moustache": {"coverage": "full", "connection": "connected"}},
    "mutton-chops-construction": {"moustache": {"coverage": "none"}},
    "circle-beard-construction": {"moustache": {"connection": "connected"}, "connectors": {"coverage": "full"}},
    "van-dyke-construction": {"moustache": {"connection": "disconnected"}},
    "horseshoe-moustache-construction": {"connectors": {"coverage": "partial", "connection": "connected"}},
    "chin-curtain-construction": {"moustache": {"coverage": "none"}},
    "soul-patch-construction": {"under_lip": {"coverage": "full"}, "chin": {"coverage": "none"}},
}


def _resolve(index: dict, pin: ClaimPin, *, essential: bool = False) -> tuple[dict | None, dict | None]:
    identity = {**pin._asdict(), "essential": essential}
    by_id = index["by_id"]
    document = by_id.get(pin.doc_id)
    reason = None
    if document is None:
        reason = "missing_document"
    elif type(pin.revision) is not int or document.get("version") != pin.revision:
        reason = "stale_revision"
    elif (document.get("doc_type") != "rule" or document.get("entity_kind") != "grooming"
          or corpus.validate_document(document)):
        reason = "invalid_document"
    else:
        claim = next(
            (item for item in document.get("claims", ()) if item["claim_id"] == pin.claim_id),
            None,
        )
        if claim is None:
            reason = "missing_claim"
        elif pin.role == "construction" and claim["claim_type"] != "construction":
            reason = "invalid_construction_claim"
        elif any(ref["kind"] == "local" and ref["doc_id"] not in by_id for ref in claim.get("evidence") or ()):
            reason = "missing_local_evidence"
        elif essential and (claim.get("support") not in ("supported", "limited") or not claim.get("evidence")):
            reason = "unsupported_essential_claim"
        elif essential and claim.get("review", {}).get("document_version", pin.revision) != pin.revision:
            reason = "stale_essential_review"
        else:
            customer_eligible = (
                corpus.is_customer_evidence(document, index)
                and corpus.is_rankable(document, by_id, None)
                and claim.get("support") in ("supported", "limited")
                and bool(claim.get("evidence"))
                and all(ref["kind"] == "external" or corpus.is_customer_evidence(by_id[ref["doc_id"]], index)
                        for ref in claim["evidence"])
            )
            return {
                **identity,
                "document_status": document["status"],
                "document_provenance": document["provenance"],
                "rule_when": document["payload"]["when"],
                "claim": claim,
                "review_current": claim.get("review", {}).get("document_version") == pin.revision,
                "applicability": (
                    "unresolved" if claim.get("support") not in ("supported", "limited")
                    else "construction" if essential and pin.role == "construction"
                    else "conditional"
                ),
                "customer_eligible": customer_eligible,
            }, None
    return None, {**identity, "reason": reason}


def lookup_claim(index: dict, doc_id: str, revision: int, claim_id: str) -> dict:
    """Inspect one exact revision, including explicitly unknown claims."""
    claim, issue = _resolve(index, ClaimPin(doc_id, revision, claim_id, "evidence"))
    return deepcopy({"claim": claim, "issue": issue})


def _contextual_claims(index: dict, pins: tuple[ClaimPin, ...]) -> tuple[list[dict], list[dict]]:
    claims, issues = [], []
    for pin in dict.fromkeys(pins):
        claim, issue = _resolve(index, pin)
        if issue:
            issues.append(issue)
        else:
            claims.append(claim)
    return claims, issues


def general_grooming(index: dict, *, objective: str | None = None, region: str | None = None) -> dict:
    """Retrieve objective or region scope without a construction or personal interpretation."""
    if objective is None and region is None:
        raise ValueError("an objective or region is required")
    if objective is not None and objective not in _GENERAL:
        raise ValueError(f"unknown grooming objective {objective!r}; choose from {', '.join(_GENERAL)}")
    if region is not None and region not in _REGIONAL_OBJECTIVES:
        raise ValueError(f"unknown grooming region {region!r}; choose from {', '.join(_REGIONAL_OBJECTIVES)}")
    regional = _REGIONAL_OBJECTIVES.get(region, ())
    selected = (objective,) if objective else regional
    if region and objective and objective not in regional + _CROSS_REGION:
        return {"objective": objective, "region": region, "claims": [],
                "issues": [{"reason": "unresolved_objective_region"}], "customer_eligible": False}
    claims, issues = _contextual_claims(
        index, tuple(pin for key in selected for pin in _GENERAL[key]) + _GENERAL_CONTEXT,
    )
    return deepcopy({"objective": objective, "region": region, "claims": claims, "issues": issues,
                     "customer_eligible": bool(claims) and not issues
                     and all(claim["customer_eligible"] for claim in claims)})


def _profile_context(canonical_id: str, profile: dict) -> tuple[ClaimPin, ...]:
    family = profile["family"]
    regions = profile["construction"].get("regions", {})
    pins = _PRACTICAL + _ALTERNATIVES + _PRESERVATION + _ROUTINE
    pins += _general("practice-products-and-comfort", "comfort", "unknown-tolerance-keeps-product-optional",
                     "recurring-discomfort-limits-contact")
    if growth := _GROWTH.get(family):
        pins += _grooming("growth-requirements", "physical_requirement", f"{growth}-regional-requirement", revision=2)
    if family == "clean_shaven":
        return (pins + _SHAVE + _general("practice-products-and-comfort", "product", "cleansing-and-shaving-preparation")
                + _grooming("growth-uncertainty", "growth", "clean-shaven-does-not-prove-capacity")
                + _grooming("transformations", "transformation", "clean-to-visible-hair-requires-regrowth", revision=2))

    pins += _MAINTENANCE + _SELECTIVE + _grooming("growth-uncertainty", "growth",
        "coverage-pattern-is-coarse", "visible-fullness-is-not-density", "conflicting-coverage-stays-unresolved")
    pins += _grooming("growth-requirements", "physical_requirement", "length-and-direction-compatibility", revision=2)
    pins += _grooming("trim-technique-and-tools", "tool", "clean-and-seat-tools")
    if family == "stubble":
        pins += _STUBBLE + _grooming("trim-technique-and-tools", "technique", "guard-numbers-are-tool-specific")
    if family == "full_beard":
        pins += _general("practice-products-and-comfort", "product", "moisturizer-and-retained-hair-conditioning")
        pins += _grooming("facial-visual-effects", "visual_effect", "jaw-edge-definition",
                          "lower-outline-shape", "compact-silhouette-option")
        pins += _NECK + _grooming("trim-technique-and-tools", "technique", "neckline-landmark-not-universal")
        pins += _grooming("transformations", "transformation", "full-beard-to-moustache-clears-lower-face",
                          "full-beard-to-goatee-clears-cheeks", "reduce-to-stubble-or-clean-removes-length-and-outline",
                          revision=2)
    if family in ("moustache", "sideburns", "mutton_chops", "soul_patch"):
        pins += _grooming("transformations", "transformation", "narrower-styles-clear-specific-regions", revision=2)
    if regions.get("moustache", {}).get("coverage") in ("full", "partial"):
        pins += _pins("rule-beard-moustache-lip-edge", "visual_effect", "beard-moustache-lip-edge")
        pins += _grooming("trim-technique-and-tools", "technique", "moustache-lip-line-trim")
    if family in ("sideburns", "mutton_chops") or "sideburns" in regions:
        pins += _SIDEBURNS + _pins("rule-hair-beard-sideburn-transition", "visual_effect", "hair-beard-sideburn-transition")
    if canonical_id in ("grooming-classic-goatee", "grooming-balbo-beard"):
        conflict = "classic-goatee-terminology-conflict" if canonical_id.endswith("classic-goatee") else "balbo-moustache-connection-conflict"
        pins += _grooming("terminology-boundaries", "terminology", conflict)
    return pins


def _regional_conflicts(regions: dict, essential: list[dict]) -> list[dict]:
    issues = []
    for region, definition in regions.items():
        if definition.get("coverage") == "none" and (
            definition.get("length") is not None or definition.get("connection") == "connected"
        ):
            issues.append({"reason": "conflicting_regional_requirements", "region": region, "essential": True})
        if (region != "overall" and regions.get("overall", {}).get("coverage") == "none"
                and definition.get("coverage") in ("full", "partial")):
            issues.append({"reason": "conflicting_regional_requirements", "region": region, "essential": True})
    for claim in essential:
        for region, expected in _EXACT_REGIONS.get(claim["claim_id"], {}).items():
            if any(regions.get(region, {}).get(key) != value for key, value in expected.items()):
                issues.append({"reason": "conflicting_construction_evidence", "region": region,
                               "claim_id": claim["claim_id"], "essential": True})
    return issues


def grooming_profile(index: dict, canonical_id: str) -> dict | None:
    """Project a grooming term, failing closed on essential construction issues."""
    term = index["by_canonical"].get(("term", canonical_id))
    if not term or term.get("entity_kind") != "grooming":
        return None
    payload = term["payload"]
    profile = payload.get("profile")
    if profile is None:
        return None

    result = {
        "canonical_id": canonical_id, "doc_id": term["doc_id"], "revision": term["version"],
        "name": payload.get("name", payload["style"]), "status": term["status"],
        "provenance": term["provenance"], "customer_eligible": False, "complete": False,
        "construction": None, "claims": [], "issues": [],
    }
    issues = result["issues"]
    if errors := corpus.validate_document(term):
        issues.append({"reason": "invalid_profile", "errors": errors, "essential": True})
        return deepcopy(result)

    claims = []
    for ref in profile["claim_references"]:
        pin = ClaimPin(ref["doc_id"], ref["revision"], ref["claim_id"], ref["role"])
        claim, issue = _resolve(index, pin, essential=ref["essential"])
        if issue:
            issues.append(issue)
        else:
            claims.append(claim)
    essential = [claim for claim in claims if claim["essential"]]
    issues.extend(_regional_conflicts(profile["construction"].get("regions", {}), essential))

    parent_eligible = True
    if parent_pin := payload.get("variant_of"):
        parent_id = parent_pin["canonical_id"]
        parent = index["by_canonical"].get(("term", parent_id))
        result["variant_of"] = parent_pin
        if (not parent or parent["version"] != parent_pin["revision"]
                or parent.get("entity_kind") != "grooming"
                or parent["payload"].get("variant_of")
                or parent["payload"].get("profile", {}).get("family") != profile["family"]):
            issues.append({"reason": "missing_stale_or_incompatible_parent", "essential": True})
        else:
            parent_result = grooming_profile(index, parent_id)
            if not parent_result or not parent_result["complete"]:
                issues.append({"reason": "incomplete_parent_construction", "essential": True})
            else:
                parent_eligible = parent_result["customer_eligible"]
                parent_pins = {(claim["doc_id"], claim["revision"], claim["claim_id"])
                               for claim in parent_result["claims"] if claim["essential"]}
                # A shared exact pin is compatible only if the variant explicitly
                # cites it. Parent-only requirements never fill unrecorded fields.
                for claim in claims:
                    if (claim["doc_id"], claim["revision"], claim["claim_id"]) in parent_pins:
                        claim["shared_parent_claim"] = True
                omitted = parent_pins - {(claim["doc_id"], claim["revision"], claim["claim_id"]) for claim in claims}
                for doc_id, revision, claim_id in sorted(omitted):
                    issues.append({"reason": "parent_claim_not_confirmed_for_variant", "doc_id": doc_id,
                                   "revision": revision, "claim_id": claim_id, "essential": False})
    if any(issue.get("essential") for issue in issues):
        return deepcopy(result)

    contextual, unavailable = _contextual_claims(index, _profile_context(canonical_id, profile))
    issues.extend(unavailable)
    result.update(
        complete=True, family=profile["family"], construction_class=profile["construction_class"],
        catalog_classification=payload.get("catalog_classification"),
        construction=profile["construction"], variation_axes=profile["variation_axes"],
        regional_precedence="selected_construction",
        construction_notes=payload.get("construction_notes"),
        terminology_uncertainty=profile.get("terminology_uncertainty"),
        modifier_applicability=profile.get("modifier_applicability"),
        claims=claims + contextual,
        customer_eligible=(corpus.is_customer_evidence(term, index) and parent_eligible
                           and all(claim["customer_eligible"] for claim in essential)),
    )
    return deepcopy(result)
