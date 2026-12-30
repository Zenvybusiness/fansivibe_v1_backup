"""Internal K10.2 garment and fit decision intelligence.

This module connects the K10.1 FFO knowledge to existing User Model,
garment, wardrobe, product and temporary request data. It is internal and
customer-ineligible; no persistence, public API, legacy scoring or Flutter
changes occur here.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Any

from app.data.ffo import corpus, garment_access
from app.domain import skin_body_profile as skin_body
from app.domain.owner_context import OwnerContext
from app.domain.style_preferences import ExplicitStylePreferences

K10_SUBJECTS = garment_access.K10_SUBJECTS
SUBJECT_RULES = garment_access.SUBJECT_RULES
_FIT_LABELS = {
    "compression": "compression-fit",
    "fitted": "fitted-fit",
    "regular": "regular-fit",
    "relaxed": "relaxed-fit",
    "loose": "loose-fit",
    "oversized": "oversized-fit",
    "slim": "slim-fit",
    "tailored": "tailored-fit",
}
_DRAFT_AUTHORIZATION = "K10.1 claims are draft and not customer-authorized"


def _field(value: object, name: str, default: object = None) -> object:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _text(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _texts(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value.strip(),) if value.strip() else ()
    if isinstance(value, (list, tuple, set)):
        return tuple(
            item.strip() for item in value
            if isinstance(item, str) and item.strip()
        )
    return ()


def _key(value: object) -> str:
    return " ".join(
        str(value or "").casefold().replace("-", " ").replace("_", " ").split()
    )


def _unique(values: tuple[Any, ...]) -> tuple[Any, ...]:
    seen: set[Any] = set()
    unique = []
    for value in values:
        marker = repr(value)
        if marker not in seen:
            seen.add(marker)
            unique.append(value)
    return tuple(unique)


def _ref(resolved: Mapping[str, Any]) -> dict:
    reference = resolved.get("reference") or {}
    return {
        "doc_id": reference.get("doc_id"),
        "revision": reference.get("revision"),
        "claim_id": reference.get("claim_id"),
        "customer_eligible": False,
    }


def _evidence_refs(items: tuple[dict, ...]) -> tuple[dict, ...]:
    evidence = []
    for item in items:
        for ref in item.get("evidence") or ():
            if ref.get("kind") == "local":
                evidence.append({
                    "doc_id": ref.get("doc_id"),
                    "revision": ref.get("revision"),
                    "status": ref.get("status"),
                })
    return _unique(tuple(dict(ref) for ref in evidence))


@dataclass(frozen=True)
class GarmentMeasurement:
    """A body, garment, or brand-chart measurement with its definition."""

    point: str
    value: float
    unit: str = "cm"
    definition: str = "circumference"
    kind: str = "garment"
    source: str = "unknown"
    confirmed: bool = False
    uncertainty: float | None = None
    verification_status: str = "unknown"
    measured_at: str | None = None
    variant_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "point": self.point,
            "value": self.value,
            "unit": self.unit,
            "definition": self.definition,
            "kind": self.kind,
            "source": self.source,
            "confirmed": self.confirmed,
            "uncertainty": self.uncertainty,
            "verification_status": self.verification_status,
            "measured_at": self.measured_at,
            "variant_id": self.variant_id,
        }


@dataclass(frozen=True)
class GarmentItem:
    item_id: str | None = None
    name: str | None = None
    category: str | None = None
    subcategory: str | None = None
    construction: tuple[str, ...] = ()
    fit: str | None = None
    fit_confidence: float | None = None
    silhouette: str | None = None
    material: str | None = None
    textile: str | None = None
    pattern: str | None = None
    color: str | None = None
    size_label: str | None = None
    measurements: tuple[GarmentMeasurement, ...] = ()
    stretch: bool | None = None
    properties: Mapping[str, Any] = field(default_factory=dict)
    owned: bool = False
    available: bool | None = None
    price: float | None = None
    currency: str | None = None
    source: str = "unknown"

    @classmethod
    def from_record(cls, record: object) -> "GarmentItem":
        item_id = _field(record, "id")
        return cls(
            item_id=str(item_id) if item_id is not None else None,
            name=str(_field(record, "name", "") or "") or None,
            category=str(_field(record, "category", "") or "") or None,
            subcategory=str(_field(record, "subcategory", "") or "") or None,
            fit=str(_field(record, "fit", "") or "") or None,
            fit_confidence=_field(record, "fit_confidence"),
            material=str(_field(record, "material", "") or "") or None,
            color=str(_field(record, "color", "") or "") or None,
            owned=True,
            available=True,
            source="wardrobe",
        )

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "name": self.name,
            "category": self.category,
            "subcategory": self.subcategory,
            "construction": list(self.construction),
            "fit": self.fit,
            "fit_confidence": self.fit_confidence,
            "silhouette": self.silhouette,
            "material": self.material,
            "textile": self.textile,
            "pattern": self.pattern,
            "color": self.color,
            "size_label": self.size_label,
            "measurements": [item.to_dict() for item in self.measurements],
            "stretch": self.stretch,
            "properties": dict(self.properties),
            "owned": self.owned,
            "available": self.available,
            "price": self.price,
            "currency": self.currency,
            "source": self.source,
        }


def _profile_style(profile: object) -> tuple[dict, dict]:
    preferences = _field(profile, "preferences", {}) or {}
    style = _field(profile, "style_profile", {}) or {}
    return (
        dict(preferences) if isinstance(preferences, Mapping) else {},
        dict(style) if isinstance(style, Mapping) else {},
    )


def _owner_measurements(style: Mapping[str, Any]) -> tuple[GarmentMeasurement, ...]:
    points = (
        ("shoulder_width_cm", "shoulder"),
        ("chest_circumference_cm", "chest"),
        ("waist_circumference_cm", "waist"),
        ("hip_circumference_cm", "hip"),
        ("inseam_cm", "inseam"),
        ("neck_circumference_cm", "neck"),
        ("upper_arm_circumference_cm", "upper_arm"),
        ("thigh_circumference_cm", "thigh"),
        ("arm_length_cm", "arm_length"),
        ("torso_length_cm", "torso_length"),
    )
    measurements = []
    for field_name, point in points:
        value = skin_body.positive_cm(style.get(field_name))
        if value is not None:
            measurements.append(GarmentMeasurement(
                point=point,
                value=value,
                definition="length" if point in {"inseam", "arm_length", "torso_length"} else "circumference",
                kind="body",
                source="profile",
                confirmed=True,
            ))
    return tuple(measurements)


@dataclass(frozen=True)
class GarmentUserContext:
    measurements: tuple[GarmentMeasurement, ...] = ()
    height_cm: float | None = None
    body_shape: str | None = None
    shoulder_slope: str | None = None
    torso_leg_proportion: str | None = None
    preferred_fits: tuple[str, ...] = ()
    preferred_fits_by_category: Mapping[str, str] = field(default_factory=dict)
    clothing_sizes: tuple[dict, ...] = ()
    preferred_categories: tuple[str, ...] = ()
    excluded_categories: tuple[str, ...] = ()
    preferred_materials: tuple[str, ...] = ()
    excluded_materials: tuple[str, ...] = ()
    preferred_patterns: tuple[str, ...] = ()
    preferred_silhouettes: tuple[str, ...] = ()
    preferred_colors: tuple[str, ...] = ()
    disliked_colors: tuple[str, ...] = ()
    color_exclusions: tuple[str, ...] = ()
    style_identity: str | None = None
    aesthetics: tuple[str, ...] = ()
    goals: tuple[str, ...] = ()
    daily_routine: str | None = None
    work_environment: tuple[str, ...] = ()
    regular_activities: tuple[str, ...] = ()
    comfort_requirements: tuple[str, ...] = ()
    dress_requirements: tuple[str, ...] = ()
    appearance_boundaries: str | None = None
    practical_restrictions: str | None = None
    min_budget: float | None = None
    max_budget: float | None = None
    budget_currency: str | None = None
    no_purchase: bool = False
    wardrobe: tuple[GarmentItem, ...] = ()
    conflicts: tuple[str, ...] = ()
    source: str = "guest"
    disliked_aesthetics: tuple[str, ...] | None = None

    @classmethod
    def from_owner(
        cls, profile: object, wardrobe: tuple[object, ...] = (),
    ) -> "GarmentUserContext":
        preferences, style = _profile_style(profile)
        explicit = ExplicitStylePreferences.from_preferences(preferences)
        owner = OwnerContext.from_preferences(preferences)
        raw_explicit = preferences.get("explicit_style_preferences")
        raw_explicit = raw_explicit if isinstance(raw_explicit, Mapping) else {}

        def group(name: str) -> tuple[str, ...] | None:
            values = raw_explicit.get(name)
            if not isinstance(values, list):
                return None
            return tuple(str(value).strip().lower() for value in values if isinstance(value, str) and value.strip())

        fits = preferences.get("preferred_fits_by_category")
        fits = {
            str(category).lower(): str(fit).strip().lower()
            for category, fit in (fits.items() if isinstance(fits, Mapping) else ())
            if isinstance(fit, str) and fit.strip()
        }
        sizes = tuple(
            dict(size) for size in preferences.get("clothing_sizes") or ()
            if isinstance(size, Mapping)
        )
        return cls(
            measurements=_owner_measurements(style),
            height_cm=skin_body.positive_cm(style.get("height_cm")),
            body_shape=style.get("body_shape") if isinstance(style.get("body_shape"), str) else None,
            shoulder_slope=style.get("shoulder_slope") if isinstance(style.get("shoulder_slope"), str) else None,
            torso_leg_proportion=style.get("torso_leg_proportion") if isinstance(style.get("torso_leg_proportion"), str) else None,
            preferred_fits=_texts(preferences.get("preferred_fits")) or _texts(preferences.get("preferredFits")),
            preferred_fits_by_category=fits,
            clothing_sizes=sizes,
            preferred_categories=group("preferredGarmentCategories") or (),
            excluded_categories=group("excludedGarmentCategories") or (),
            preferred_materials=explicit.preferred_materials or (),
            excluded_materials=explicit.excluded_materials or (),
            preferred_patterns=group("preferredPatterns") or (),
            preferred_silhouettes=_texts(preferences.get("preferred_silhouettes")) or _texts(preferences.get("preferredSilhouettes")),
            preferred_colors=explicit.preferred_colors or (),
            disliked_colors=explicit.disliked_colors or (),
            color_exclusions=tuple(explicit.excluded_colors or ()),
            style_identity=style.get("style_type") if isinstance(style.get("style_type"), str) else None,
            aesthetics=explicit.preferred_aesthetics or (),
            goals=_texts(preferences.get("appearance_goals")),
            daily_routine=owner.daily_routine,
            work_environment=owner.work_environment or (),
            regular_activities=owner.regular_activities or (),
            comfort_requirements=owner.comfort_requirements or (),
            dress_requirements=owner.dress_requirements or (),
            appearance_boundaries=_text(
                preferences.get("appearance_boundaries")
                or preferences.get("appearanceBoundaries")
            ),
            practical_restrictions=_text(
                preferences.get("practical_restrictions")
                or preferences.get("practicalRestrictions")
            ),
            min_budget=owner.min_budget,
            max_budget=owner.max_budget,
            budget_currency=owner.budget_currency,
            no_purchase=owner.max_budget == 0,
            wardrobe=tuple(GarmentItem.from_record(record) for record in wardrobe),
            source="returning_owner",
            disliked_aesthetics=explicit.disliked_aesthetics,
        )


@dataclass(frozen=True)
class GarmentRequest:
    items: tuple[GarmentItem, ...] = ()
    purpose: str = "general"
    desired_fit: str | None = None
    desired_silhouette: str | None = None
    desired_effect: str | None = None
    desired_changes: tuple[str, ...] = ()
    preserve: tuple[str, ...] = ()
    acceptable_tradeoffs: tuple[str, ...] = ()
    occasion: str | None = None
    temporary_preferred_fit: str | None = None
    temporary_comfort_requirements: tuple[str, ...] = ()
    temporary_dress_requirements: tuple[str, ...] = ()
    movement_required: bool = False
    sitting_walking: bool = False
    virtual_tryon: bool = False
    physical_fit_requested: bool = False
    visual_requested: bool = True
    practical_requested: bool = True
    wants_alternatives: bool = False
    owned_only: bool = False
    no_purchase: bool = False
    candidate_items: tuple[GarmentItem, ...] = ()
    feedback: str | None = None


@dataclass(frozen=True)
class GarmentKnowledgeGate:
    index: Mapping[str, Any]
    unavailable_doc_ids: frozenset[str] = frozenset()
    unavailable_claim_ids: frozenset[tuple[str, str]] = frozenset()
    unavailable_evidence_doc_ids: frozenset[str] = frozenset()
    expected_revisions: tuple[tuple[str, int], ...] = ()

    @classmethod
    def internal(cls, index: Mapping[str, Any]) -> "GarmentKnowledgeGate":
        return cls(index=index)

    def _accept(self, resolved: Mapping[str, Any]) -> bool:
        if resolved.get("issue"):
            return False
        reference = resolved.get("reference") or {}
        doc_id = reference.get("doc_id")
        claim_id = reference.get("claim_id")
        if not doc_id or not claim_id:
            return False
        if doc_id in self.unavailable_doc_ids:
            return False
        if (doc_id, claim_id) in self.unavailable_claim_ids:
            return False
        doc = self.index["by_id"].get(doc_id)
        if doc is None or doc.get("status") in {"withdrawn", "retired", "deprecated"}:
            return False
        expected = dict(self.expected_revisions)
        if doc_id in expected and reference.get("revision") != expected[doc_id]:
            return False
        for evidence in resolved.get("evidence") or ():
            if evidence.get("kind") != "local":
                continue
            evidence_doc = evidence.get("doc_id")
            if evidence_doc in self.unavailable_doc_ids or evidence_doc in self.unavailable_evidence_doc_ids:
                return False
            if evidence_doc in expected and evidence.get("revision") != expected[evidence_doc]:
                return False
            if evidence.get("status") in {"withdrawn", "retired", "deprecated"}:
                return False
            if evidence.get("resolved") is False:
                return False
        return True

    def claim(self, doc_id: str, claim_id: str) -> dict | None:
        resolved = garment_access.claim_reference(self.index, doc_id, claim_id)
        if not self._accept(resolved):
            return None
        return {
            "reference": _ref(resolved),
            "claim": deepcopy(resolved["claim"]),
            "evidence": tuple(deepcopy(resolved["evidence"])),
        }

    def rule(self, rule_id: str) -> tuple[dict, ...]:
        doc = self.index["by_id"].get(rule_id)
        if doc is None or doc.get("doc_type") != "rule":
            return ()
        claims = []
        for claim in doc.get("claims", ()):
            resolved = self.claim(rule_id, claim["claim_id"])
            if resolved is None:
                return ()
            claims.append(resolved)
        return tuple(claims)


@dataclass(frozen=True)
class GarmentFinding:
    subject: str
    status: str
    statement: str
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "status": self.status,
            "statement": self.statement,
            "claim_refs": list(self.claim_refs),
            "evidence_refs": list(self.evidence_refs),
            "conditions": list(self.conditions),
            "limitations": list(self.limitations),
        }


@dataclass(frozen=True)
class GarmentDimension:
    status: str
    findings: tuple[GarmentFinding, ...] = ()
    conditions: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "findings": [finding.to_dict() for finding in self.findings],
            "conditions": list(self.conditions),
            "limitations": list(self.limitations),
            "claim_refs": list(self.claim_refs),
            "evidence_refs": list(self.evidence_refs),
        }


@dataclass(frozen=True)
class GarmentQuestion:
    question_id: str
    prompt: str
    reason: str
    affects: tuple[str, ...]
    kind: str
    options: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "question_id": self.question_id,
            "prompt": self.prompt,
            "reason": self.reason,
            "affects": list(self.affects),
            "kind": self.kind,
            "options": list(self.options),
        }


@dataclass(frozen=True)
class GarmentAlternative:
    kind: str
    replaces_item_id: str | None
    alternative_item_id: str | None
    alternative_canonical_id: str | None
    alternative_name: str | None
    changes: str
    preserves: tuple[str, ...] = ()
    addresses: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    evidence_required: tuple[str, ...] = ()
    owned: bool | None = None
    available: bool | None = None
    affordability: str = "unknown"
    physical_fit_unknown: bool = True
    requirement_assessment: tuple[dict, ...] = ()
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "replaces_item_id": self.replaces_item_id,
            "alternative_item_id": self.alternative_item_id,
            "alternative_canonical_id": self.alternative_canonical_id,
            "alternative_name": self.alternative_name,
            "changes": self.changes,
            "preserves": list(self.preserves),
            "addresses": list(self.addresses),
            "limitations": list(self.limitations),
            "evidence_required": list(self.evidence_required),
            "owned": self.owned,
            "available": self.available,
            "affordability": self.affordability,
            "physical_fit_unknown": self.physical_fit_unknown,
            "requirement_assessment": list(self.requirement_assessment),
            "claim_refs": list(self.claim_refs),
            "evidence_refs": list(self.evidence_refs),
        }


@dataclass(frozen=True)
class GarmentEvaluation:
    status: str
    dimensions: dict[str, GarmentDimension]
    resolved_items: tuple[dict, ...]
    physical_fit: dict
    visual: dict
    practical: dict
    preferences: dict
    context: dict
    color: dict
    alternatives: tuple[GarmentAlternative, ...]
    questions: tuple[GarmentQuestion, ...]
    limitations: tuple[str, ...]
    evidence: tuple[dict, ...]
    information: dict
    eligibility: dict
    learning: dict
    coverage: dict[str, str]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "dimensions": {key: value.to_dict() for key, value in self.dimensions.items()},
            "resolved_items": list(self.resolved_items),
            "physical_fit": self.physical_fit,
            "visual": self.visual,
            "practical": self.practical,
            "preferences": self.preferences,
            "context": self.context,
            "color": self.color,
            "alternatives": [item.to_dict() for item in self.alternatives],
            "questions": [question.to_dict() for question in self.questions],
            "limitations": list(self.limitations),
            "evidence": list(self.evidence),
            "information": self.information,
            "eligibility": self.eligibility,
            "learning": self.learning,
            "coverage": self.coverage,
        }

    as_dict = to_dict


def _dimension(
    subject: str,
    status: str,
    findings: tuple[GarmentFinding, ...] = (),
    *,
    claims: tuple[dict, ...] = (),
    conditions: tuple[str, ...] = (),
    limitations: tuple[str, ...] = (),
) -> GarmentDimension:
    return GarmentDimension(
        status=status,
        findings=findings,
        conditions=_unique(tuple(conditions) + tuple(
            value for finding in findings for value in finding.conditions
        )),
        limitations=_unique(tuple(limitations) + tuple(
            value for finding in findings for value in finding.limitations
        )),
        claim_refs=_unique(tuple(_ref(item) for item in claims)),
        evidence_refs=_evidence_refs(claims),
    )


def _unavailable(subject: str) -> GarmentDimension:
    return _dimension(
        subject,
        "withheld",
        (GarmentFinding(
            subject,
            "withheld",
            "Required K10.1 claims are missing, stale, withdrawn or gated; no conclusion is inferred.",
        ),),
        limitations=("Dependent conclusions are withheld when required knowledge is unavailable.",),
    )


def _fit_resolution(index: Mapping[str, Any], value: str | None) -> dict | None:
    if not value:
        return None
    resolved = garment_access.resolve_garment_concept(index, value, entity_kind="fit")
    if resolved["resolution"] in {"unknown", "ambiguous"}:
        label = _FIT_LABELS.get(_key(value))
        if label:
            return garment_access.resolve_garment_concept(index, label, entity_kind="fit")
    return resolved


def _resolved_item(index: Mapping[str, Any], item: GarmentItem) -> dict:
    def resolve(value: str | None, kind: str, *, fit: bool = False) -> dict | None:
        if not value:
            return None
        result = _fit_resolution(index, value) if fit else garment_access.resolve_garment_concept(
            index, value, entity_kind=kind,
        )
        return result

    return {
        "item": item.to_dict(),
        "subcategory": resolve(item.subcategory, "garment"),
        "fit": resolve(item.fit, "fit", fit=True),
        "silhouette": resolve(item.silhouette, "silhouette"),
        "material": resolve(item.material, "material"),
        "textile": resolve(item.textile, "textile"),
        "pattern": resolve(item.pattern, "pattern"),
        "construction": tuple(
            {"raw": value, "resolved": resolve(value, "garment_construction")}
            for value in item.construction
        ),
    }


def _identity_dimension(index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...]) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["garment_identity"])
    if not claims:
        return _unavailable("garment_identity")
    if not items:
        return _dimension("garment_identity", "not_assessed", claims=claims)
    findings = []
    for item in items:
        resolved = _resolved_item(index, item)
        subcategory = resolved["subcategory"]
        if subcategory and subcategory["canonical_ids"]:
            findings.append(GarmentFinding(
                "garment_identity", "supported",
                f"Garment subcategory '{item.subcategory}' resolves to {subcategory['canonical_ids'][0]}.",
                limitations=("A category grouping such as tops or bottoms is not a garment identity.",),
            ))
        else:
            findings.append(GarmentFinding(
                "garment_identity", "needs_information",
                f"Garment subcategory '{item.subcategory or 'unknown'}' is not an exact knowledge identity; it was not guessed.",
                limitations=("Supply a supported garment type before making identity-specific claims.",),
            ))
        if item.material:
            material = resolved["material"]
            if material and material["resolution"] in {"unknown", "ambiguous"}:
                textile = garment_access.resolve_garment_concept(index, item.material, entity_kind="textile")
                if textile["canonical_ids"]:
                    findings.append(GarmentFinding(
                        "garment_identity", "needs_information",
                        f"Raw material '{item.material}' is a textile identity, not a fiber/material identity.",
                        limitations=("Fiber and fabric are separate knowledge axes.",),
                    ))
    status = "supported" if any(f.status == "supported" for f in findings) else "needs_information"
    return _dimension("garment_identity", status, tuple(findings), claims=claims)


def _construction_dimension(index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...]) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["construction"])
    if not claims:
        return _unavailable("construction")
    if not items:
        return _dimension("construction", "not_assessed", claims=claims)
    findings = []
    for item in items:
        resolved = _resolved_item(index, item)
        if not item.construction:
            findings.append(GarmentFinding(
                "construction", "unknown",
                "Construction is unknown for this garment; it was not inferred from category, fit or silhouette.",
            ))
            continue
        for value in resolved["construction"]:
            result = value["resolved"]
            status = "supported" if result and result["canonical_ids"] else "needs_information"
            findings.append(GarmentFinding(
                "construction", status,
                f"Construction feature '{value['raw']}' resolves to {result['canonical_ids'] if result else ()}.",
                limitations=("Construction effects are conditional on garment, fabric and cut.",),
            ))
    status = "conditional" if any(f.status in {"supported", "needs_information"} for f in findings) else "unknown"
    return _dimension("construction", status, tuple(findings), claims=claims)


def _materials_dimension(index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...]) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["materials"])
    if not claims:
        return _unavailable("materials")
    if not items:
        return _dimension("materials", "not_assessed", claims=claims)
    findings = []
    for item in items:
        if item.material:
            result = garment_access.resolve_garment_concept(index, item.material, entity_kind="material")
            if result["canonical_ids"]:
                findings.append(GarmentFinding(
                    "materials", "supported",
                    f"Fiber/material '{item.material}' resolves to {result['canonical_ids'][0]}.",
                ))
            else:
                findings.append(GarmentFinding(
                    "materials", "needs_information",
                    f"Fiber/material '{item.material}' is not an exact material identity; it was not treated as one.",
                ))
        if item.textile:
            result = garment_access.resolve_garment_concept(index, item.textile, entity_kind="textile")
            findings.append(GarmentFinding(
                "materials",
                "supported" if result["canonical_ids"] else "needs_information",
                f"Textile/fabric '{item.textile}' resolves to {result['canonical_ids'] if result['canonical_ids'] else 'unknown'}.",
                limitations=("Fabric structure is not the same as fiber composition.",),
            ))
        if item.stretch is None:
            findings.append(GarmentFinding(
                "materials", "unknown",
                "Stretch is not supplied; fiber identity alone does not establish stretch.",
            ))
    status = "conditional" if any(f.status == "supported" for f in findings) else "needs_information"
    return _dimension("materials", status, tuple(findings), claims=claims)


def _pattern_dimension(index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...]) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["pattern_surface"])
    if not claims:
        return _unavailable("pattern_surface")
    if not items:
        return _dimension("pattern_surface", "not_assessed", claims=claims)
    findings = []
    for item in items:
        if item.pattern:
            result = garment_access.resolve_garment_concept(index, item.pattern, entity_kind="pattern")
            findings.append(GarmentFinding(
                "pattern_surface",
                "supported" if result["canonical_ids"] else "needs_information",
                f"Pattern '{item.pattern}' resolves to {result['canonical_ids'] if result['canonical_ids'] else 'unknown'}.",
                limitations=("A solid pattern does not establish texture or surface finish.",),
            ))
        else:
            findings.append(GarmentFinding(
                "pattern_surface", "unknown",
                "Pattern and surface are unknown; they were not inferred from color or material.",
            ))
    return _dimension("pattern_surface", "conditional" if findings else "unknown", tuple(findings), claims=claims)


def _fit_dimension(
    index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest,
) -> tuple[GarmentDimension, dict]:
    claims = gate.rule(SUBJECT_RULES["fit"])
    if not claims:
        return _unavailable("fit"), {"state": "unavailable"}
    data = {"stored": None, "temporary": request.temporary_preferred_fit, "effective": None, "source": None}
    findings = []
    for item in items:
        resolved = _fit_resolution(index, item.fit)
        if resolved and resolved["canonical_ids"]:
            findings.append(GarmentFinding(
                "fit", "supported",
                f"Garment fit '{item.fit}' resolves to {resolved['canonical_ids'][0]}; actual ease remains unknown without measurements.",
                limitations=("Fit labels are not interchangeable across brands or size systems.",),
            ))
            if item.fit_confidence is None:
                findings.append(GarmentFinding(
                    "fit", "conditional",
                    "Fit-label confidence was not supplied; the label is not treated as physical-fit evidence.",
                ))
            else:
                findings.append(GarmentFinding(
                    "fit", "conditional",
                    f"Fit-label confidence is {item.fit_confidence:g}; it describes the label evidence, not actual ease.",
                ))
        elif item.fit:
            findings.append(GarmentFinding(
                "fit", "needs_information",
                f"Garment fit '{item.fit}' is not an exact fit identity; it was not treated as slim or regular.",
            ))
        else:
            findings.append(GarmentFinding("fit", "unknown", "No garment fit label or fit evidence was supplied."))

    preferred = None
    preferred_source = None
    if items:
        item = items[0]
        category = (item.category or "").lower()
        preferred = context.preferred_fits_by_category.get(category) if category else None
        preferred_source = "category_specific" if preferred else None
        preferred = preferred or (context.preferred_fits[0] if context.preferred_fits else None)
        if preferred and preferred_source is None:
            preferred_source = "general"
    if preferred:
        data["stored"] = preferred
        data["source"] = preferred_source
    desired = request.temporary_preferred_fit or request.desired_fit
    if desired:
        desired_resolved = _fit_resolution(index, desired)
        effective = desired_resolved["canonical_ids"][0] if desired_resolved and desired_resolved["canonical_ids"] else desired
        data["effective"] = effective
        data["source"] = "temporary_request" if request.temporary_preferred_fit else "requested_fit"
    elif preferred:
        resolved = _fit_resolution(index, preferred)
        data["effective"] = resolved["canonical_ids"][0] if resolved and resolved["canonical_ids"] else preferred
    if data["stored"] and data["temporary"] and _key(data["stored"]) != _key(data["temporary"]):
        findings.append(GarmentFinding(
            "fit", "conflict",
            f"Temporary fit '{data['temporary']}' differs from stored preference '{data['stored']}'. Temporary request takes precedence for this evaluation and is not persisted.",
            limitations=("No permanent preference change is made by this evaluator.",),
        ))
    status = "conflict" if any(f.status == "conflict" for f in findings) else (
        "supported" if any(f.status == "supported" for f in findings) else "conditional" if data["effective"] else "needs_information"
    )
    return _dimension("fit", status, tuple(findings), claims=claims), data


def _silhouette_dimension(index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...]) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["silhouette"])
    if not claims:
        return _unavailable("silhouette")
    if not items:
        return _dimension("silhouette", "not_assessed", claims=claims)
    findings = []
    for item in items:
        resolved = garment_access.resolve_garment_concept(index, item.silhouette, entity_kind="silhouette") if item.silhouette else None
        if resolved and resolved["canonical_ids"]:
            findings.append(GarmentFinding(
                "silhouette", "conditional",
                f"Silhouette '{item.silhouette}' resolves to {resolved['canonical_ids'][0]}; it describes outer shape, not fit.",
                limitations=("A wide-leg silhouette does not establish a loose waist or any local fit.",),
            ))
        else:
            findings.append(GarmentFinding(
                "silhouette", "unknown",
                "Silhouette is unknown; it was not inferred from fit, category or fabric.",
            ))
    return _dimension("silhouette", "conditional" if any(f.status == "conditional" for f in findings) else "unknown", tuple(findings), claims=claims)


def _body_garment_dimension(
    index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext,
) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["body_garment"])
    if not claims:
        return _unavailable("body_garment")
    body = tuple(item for item in context.measurements if item.kind == "body")
    findings = [
        GarmentFinding(
            "body_garment", "supported" if body else "unknown",
            "Personal body measurements and garment measurements are separate evidence classes."
            if body else "No personal body measurements are available; no body measurement was fabricated.",
            limitations=("Body shape alone is not a substitute for measurements or a suitability judgment.",),
        ),
    ]
    if context.body_shape:
        findings.append(GarmentFinding(
            "body_garment", "conditional",
            f"Body shape '{context.body_shape}' is descriptive and was not used to infer physical fit or suitability.",
        ))
    return _dimension("body_garment", "conditional" if body else "unknown", tuple(findings), claims=claims)


def _physical_fit(
    index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest,
) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["size_fit"])
    if not claims:
        return _unavailable("size_fit")
    if not request.physical_fit_requested and request.purpose != "physical_fit":
        return _dimension("size_fit", "not_assessed", claims=claims)
    if not items:
        return _dimension(
            "size_fit", "needs_information",
            (GarmentFinding("size_fit", "needs_information", "No garment was supplied for physical-fit assessment."),),
            claims=claims,
        )
    if request.virtual_tryon:
        return _dimension(
            "size_fit", "evidence_insufficient",
            (GarmentFinding("size_fit", "evidence_insufficient", "Virtual try-on does not establish physical fit, comfort or garment measurements."),),
            claims=claims,
        )
    body = tuple(measurement for measurement in context.measurements if measurement.kind == "body")
    body_by_point: dict[str, GarmentMeasurement] = {}
    for measurement in body:
        current = body_by_point.get(measurement.point)
        if current is None or (measurement.confirmed and not current.confirmed):
            body_by_point[measurement.point] = measurement
    findings = []
    if not body:
        findings.append(GarmentFinding(
            "size_fit", "needs_information",
            "Personal body measurements are missing; personal physical fit cannot be confirmed.",
        ))
    for item in items:
        charts = tuple(
            measurement for measurement in item.measurements
            if "chart" in measurement.source.casefold()
        )
        garment = tuple(
            measurement for measurement in item.measurements
            if measurement.kind == "garment" and measurement not in charts
        )
        if item.size_label:
            findings.append(GarmentFinding(
                "size_fit", "conditional",
                f"Size label '{item.size_label}' is a brand/category-specific identifier, not a measurement or proof of physical fit.",
            ))
        if charts:
            findings.append(GarmentFinding(
                "size_fit", "needs_information",
                "A brand body-size chart is not an actual garment measurement and was not compared as one.",
            ))
        if not garment:
            findings.append(GarmentFinding(
                "size_fit", "needs_information",
                "Garment measurements are missing; physical fit cannot be confirmed from a size label, category or image.",
            ))
        if garment and body:
            garment_by_point: dict[str, GarmentMeasurement] = {}
            for measurement in garment:
                garment_by_point.setdefault(measurement.point, measurement)
            for point, garment_value in garment_by_point.items():
                body_value = body_by_point.get(point)
                if body_value is None:
                    continue
                if (
                    garment_value.unit.casefold() != body_value.unit.casefold()
                    or garment_value.definition != body_value.definition
                    or garment_value.definition not in {"circumference", "length"}
                ):
                    findings.append(GarmentFinding(
                        "size_fit", "evidence_insufficient",
                        f"Measurement '{point}' was not compared because units or definitions are incompatible.",
                    ))
                    continue
                difference = garment_value.value - body_value.value
                findings.append(GarmentFinding(
                    "size_fit", "conditional",
                    f"Compatible {point} values differ by {difference:.1f} {garment_value.unit}; this is a descriptive difference, not proof of suitable fit.",
                    limitations=("Wearing ease, design ease and garment-specific feedback remain required.",),
                ))
        if item.stretch is None:
            findings.append(GarmentFinding(
                "size_fit", "unknown",
                "Stretch is unknown; no stretch allowance was assumed.",
            ))
    status = "evidence_insufficient" if any(f.status == "evidence_insufficient" for f in findings) else (
        "needs_information" if any(f.status == "needs_information" for f in findings) else "conditional"
    )
    return _dimension("size_fit", status, tuple(findings), claims=claims)


def _visual_dimension(
    index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest,
) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["visual_effects"])
    if not claims:
        return _unavailable("visual_effects")
    if not request.visual_requested or not items:
        return _dimension("visual_effects", "not_assessed", claims=claims)
    item = items[0]
    effect = _key(request.desired_effect or " ".join(context.goals))
    findings = []
    if "structured" in effect:
        if item.construction:
            findings.append(GarmentFinding(
                "visual_effects", "conditional",
                "Known construction features may support a structured appearance, subject to cut, fabric and fit.",
            ))
        else:
            findings.append(GarmentFinding(
                "visual_effects", "needs_information",
                "A structured appearance was requested, but construction is unknown; no visual guarantee is made.",
            ))
    if "volume" in effect or "relaxed" in effect:
        if item.silhouette:
            findings.append(GarmentFinding(
                "visual_effects", "conditional",
                f"Silhouette '{item.silhouette}' may support the requested volume direction; it does not establish fit.",
                limitations=("Length, fabric and body proportions can change the visual effect.",),
            ))
        else:
            findings.append(GarmentFinding(
                "visual_effects", "needs_information",
                "A volume direction was requested, but silhouette is unknown.",
            ))
    if not findings:
        findings.append(GarmentFinding(
            "visual_effects", "conditional",
            "Visual suitability is conditional on silhouette, construction, length, fabric and stated goals; no universal attractiveness or body judgment is made.",
        ))
    return _dimension("visual_effects", "conditional", tuple(findings), claims=claims)


def _practical_dimension(
    gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest,
) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["comfort"])
    if not claims:
        return _unavailable("comfort")
    if not request.practical_requested or not items:
        return _dimension("comfort", "not_assessed", claims=claims)
    item = items[0]
    findings = []
    if item.stretch is not None:
        findings.append(GarmentFinding(
            "comfort", "conditional",
            f"Stretch is stated as {item.stretch}; actual comfort and movement still depend on fit and garment construction.",
        ))
    else:
        findings.append(GarmentFinding(
            "comfort", "unknown",
            "Stretch is unknown; fiber identity alone does not establish stretch or comfort.",
        ))
    for name in ("breathability", "care", "movement"):
        if name in item.properties:
            findings.append(GarmentFinding(
                "comfort", "conditional",
                f"{name.title()} is supplied as {item.properties[name]!r}; it remains a garment-specific property.",
            ))
        elif name in {"breathability", "movement"} and (request.movement_required or request.sitting_walking):
            findings.append(GarmentFinding(
                "comfort", "needs_information",
                f"{name.title()} is missing; no claim is made from fiber identity.",
            ))
    if request.movement_required or request.sitting_walking:
        findings.append(GarmentFinding(
            "comfort", "conditional",
            "Movement and sitting/walking requirements were requested; verify them with actual garment measurements, stretch and wearing feedback.",
        ))
    if context.comfort_requirements or request.temporary_comfort_requirements:
        findings.append(GarmentFinding(
            "comfort", "conditional",
            "Comfort requirements are personal and contextual; they do not establish actual comfort without garment evidence.",
        ))
    if context.dress_requirements or request.temporary_dress_requirements:
        findings.append(GarmentFinding(
            "comfort", "conditional",
            "Dress requirements are context-specific and are not generalized into a permanent lifestyle rule.",
        ))
    status = "needs_information" if any(f.status == "needs_information" for f in findings) else "conditional"
    return _dimension("comfort", status, tuple(findings), claims=claims)


def _preferences_dimension(
    index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest,
) -> tuple[GarmentDimension, dict]:
    claims = gate.rule(SUBJECT_RULES["preferences"])
    if not claims:
        return _unavailable("preferences"), {"effective_fit": None, "conflict": False}
    findings = []
    general_fit = context.preferred_fits[0] if context.preferred_fits else None
    temporary_fit = request.temporary_preferred_fit or request.desired_fit
    item_data = []
    for item in items:
        category = (item.category or "").lower() or None
        category_fit = context.preferred_fits_by_category.get(category) if category else None
        effective = temporary_fit or category_fit or general_fit
        source = (
            "temporary_request" if temporary_fit
            else "category_specific" if category_fit
            else "general" if general_fit
            else None
        )
        conflict = bool(
            temporary_fit and category_fit
            and _key(temporary_fit) != _key(category_fit)
        )
        item_data.append({
            "category": category,
            "category_fit": category_fit,
            "general_fit": general_fit,
            "temporary_fit": temporary_fit,
            "effective_fit": effective,
            "source": source,
            "conflict": conflict,
        })
        if category_fit:
            findings.append(GarmentFinding(
                "preferences", "supported",
                f"Category-specific fit preference for {category} is '{category_fit}' and applies only to that category.",
            ))
        if conflict:
            findings.append(GarmentFinding(
                "preferences", "conflict",
                f"Temporary fit '{temporary_fit}' conflicts with stored category preference '{category_fit}'; the temporary request is used for this evaluation only.",
                limitations=("No stored preference is overwritten.",),
            ))
        if category and category in {_key(value) for value in context.excluded_categories}:
            findings.append(GarmentFinding("preferences", "blocked", f"Category '{category}' is explicitly excluded."))
        if item.material and {_key(value) for value in context.excluded_materials} & {_key(item.material)}:
            findings.append(GarmentFinding("preferences", "blocked", f"Material '{item.material}' is explicitly excluded."))
        if item.pattern and context.preferred_patterns:
            matched = _key(item.pattern) in {_key(value) for value in context.preferred_patterns}
            findings.append(GarmentFinding(
                "preferences", "supported" if matched else "not_aligned",
                f"Pattern '{item.pattern}' {'matches' if matched else 'does not match'} stored pattern preferences.",
            ))
        if item.category and context.preferred_categories:
            matched = _key(item.category) in {_key(value) for value in context.preferred_categories}
            findings.append(GarmentFinding(
                "preferences", "supported" if matched else "not_aligned",
                f"Garment category '{item.category}' {'matches' if matched else 'does not match'} stored category preferences.",
            ))
        if item.silhouette and context.preferred_silhouettes:
            matched = _key(item.silhouette) in {_key(value) for value in context.preferred_silhouettes}
            findings.append(GarmentFinding(
                "preferences", "supported" if matched else "not_aligned",
                f"Silhouette '{item.silhouette}' {'matches' if matched else 'does not match'} stored silhouette preferences.",
                limitations=("Silhouette preference is not physical-fit evidence.",),
            ))
        if item.category and context.clothing_sizes:
            matching = [
                size for size in context.clothing_sizes
                if _key(size.get("category")) == _key(item.category)
            ]
            findings.append(GarmentFinding(
                "preferences", "conditional" if matching else "unknown",
                "A stored clothing size exists for this category; it remains a contextual label, not a measurement."
                if matching else "No stored clothing size applies; no size recommendation is made.",
            ))
    if general_fit and general_fit != (item_data[0]["category_fit"] if item_data else None):
        findings.append(GarmentFinding(
            "preferences", "conditional",
            f"General fit preference is '{general_fit}'; category-specific preference takes precedence where present.",
        ))
    first = item_data[0] if item_data else {
        "category_fit": None,
        "general_fit": general_fit,
        "temporary_fit": temporary_fit,
        "effective_fit": temporary_fit or general_fit,
        "source": "temporary_request" if temporary_fit else "general" if general_fit else None,
        "conflict": False,
    }
    data = {
        "category_fit": first["category_fit"],
        "general_fit": general_fit,
        "temporary_fit": temporary_fit,
        "effective_fit": first["effective_fit"],
        "source": first["source"],
        "precedence": "temporary request > category-specific fit > general fit",
        "conflict": any(entry["conflict"] for entry in item_data),
        "items": item_data,
    }
    if any(f.status == "blocked" for f in findings):
        status = "blocked"
    elif any(f.status == "conflict" for f in findings):
        status = "conflict"
    elif any(f.status == "supported" for f in findings):
        status = "supported"
    elif any(f.status == "not_aligned" for f in findings):
        status = "not_aligned"
    else:
        status = "not_assessed"
    return _dimension("preferences", status, tuple(findings), claims=claims), data


def _context_dimension(
    gate: GarmentKnowledgeGate, context: GarmentUserContext, request: GarmentRequest,
) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["preferences"])
    if not claims:
        return _unavailable("preferences")
    has_context = any((
        context.daily_routine, context.work_environment, context.regular_activities,
        context.comfort_requirements, context.dress_requirements,
        context.appearance_boundaries, context.practical_restrictions,
        request.occasion, request.temporary_comfort_requirements,
        request.temporary_dress_requirements, context.max_budget is not None,
    ))
    if not has_context:
        return _dimension("preferences", "not_assessed", claims=claims)
    findings = [GarmentFinding(
        "preferences", "conditional",
        "Lifestyle, occasion and dress requirements are contextual; a temporary request is not converted into a permanent preference.",
    )]
    if request.occasion:
        findings.append(GarmentFinding("preferences", "conditional", f"Temporary occasion '{request.occasion}' applies to this evaluation only."))
    if context.appearance_boundaries:
        findings.append(GarmentFinding(
            "preferences", "conditional",
            "Stored appearance boundaries were retrieved as free-text context and were not converted into deterministic hard restrictions.",
        ))
    if context.practical_restrictions:
        findings.append(GarmentFinding(
            "preferences", "conditional",
            "Stored practical restrictions were retrieved as free-text context and were not converted into deterministic hard restrictions.",
        ))
    return _dimension("preferences", "conditional", tuple(findings), claims=claims)


def _color_dimension(
    index: Mapping[str, Any], items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest,
) -> GarmentDimension:
    colored = [item for item in items if item.color]
    if len(colored) < 2:
        return _dimension("visual_effects", "not_assessed", limitations=("Color coordination needs at least two supplied garment colors.",))
    try:
        from app.application.color_intelligence import (
            ColorRequest, ColorUserContext, ColorWardrobeItem,
            evaluate as evaluate_color,
        )
        color_request = ColorRequest(
            items=tuple(
                ColorWardrobeItem(
                    color=item.color or "",
                    item_id=item.item_id,
                    name=item.name,
                    category=item.category,
                    material=item.material,
                    owned=item.owned,
                    available=item.available,
                )
                for item in colored
            ),
            occasion=request.occasion,
            dress_requirements=tuple(context.dress_requirements) + tuple(request.temporary_dress_requirements),
            desired_effect=request.desired_effect,
        )
        color_context = ColorUserContext(
            preferred_colors=context.preferred_colors or None,
            disliked_colors=context.disliked_colors or None,
            color_exclusions=context.color_exclusions or None,
            style_identity=context.style_identity,
            aesthetics=context.aesthetics,
            goals=context.goals,
            preferred_occasions=(request.occasion,) if request.occasion else (),
            dress_requirements=tuple(context.dress_requirements) or None,
            min_budget=context.min_budget,
            max_budget=context.max_budget,
            budget_currency=context.budget_currency,
            no_purchase=context.no_purchase or request.no_purchase,
            source=context.source,
        )
        result = evaluate_color(index, color_request, color_context)
        return _dimension(
            "visual_effects", result.status,
            (GarmentFinding(
                "visual_effects", result.status,
                "Color coordination was evaluated through the existing K9 internal evaluator; it does not establish physical fit, comfort or practical suitability.",
            ),),
            limitations=result.limitations,
        )
    except Exception as error:
        return _dimension(
            "visual_effects", "withheld",
            (GarmentFinding("visual_effects", "withheld", f"Color coordination was withheld: {error}"),),
        )


def _affordability(item: GarmentItem, context: GarmentUserContext, request: GarmentRequest) -> str:
    if item.owned:
        return "owned"
    if request.no_purchase or context.no_purchase or context.max_budget == 0:
        return "not_allowed"
    if context.max_budget is None:
        return "unknown"
    if item.price is None or item.currency is None or context.budget_currency is None:
        return "unknown"
    if item.currency != context.budget_currency:
        return "unknown"
    return "within_budget" if item.price <= context.max_budget else "over_budget"


def _alternative_matches(item: GarmentItem, target: GarmentItem) -> bool:
    return _key(item.category) == _key(target.category)


def _alternative_requirements(
    index: Mapping[str, Any], candidate: GarmentItem, target: GarmentItem,
    context: GarmentUserContext, request: GarmentRequest, affordability: str,
) -> tuple[dict, ...]:
    """Assess every applicable requirement without upgrading unknown evidence."""
    assessed: list[dict] = []

    def add(requirement: str, status: str, detail: str) -> None:
        assessed.append(
            {"requirement": requirement, "status": status, "detail": detail}
        )

    add("category", "verified", f"Same category as '{target.category or 'target'}'.")

    wanted_fit = request.temporary_preferred_fit or request.desired_fit
    if wanted_fit:
        wanted = _fit_resolution(index, wanted_fit)
        actual = _fit_resolution(index, candidate.fit)
        if wanted and wanted["canonical_ids"] and actual and actual["canonical_ids"]:
            if wanted["canonical_ids"][0] == actual["canonical_ids"][0]:
                add("fit_direction", "verified", f"Fit direction matches '{wanted_fit}'.")
            else:
                add(
                    "fit_direction", "conflict",
                    f"Fit direction '{candidate.fit}' differs from requested '{wanted_fit}'.",
                )
        else:
            add(
                "fit_direction", "insufficient",
                "Fit evidence is missing or not a resolvable fit identity.",
            )

    if request.desired_silhouette:
        actual = garment_access.resolve_garment_concept(
            index, candidate.silhouette, entity_kind="silhouette"
        ) if candidate.silhouette else None
        wanted = garment_access.resolve_garment_concept(
            index, request.desired_silhouette, entity_kind="silhouette"
        )
        if wanted["canonical_ids"] and actual and actual["canonical_ids"]:
            if wanted["canonical_ids"][0] == actual["canonical_ids"][0]:
                add("silhouette_direction", "verified", "Silhouette direction matches.")
            else:
                add("silhouette_direction", "conflict", "Silhouette direction differs.")
        else:
            add("silhouette_direction", "insufficient", "Silhouette evidence is missing.")

    if request.desired_effect:
        add(
            "visual_effect", "insufficient",
            "The requested visual effect cannot be verified from the supplied garment evidence.",
        )

    needs_movement = request.movement_required or request.sitting_walking
    needs_comfort = bool(
        request.temporary_comfort_requirements or context.comfort_requirements
    )
    if needs_movement or needs_comfort:
        movement = candidate.properties.get("movement")
        comfort = candidate.properties.get("comfort")
        breathability = candidate.properties.get("breathability")
        if movement is not None:
            add("movement", "conditional", f"Movement was supplied as {movement!r}.")
        elif candidate.stretch is True:
            add(
                "movement", "conditional",
                "Stretch is stated, but unrestricted movement is not verified.",
            )
        else:
            add(
                "movement", "insufficient",
                "Movement evidence is missing; fiber identity does not establish it.",
            )
        if comfort is not None or breathability is not None:
            value = comfort if comfort is not None else breathability
            add("comfort", "conditional", f"Comfort evidence was supplied as {value!r}.")
        elif candidate.stretch is True:
            add(
                "comfort", "conditional",
                "Stretch is stated, but comfort is not verified.",
            )
        else:
            add(
                "comfort", "insufficient",
                "Comfort evidence is missing; fiber identity does not establish comfort.",
            )

    if request.temporary_dress_requirements or context.dress_requirements:
        add(
            "dress_requirements", "insufficient",
            "Dress requirements are contextual and are not verified by the supplied garment evidence.",
        )
    if context.practical_restrictions:
        add(
            "practical_restrictions", "insufficient",
            "Stored practical restrictions are free text and were not converted into a hard rule.",
        )
    if context.appearance_boundaries:
        add(
            "appearance_boundaries", "insufficient",
            "Stored appearance boundaries are free text and were not converted into a hard rule.",
        )

    add("ownership", "verified" if candidate.owned else "conditional",
        "Owned candidate." if candidate.owned else "Product candidate; ownership is not claimed.")
    if candidate.owned or candidate.available is True:
        add("availability", "verified", "Candidate is available.")
    else:
        add("availability", "insufficient", "Availability is not confirmed.")
    if candidate.owned or affordability == "within_budget":
        add("budget", "verified", "No purchase is required or the price is within budget.")
    else:
        add("budget", "insufficient", "Budget compatibility is not confirmed.")
    return tuple(assessed)


def _alternatives(
    index: Mapping[str, Any], gate: GarmentKnowledgeGate, items: tuple[GarmentItem, ...],
    context: GarmentUserContext, request: GarmentRequest, preference_data: dict,
) -> tuple[GarmentDimension, tuple[GarmentAlternative, ...]]:
    claims = gate.rule(SUBJECT_RULES["alternatives"])
    if not claims:
        return _unavailable("alternatives"), ()
    if not request.wants_alternatives:
        return _dimension("alternatives", "not_assessed", claims=claims), ()
    alternatives = []
    for item in items:
        resolved = _resolved_item(index, item)
        for field, kind in (("fit", "fit"), ("silhouette", "silhouette")):
            value = resolved[field]
            canonical_id = value["canonical_ids"][0] if value and value["canonical_ids"] else None
            if canonical_id is None:
                continue
            for candidate in garment_access.concept_alternatives(index, canonical_id):
                alternatives.append(GarmentAlternative(
                    kind=f"{field}_direction",
                    replaces_item_id=item.item_id,
                    alternative_item_id=None,
                    alternative_canonical_id=candidate["canonical_id"],
                    alternative_name=(candidate["target"] or {}).get("name"),
                    changes=f"Change {field} direction from {canonical_id} to {candidate['canonical_id']}.",
                    preserves=tuple(request.preserve) or ("garment category and stated purpose",),
                    addresses=tuple(
                        value for value in (
                            "temporary fit request" if request.temporary_preferred_fit else None,
                            "stored fit preference" if preference_data.get("effective_fit") else None,
                        ) if value
                    ),
                    limitations=tuple(candidate["limitations"] or ("Knowledge-only alternative; actual garment evidence is not established.",)),
                    evidence_required=("actual garment measurements", "actual fit or wearing feedback"),
                    owned=None,
                    available=None,
                    affordability="not_applicable",
                    physical_fit_unknown=True,
                    claim_refs=tuple(claim["reference"] for claim in candidate["claims"] if claim.get("reference")),
                ))
    candidates = tuple(request.candidate_items) + tuple(context.wardrobe)
    seen = set()
    for item in items:
        for candidate in candidates:
            if candidate.item_id and candidate.item_id in seen:
                continue
            if candidate.item_id:
                seen.add(candidate.item_id)
            if not _alternative_matches(candidate, item):
                continue
            if request.owned_only and not candidate.owned:
                continue
            affordability = _affordability(candidate, context, request)
            if affordability in {"not_allowed", "over_budget"}:
                continue
            if not candidate.owned and request.no_purchase:
                continue
            if not candidate.owned and candidate.available is False:
                continue
            assessment = _alternative_requirements(
                index, candidate, item, context, request, affordability
            )
            addresses = tuple(
                entry["requirement"] for entry in assessment
                if entry["status"] in {"verified", "conditional"}
            )
            unresolved = tuple(
                entry["detail"] for entry in assessment
                if entry["status"] in {"insufficient", "conflict"}
            )
            alternatives.append(GarmentAlternative(
                kind="owned_item" if candidate.owned else "product",
                replaces_item_id=item.item_id,
                alternative_item_id=candidate.item_id,
                alternative_canonical_id=None,
                alternative_name=candidate.name,
                changes="Use an actual available garment candidate in the same category.",
                preserves=tuple(request.preserve) or ("garment category",),
                addresses=addresses or ("owned or product alternative request",),
                limitations=(
                    "Physical fit remains unknown unless the candidate has compatible measurements and evidence.",
                    *unresolved,
                ),
                evidence_required=tuple(
                    dict.fromkeys(
                        ("actual garment measurements", "actual availability",
                         *(entry["requirement"] for entry in assessment
                           if entry["status"] == "insufficient"))
                    )
                ),
                owned=candidate.owned,
                available=candidate.available,
                affordability=affordability,
                physical_fit_unknown=True,
                requirement_assessment=assessment,
                claim_refs=tuple(claim["reference"] for claim in claims if claim["claim"]["claim_type"] == "conditional_compatibility"),
            ))
    if not alternatives:
        return _dimension(
            "alternatives", "no_alternative",
            (GarmentFinding("alternatives", "no_alternative", "No suitable alternative met the supplied ownership, budget and category constraints."),),
            claims=claims,
        ), ()
    return _dimension(
        "alternatives", "conditional",
        (GarmentFinding("alternatives", "conditional", "Alternatives are conditional and preserve only the stated constraints; physical fit remains unknown."),),
        claims=claims,
    ), tuple(alternatives)


def _evidence_dimension(gate: GarmentKnowledgeGate) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["evidence"])
    if not claims:
        return _unavailable("evidence")
    return _dimension(
        "evidence", "conditional",
        (GarmentFinding(
            "evidence", "conditional",
            "K10.1 claims are draft and limited; eligibility is internal only and no professional approval is implied.",
        ),),
        claims=claims,
        limitations=("Limited claims do not become guaranteed recommendations.",),
    )


def _learning_dimension(gate: GarmentKnowledgeGate, request: GarmentRequest) -> GarmentDimension:
    claims = gate.rule(SUBJECT_RULES["learning"])
    if not claims:
        return _unavailable("learning")
    findings = [GarmentFinding(
        "learning", "conditional",
        "Garment-specific feedback is context-specific and is not generalized into a permanent preference.",
    )]
    if request.feedback:
        findings.append(GarmentFinding(
            "learning", "conditional",
            f"Supplied feedback '{request.feedback}' is treated as item-specific context, not a universal preference.",
        ))
    return _dimension("learning", "conditional", tuple(findings), claims=claims)


def _questions(
    request: GarmentRequest, context: GarmentUserContext, items: tuple[GarmentItem, ...],
    preference_data: dict,
) -> tuple[GarmentQuestion, ...]:
    questions = []
    if not items and request.purpose != "general":
        questions.append(GarmentQuestion(
            "garment_subtype", "Which garment type are you asking about?",
            "Garment identity cannot be resolved without a type.", ("identity",), "garment",
        ))
    if request.wants_alternatives and not request.owned_only and context.wardrobe:
        questions.append(GarmentQuestion(
            "alternatives_scope", "Do you want alternatives from your existing wardrobe only?",
            "Ownership changes which alternatives are real.", ("alternatives",),
            "choice", ("owned_only", "all"),
        ))
    if preference_data.get("conflict"):
        questions.append(GarmentQuestion(
            "fit_priority", "Should this evaluation keep your saved fit preference or use the temporary request?",
            "A temporary request conflicts with a stored preference.", ("preferences", "fit"),
            "choice", ("use_temporary", "keep_saved"),
        ))
    return tuple(questions[:3])


def _status(dimensions: Mapping[str, GarmentDimension], items: tuple[GarmentItem, ...]) -> str:
    if not items or dimensions["garment_identity"].status == "needs_information":
        return "needs_information"
    statuses = {dimension.status for dimension in dimensions.values()}
    if "withheld" in statuses:
        return "knowledge_unavailable"
    if "blocked" in statuses:
        return "blocked"
    if "conflict" in statuses:
        return "conflict"
    if "no_alternative" in statuses:
        return "no_alternative"
    if dimensions["size_fit"].status == "needs_information":
        return "needs_information"
    if (
        "conditional" in statuses
        or "not_aligned" in statuses
        or "needs_information" in statuses
        or "evidence_insufficient" in statuses
        or "unknown" in statuses
        or "not_assessed" in statuses
    ):
        return "supported_with_conditions"
    return "supported"


def _information(
    context: GarmentUserContext, request: GarmentRequest, items: tuple[GarmentItem, ...],
    dimensions: Mapping[str, GarmentDimension], preference_data: dict,
) -> dict:
    body = tuple(item for item in context.measurements if item.kind == "body")
    garment_measurements = tuple(
        measurement for item in items for measurement in item.measurements
        if measurement.kind == "garment"
    )
    consumed = [
        value for value, present in (
            ("body_measurements", bool(body)),
            ("garment_measurements", bool(garment_measurements)),
            ("preferred_fits", bool(context.preferred_fits)),
            ("preferred_fits_by_category", bool(context.preferred_fits_by_category)),
            ("clothing_sizes", bool(context.clothing_sizes)),
            ("goals", bool(context.goals)),
            ("style_identity", bool(context.style_identity)),
            ("comfort_requirements", bool(context.comfort_requirements or request.temporary_comfort_requirements)),
            ("dress_requirements", bool(context.dress_requirements or request.temporary_dress_requirements)),
            ("appearance_boundaries", bool(context.appearance_boundaries)),
            ("practical_restrictions", bool(context.practical_restrictions)),
            ("budget", context.max_budget is not None),
            ("wardrobe", bool(context.wardrobe)),
        ) if present
    ]
    projected = [
        value for value, present in (
            ("body_shape", bool(context.body_shape)),
            ("height", context.height_cm is not None),
            ("shoulder_slope", bool(context.shoulder_slope)),
            ("torso_leg_proportion", bool(context.torso_leg_proportion)),
        ) if present
    ]
    missing = []
    if dimensions["size_fit"].status in {"needs_information", "withheld", "evidence_insufficient"}:
        if not body:
            missing.append("body_measurements")
        if not garment_measurements:
            missing.append("garment_measurements")
    if any(item.stretch is None for item in items):
        missing.append("stretch")
    if not any(item.silhouette for item in items):
        missing.append("garment_silhouette")
    if not any(item.construction for item in items):
        missing.append("garment_construction")
    return {
        "user_model": {
            "source": context.source,
            "body_measurements": [item.to_dict() for item in body],
            "body_shape": {"state": "projected_not_used_for_fit" if context.body_shape else "unknown"},
            "preferred_fits": {"state": "confirmed" if context.preferred_fits else "unknown", "values": list(context.preferred_fits)},
            "preferred_fits_by_category": {"state": "confirmed" if context.preferred_fits_by_category else "unknown", "values": dict(context.preferred_fits_by_category)},
            "clothing_sizes": {"state": "contextual_label_only" if context.clothing_sizes else "unknown", "values": list(context.clothing_sizes)},
            "appearance_boundaries": {"state": "provided_uninterpreted" if context.appearance_boundaries else "unknown"},
            "practical_restrictions": {"state": "provided_uninterpreted" if context.practical_restrictions else "unknown"},
            "goals": {"state": "confirmed" if context.goals else "unknown", "values": list(context.goals)},
            "budget": {"state": "unknown" if context.max_budget is None else "confirmed", "max": context.max_budget, "currency": context.budget_currency},
            "conflicts": list(context.conflicts),
            "effective_fit": preference_data,
        },
        "temporary_request": {
            "fit": request.temporary_preferred_fit or request.desired_fit,
            "silhouette": request.desired_silhouette,
            "effect": request.desired_effect,
            "occasion": request.occasion,
            "movement_required": request.movement_required,
            "sitting_walking": request.sitting_walking,
            "owned_only": request.owned_only,
            "no_purchase": request.no_purchase or context.no_purchase,
            "virtual_tryon": request.virtual_tryon,
        },
        "consumed": consumed,
        "projected": projected,
        "missing": _unique(tuple(missing)),
        "unsupported": [
            "hash_derived_body_type_as_physical_fit",
            "virtual_tryon_as_physical_fit",
            "fiber_identity_as_stretch_or_comfort",
            "size_label_as_measurement",
        ],
        "persistence": {"writes": 0, "temporary_answers_persisted": False},
    }


def _eligibility(gate: GarmentKnowledgeGate) -> dict:
    return {
        "customer_eligible": False,
        "authorization": _DRAFT_AUTHORIZATION,
        "evidence_strength": "limited",
        "reason": "K10.1 garment and fit claims are draft; this is internal synthetic evaluation only.",
        "gate": {
            "unavailable_doc_ids": sorted(gate.unavailable_doc_ids),
            "unavailable_claim_ids": [list(value) for value in sorted(gate.unavailable_claim_ids)],
            "unavailable_evidence_doc_ids": sorted(gate.unavailable_evidence_doc_ids),
        },
    }


def evaluate(
    index: Mapping[str, Any],
    request: GarmentRequest,
    context: GarmentUserContext | None = None,
    gate: GarmentKnowledgeGate | None = None,
) -> GarmentEvaluation:
    context = context or GarmentUserContext()
    gate = gate or GarmentKnowledgeGate.internal(index)
    items = request.items
    fit_dimension, preference_data = _fit_dimension(index, gate, items, context, request)
    preferences_dimension, preference_data = _preferences_dimension(
        index, gate, items, context, request,
    )
    alternatives_dimension, alternatives = _alternatives(
        index, gate, items, context, request, preference_data,
    )
    physical = _physical_fit(index, gate, items, context, request)
    dimensions = {
        "garment_identity": _identity_dimension(index, gate, items),
        "construction": _construction_dimension(index, gate, items),
        "materials": _materials_dimension(index, gate, items),
        "pattern_surface": _pattern_dimension(index, gate, items),
        "fit": fit_dimension,
        "silhouette": _silhouette_dimension(index, gate, items),
        "body_garment": _body_garment_dimension(index, gate, items, context),
        "size_fit": physical,
        "visual_effects": _visual_dimension(index, gate, items, context, request),
        "comfort": _practical_dimension(gate, items, context, request),
        "preferences": preferences_dimension,
        "context": _context_dimension(gate, context, request),
        "alternatives": alternatives_dimension,
        "evidence": _evidence_dimension(gate),
        "learning": _learning_dimension(gate, request),
    }
    color_dimension = _color_dimension(index, items, context, request)
    limitations = []
    evidence = []
    for dimension in dimensions.values():
        limitations.extend(dimension.limitations)
        evidence.extend(dimension.evidence_refs)
    if color_dimension.findings:
        limitations.extend(color_dimension.limitations)
        evidence.extend(color_dimension.evidence_refs)
    return GarmentEvaluation(
        status=_status(dimensions, items),
        dimensions=dimensions,
        resolved_items=tuple(_resolved_item(index, item) for item in items),
        physical_fit=physical.to_dict(),
        visual=dimensions["visual_effects"].to_dict(),
        practical=dimensions["comfort"].to_dict(),
        preferences=preferences_dimension.to_dict(),
        context=dimensions["context"].to_dict(),
        color=color_dimension.to_dict(),
        alternatives=alternatives,
        questions=_questions(request, context, items, preference_data),
        limitations=_unique(tuple(limitations)),
        evidence=_unique(tuple(evidence)),
        information=_information(context, request, items, dimensions, preference_data),
        eligibility=_eligibility(gate),
        learning={
            "temporary_only": True,
            "persisted": False,
            "temporary_answers_applied": False,
            "durable_updates": 0,
            "boundary": "No profile, wardrobe, preference or feedback write is performed.",
        },
        coverage={key: dimensions[key].status for key in K10_SUBJECTS},
    )


@lru_cache(maxsize=1)
def default_index() -> dict:
    return corpus.build_index(corpus.load_documents())


def evaluate_garment(
    request: GarmentRequest,
    context: GarmentUserContext | None = None,
    gate: GarmentKnowledgeGate | None = None,
    index: Mapping[str, Any] | None = None,
) -> GarmentEvaluation:
    index = index or default_index()
    return evaluate(index, request, context, gate)


@dataclass(frozen=True)
class GarmentInteraction:
    index: Mapping[str, Any]
    request: GarmentRequest
    context: GarmentUserContext
    gate: GarmentKnowledgeGate
    evaluation: GarmentEvaluation
    answers: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(
        cls,
        request: GarmentRequest,
        context: GarmentUserContext | None = None,
        gate: GarmentKnowledgeGate | None = None,
        index: Mapping[str, Any] | None = None,
    ) -> "GarmentInteraction":
        index = index or default_index()
        context = context or GarmentUserContext()
        gate = gate or GarmentKnowledgeGate.internal(index)
        return cls(index, request, context, gate, evaluate(index, request, context, gate))

    def answer(self, question_id: str, value: str) -> "GarmentInteraction":
        question = next(
            (item for item in self.evaluation.questions if item.question_id == question_id),
            None,
        )
        if question is None:
            raise ValueError(f"Unknown question: {question_id}")
        if question.kind == "choice" and value not in question.options:
            raise ValueError("Unsupported answer.")
        if question_id == "alternatives_scope":
            request = replace(self.request, owned_only=value == "owned_only")
        elif question_id == "fit_priority":
            request = replace(
                self.request,
                temporary_preferred_fit=None if value == "keep_saved" else self.request.temporary_preferred_fit,
            )
        elif question_id == "garment_subtype":
            resolved = garment_access.resolve_garment_concept(
                self.index, value, entity_kind="garment",
            )
            if not resolved["canonical_ids"]:
                raise ValueError("The answer did not resolve to an exact garment identity.")
            items = self.request.items or (GarmentItem(),)
            request = replace(
                self.request,
                items=(replace(items[0], subcategory=value),) + items[1:],
            )
        else:
            raise ValueError(f"Unsupported question kind: {question.kind}")
        evaluation = evaluate(self.index, request, self.context, self.gate)
        learning = dict(evaluation.learning)
        learning.update({
            "temporary_answers_applied": True,
            "answer_count": len(self.answers) + 1,
            "persisted": False,
        })
        evaluation = replace(evaluation, learning=learning)
        return replace(
            self,
            request=request,
            evaluation=evaluation,
            answers=self.answers + ((question_id, value),),
        )

    def correct_item(self, item_id: str, **changes: Any) -> "GarmentInteraction":
        allowed = {
            "subcategory", "fit", "silhouette", "material", "textile",
            "pattern", "color", "size_label", "stretch", "construction",
            "measurements",
        }
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unsupported correction fields: {sorted(unknown)}")
        items = []
        found = False
        for item in self.request.items:
            if item.item_id == item_id:
                found = True
                items.append(replace(item, **changes))
            else:
                items.append(item)
        if not found:
            raise ValueError(f"Unknown item: {item_id}")
        request = replace(self.request, items=tuple(items))
        return replace(
            self,
            request=request,
            evaluation=evaluate(self.index, request, self.context, self.gate),
        )


__all__ = [
    "GarmentAlternative",
    "GarmentDimension",
    "GarmentEvaluation",
    "GarmentFinding",
    "GarmentInteraction",
    "GarmentItem",
    "GarmentKnowledgeGate",
    "GarmentMeasurement",
    "GarmentQuestion",
    "GarmentRequest",
    "GarmentUserContext",
    "K10_SUBJECTS",
    "SUBJECT_RULES",
    "evaluate",
    "evaluate_garment",
]
