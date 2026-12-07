"""Offline internal interpretation of exact FFO grooming evidence."""

from dataclasses import dataclass, field, replace

from app.application.grooming_pilot_context import GroomingContext, GroomingInputs, resolve_inputs
from app.infrastructure.external.knowledge import CatalogKnowledgeSource

SUPPORTED = "supported"
CONDITIONAL = "conditional"
CONFLICT = "known_conflict"
NEEDS = "needs_information"
PROFESSIONAL = "professional_assessment_appropriate"
WITHHELD = "knowledge_unavailable"

K8 = "rule-grooming-"
GG = "rule-general-grooming-"
PIN = tuple[str, int, str]


def beard_pin(rule: str, claim: str, revision: int = 1) -> PIN:
    return K8 + rule, revision, claim


def grooming_pin(rule: str, claim: str) -> PIN:
    return GG + "practice-" + rule, 1, claim


PRESERVE = beard_pin("transformations", "transformation-must-respect-boundaries", 2)
REGROWTH = beard_pin("transformations", "cutting-is-immediate-regrowth-is-not", 2)
LENGTH = beard_pin("growth-requirements", "length-and-direction-compatibility", 2)
UNCERTAINTY = beard_pin("growth-uncertainty", "clean-shaven-does-not-prove-capacity")
BEARD_TIME = beard_pin("maintenance-practicality", "daily-and-weekly-time-are-separate")
BEARD_BUDGET = beard_pin("maintenance-practicality", "zero-budget-is-known-zero")
BEARD_WORK = beard_pin("maintenance-practicality", "workplace-acceptance-is-context-specific")
BEARD_ALT = beard_pin("constrained-alternatives", "alternative-must-preserve-goal-and-boundary")
BEARD_TOOLS = beard_pin("constrained-alternatives", "unknown-tools-not-no-tools")
TIME = grooming_pin("routines-and-constraints", "zero-daily-time-keeps-periodic-separate")
INVENTORY = grooming_pin("routines-and-constraints", "zero-budget-and-tool-inventory")
WORK = grooming_pin("routines-and-constraints", "confirm-workplace-and-skill-constraints")
REVERSIBLE = grooming_pin("routines-and-constraints", "reversible-or-protected-alternatives")
ROUTINE = grooming_pin("routines-and-constraints", "compose-only-needed-activities")
COMFORT = grooming_pin("products-and-comfort", "recurring-discomfort-limits-contact")
TOLERANCE = grooming_pin("products-and-comfort", "unknown-tolerance-keeps-product-optional")
TOOL_CARE = grooming_pin("tools", "tool-care-follows-model-and-use")
BROW_PRESERVE = GG + "brows", 1, "preserve-arch-while-tidying"

# This allowlist defines executable interpretations, not new construction facts.
# Requirements come from exact profile projections, not parent or operational codes.
_CONSTRUCTIONS = {
    "grooming-short-boxed-beard": beard_pin("beard-construction", "boxed-beard-construction"),
    "grooming-full-beard": beard_pin("beard-construction", "full-beard-family"),
    "grooming-natural-full-beard": beard_pin("beard-construction", "natural-full-beard-construction"),
    "grooming-classic-goatee": beard_pin("goatee-construction", "classic-goatee-construction"),
    "grooming-circle-beard": beard_pin("goatee-construction", "circle-beard-construction"),
    "grooming-van-dyke-beard": beard_pin("goatee-construction", "van-dyke-construction"),
    "grooming-friendly-mutton-chops": beard_pin("sideburns-and-mutton-chops-construction", "friendly-mutton-chops-construction"),
    "grooming-horseshoe-moustache": beard_pin("moustache-construction", "horseshoe-moustache-construction"),
    "grooming-clean-shaven": beard_pin("stubble-construction", "clean-shaven-construction"),
    "grooming-light-stubble": beard_pin("stubble-construction", "stubble-family-construction"),
    "grooming-soul-patch": beard_pin("goatee-construction", "soul-patch-construction"),
    "grooming-stubble": beard_pin("stubble-construction", "stubble-family-construction"),
    "grooming-designer-stubble": beard_pin("stubble-construction", "designer-stubble-construction"),
    "grooming-bandholz-beard": beard_pin("beard-construction", "bandholz-beard-construction"),
    "grooming-chin-curtain-beard": beard_pin("beard-construction", "chin-curtain-construction"),
    "grooming-ducktail-beard": beard_pin("beard-construction", "ducktail-beard-construction"),
    "grooming-garibaldi-beard": beard_pin("beard-construction", "garibaldi-beard-construction"),
    "grooming-long-boxed-beard": beard_pin("beard-construction", "boxed-beard-construction"),
    "grooming-rounded-beard": beard_pin("beard-construction", "rounded-beard-construction"),
    "grooming-squared-beard": beard_pin("beard-construction", "squared-beard-construction"),
    "grooming-verdi-beard": beard_pin("beard-construction", "verdi-beard-construction"),
    "grooming-anchor-beard": beard_pin("goatee-construction", "anchor-construction"),
    "grooming-balbo-beard": beard_pin("goatee-construction", "balbo-construction"),
    "grooming-chin-strap-beard": beard_pin("beard-construction", "chin-strap-construction"),
    "grooming-extended-goatee": beard_pin("goatee-construction", "extended-goatee-construction"),
    "grooming-chevron-moustache": beard_pin("moustache-construction", "chevron-moustache-construction"),
    "grooming-english-moustache": beard_pin("moustache-construction", "english-moustache-construction"),
    "grooming-handlebar-moustache": beard_pin("moustache-construction", "handlebar-moustache-construction"),
    "grooming-pencil-moustache": beard_pin("moustache-construction", "pencil-moustache-construction"),
    "grooming-walrus-moustache": beard_pin("moustache-construction", "walrus-moustache-construction"),
    "grooming-sideburns": beard_pin("sideburns-and-mutton-chops-construction", "sideburns-family-construction"),
    "grooming-extended-sideburns": beard_pin("sideburns-and-mutton-chops-construction", "extended-sideburns-construction"),
    "grooming-mutton-chops": beard_pin("sideburns-and-mutton-chops-construction", "mutton-chops-construction"),
}
_CHIN_FOCUSED = {"grooming-classic-goatee", "grooming-van-dyke-beard", "grooming-circle-beard"}
_ALTERNATIVES = {
    "grooming-full-beard": ("grooming-classic-goatee", "grooming-van-dyke-beard"),
    "grooming-short-boxed-beard": ("grooming-classic-goatee", "grooming-van-dyke-beard"),
    "grooming-circle-beard": ("grooming-van-dyke-beard",),
}
_LENGTH_ORDER = ("stubble", "short", "medium", "long")
_DIMENSIONS = ("physical", "visual", "goal", "preference", "preservation", "practical", "transformation", "information")
_STATUSES = (WITHHELD, CONFLICT, PROFESSIONAL, NEEDS, CONDITIONAL, SUPPORTED)


def _identity(item) -> PIN:
    return item["doc_id"], item["revision"], item["claim_id"]


@dataclass
class Assessment:
    """Accumulate findings and distinguish interpreted claims from projected evidence."""

    projected: dict
    used: set[PIN] = field(default_factory=set)
    gaps: dict = field(default_factory=dict)

    @property
    def claims(self):
        return self.projected.get("claims", ())

    def get_claim(self, key: PIN) -> dict | None:
        return next((item for item in self.claims if (
            _identity(item) == key or key in item.get("selectors", ())
        ) and item["claim"].get("support") in ("supported", "limited") and item["claim"].get("evidence")), None)

    def finding(self, status: str, reason: str, *pins: PIN) -> dict:
        if self.projected.get("eligible_only") and any(self.get_claim(key) is None for key in pins):
            return {"status": status, "reason": reason, "evidence": []}
        evidence = []
        for key in dict.fromkeys(pins):
            if item := self.get_claim(key):
                evidence.append(item)
                self.used.add(key)
        return {"status": status, "reason": reason, "evidence": evidence}

    def gap(self, key: str, question: str | None, priority: int = 3) -> None:
        if key not in self.gaps or (question and not self.gaps[key]["question"]):
            self.gaps[key] = {"key": key, "question": question, "priority": priority}

    def report(self) -> dict:
        def used(claim) -> bool:
            return _identity(claim) in self.used or any(
                selector in self.used for selector in claim.get("selectors", ())
            )

        return {
            "internal_only": True,
            "customer_eligible": False,
            "knowledge_issues": self.projected.get("issues", []),
            "missing_information": list(self.gaps.values()),
            "supporting_claims": [claim for claim in self.claims if used(claim)],
            "projected_only_claims": [claim for claim in self.claims if not used(claim)],
        }


def _status(findings: list[dict]) -> str:
    statuses = {finding["status"] for finding in findings}
    return next((status for status in _STATUSES if status in statuses), CONDITIONAL)


def _dimension(findings: list[dict]) -> dict:
    return {"status": _status(findings), "findings": findings}


def _required(assessment: Assessment, pin: PIN) -> bool:
    if assessment.get_claim(pin):
        return True
    assessment.gap("knowledge:" + pin[2], None)
    return False


def _stored_conflicts(a: Assessment, user: GroomingInputs, *, check_presence: bool = False) -> None:
    if check_presence and "conflict" in user.appearance["beardPresent"]:
        a.gap("conflict:beardPresent", None)
    for key in user.unmapped:
        a.gap("unmapped:" + key, "Which parts of the recorded requirement should apply to this grooming choice?", 0)


def _presence_conflict(a: Assessment, user: GroomingInputs, regions) -> bool:
    stored = user.appearance["beardPresent"]
    if stored["state"] not in ("confirmed", "manual"):
        return False
    visible = {area for area, observation in user.context.regions.items()
               if area in ("overall", "cheeks", "jawline", "chin", "moustache", "under_lip")
               and observation.coverage in ("full", "partial")}
    overall = user.context.regions.get("overall")
    if (stored["value"] is False and (visible & set(regions) or ("overall" in regions and visible))
            or stored["value"] is True and "overall" in regions and overall and overall.coverage == "none"):
        a.gap("conflict:temporary_beard_presence",
              "Has your visible facial hair changed since the recorded beard observation?", 0)
        return True
    return False


def _practical(a: Assessment, user: GroomingInputs, *, beard: bool, action: bool) -> tuple[list[dict], str]:
    context, owner = user.context, user.owner
    daily = owner.daily_styling_minutes
    weekly = owner.weekly_maintenance_minutes
    if daily is None:
        daily = context.daily_styling_minutes
    if weekly is None:
        weekly = context.weekly_maintenance_minutes
    time_pin, inventory_pin = (BEARD_TIME, BEARD_BUDGET) if beard else (TIME, INVENTORY)
    cadence = context.cadence or "as_needed"
    findings = []
    scheduled = cadence in ("daily", "periodic") or (context.cadence is None and daily == 0)
    if (a.projected.get("eligible_only") and (scheduled or (action and context.immediate_minutes == 0))
            and not _required(a, time_pin)):
        return [a.finding(WITHHELD, "Eligible evidence for the applicable allowance is unavailable.")], cadence
    if action and context.immediate_minutes == 0:
        findings.append(a.finding(CONFLICT, "The immediate allowance is zero.", time_pin))
    if cadence == "daily" and daily == 0:
        findings.append(a.finding(CONFLICT, "Zero daily time excludes the required daily activity.", time_pin))
    elif cadence == "periodic" and weekly == 0:
        findings.append(a.finding(CONFLICT, "Zero weekly maintenance time excludes this periodic activity.", time_pin))
    elif (
        (cadence == "daily" and daily is None)
        or (cadence == "periodic" and weekly is None)
    ):
        field = "daily" if cadence == "daily" else "periodic"
        a.gap(field + "_allowance", f"What time is available for {field} grooming?")
        findings.append(a.finding(NEEDS, "The allowance for the chosen cadence is unknown.", time_pin))
    elif context.cadence is None and daily == 0:
        if (weekly or 0) > 0:
            cadence = "periodic"
            findings.append(a.finding(CONDITIONAL, "Exclude daily activity. Check periodic work against the separate weekly allowance.", time_pin))
        elif action and not context.immediate_minutes:
            if weekly == 0:
                findings.append(a.finding(CONFLICT, "Both recurring allowances are zero and no separate immediate slot was supplied.", time_pin))
            else:
                a.gap("periodic_allowance", "How many minutes are available for separate weekly upkeep?")
                findings.append(a.finding(NEEDS, "Daily activity is excluded and a separate allowance is unconfirmed.", time_pin))
    elif cadence == "unresolved":
        a.gap("cadence", "Is this a one-time task, occasional upkeep, or part of a regular routine?")
        findings.append(a.finding(NEEDS, "The requested cadence is unresolved.", time_pin))
    elif context.cadence is not None:
        findings.append(a.finding(CONDITIONAL, "The selected cadence is allowed where its real workload fits the known allowance.", time_pin))
    if owner.max_budget == 0 or (not beard and context.avoid_purchases):
        findings.append(a.finding(SUPPORTED, "Limit options to existing resources. Exclude purchases and paid services.", inventory_pin))
    return findings, cadence


def _physical(a: Assessment, user: GroomingInputs, construction: dict, pin: PIN):
    context = user.context
    physical, changes = [], []
    requirements = construction.get("regions", {})
    for region, requirement in requirements.items():
        observed = context.regions.get(region)
        label = region.replace("_", " ")
        for field in ("coverage", "length", "connection"):
            target = requirement.get(field)
            if target is None:
                continue
            value = getattr(observed, field) if observed else None
            if field in ("length", "connection") and observed and observed.coverage == "none":
                if field == "connection" and target == "connected" and requirement.get("coverage") not in ("full", "partial"):
                    status = CONDITIONAL if context.recently_shaved else CONFLICT
                    physical.append(a.finding(status, f"No visible {label} hair currently supports the required connection.", pin))
                continue
            if value is None:
                a.gap(f"{region}:{field}", f"What {field} is visible in the {label}?", 1 if field == "connection" else 2)
                physical.append(a.finding(NEEDS, f"{label.capitalize()} {field} is unverified.", pin))
            elif target == value or (field == "coverage" and target == "partial" and value == "full"):
                physical.append(a.finding(SUPPORTED, f"{label.capitalize()} {field} meets the recorded requirement.", pin))
                if field == "coverage" and target != value:
                    changes.append({"region": region, "kind": "boundary_refinement_possible", "target": target})
            elif field == "coverage" and target == "none":
                changes.append({"region": region, "kind": "clear", "target": target})
                physical.append(a.finding(CONDITIONAL, f"The target clears the {label}; verify the chosen boundary before removal.", pin))
            elif field == "length" and _LENGTH_ORDER.index(value) > _LENGTH_ORDER.index(target):
                changes.append({"region": region, "kind": "shorten", "target": target})
                physical.append(a.finding(CONDITIONAL, f"The {label} is longer than the recorded target category.", pin))
            elif field == "connection" and value == "connected":
                changes.append({"region": region, "kind": "separate", "target": target})
                physical.append(a.finding(CONDITIONAL, f"The current {label} connection would need alteration.", pin))
            elif context.recently_shaved and field in ("coverage", "length"):
                changes.append({"region": region, "kind": "regrowth_unverified", "target": target})
                physical.append(a.finding(CONDITIONAL, f"The recently shaved {label} does not establish growth capacity.", pin, UNCERTAINTY))
            else:
                physical.append(a.finding(CONFLICT, f"Observed {label} {field} falls short of the selected construction now.", pin, LENGTH))
                changes.append({"region": region, "kind": "additional_growth_unverified", "target": target})
        if requirement.get("edge") == "defined":
            if observed and observed.edge == "natural":
                changes.append({"region": region, "kind": "define_edge", "target": "defined"})
            elif not observed or observed.edge is None:
                a.gap(region + ":edge", f"What is the current {label} edge?")
    if construction.get("edge") == "defined":
        overall = context.regions.get("overall")
        if overall and overall.edge == "natural":
            changes.append({"region": "overall", "kind": "define_edge", "target": "defined"})
        elif not overall or overall.edge is None:
            a.gap("overall:edge", "Is the current outer beard outline natural or defined?")
    return physical, changes


def _preservation(a: Assessment, user: GroomingInputs, construction: dict, changes: list[dict], pin: PIN) -> list[dict]:
    findings = []
    regions = construction.get("regions", {})
    whole_clear = regions.get("overall", {}).get("coverage") == "none"
    for feature, region, kinds in (
        ("moustache", "moustache", {"clear", "shorten", "separate", "boundary_refinement_possible"}),
        ("chin_length", "chin", {"clear", "shorten"}),
    ):
        if feature not in user.protected:
            continue
        if whole_clear or any(c["region"] == region and c["kind"] in kinds for c in changes):
            findings.append(a.finding(CONFLICT, f"The target would alter protected {feature.replace('_', ' ')}.", pin, PRESERVE))
        elif feature == "moustache" and regions.get(region, {}).get("coverage") == "none":
            findings.append(a.finding(CONFLICT, "This construction clears the protected moustache.", pin, PRESERVE))
        elif not regions.get(region) or not user.context.regions.get(region) or any(
            key.startswith(region + ":") for key in a.gaps
        ):
            a.gap(f"preservation:{region}", f"Can the target retain the existing {feature.replace('_', ' ')}?", 0)
            findings.append(a.finding(NEEDS, f"Preservation of {feature.replace('_', ' ')} is unresolved.", pin, PRESERVE))
    if "beard" in user.protected and any(c["kind"] in _CUT_CHANGES for c in changes):
        findings.append(a.finding(CONFLICT, "The known cutting changes would alter a protected beard.", pin, PRESERVE))
    permitted = user.context.clear_regions
    if permitted is not None and any(c["kind"] == "clear" and c["region"] not in permitted for c in changes):
        findings.append(a.finding(CONFLICT, "The target clears a region outside the explicit clearance list.", pin, PRESERVE))
    reversible = user.no_cutting or "reversible" in user.desired
    if reversible and any(c["kind"] in _CUT_CHANGES for c in changes):
        findings.append(a.finding(CONFLICT, "The required change crosses the explicit no-cutting restriction.", pin, PRESERVE))
    if reversible and not changes and a.gaps:
        findings.append(a.finding(NEEDS, "Confirm that this target requires no cutting under the stated restriction.", pin, PRESERVE))
    if user.unmapped:
        findings.append(a.finding(NEEDS, "Some owner requirements have no bounded interpretation.", PRESERVE))
    return findings


_CUT_CHANGES = frozenset(("clear", "shorten", "separate", "boundary_refinement_possible", "define_edge"))


def _beard_visual_goal(a: Assessment, user: GroomingInputs, canonical: str, construction: dict, pin: PIN):
    visual, goal, preference = [], [], []
    if "hair_beard_coordination" in user.desired:
        unknown = next((item for item in a.claims if _identity(item) == beard_pin(
            "facial-visual-effects", "combined-hair-beard-effect-unassessed"
        )), None)
        visual.append({"status": NEEDS, "reason": "A combined hair-and-beard effect is unassessed.",
                       "evidence": [], "unresolved_evidence": [unknown] if unknown else []})
    for tag, effect, supported in (
        ("jaw_definition", "jaw-edge-definition", construction.get("edge") == "defined"),
        ("fuller_appearance", "lateral-width-option", canonical in {"grooming-full-beard", "grooming-natural-full-beard"}),
    ):
        if tag not in user.desired:
            continue
        effect_pin = beard_pin("facial-visual-effects", effect)
        if supported and a.get_claim(effect_pin):
            reason = ("A defined edge can make the jaw perimeter more visible where coverage permits."
                      if tag == "jaw_definition" else
                      "Retained side volume can increase visible lower-face width where growth permits; no growth increase is established.")
            visual.append(a.finding(CONDITIONAL, reason, effect_pin))
            goal.append(a.finding(CONDITIONAL, "This local effect addresses the explicit appearance goal under its conditions.", effect_pin))
        else:
            visual.append(a.finding(NEEDS, "No executable visual interpretation for this goal and construction.", pin))
    if "chin_focus" in user.desired and canonical in _CHIN_FOCUSED:
        goal.append(a.finding(SUPPORTED, "The construction retains a chin-focused region.", pin))
    if not visual:
        visual.append(a.finding(CONDITIONAL, "Visual fit is unassessed without a supported local effect and explicit goal. Face shape alone is insufficient.", pin))
    if "natural_outline" in user.desired and construction.get("edge") == "defined":
        preference.append(a.finding(CONFLICT, "The defined edge conflicts with the stated natural-outline preference.", pin, PRESERVE))
    if canonical in user.context.preferred_profiles:
        preference.append(a.finding(SUPPORTED, "This canonical construction was explicitly preferred for comparison.", pin))
    if canonical in user.context.excluded_profiles:
        preference.append(a.finding(CONFLICT, "This canonical construction was explicitly excluded.", pin))
    return visual, goal, preference


def _beard(user: GroomingInputs, knowledge, canonical: str) -> dict:
    projected = knowledge.lookup_internal_grooming_profile(canonical) or {}
    scoped_lookup = getattr(knowledge, "lookup_scoped_grooming_claim", None)
    lookup = (lambda *pin: scoped_lookup(canonical, *pin)) if scoped_lookup else knowledge.lookup_internal_grooming_claim
    if projected.get("complete") and "fuller_appearance" in user.desired and canonical in {
        "grooming-full-beard", "grooming-natural-full-beard",
    }:
        visual = lookup(K8 + "facial-visual-effects", 1, "lateral-width-option")
        if visual["claim"]:
            projected = _add_projected(projected, {"claims": [visual["claim"]]})
        elif visual["issue"]:
            projected = _add_projected(projected, {"issues": [visual["issue"]]})
    if projected.get("complete") and "hair_beard_coordination" in user.desired:
        combined = lookup(K8 + "facial-visual-effects", 1,
                                                            "combined-hair-beard-effect-unassessed")
        projected = _add_projected(projected, {"claims": [combined["claim"]] if combined["claim"] else [],
                                               "issues": [combined["issue"]] if combined["issue"] else []})
    a = Assessment(projected)
    base = {"canonical_id": canonical, "profile_revision": projected.get("revision"),
            "construction": None, "alternatives": [], "transformation": []}
    pin = _CONSTRUCTIONS.get(canonical)
    if pin is None and projected.get("complete"):
        base.update(coverage="knowledge_only", status="knowledge_only", construction=projected["construction"])
        return {**base, **a.report()}
    claim = a.get_claim(pin) if pin else None
    if not projected.get("complete") or projected.get("revision") != 1 or not claim or not claim["essential"]:
        a.gap("essential_construction", None)
        dimensions = {name: _dimension([a.finding(WITHHELD, "Exact essential construction knowledge is unavailable.")])
                      for name in _DIMENSIONS}
        return {**base, "coverage": "executable" if pin else "unavailable", "status": WITHHELD,
                "dimensions": dimensions, **a.report()}

    construction = projected["construction"]
    _stored_conflicts(a, user, check_presence=True)
    if _presence_conflict(a, user, {"overall", *construction.get("regions", {})}):
        physical, changes = [a.finding(NEEDS, "Temporary coverage and recorded beard presence disagree.", pin)], []
    else:
        physical, changes = _physical(a, user, construction, pin)
    preservation = _preservation(a, user, construction, changes, pin)
    visual, goal, preference = _beard_visual_goal(a, user, canonical, construction, pin)
    cutting = any(change["kind"] in _CUT_CHANGES for change in changes)
    practical, cadence = _practical(a, user, beard=True, action=cutting)
    if user.workplace == "clean_shaven_only" and projected["family"] != "clean_shaven":
        practical.append(a.finding(CONFLICT, "The explicit workplace requirement excludes this visible-hair construction.", BEARD_WORK, pin))
    if cutting and user.context.tools is None and not user.no_cutting:
        a.gap("tools", "Which compatible tools and attachments are available?", 2)
        practical.append(a.finding(NEEDS, "Tool availability for the known cutting changes is unknown.", BEARD_TOOLS, pin))
    elif cutting and user.context.tools is not None and not user.no_cutting:
        compatible = user.context.tools & {"manual_razor", "electric_shaver", "guarded_trimmer", "detail_trimmer"}
        if not compatible:
            practical.append(a.finding(CONFLICT, "The known inventory cannot perform the recorded cutting changes.", BEARD_TOOLS, pin))
        else:
            removal = any(change["kind"] in ("clear", "separate") for change in changes)
            trimming = any(change["kind"] in ("shorten", "define_edge", "boundary_refinement_possible") for change in changes)
            if (removal and not compatible & {"manual_razor", "electric_shaver"}) or (
                trimming and not compatible & {"guarded_trimmer", "detail_trimmer"}
            ):
                practical.append(a.finding(CONFLICT, "Known tools do not cover every required kind of change.", BEARD_TOOLS, pin))
            else:
                practical.append(a.finding(CONDITIONAL, "Check the actual head, guard or shave mode for each regional change.", BEARD_TOOLS, pin))
    if cutting and user.context.reported_discomfort == "recurring":
        practical.append(a.finding(PROFESSIONAL, "Recurring discomfort limits home cutting or shaving; qualified assessment is appropriate.", COMFORT))
    if "conflict" in user.appearance["beardPresent"]:
        physical.append(a.finding(NEEDS, "Conflicting appearance observations remain separate and do not establish regional growth.", pin))
    if a.get_claim(REGROWTH):
        for change in changes:
            change["evidence"] = a.finding(CONDITIONAL, "Removal requires regrowth to reverse; future growth is unverified.", pin, REGROWTH)["evidence"]
    else:
        changes = []
        a.gap("knowledge:" + REGROWTH[2], None)
    transformation = a.finding(CONDITIONAL if changes else NEEDS if a.gaps else SUPPORTED,
                               "Review regional changes and retained features before any irreversible action.", pin, PRESERVE)
    dimensions = {name: _dimension(items) for name, items in (
        ("physical", physical), ("visual", visual), ("goal", goal), ("preference", preference),
        ("preservation", preservation), ("practical", practical), ("transformation", [transformation]),
        ("information", [a.finding(NEEDS if a.gaps else SUPPORTED, "Information completeness is reported independently.")]),
    )}
    status = _status([dimensions[name] for name in ("physical", "preference", "preservation", "practical", "information")])
    conflicts = [item for dimension in dimensions.values() for item in dimension["findings"] if item["status"] == CONFLICT]
    return {**base, "coverage": "executable", "status": status, "construction": construction,
            "dimensions": dimensions, "conflicts": conflicts, "transformation": changes, "cadence": cadence,
            "alternative_evidence": a.get_claim(BEARD_ALT), **a.report()}

_MANUAL = grooming_pin("face-and-neck", "manual-shave-for-close-finish")
_ELECTRIC = grooming_pin("face-and-neck", "electric-shave-by-device-mode")
_GUARDED = grooming_pin("face-and-neck", "guarded-shortening-retains-stubble")
_SELECTIVE = grooming_pin("face-and-neck", "clear-outside-protected-outline")
_BROW = grooming_pin("brows-and-sideburns", "arrange-brows-without-removal")
_BROW_PRECISION = grooming_pin("brows-and-sideburns", "brow-trim-or-removal-is-precision-work")
_SIDEBURN = grooming_pin("brows-and-sideburns", "sideburn-edge-keep-endpoint")
_NECK = grooming_pin("face-and-neck", "neck-edge-refine-with-beard-preserved")
_PREP = grooming_pin("products-and-comfort", "cleansing-and-shaving-preparation")
_PRODUCT = grooming_pin("products-and-comfort", "moisturizer-and-retained-hair-conditioning")
_TOOL_CHOICE = grooming_pin("tools", "cutting-tools-by-selected-task")
_REGION = {
    "clean_shaven": "face", "retained_stubble": "face", "eyebrow_refinement": "brows",
    "sideburn_refinement": "sideburns", "neckline_refinement": "neckline",
}
_EXPLICIT_REGIONS = {
    "cheeks": "cheeks", "jawline": "jawline", "chin": "chin", "upper_lip": "moustache",
    "under_lip": "under_lip", "neckline": "neckline",
}
_ACTIONS = {
    "retained_stubble": ("guarded_shortening", _GUARDED, ("guarded_trimmer",)),
    "eyebrow_refinement": ("reversible_brow_arrangement", _BROW, ("brow_brush", "comb")),
    "sideburn_refinement": ("sideburn_perimeter_only", _SIDEBURN, ("detail_trimmer",)),
    "neckline_refinement": ("neck_edge_only", _NECK, ("detail_trimmer",)),
}
_ARRANGEMENT_TOOLS = grooming_pin("tools", "arrangement-and-precision-tools")
_SUPPORTING = {"tools", "products", "practical_constraints"}


def _products(context):
    if context.existing_products is not None:
        return context.existing_products
    if context.tools is None:
        return None
    return context.tools & {"shave_prep", "post_grooming_product"}
_HELD_REASONS = {WITHHELD, CONFLICT, PROFESSIONAL}
BROW_EVIDENCE = {
    "arrangement": _BROW,
    "preservation": BROW_PRESERVE,
    "care": TOOL_CARE,
    "comfort": COMFORT,
}


def _general_findings(user: GroomingInputs, a: Assessment, objective: str, region: str | None):
    context = user.context
    findings, activities, optional, alternatives = [], [], [], []
    if objective == "selective_removal" and region not in _EXPLICIT_REGIONS and context.clear_regions == frozenset():
        findings.append(a.finding(SUPPORTED, "The explicit clearance list is empty. Leave the regions unchanged.", _SELECTIVE))
        return findings, activities, optional, alternatives, None
    checks_only = objective == "skin_comfort"
    practical, cadence = _practical(a, user, beard=False, action=not checks_only)
    findings.extend(practical)
    if user.unmapped:
        findings.append(a.finding(NEEDS, "Unmapped owner requirements need clarification before acting.", REVERSIBLE))
    if objective == "skin_comfort" or context.reported_discomfort == "recurring":
        if not _required(a, COMFORT):
            findings.append(a.finding(WITHHELD, "The exact comfort safeguard is unavailable."))
            return findings, activities, optional, alternatives, cadence
    if context.reported_discomfort == "recurring":
        findings.append(a.finding(PROFESSIONAL, "Report recurring discomfort for qualified assessment before additional irritating contact.", COMFORT))
    if objective == "skin_comfort":
        if context.reported_discomfort is None:
            a.gap("discomfort", "Has grooming caused discomfort, and does it recur?", 1)
            findings.append(a.finding(NEEDS, "Comfort history is unknown.", COMFORT))
        elif context.reported_discomfort != "recurring":
            findings.append(a.finding(CONDITIONAL, "Consider reduced contact and defer any finish that would require repeating an uncomfortable step.", COMFORT))
        return findings, activities, optional, alternatives, cadence

    if user.workplace == "clean_shaven_only" and objective == "retained_stubble":
        findings.append(a.finding(CONFLICT, "The confirmed clean-shaven workplace rule conflicts with retained stubble.", WORK, _GUARDED))
    if context.desired_finish == "defined" and "natural_outline" in user.desired:
        findings.append(a.finding(CONFLICT, "The defined finish conflicts with the stated natural-outline preference.", REVERSIBLE))
    if context.desired_finish == "close" and objective == "retained_stubble":
        findings.append(a.finding(CONFLICT, "A close finish conflicts with the retained-stubble objective.", _GUARDED))
    if context.desired_finish == "stubble" and objective == "clean_shaven":
        findings.append(a.finding(CONFLICT, "Retained stubble conflicts with the clean-shaven objective.", _MANUAL))

    removal_regions = None
    if objective == "clean_shaven":
        removal_regions = set(_EXPLICIT_REGIONS.values()) if region == "face" else {_EXPLICIT_REGIONS.get(region, region)}
        if context.clear_regions is not None and not removal_regions <= context.clear_regions:
            findings.append(a.finding(CONFLICT, "A close finish would extend beyond the permitted clearance regions.", _MANUAL, REVERSIBLE))
    elif objective == "selective_removal":
        removal_regions = {_EXPLICIT_REGIONS[region]} if region in _EXPLICIT_REGIONS else context.clear_regions
        if context.clear_regions is not None and region in _EXPLICIT_REGIONS and not removal_regions <= context.clear_regions:
            findings.append(a.finding(CONFLICT, "The selected region is outside the explicitly permitted clearance.", _SELECTIVE, REVERSIBLE))
        if removal_regions is None:
            a.gap("clear_regions", "Which visible regions should be cleared?", 0)
            findings.append(a.finding(NEEDS, "No clearance regions have been specified.", _SELECTIVE))
            return findings, activities, optional, alternatives, cadence
        if removal_regions - set(_EXPLICIT_REGIONS.values()) - {"sideburns"}:
            findings.append(a.finding(CONFLICT, "The selected areas are outside this facial and neck removal technique.", _SELECTIVE))
    if removal_regions:
        if ("beard" in user.protected or ("moustache" in user.protected and "moustache" in removal_regions)
                or ("chin_length" in user.protected and "chin" in removal_regions)
                or (user.protected & {"sideburn_endpoints", "hairstyle"} and "sideburns" in removal_regions)):
            findings.append(a.finding(CONFLICT, "Clearance overlaps an explicitly protected region or length.", _SELECTIVE, REVERSIBLE, _MANUAL))
    if objective == "retained_stubble" and user.protected & {"beard", "moustache", "chin_length", "sideburn_endpoints"}:
        findings.append(a.finding(CONFLICT, "Broad guarded shortening is outside the protected scope.", _GUARDED, REVERSIBLE))

    if _status(findings) in _HELD_REASONS:
        return findings, activities, optional, alternatives, cadence

    checked = (removal_regions if removal_regions else
               {"overall"} if region == "face" else {_EXPLICIT_REGIONS.get(region, region)})
    if _presence_conflict(a, user, checked):
        findings.append(a.finding(NEEDS, "Temporary coverage and recorded beard presence disagree.",
                                  _SELECTIVE if objective == "selective_removal" else
                                  _GUARDED if objective == "retained_stubble" else _MANUAL))
        return findings, activities, optional, alternatives, cadence

    if (objective == "clean_shaven" and removal_regions and all(
        context.regions.get(area) and context.regions[area].clear_view is True
        and context.regions[area].coverage == "none" for area in removal_regions
    )):
        appearance = (GG + "appearance-and-objectives", 1, "visible-hair-and-growth-capacity")
        findings.append(a.finding(SUPPORTED, "The confirmed current appearance already meets the visible-hair objective. Growth capacity remains unknown.", appearance))
        return findings, activities, optional, alternatives, cadence

    no_cutting = user.no_cutting or "reversible" in user.desired or context.desired_finish == "arrange_only"
    if no_cutting and objective != "eyebrow_refinement":
        findings.append(a.finding(CONFLICT, "This interpreted technique requires cutting or removal, which the stated boundary excludes.", REVERSIBLE))
        return findings, activities, optional, alternatives, cadence
    if objective == "eyebrow_refinement" and context.desired_finish == "defined":
        if "brow_arch" in user.protected:
            findings.append(a.finding(CONFLICT, "The temporary reshape request conflicts with the explicit natural-arch preservation boundary.",
                                      BROW_PRESERVE, _BROW_PRECISION))
        else:
            findings.append(a.finding(PROFESSIONAL, "A defined reshaping request exceeds the pilot's reversible brow technique.",
                                      _BROW_PRECISION))
        if a.get_claim(REVERSIBLE):
            alternatives.append(a.finding(
                CONDITIONAL, "Keep the natural arch and outline unchanged; do not reshape.", BROW_PRESERVE, REVERSIBLE,
            ))
        return findings, activities, optional, alternatives, cadence

    if objective in _ACTIONS:
        action, pin, available = _ACTIONS[objective]
    else:
        use_electric = context.tools and "electric_shaver" in context.tools and (
            context.electric_mode is not None or "manual_razor" not in context.tools
        )
        action, pin, available = (("electric_shave", _ELECTRIC, ("electric_shaver",)) if use_electric
                                  else ("manual_shave", _MANUAL, ("manual_razor",)))
    required = [pin, TOOL_CARE]
    if objective == "selective_removal":
        required.append(_SELECTIVE)
    if objective == "eyebrow_refinement":
        required.append(BROW_PRESERVE)
    needs_prep = action == "manual_shave" or (action == "electric_shave" and context.electric_mode == "wet")
    if needs_prep:
        required.extend((_PREP, TOLERANCE))
    missing_required = [item for item in required if not _required(a, item)]
    if missing_required:
        findings.append(a.finding(WITHHELD, "The exact interpreted technique or selective-removal evidence is unavailable."))
        return findings, activities, optional, alternatives, cadence

    if context.tools is None:
        a.gap("tools", "Which compatible tools and attachments are available?", 2)
        findings.append(a.finding(NEEDS, "Tool availability is unknown.", INVENTORY, pin))
    elif not set(available).intersection(context.tools):
        findings.append(a.finding(CONFLICT, "The known inventory lacks the tool required by this technique.", INVENTORY, pin))
    if action == "electric_shave" and context.electric_mode is None:
        a.gap("electric_mode", "Which wet or dry modes does the available electric shaver support?", 1)
        findings.append(a.finding(NEEDS, "The electric use mode needs verification.", _ELECTRIC))
    products = _products(context)
    if needs_prep:
        if products is None:
            a.gap("shave_prep", "Which compatible preparation and post-grooming products are available?", 1)
            findings.append(a.finding(NEEDS, "Required preparation availability is unknown.", _PREP, INVENTORY))
        elif "shave_prep" not in products:
            findings.append(a.finding(CONFLICT, "The needed compatible shaving preparation is absent from the known inventory.", pin, INVENTORY))
        elif context.product_tolerance != "tolerated":
            if context.product_tolerance is None:
                a.gap("prep_tolerance", "Is the available shaving preparation tolerated in this region?", 1)
                findings.append(a.finding(NEEDS, "Preparation tolerance is unknown.", pin, TOLERANCE))
            else:
                findings.append(a.finding(CONFLICT, "A reported product reaction rules out this preparation.", pin, TOLERANCE))
    if _status(findings) in _HELD_REASONS:
        return findings, activities, optional, alternatives, cadence

    for area in sorted(checked):
        observed = context.regions.get(area)
        if not observed or observed.clear_view is None:
            a.gap(f"{area}:view", f"Can you clearly see the {area.replace('_', ' ')} area to be groomed?", 1)
            findings.append(a.finding(NEEDS, "Confirm visibility before attempting the selected technique.", pin))
        elif not observed.clear_view:
            findings.append(a.finding(CONFLICT, "The target edge or working region is not clearly visible.", pin))
    precision = objective in ("sideburn_refinement", "neckline_refinement", "selective_removal")
    if precision:
        areas = ", ".join(area.replace("_", " ") for area in sorted(checked))
        boundary_key = "boundary:" + areas
        confirmed_boundary = context.boundary_confirmations.get(boundary_key, context.technique_scope_confirmed)
        if confirmed_boundary is None:
            a.gap(boundary_key, f"Can you isolate the agreed edge in {areas} without crossing protected hair?", 0)
            findings.append(a.finding(NEEDS, "The exact working boundary and control are unconfirmed.", pin, REVERSIBLE))
        elif not confirmed_boundary:
            findings.append(a.finding(CONFLICT, "The agreed edge cannot be isolated or controlled.", pin, REVERSIBLE))
    if objective == "retained_stubble":
        for area in sorted(checked):
            hair = context.regions.get(area)
            if hair and hair.coverage == "none":
                findings.append(a.finding(CONFLICT, "There is no currently visible hair in the selected region to retain as stubble.", _GUARDED))
            elif not hair or hair.coverage is None or hair.length is None:
                a.gap(f"{area}:stubble", f"Is there usable hair length in {area.replace('_', ' ')} to retain as stubble?", 1)
                findings.append(a.finding(NEEDS, "Visible hair and usable starting length are unconfirmed in the selected region.", _GUARDED))

    if _status(findings) in _HELD_REASONS:
        return findings, activities, optional, alternatives, cadence
    if a.gaps:
        return findings, activities, optional, alternatives, cadence
    technique = a.finding(CONDITIONAL, "Match the chosen technique to the recorded prerequisites and protected scope.",
                          pin, *(_SELECTIVE,) if objective == "selective_removal" else ())
    findings.append(technique)
    if needs_prep:
        findings.append(a.finding(CONDITIONAL, "Use compatible shaving preparation already tolerated in the selected area.", _PREP, TOLERANCE))
    if objective == "eyebrow_refinement":
        findings.append(a.finding(CONDITIONAL, "Keep the existing natural arch and outline; arrangement must not remove or reshape hair.",
                                  BROW_PRESERVE, pin))
    brow = context.regions.get("brows")
    if action == "reversible_brow_arrangement" and brow and brow.asymmetry == "visible":
        findings.append(a.finding(CONDITIONAL, "Keep the observed asymmetry and natural outline during reversible arrangement.", pin))
    activities.append({"activity": action, "regions": sorted(checked), "frequency": cadence, "required": True,
                       "evidence": technique["evidence"],
                       "required_resources": [next((tool for tool in available if tool in (context.tools or ())), available[0])]
                       + (["shave_prep"] if needs_prep else [])})
    if a.get_claim(TOOL_CARE):
        activities.append({"activity": "device_or_implement_care_after_use", "regions": sorted(checked),
                           "frequency": "as_needed", "required": True,
                           "evidence": a.finding(CONDITIONAL, "Care follows the device or implement instructions.", TOOL_CARE)["evidence"]})
    if (action in ("manual_shave", "electric_shave") and context.product_tolerance == "tolerated"
            and "post_grooming_product" in (products or ()) and a.get_claim(_PRODUCT) and a.get_claim(TOLERANCE)):
        optional.append({"activity": "consider_existing_tolerated_post_grooming_product", "required": False,
                         "frequency": "as_needed", "evidence": a.finding(CONDITIONAL, "A tolerated moisturizer is optional.", _PRODUCT, TOLERANCE)["evidence"]})
    if objective == "eyebrow_refinement" and a.get_claim(REVERSIBLE):
        alternatives.append(a.finding(CONDITIONAL, "Leave the natural arch and outline unchanged if temporary arrangement is unnecessary.", REVERSIBLE, _BROW))
    return findings, activities, optional, alternatives, cadence


def _add_projected(target: dict, *packs: dict) -> dict:
    claims = {_identity(item): item for pack in (target, *packs) for item in pack.get("claims", ())}
    return {**target, "claims": list(claims.values()),
            "issues": [issue for pack in (target, *packs) for issue in pack.get("issues", ())]}


def _finish_clashes(selections, user: GroomingInputs) -> set:
    """Find competing clear/retain objectives only where their regions overlap."""
    facial = set(_EXPLICIT_REGIONS.values())
    clear, retain = {}, {}
    for objective, region in selections:
        if region is not None and region not in ("face", "cheeks", "jawline", "chin", "upper_lip", "under_lip"):
            if (objective, region) != ("selective_removal", "neckline"):
                continue
        key = (objective, region or _REGION.get(objective))
        area = _EXPLICIT_REGIONS.get(region)
        if objective in ("clean_shaven", "selective_removal"):
            clear[key] = {area} if area else facial if objective == "clean_shaven" else set(user.context.clear_regions or ())
        elif objective == "retained_stubble":
            retain[key] = {area} if area else facial
    return {key for left, regions in clear.items() for right, retained in retain.items()
            if regions & retained for key in (left, right)}


def _supporting(user: GroomingInputs, get_general, get_pack, objective: str, region: str | None, clashes: set, a: Assessment) -> dict:
    context = user.context
    selection = context.requested_activity
    findings = []
    task = None
    alternatives = []
    if selection is None:
        a.gap("requested_activity", "Which grooming activity would you like help with?", 0)
        findings.append(a.finding(NEEDS, "Select an activity to assess the resources and constraints that apply."))
    else:
        task = _general(user, get_general, selection, region, clashes)
        alternatives.extend(task["alternatives"])
        if task["status"] not in _HELD_REASONS:
            for gap in task["missing_information"]:
                if objective == "practical_constraints" or gap["key"] in {
                    "tools", "electric_mode", "shave_prep", "prep_tolerance", "clear_regions",
                }:
                    a.gap(gap["key"], gap["question"], gap["priority"])
        if task["coverage"] == "unresolved" and not any(
            issue["reason"] == "knowledge_unavailable" for issue in task["knowledge_issues"]
        ):
            findings.append(a.finding(NEEDS, "The selected activity and region could not be resolved."))
        elif objective == "tools":
            if selection == "eyebrow_refinement":
                pin = _ARRANGEMENT_TOOLS
            elif selection in ("retained_stubble", "sideburn_refinement", "neckline_refinement"):
                pin = _ACTIONS[selection][1]
                a.projected = _add_projected(a.projected, get_pack(selection, region or _REGION[selection]))
            else:
                pin = _TOOL_CHOICE
            if _required(a, pin):
                categories = (_ACTIONS[selection][2] if selection in _ACTIONS
                              else ("manual_razor", "electric_shaver"))
                inventory = context.tools
                available = sorted(set(categories) & (inventory or set()))
                if inventory is None:
                    a.gap("tools", "Which compatible tools and attachments are available?", 2)
                    reason = f"Confirm availability of a compatible tool for the selected activity ({', '.join(categories)})."
                    status = NEEDS
                elif available:
                    reason = (
                        f"The confirmed inventory includes relevant categories ({', '.join(available)}). "
                        "Check the activity assessment for compatibility and use conditions."
                    )
                    status = CONDITIONAL
                else:
                    reason = f"The confirmed inventory lacks the relevant categories ({', '.join(categories)}). Other categories do not substitute."
                    status = CONFLICT
                    if not alternatives and a.get_claim(REVERSIBLE):
                        alternatives.append(a.finding(CONDITIONAL, "Defer the change and leave the selected region as it is.", REVERSIBLE))
                findings.append(a.finding(status, reason, pin))
                if available and a.get_claim(TOOL_CARE):
                    findings.append(a.finding(CONDITIONAL, "Follow the implement instructions for cleaning, drying and storage after use.", TOOL_CARE))
            else:
                findings.append(a.finding(WITHHELD, "The exact tool category guidance is unavailable."))
        elif objective == "products":
            if selection in ("clean_shaven", "selective_removal"):
                products = _products(context)
                if a.get_claim(_PREP):
                    findings.append(a.finding(
                        CONDITIONAL, "Compatible shaving cream or gel is required for the manual wet-shave method.", _PREP,
                    ))
                if (products is not None and "post_grooming_product" not in products
                        and a.get_claim(_PRODUCT)):
                    findings.append(a.finding(CONDITIONAL, "Skip the optional post-grooming product. It is absent from the confirmed inventory.", _PRODUCT))
                if task["optional_activities"]:
                    findings.append(a.finding(CONDITIONAL, "An existing tolerated moisturizer is optional.", _PRODUCT, TOLERANCE))
            elif (selection == "retained_stubble" and task["activities"]
                  and "post_grooming_product" in (_products(context) or ())
                  and context.product_tolerance == "tolerated"
                  and a.get_claim(_PRODUCT) and a.get_claim(TOLERANCE)):
                findings.append(a.finding(
                    CONDITIONAL, "A tolerated existing facial-hair conditioner is optional if wanted for manageability.",
                    _PRODUCT, TOLERANCE,
                ))
            if not findings:
                findings.append(a.finding(WITHHELD, "No product-category step is established for the selected scope and evidence."))
            if (context.avoid_purchases or user.owner.max_budget == 0) and a.get_claim(INVENTORY):
                findings.append(a.finding(SUPPORTED, "Use confirmed existing resources only.", INVENTORY))
        else:
            practical, _ = _practical(a, user, beard=False, action=True)
            findings.extend(practical)
            if user.workplace == "clean_shaven_only" and a.get_claim(WORK):
                findings.append(a.finding(CONFLICT if selection == "retained_stubble" else CONDITIONAL,
                                          "Apply the confirmed clean-shaven workplace restriction to the selected activity.", WORK))
            if not findings and a.get_claim(INVENTORY):
                findings.append(a.finding(CONDITIONAL, "Feasibility depends on confirmed compatible tools and tolerated existing products.", INVENTORY))
        if task["status"] in _HELD_REASONS or a.gaps:
            findings.append(a.finding(task["status"] if task["status"] in _HELD_REASONS else NEEDS,
                                      "See the requested activity assessment for the remaining requirements."))
    return {"objective": objective, "region": region, "coverage": "supporting",
            "status": _status(findings), "findings": findings, "activity_assessment": task,
            "activities": [], "optional_activities": [],
            "alternatives": alternatives, **a.report()}


def _general(user: GroomingInputs, get_general, objective: str, region: str | None, clashes: set) -> dict:
    region = region or _REGION.get(objective)

    def get_pack(pack_objective, pack_region):
        return get_general(pack_objective, pack_region, owner=(objective, region))

    projected = get_pack(objective, region)
    if projected.get("issues") and not projected.get("claims"):
        a = Assessment(projected)
        return {"objective": objective, "region": region, "coverage": "unresolved", "status": NEEDS,
                "findings": [], "activities": [], "optional_activities": [], "alternatives": [], **a.report()}

    if objective in _SUPPORTING:
        if objective == "products":
            projected = _add_projected(projected, get_pack("practical_constraints", None))
        return _supporting(user, get_general, get_pack, objective, region, clashes, Assessment(projected))

    if objective in ("combined_minimal", "routine"):
        a = Assessment(projected)
        findings, tasks, activities, optional = [], [], [], []
        _stored_conflicts(a, user)
        if not user.context.activities:
            a.gap("routine_activities", "Which specific regions or grooming activities belong in the minimal routine?", 0)
            findings.append(a.finding(NEEDS, "Choose the desired activities before composing the routine.", ROUTINE))
        elif not _required(a, ROUTINE):
            findings.append(a.finding(WITHHELD, "The exact routine-composition claim is unavailable."))
        else:
            task_user = user
            if objective == "routine" and user.context.cadence is None:
                task_user = replace(user, context=user.context.model_copy(update={"cadence": "unresolved"}))
            for selection in dict.fromkeys(user.context.activities):
                task = _general(task_user, get_general, selection, region, clashes)
                if task["coverage"] == "unresolved" and not any(
                    issue["reason"] == "knowledge_unavailable" for issue in task["knowledge_issues"]
                ):
                    continue
                tasks.append(task)
                activities.extend(task["activities"])
                optional.extend(task["optional_activities"])
                for gap in task["missing_information"]:
                    a.gap(gap["key"], None if task["status"] in _HELD_REASONS else gap["question"], gap["priority"])
            status = _status(tasks) if tasks else NEEDS
            if not tasks:
                a.gap("routine_activities", "Which activities apply within the selected region?", 0)
            if objective == "routine" and user.context.current_routine and activities:
                assigned = {item["frequency"] for item in activities if item["activity"] != "device_or_implement_care_after_use"}
                if assigned & set(user.context.current_routine):
                    findings.append(a.finding(CONDITIONAL, "The activity can be considered within the existing routine at the matching cadence.", ROUTINE))
            findings.append(a.finding(status, "The routine contains only individually assessed requested activities. Blocked or unresolved actions stay out.", ROUTINE))
        return {"objective": objective, "region": region, "coverage": "composed", "status": _status(findings),
                "findings": findings, "tasks": tasks, "activities": activities, "optional_activities": optional,
                "alternatives": [alternative for task in tasks for alternative in task["alternatives"]], **a.report()}

    if objective in _ACTIONS or objective in ("clean_shaven", "selective_removal"):
        packs = [get_pack("tools", None)]
        if objective in ("clean_shaven", "selective_removal"):
            packs.append(get_pack("products", None))
        if objective == "selective_removal":
            packs.append(get_pack("clean_shaven", None))
        if user.context.reported_discomfort == "recurring":
            packs.append(get_pack("skin_comfort", None))
        projected = _add_projected(projected, *packs)
    a = Assessment(projected)
    _stored_conflicts(a, user, check_presence=objective in ("clean_shaven", "retained_stubble", "selective_removal"))
    if (objective, region) in clashes:
        finish = (GG + "appearance-and-objectives", 1, "clean-shaven-and-stubble")
        findings = [a.finding(CONFLICT, "The request would both clear and retain visible hair in an overlapping region.",
                              finish, _SELECTIVE)]
        activities, optional, alternatives, cadence = [], [], [], None
    else:
        findings, activities, optional, alternatives, cadence = _general_findings(user, a, objective, region)
    if a.gaps and _status(findings) not in _HELD_REASONS:
        findings.append(a.finding(NEEDS, "Some required information is unresolved."))
    return {"objective": objective, "region": region, "coverage": "executable",
            "status": _status(findings), "findings": findings, "cadence": cadence,
            "activities": activities, "optional_activities": optional, "alternatives": alternatives, **a.report()}


def _questions(beard: list[dict], general: list[dict]) -> list[dict]:
    candidates = {}
    for result in (*beard, *general):
        choices = list(result.get("alternatives", ()))
        if result["status"] not in (*_HELD_REASONS, "knowledge_only") or result.get("tasks"):
            choices.append(result)
        for option in choices:
            if "missing_information" not in option:
                continue
            affected = option.get("canonical_id") or option["objective"]
            for gap in option["missing_information"]:
                if not gap["question"]:
                    continue
                # Multiple unmapped text fields share a single bounded clarification.
                key = "unmapped_requirements" if gap["key"].startswith("unmapped:") else gap["key"]
                item = candidates.setdefault(key, {**gap, "key": key, "affected": []})
                if affected not in item["affected"]:
                    item["affected"].append(affected)
    return sorted(candidates.values(), key=lambda item: (item["priority"], item["key"]))[:3]


def _beard_with_alternatives(user, knowledge, profiles) -> list[dict]:
    assessed = {}

    def evaluate(canonical):
        if canonical not in assessed:
            assessed[canonical] = _beard(user, knowledge, canonical)
        return assessed[canonical]

    results = []
    for canonical in dict.fromkeys(profiles):
        result = evaluate(canonical)
        if result["status"] == CONFLICT and result.get("alternative_evidence") and canonical not in user.context.excluded_profiles:
            for target in _ALTERNATIVES.get(canonical, ()):
                if target in user.context.excluded_profiles:
                    continue
                alt = evaluate(target)
                if alt["status"] in _HELD_REASONS or alt["dimensions"]["physical"]["status"] in (NEEDS, CONFLICT):
                    continue
                if alt["dimensions"]["preservation"]["status"] in (NEEDS, CONFLICT):
                    continue
                if user.desired & {"jaw_definition", "fuller_appearance"} and alt["dimensions"]["goal"]["status"] != SUPPORTED:
                    continue
                result_alternatives = {"canonical_id": target, "status": CONDITIONAL, "dimensions": alt["dimensions"],
                                       "missing_information": alt["missing_information"], "evidence": [result["alternative_evidence"]]}
                result = {**result, "alternatives": [*result["alternatives"], result_alternatives]}
            if result["alternatives"]:
                comparison = result["alternative_evidence"]
                result = {
                    **result, "supporting_claims": [*result["supporting_claims"], comparison],
                    "projected_only_claims": [claim for claim in result["projected_only_claims"]
                                              if _identity(claim) != _identity(comparison)],
                }
        results.append({key: value for key, value in result.items() if key != "alternative_evidence"})
    return results


def evaluate_grooming(
    style_profile: dict, preferences: dict, *, observations: dict | None = None,
    context: GroomingContext | None = None, profiles: tuple[str, ...] = (),
    general: tuple[tuple[str, str | None], ...] = (),
    knowledge: CatalogKnowledgeSource | None = None,
) -> dict:
    """Compare requested candidates and independent objectives without ranking or persisting."""
    if not profiles and not general:
        raise ValueError("Select at least one profile or General Grooming objective.")
    source = knowledge if knowledge is not None else CatalogKnowledgeSource()
    user = resolve_inputs(style_profile, preferences, observations or {}, context or GroomingContext())
    cached = {}

    scoped_general = getattr(source, "retrieve_scoped_general", None)

    def get_general(objective, region, *, owner=None):
        if scoped_general is not None:
            requested_objective, requested_region = owner or (objective, region)
            return scoped_general(objective=objective, region=region, requested_objective=requested_objective,
                                  requested_region=requested_region)
        key = (objective, region)
        if key not in cached:
            cached[key] = source.retrieve_internal_general_grooming(objective=objective, region=region)
        return cached[key]

    beard = _beard_with_alternatives(user, source, profiles)
    selections = list(dict.fromkeys(general))
    task_scopes = [
        (activity, region)
        for objective, region in selections if objective in ("combined_minimal", "routine")
        for activity in user.context.activities
        if not any(
            issue["reason"] == "unresolved_objective_region"
            for issue in get_general(activity, region or _REGION.get(activity)).get("issues", ())
        )
    ]
    clashes = _finish_clashes((*selections, *task_scopes), user)
    grooming = [_general(user, get_general, objective, region, clashes) for objective, region in selections]
    for result in (*beard, *grooming):
        result["alternatives_status"] = "conditional" if result["alternatives"] else "unavailable"
    return {"scope": "internal_draft_pilot", "customer_eligible": False, "inputs": user.snapshot(),
            "beard": beard, "general": grooming, "follow_up_questions": _questions(beard, grooming)}
