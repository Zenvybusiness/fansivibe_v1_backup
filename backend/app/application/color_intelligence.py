"""Connected internal color intelligence over the K9.1 color knowledge.

This module is deliberately internal. It reads the validated FFO color
knowledge and existing User Model projections, but it does not write user
data, expose production routes, or make draft claims customer-eligible.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from itertools import combinations
from typing import Any, Mapping

from app.data.ffo import color_access, corpus
from app.domain.owner_context import OwnerContext
from app.domain.style_preferences import ExplicitStylePreferences

SUBJECTS = (
    "identity",
    "relationships",
    "personal_harmony",
    "visual_effects",
    "composition",
    "material_lighting",
    "appearance_coordination",
    "preferences",
    "context",
    "alternatives",
    "evidence",
    "evolution",
)

IDENTITY_RULE = "rule-color-identity-and-fundamentals"
RELATIONSHIP_RULE = "rule-color-relationships-and-combinations"
HARMONY_RULE = "rule-color-personal-harmony"
VISUAL_RULE = "rule-color-visual-effects"
COMPOSITION_RULE = "rule-color-outfit-composition"
MATERIAL_RULE = "rule-color-material-finish-lighting"
APPEARANCE_RULE = "rule-color-appearance-coordination"
PREFERENCE_RULE = "rule-color-preferences-style-identity"
CONTEXT_RULE = "rule-color-context-occasion-practicality"
ALTERNATIVE_RULE = "rule-color-transformations-alternatives"
EVIDENCE_RULE = "rule-color-evidence-uncertainty"
EVOLUTION_RULE = "rule-color-evolution-learning"

_ROLE_ALIASES = {
    "top": "base", "tops": "base", "shirt": "base", "base": "base",
    "bottom": "base", "bottoms": "base", "trouser": "base", "trousers": "base",
    "outerwear": "support", "layer": "support", "support": "support",
    "footwear": "support", "shoes": "support", "shoe": "support",
    "accessory": "accent", "accessories": "accent", "accent": "accent",
    "bag": "accent", "jewelry": "accent",
}
_CATEGORY_ROLES = {
    "tops": "base", "bottoms": "base", "one_piece": "base", "outerwear": "support",
    "footwear": "support", "accessories": "accent", "accessory": "accent",
    "shoes": "support",
}
_LIGHT_COLORS = frozenset({"white", "cream", "blush", "light_blue", "silver", "stone", "khaki", "tan"})
_DARK_COLORS = frozenset({"black", "navy", "charcoal", "burgundy", "indigo", "olive"})
_TEMPORARY_ANSWER = "temporary_only"
_DRAFT_AUTHORIZATION = "synthetic_internal"


def _texts(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,) if value.strip() else ()
    if isinstance(value, (list, tuple, set, frozenset)):
        return tuple(str(item).strip() for item in value if isinstance(item, str) and item.strip())
    return ()


def _field(value: object, name: str, default: object = None) -> object:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _role(value: str | None, category: str | None = None) -> str | None:
    for candidate in (value, category):
        if isinstance(candidate, str):
            role = _ROLE_ALIASES.get(candidate.strip().casefold())
            if role is not None:
                return role
    return None


def _label(value: str | None) -> str:
    return " ".join((value or "").replace("-", " ").replace("_", " ").split())


def _unique(values: tuple[Any, ...]) -> tuple[Any, ...]:
    seen: set[Any] = set()
    result = []
    for value in values:
        try:
            key = value
            hash(key)
        except TypeError:
            key = repr(value)
        if key not in seen:
            seen.add(key)
            result.append(value)
    return tuple(result)


def _ref_key(ref: Mapping[str, Any]) -> tuple[Any, ...]:
    return (ref.get("doc_id"), ref.get("claim_id"), ref.get("revision"))


def _compact_ref(ref: Mapping[str, Any]) -> dict:
    return {
        "doc_id": ref.get("doc_id"),
        "claim_id": ref.get("claim_id"),
        "revision": ref.get("revision"),
        "customer_eligible": False,
    }


def _evidence_ref(ref: Mapping[str, Any]) -> dict:
    return {
        "doc_id": ref.get("doc_id"),
        "revision": ref.get("revision"),
        "status": ref.get("status"),
        "customer_eligible": ref.get("customer_eligible", False),
    }


@dataclass(frozen=True)
class ResolvedColor:
    raw: str
    resolution: str
    canonical_id: str | None
    canonical_ids: tuple[str, ...]
    identity: dict | None
    operational_status: str
    related: tuple[dict, ...] = ()
    aliases: tuple[dict, ...] = ()
    issue: str | None = None

    @property
    def known(self) -> bool:
        return self.canonical_id is not None

    def to_dict(self) -> dict:
        return {
            "raw": self.raw,
            "resolution": self.resolution,
            "canonical_id": self.canonical_id,
            "canonical_ids": list(self.canonical_ids),
            "operational_status": self.operational_status,
            "database_code": (self.identity or {}).get("database_code"),
            "database_valid": (self.identity or {}).get("database_valid", False),
            "related": [_evidence_ref(ref) for ref in self.related],
            "aliases": [_evidence_ref(ref) for ref in self.aliases],
            "issue": self.issue,
        }


@dataclass(frozen=True)
class ColorWardrobeItem:
    color: str
    item_id: str | None = None
    name: str | None = None
    role: str | None = None
    category: str | None = None
    material: str | None = None
    finish: str | None = None
    available: bool | None = None
    owned: bool | None = None
    price: float | None = None
    currency: str | None = None

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "name": self.name,
            "color": self.color,
            "role": self.role,
            "category": self.category,
            "material": self.material,
            "finish": self.finish,
            "available": self.available,
            "owned": self.owned,
            "price": self.price,
            "currency": self.currency,
        }


@dataclass(frozen=True)
class ColorRequest:
    items: tuple[ColorWardrobeItem, ...] = ()
    palette: str | None = None
    occasion: str | None = None
    dress_requirements: tuple[str, ...] = ()
    desired_effect: str | None = None
    temporary_preferred_colors: tuple[str, ...] | None = None
    temporary_disliked_colors: tuple[str, ...] | None = None
    exclusions: tuple[str, ...] | None = None
    keep_item_id: str | None = None
    lighting: str | None = None
    wants_alternatives: bool = False
    preference_mode: str = "merge"


@dataclass(frozen=True)
class ColorUserContext:
    preferred_colors: tuple[str, ...] | None = None
    disliked_colors: tuple[str, ...] | None = None
    color_exclusions: tuple[str, ...] | None = None
    style_identity: str | None = None
    aesthetics: tuple[str, ...] = ()
    goals: tuple[str, ...] = ()
    preferred_occasions: tuple[str, ...] = ()
    dress_requirements: tuple[str, ...] | None = None
    wardrobe: tuple[ColorWardrobeItem, ...] = ()
    min_budget: float | None = None
    max_budget: float | None = None
    budget_currency: str | None = None
    no_purchase: bool = False
    skin_tone: str | None = None
    skin_tone_source: str | None = None
    skin_tone_confirmed: bool = False
    undertone: str | None = None
    undertone_source: str | None = None
    undertone_confirmed: bool = False
    hair_color: str | None = None
    hair_color_source: str | None = None
    hair_color_confirmed: bool = False
    beard_color: str | None = None
    beard_color_source: str | None = None
    beard_color_confirmed: bool = False
    eye_color: str | None = None
    eye_color_source: str | None = None
    eye_color_confirmed: bool = False
    appearance_consent: bool = False
    conflicts: tuple[str, ...] = ()
    source: str = "guest"

    @classmethod
    def from_owner(
        cls,
        profile: object,
        wardrobe: tuple[object, ...] = (),
        *,
        appearance_consent: bool = False,
    ) -> "ColorUserContext":
        preferences = _field(profile, "preferences", {}) or {}
        style = _field(profile, "style_profile", {}) or {}
        if not isinstance(preferences, dict):
            preferences = {}
        if not isinstance(style, dict):
            style = {}
        explicit = ExplicitStylePreferences.from_preferences(preferences)
        owner = OwnerContext.from_preferences(preferences)
        conflicts: list[str] = []

        def provenance(name: str, value: object) -> tuple[str | None, bool]:
            raw = style.get(f"_provenance_{name}")
            if isinstance(raw, dict):
                if raw.get("value") != value:
                    conflicts.append(name)
                    return raw.get("source"), False
                return raw.get("source"), raw.get("confirmed_by_user") is True
            return ("user" if value else None), False

        def appearance(name: str) -> tuple[str | None, str | None, bool]:
            value = style.get(name)
            if not isinstance(value, str) or not value.strip():
                return None, None, False
            source, confirmed = provenance(name, value)
            return value.strip(), source, confirmed

        skin_tone, skin_source, skin_confirmed = appearance("skin_tone")
        undertone, under_source, under_confirmed = appearance("skin_undertone")
        hair_color, hair_source, hair_confirmed = appearance("hair_color")
        beard_color, beard_source, beard_confirmed = appearance("beard_color")
        eye_color, eye_source, eye_confirmed = appearance("eye_color")

        items = []
        for record in wardrobe:
            category = _field(record, "category")
            item_id = _field(record, "id")
            items.append(ColorWardrobeItem(
                item_id=str(item_id) if item_id is not None else None,
                name=str(_field(record, "name", "") or "") or None,
                color=str(_field(record, "color", "") or ""),
                role=_role(None, str(category) if category is not None else None),
                category=str(category) if category is not None else None,
                material=str(_field(record, "material", "") or "") or None,
                available=True,
                owned=True,
            ))

        preferred_occasions = _texts(preferences.get("preferred_occasions"))
        goals = _texts(preferences.get("appearance_goals"))
        return cls(
            preferred_colors=explicit.preferred_colors,
            disliked_colors=explicit.disliked_colors,
            color_exclusions=explicit.excluded_colors,
            style_identity=style.get("style_type") if isinstance(style.get("style_type"), str) else None,
            aesthetics=explicit.preferred_aesthetics or (),
            goals=goals,
            preferred_occasions=preferred_occasions,
            dress_requirements=owner.dress_requirements,
            wardrobe=tuple(items),
            min_budget=owner.min_budget,
            max_budget=owner.max_budget,
            budget_currency=owner.budget_currency,
            no_purchase=owner.max_budget == 0,
            skin_tone=skin_tone,
            skin_tone_source=skin_source,
            skin_tone_confirmed=skin_confirmed,
            undertone=undertone,
            undertone_source=under_source,
            undertone_confirmed=under_confirmed,
            hair_color=hair_color,
            hair_color_source=hair_source,
            hair_color_confirmed=hair_confirmed,
            beard_color=beard_color,
            beard_color_source=beard_source,
            beard_color_confirmed=beard_confirmed,
            eye_color=eye_color,
            eye_color_source=eye_source,
            eye_color_confirmed=eye_confirmed,
            appearance_consent=appearance_consent,
            conflicts=tuple(conflicts),
            source="returning_owner",
        )


@dataclass(frozen=True)
class ColorKnowledgeGate:
    index: Mapping[str, Any]
    unavailable_doc_ids: frozenset[str] = frozenset()
    unavailable_claim_ids: frozenset[tuple[str, str]] = frozenset()
    unavailable_evidence_doc_ids: frozenset[str] = frozenset()
    expected_revisions: tuple[tuple[str, int], ...] = ()

    @classmethod
    def internal(cls, index: Mapping[str, Any]) -> "ColorKnowledgeGate":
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
            if evidence_doc in self.unavailable_doc_ids:
                return False
            if evidence_doc in self.unavailable_evidence_doc_ids:
                return False
            if evidence_doc in expected and evidence.get("revision") != expected[evidence_doc]:
                return False
            if evidence.get("status") in {"withdrawn", "retired", "deprecated"}:
                return False
            if evidence.get("resolved") is False:
                return False
        return True

    def claim(self, doc_id: str, claim_id: str) -> dict | None:
        resolved = color_access.claim_reference(self.index, doc_id, claim_id)
        return resolved["reference"] if self._accept(resolved) else None

    def rule_refs(self, rule_id: str) -> tuple[dict, ...]:
        refs = []
        for item in color_access.color_claims(self.index, rule_id=rule_id):
            if self._accept(item):
                refs.append(_compact_ref(item["reference"]))
        return tuple(refs)

    def palette_claim(self, key: str) -> dict | None:
        palette = color_access.palette_concepts(self.index)["palettes"].get(key)
        if not palette:
            return None
        resolved = palette.get("claim_reference")
        if not resolved or not self._accept(resolved):
            return None
        return _compact_ref(resolved["reference"])


@dataclass(frozen=True)
class ColorFinding:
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
class ColorDimension:
    status: str
    findings: tuple[ColorFinding, ...] = ()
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
class ColorQuestion:
    question_id: str
    prompt: str
    reason: str
    affects: tuple[str, ...]
    kind: str
    options: tuple[str, ...] = ()
    raw_value: str | None = None
    item_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "question_id": self.question_id,
            "prompt": self.prompt,
            "reason": self.reason,
            "affects": list(self.affects),
            "kind": self.kind,
            "options": list(self.options),
            "raw_value": self.raw_value,
            "item_ids": list(self.item_ids),
        }


@dataclass(frozen=True)
class ColorAlternative:
    replaces_item_id: str | None
    replaces_color: str
    alternative_item_id: str | None
    alternative_color: str
    alternative_canonical_id: str | None
    kind: str
    available: bool | None
    owned: bool | None
    affordability: str
    reason: str
    claim_refs: tuple[dict, ...] = ()
    evidence_refs: tuple[dict, ...] = ()

    def to_dict(self) -> dict:
        return {
            "replaces_item_id": self.replaces_item_id,
            "replaces_color": self.replaces_color,
            "alternative_item_id": self.alternative_item_id,
            "alternative_color": self.alternative_color,
            "alternative_canonical_id": self.alternative_canonical_id,
            "kind": self.kind,
            "available": self.available,
            "owned": self.owned,
            "affordability": self.affordability,
            "reason": self.reason,
            "claim_refs": list(self.claim_refs),
            "evidence_refs": list(self.evidence_refs),
        }


@dataclass(frozen=True)
class ColorEvaluation:
    status: str
    dimensions: dict[str, ColorDimension]
    resolved_items: tuple[dict, ...]
    palette: dict
    preferences: dict
    context: dict
    appearance: dict
    alternatives: tuple[ColorAlternative, ...]
    questions: tuple[ColorQuestion, ...]
    limitations: tuple[str, ...]
    information: dict
    eligibility: dict
    evidence: tuple[dict, ...]
    learning: dict
    coverage: dict[str, str]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "dimensions": {key: value.to_dict() for key, value in self.dimensions.items()},
            "resolved_items": list(self.resolved_items),
            "palette": self.palette,
            "preferences": self.preferences,
            "context": self.context,
            "appearance": self.appearance,
            "alternatives": [item.to_dict() for item in self.alternatives],
            "questions": [question.to_dict() for question in self.questions],
            "limitations": list(self.limitations),
            "information": self.information,
            "eligibility": self.eligibility,
            "evidence": list(self.evidence),
            "learning": self.learning,
            "coverage": self.coverage,
        }

    as_dict = to_dict


@dataclass(frozen=True)
class _ItemView:
    item: ColorWardrobeItem
    resolved: ResolvedColor
    role: str | None

    @property
    def canonical(self) -> str | None:
        return self.resolved.canonical_id

    @property
    def known(self) -> bool:
        return self.resolved.known

    def to_dict(self) -> dict:
        return {
            "item": self.item.to_dict(),
            "role": self.role,
            **self.resolved.to_dict(),
        }


def _resolve(index: Mapping[str, Any], value: object) -> ResolvedColor:
    raw = value.strip() if isinstance(value, str) else ""
    if not raw:
        return ResolvedColor(
            raw="", resolution="unknown", canonical_id=None, canonical_ids=(),
            identity=None, operational_status="not_resolved",
            issue="empty_color_value",
        )
    base = color_access.resolve_color(index, raw)
    if base["resolution"] in {"unknown", "ambiguous"}:
        return ResolvedColor(
            raw=raw,
            resolution=base["resolution"],
            canonical_id=None,
            canonical_ids=tuple(base.get("canonical_ids") or ()),
            identity=None,
            operational_status="not_resolved",
            issue="ambiguous_color_identity" if base["resolution"] == "ambiguous" else "unknown_color_identity",
        )
    identity = base.get("identity") or {}
    operational = identity.get("operational_mapping") or {}
    return ResolvedColor(
        raw=raw,
        resolution=base["resolution"],
        canonical_id=base["canonical_ids"][0],
        canonical_ids=tuple(base["canonical_ids"]),
        identity=identity,
        operational_status="supported" if operational.get("kind") == "exact_operational_code" else "unsupported_operational",
        related=tuple(identity.get("related") or ()),
        aliases=tuple(identity.get("aliases") or ()),
    )


def _view(index: Mapping[str, Any], item: ColorWardrobeItem) -> _ItemView:
    return _ItemView(item=item, resolved=_resolve(index, item.color), role=_role(item.role, item.category))


def _views(index: Mapping[str, Any], request: ColorRequest) -> tuple[_ItemView, ...]:
    return tuple(_view(index, item) for item in request.items)


def _neutral_anchors(index: Mapping[str, Any]) -> frozenset[str]:
    palette = color_access.palette_concepts(index)["palettes"].get("neutral_anchor")
    if not palette:
        return frozenset()
    claim = (palette.get("claim_reference") or {}).get("claim") or {}
    return frozenset(
        evidence["doc_id"][5:].replace("-", "_")
        for evidence in claim.get("evidence") or ()
        if evidence.get("kind") == "local" and str(evidence.get("doc_id", "")).startswith("term-")
    )


def _palette_members(index: Mapping[str, Any], key: str) -> frozenset[str]:
    palette = color_access.palette_concepts(index)["palettes"].get(key)
    if not palette:
        return frozenset()
    claim = (palette.get("claim_reference") or {}).get("claim") or {}
    return frozenset(
        evidence["doc_id"][5:].replace("-", "_")
        for evidence in claim.get("evidence") or ()
        if evidence.get("kind") == "local" and str(evidence.get("doc_id", "")).startswith("term-")
    )


def _group_info(value: tuple[str, ...] | None, source: str) -> dict:
    if value is None:
        return {"state": "unknown", "source": source, "values": []}
    if not value:
        return {"state": "cleared", "source": source, "values": []}
    return {"state": "confirmed", "source": source, "values": list(value)}


def _appearance_info(value: str | None, source: str | None, confirmed: bool) -> dict:
    if value is None:
        return {"state": "unknown", "source": source, "value": None, "confirmed": False}
    if confirmed:
        state = "confirmed"
    elif source == "temporary":
        state = "temporary"
    elif source:
        state = "inferred"
    else:
        state = "unknown"
    return {"state": state, "source": source, "value": value, "confirmed": confirmed}


def _dimension(
    subject: str,
    status: str,
    findings: tuple[ColorFinding, ...] = (),
    conditions: tuple[str, ...] = (),
    limitations: tuple[str, ...] = (),
    claim_refs: tuple[dict, ...] = (),
    evidence_refs: tuple[dict, ...] = (),
) -> ColorDimension:
    return ColorDimension(
        status=status,
        findings=findings,
        conditions=_unique(conditions),
        limitations=_unique(limitations),
        claim_refs=_unique(claim_refs),
        evidence_refs=_unique(evidence_refs),
    )


def _unavailable(subject: str, rule_id: str) -> ColorDimension:
    return _dimension(
        subject,
        "knowledge_unavailable",
        findings=(ColorFinding(
            subject, "knowledge_unavailable",
            f"Required claims for {rule_id} are unavailable; no conclusion is inferred.",
        ),),
        limitations=("Missing, stale, or withdrawn knowledge withholds the dependent conclusion.",),
    )


def _identity_dimension(index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...]) -> ColorDimension:
    refs = gate.rule_refs(IDENTITY_RULE)
    if not refs:
        return _unavailable("identity", IDENTITY_RULE)
    findings = []
    conditions = []
    if not views:
        return _dimension("identity", "not_assessed", limitations=("No garment colors were supplied.",), claim_refs=refs)
    for view in views:
        resolved = view.resolved
        if not resolved.known:
            findings.append(ColorFinding(
                "identity", "needs_information",
                f"Color '{resolved.raw}' is {resolved.resolution}; it was not guessed or broadened.",
                claim_refs=refs,
                conditions=("Ask for the intended named color before making a dependent conclusion.",),
            ))
            continue
        if resolved.resolution == "alias":
            findings.append(ColorFinding(
                "identity", "supported",
                f"'{resolved.raw}' resolves to {resolved.canonical_id}; the raw value remains distinct.",
                claim_refs=refs,
                conditions=("Alias resolution is exact within K9.1, not an approximate match.",),
            ))
        else:
            findings.append(ColorFinding(
                "identity", "supported",
                f"'{resolved.raw}' resolves exactly to {resolved.canonical_id}.",
                claim_refs=refs,
            ))
        if resolved.operational_status == "unsupported_operational":
            findings.append(ColorFinding(
                "identity", "conditional",
                f"{resolved.canonical_id} has no operational database code and remains FFO-only.",
                claim_refs=refs,
                conditions=("Do not convert this identity into another operational color.",),
            ))
            conditions.append(f"{resolved.canonical_id} is FFO-only; no production mapping is assumed.")
        if resolved.related:
            findings.append(ColorFinding(
                "identity", "supported",
                f"{resolved.canonical_id} has {len(resolved.related)} related color relationship(s).",
                claim_refs=refs,
                evidence_refs=tuple(_evidence_ref(ref) for ref in resolved.related),
                conditions=("Related colors are not aliases and do not replace the resolved identity.",),
            ))
    status = "needs_information" if any(not view.known for view in views) else (
        "supported_with_conditions" if conditions else "supported"
    )
    return _dimension(
        "identity", status, tuple(findings), tuple(conditions),
        ("Named colors are qualitative; no RGB, saturation, or lightness measurements are invented.",),
        refs,
    )


def _relationship_between(a: _ItemView, b: _ItemView) -> dict | None:
    for relationship in a.resolved.related:
        if relationship.get("related_id") == b.canonical:
            return relationship
    for relationship in b.resolved.related:
        if relationship.get("related_id") == a.canonical:
            return relationship
    return None


def _pair_assessment(index: Mapping[str, Any], a: _ItemView, b: _ItemView) -> tuple[str, str, tuple[str, ...], tuple[dict, ...]]:
    relationship = _relationship_between(a, b)
    if relationship is not None:
        refs = (_evidence_ref(relationship),)
        if relationship.get("rel_type") == "PAIRS_WITH":
            return "supported", f"{a.canonical} and {b.canonical} have a direct K9.1 pairing relationship.", (), refs
        if relationship.get("role") == "alternative":
            return (
                "supported_with_conditions",
                f"{a.canonical} and {b.canonical} are related alternatives, not the same color.",
                ("Treat the relationship as an alternative direction, not an exact match.",),
                refs,
            )
        return "supported_with_conditions", f"{a.canonical} and {b.canonical} have a related-color relationship.", (), refs
    anchors = _neutral_anchors(index)
    if a.canonical in anchors or b.canonical in anchors:
        conditions = ("A neutral-anchor role is contextual; navy and beige remain chromatic families.",)
        return (
            "supported_with_conditions",
            f"{a.canonical} and {b.canonical} include a neutral anchor; no warm/cool clash is asserted.",
            conditions,
            (),
        )
    family_a = (a.resolved.identity or {}).get("semantic_family")
    family_b = (b.resolved.identity or {}).get("semantic_family")
    if family_a and family_a == family_b:
        return (
            "supported_with_conditions",
            f"{a.canonical} and {b.canonical} share the {family_a} family; tonal coordination is conditional.",
            ("Tonal coordination depends on lightness, material, and lighting.",),
            (),
        )
    temp_a = (a.resolved.identity or {}).get("temperature")
    temp_b = (b.resolved.identity or {}).get("temperature")
    if temp_a in {"warm", "cool"} and temp_b in {"warm", "cool"} and temp_a != temp_b:
        return (
            "supported_with_conditions",
            f"{a.canonical} and {b.canonical} mix warm and cool tendencies; this is not incompatibility.",
            ("Use context or a neutral anchor if a calmer result is wanted; no automatic clash is claimed.",),
            (),
        )
    return (
        "supported_with_conditions",
        f"{a.canonical} and {b.canonical} have no exact K9.1 pair claim; the combination remains conditional.",
        ("Do not convert an absent pair claim into a clash warning.",),
        (),
    )


def _relationships_dimension(index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...]) -> ColorDimension:
    refs = gate.rule_refs(RELATIONSHIP_RULE)
    if not refs:
        return _unavailable("relationships", RELATIONSHIP_RULE)
    if len(views) < 2:
        return _dimension(
            "relationships", "not_assessed" if not views else "partial",
            limitations=("At least two resolved colors are needed for pairwise color assessment.",),
            claim_refs=refs,
        )
    findings = []
    conditions = []
    evidence = []
    unresolved = False
    for a, b in combinations(views, 2):
        if not a.known or not b.known:
            unresolved = True
            findings.append(ColorFinding(
                "relationships", "needs_information",
                "A pair contains an unresolved color; no pair conclusion is inferred.",
                claim_refs=refs,
            ))
            continue
        status, statement, pair_conditions, pair_evidence = _pair_assessment(index, a, b)
        findings.append(ColorFinding(
            "relationships", status, statement,
            claim_refs=refs, evidence_refs=pair_evidence, conditions=pair_conditions,
        ))
        conditions.extend(pair_conditions)
        evidence.extend(pair_evidence)
    status = "needs_information" if unresolved else (
        "supported_with_conditions" if conditions else "supported"
    )
    return _dimension(
        "relationships", status, tuple(findings), tuple(conditions),
        ("Pairwise support is limited and contextual; absence of a claim is not a clash.",),
        refs, tuple(evidence),
    )


def _palette_result(index: Mapping[str, Any], gate: ColorKnowledgeGate, requested: str | None, views: tuple[_ItemView, ...]) -> dict:
    if not requested:
        return {"requested": None, "status": "not_assessed", "interpretation": None, "claim_ref": None, "conditions": [], "limitations": []}
    normalized = " ".join(requested.replace("_", " ").replace("-", " ").casefold().split())
    concepts = color_access.palette_concepts(index)
    if normalized not in {" ".join(value.casefold().split()) for value in concepts["request_values"]}:
        return {
            "requested": requested, "normalized": normalized, "status": "unsupported",
            "interpretation": "The palette request is not part of the K9.1 palette vocabulary.",
            "claim_ref": None, "conditions": [], "limitations": ["No palette conclusion is inferred from an unsupported request."],
        }
    key = normalized.replace(" ", "_")
    claim = gate.palette_claim(key)
    if claim is None:
        return {
            "requested": requested, "normalized": normalized, "status": "knowledge_unavailable",
            "interpretation": "The palette claim is unavailable; no palette conclusion is inferred.",
            "claim_ref": None, "conditions": [], "limitations": ["Missing, stale, or withdrawn palette knowledge withholds this conclusion."],
        }
    if not views:
        return {
            "requested": requested, "normalized": normalized, "status": "needs_information",
            "interpretation": "No garment colors were supplied for the palette request.",
            "claim_ref": claim, "conditions": [], "limitations": [],
        }
    if any(not view.known for view in views):
        return {
            "requested": requested, "normalized": normalized, "status": "needs_information",
            "interpretation": "At least one color is unresolved; the palette cannot be assessed yet.",
            "claim_ref": claim, "conditions": [], "limitations": ["Unknown colors are not guessed into a palette."],
        }
    colors = {view.canonical for view in views if view.canonical}
    families = {(view.resolved.identity or {}).get("semantic_family") for view in views}
    members = _palette_members(index, key)
    anchors = _neutral_anchors(index)
    conditions: list[str] = []
    if key == "monochrome":
        ok = len(colors) == 1 or (len(families) == 1 and None not in families) or colors <= anchors
        interpretation = "One color family, one named color, or a tonal neutral range."
        if colors <= anchors and len(colors) > 1:
            conditions.append("Neutral colors can form a tonal monochrome interpretation; verify lightness and texture.")
    elif key in {"warm", "cool"}:
        ok = colors <= members | anchors
        interpretation = f"The requested palette leans {key}; neutral anchors may still be used."
        if colors - members:
            conditions.append("Neutral-anchor use is contextual and does not change each color's own family.")
    elif key == "earth_tones":
        ok = colors <= members
        interpretation = "The requested palette uses the established earth-tone candidates."
    elif key == "pastel":
        ok = colors <= members
        interpretation = "The requested palette uses light, relatively soft candidates; membership is qualitative."
    elif key == "high_contrast":
        has_light = bool(colors & _LIGHT_COLORS)
        has_dark = bool(colors & _DARK_COLORS)
        ok = has_light and has_dark
        interpretation = "The requested palette needs a clear light-dark or chromatic separation."
        conditions.append("No universal contrast ratio is applied; placement and lighting matter.")
    else:
        ok = False
        interpretation = "The palette request is not supported."
    status = "supported" if ok else "not_aligned"
    if ok and conditions:
        status = "supported_with_conditions"
    if not ok:
        conditions.append("Not aligned is a palette-fit result, not a universal suitability judgment.")
    return {
        "requested": requested,
        "normalized": normalized,
        "status": status,
        "interpretation": interpretation,
        "claim_ref": claim,
        "conditions": conditions,
        "limitations": ["Palette membership is qualitative; no numeric hue, saturation, or contrast threshold is used."],
    }


def _visual_dimension(index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...], palette: dict, context: ColorUserContext, request: ColorRequest) -> ColorDimension:
    refs = gate.rule_refs(VISUAL_RULE)
    if not refs:
        return _unavailable("visual_effects", VISUAL_RULE)
    if not views and not request.palette:
        return _dimension("visual_effects", "not_assessed", claim_refs=refs)
    findings = []
    conditions = []
    if views:
        known = [view for view in views if view.known]
        colors = {view.canonical for view in known}
        light = bool(colors & _LIGHT_COLORS)
        dark = bool(colors & _DARK_COLORS)
        families = {(view.resolved.identity or {}).get("semantic_family") for view in known}
        if light and dark:
            findings.append(ColorFinding(
                "visual_effects", "supported",
                "The combination contains a light-dark contrast.",
                claim_refs=refs,
            ))
        elif len(families) == 1 and None not in families:
            findings.append(ColorFinding(
                "visual_effects", "supported_with_conditions",
                "The combination has tonal continuity rather than a strong light-dark split.",
                claim_refs=refs,
                conditions=("Tonal continuity depends on material and lighting.",),
            ))
            conditions.append("Tonal continuity is qualitative and lighting-dependent.")
        else:
            findings.append(ColorFinding(
                "visual_effects", "supported_with_conditions",
                "The combination has a mixed visual effect without a universal contrast rule.",
                claim_refs=refs,
            ))
            conditions.append("No universal contrast ratio or color proportion is applied.")
        goal = " ".join(filter(None, (request.desired_effect, " ".join(context.goals)))).casefold()
        if goal:
            if any(word in goal for word in ("lower contrast", "subtle", "restrained", "calm")):
                effect_status = "supported" if not (light and dark) else "supported_with_conditions"
                findings.append(ColorFinding(
                    "visual_effects", effect_status,
                    "The requested restrained effect is checked against the observed light-dark separation.",
                    claim_refs=refs,
                    conditions=("A high-contrast pair can still be used, but it is not presented as the requested restrained effect.",),
                ))
            elif any(word in goal for word in ("higher contrast", "bold", "expressive", "stronger")):
                effect_status = "supported" if light and dark else "supported_with_conditions"
                findings.append(ColorFinding(
                    "visual_effects", effect_status,
                    "The requested expressive effect is checked against the observed light-dark separation.",
                    claim_refs=refs,
                ))
    if request.palette:
        palette_status = palette.get("status")
        findings.append(ColorFinding(
            "visual_effects", palette_status,
            str(palette.get("interpretation")),
            claim_refs=(palette["claim_ref"],) if palette.get("claim_ref") else (),
            conditions=tuple(palette.get("conditions") or ()),
        ))
        conditions.extend(palette.get("conditions") or ())
    status = "supported_with_conditions" if conditions else "supported"
    if palette.get("status") == "not_aligned":
        status = "not_aligned"
    if palette.get("status") in {"needs_information", "knowledge_unavailable"}:
        status = palette["status"]
    return _dimension(
        "visual_effects", status, tuple(findings), tuple(conditions),
        ("Visual effects are qualitative; no universal ratio, score, or measurement is used.",),
        refs,
    )


def _composition_dimension(index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...]) -> ColorDimension:
    refs = gate.rule_refs(COMPOSITION_RULE)
    if not refs:
        return _unavailable("composition", COMPOSITION_RULE)
    if not views:
        return _dimension("composition", "needs_information", limitations=("No outfit items were supplied.",), claim_refs=refs)
    if any(not view.known for view in views):
        return _dimension(
            "composition", "needs_information",
            findings=(ColorFinding("composition", "needs_information", "An unresolved color prevents a full composition conclusion.", claim_refs=refs),),
            claim_refs=refs,
        )
    roles = [view.role for view in views]
    conditions = []
    if any(role is None for role in roles):
        conditions.append("At least one garment role or category is missing; base/support/accent assignment is partial.")
    base = roles.count("base")
    support = roles.count("support")
    accent = roles.count("accent")
    anchors = _neutral_anchors(index)
    neutral_views = [view for view in views if view.canonical in anchors]
    findings = []
    if neutral_views:
        findings.append(ColorFinding(
            "composition", "supported_with_conditions",
            "A neutral-anchor role is available in the composition.",
            claim_refs=refs,
            conditions=("The anchor is contextual and does not make navy or beige colorless.",),
        ))
        conditions.append("Neutral-anchor strength is contextual, not a universal color property.")
    else:
        findings.append(ColorFinding(
            "composition", "supported_with_conditions",
            "No neutral anchor is required; the composition can be read as tonal or expressive.",
            claim_refs=refs,
            conditions=("Do not turn the absence of a neutral into a clash or a rule violation.",),
        ))
        conditions.append("A neutral anchor is optional, not a universal requirement.")
    findings.append(ColorFinding(
        "composition", "supported",
        f"Composition roles are base={base}, support={support}, accent={accent}; no universal color ratio is applied.",
        claim_refs=refs,
    ))
    if len(views) < 2:
        status = "partial"
        conditions.append("A single item cannot be assessed as a complete outfit.")
    else:
        status = "supported_with_conditions" if conditions else "supported"
    return _dimension(
        "composition", status, tuple(findings), tuple(conditions),
        ("Garment roles are contextual; footwear and accessory coordination are not inferred from color alone.",),
        refs,
    )


def _resolve_group(index: Mapping[str, Any], values: tuple[str, ...] | None) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if values is None:
        return (), ()
    resolved = []
    unresolved = []
    for value in values:
        item = _resolve(index, value)
        if item.known:
            resolved.append(item.canonical_id or "")
        else:
            unresolved.append(value)
    return tuple(_unique(tuple(resolved))), tuple(unresolved)


def _merge_groups(a: tuple[str, ...] | None, b: tuple[str, ...] | None) -> tuple[str, ...] | None:
    if a is None and b is None:
        return None
    return tuple(_unique(tuple(a or ()) + tuple(b or ())))


def _preferences_dimension(
    index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...],
    context: ColorUserContext, request: ColorRequest,
) -> tuple[ColorDimension, dict, tuple[str, ...]]:
    refs = gate.rule_refs(PREFERENCE_RULE)
    if not refs:
        return _unavailable("preferences", PREFERENCE_RULE), {}, ()
    mode = request.preference_mode if request.preference_mode in {"merge", "saved", "current"} else "merge"
    durable_preferred = context.preferred_colors
    durable_disliked = context.disliked_colors
    temporary_preferred = request.temporary_preferred_colors
    temporary_disliked = request.temporary_disliked_colors
    if mode == "saved":
        temporary_preferred = None
        temporary_disliked = None
        exclusions = context.color_exclusions
    elif mode == "current":
        durable_preferred = None
        durable_disliked = None
        exclusions = request.exclusions if request.exclusions is not None else ()
    else:
        exclusions = _merge_groups(context.color_exclusions, request.exclusions)
    preferred = _merge_groups(durable_preferred, temporary_preferred)
    disliked = _merge_groups(durable_disliked, temporary_disliked)
    pref_ids, pref_unresolved = _resolve_group(index, preferred)
    dis_ids, dis_unresolved = _resolve_group(index, disliked)
    exclusion_ids, exclusion_unresolved = _resolve_group(index, exclusions)
    item_ids = {view.canonical for view in views if view.known}
    conflicts: list[str] = []
    if set(pref_ids) & set(dis_ids):
        conflicts.append("same color is both preferred and disliked")
    if set(pref_ids) & set(exclusion_ids):
        conflicts.append("preferred color is also explicitly excluded")
    if temporary_preferred is not None and durable_disliked is not None:
        temp_ids, _ = _resolve_group(index, temporary_preferred)
        if set(temp_ids) & set(durable_disliked):
            conflicts.append("current request prefers a saved disliked color")
    if temporary_disliked is not None and durable_preferred is not None:
        temp_ids, _ = _resolve_group(index, temporary_disliked)
        if set(temp_ids) & set(durable_preferred):
            conflicts.append("current request dislikes a saved preferred color")
    findings = []
    conditions = []
    if preferred is None:
        findings.append(ColorFinding("preferences", "not_assessed", "Preferred colors are unknown; they are treated as neutral.", claim_refs=refs))
    elif not preferred:
        findings.append(ColorFinding("preferences", "supported", "Preferred colors are explicitly cleared; no fallback is used.", claim_refs=refs))
    else:
        matched = tuple(sorted(item_ids & set(pref_ids)))
        if matched:
            findings.append(ColorFinding("preferences", "supported", f"Supplied item color(s) align with preferred color(s): {', '.join(matched)}.", claim_refs=refs))
        else:
            findings.append(ColorFinding("preferences", "not_assessed", "No supplied item matches the preferred colors; absence is not negative evidence.", claim_refs=refs))
    if disliked is None:
        findings.append(ColorFinding("preferences", "not_assessed", "Disliked colors are unknown; none are assumed.", claim_refs=refs))
    elif not disliked:
        findings.append(ColorFinding("preferences", "supported", "Disliked colors are explicitly cleared; no fallback is used.", claim_refs=refs))
    else:
        matched = tuple(sorted(item_ids & set(dis_ids)))
        if matched:
            findings.append(ColorFinding("preferences", "avoid", f"Disliked color(s) are present and are not ignored: {', '.join(matched)}.", claim_refs=refs, conditions=("Disliked is a soft avoid/deprioritize signal, not automatically a hard ban.",)))
            conditions.append("Disliked colors are deprioritized, not silently ignored or made permanent hard exclusions.")
        else:
            findings.append(ColorFinding("preferences", "supported", "No supplied item matches a disliked color; no dislike is inferred.", claim_refs=refs))
    if exclusion_ids:
        matched = tuple(sorted(item_ids & set(exclusion_ids)))
        if matched:
            findings.append(ColorFinding("preferences", "blocked", f"Explicit color exclusion(s) apply to: {', '.join(matched)}.", claim_refs=refs, conditions=("A hard exclusion must be respected by the outfit and every alternative.",)))
        else:
            findings.append(ColorFinding("preferences", "supported", "No supplied item violates an explicit color exclusion.", claim_refs=refs))
    if pref_unresolved or dis_unresolved or exclusion_unresolved:
        findings.append(ColorFinding("preferences", "needs_information", "An unresolved preference or exclusion value was not guessed.", claim_refs=refs))
    if conflicts:
        findings.append(ColorFinding("preferences", "conflict", "; ".join(conflicts) + ".", claim_refs=refs, conditions=("Do not silently resolve durable/current preference conflicts.",)))
    status = "supported"
    if exclusion_ids and item_ids & set(exclusion_ids):
        status = "blocked"
    elif conflicts:
        status = "conflict"
    elif pref_unresolved or dis_unresolved or exclusion_unresolved:
        status = "needs_information"
    elif conditions:
        status = "supported_with_conditions"
    data = {
        "preferred": {"state": "unknown" if preferred is None else "cleared" if not preferred else "confirmed", "values": list(preferred or ())},
        "disliked": {"state": "unknown" if disliked is None else "cleared" if not disliked else "confirmed", "values": list(disliked or ())},
        "exclusions": {"state": "unknown" if exclusions is None else "cleared" if not exclusions else "confirmed", "values": list(exclusions or ())},
        "effects": [finding.statement for finding in findings if finding.status in {"avoid", "blocked", "conflict"}],
        "conflicts": conflicts,
        "preference_mode": mode,
    }
    return _dimension(
        "preferences", status, tuple(findings), tuple(conditions),
        ("No permanent preference is inferred from one selection, view, or temporary answer.",),
        refs,
    ), data, tuple(conflicts)


def _context_dimension(gate: ColorKnowledgeGate, context: ColorUserContext, request: ColorRequest) -> tuple[ColorDimension, dict]:
    refs = gate.rule_refs(CONTEXT_RULE)
    if not refs:
        return _unavailable("context", CONTEXT_RULE), {}
    requirements = request.dress_requirements or context.dress_requirements or ()
    occasion = request.occasion
    budget_state = "unknown" if context.max_budget is None else "no_purchase" if context.max_budget == 0 or context.no_purchase else "confirmed"
    findings = []
    conditions = []
    if requirements:
        findings.append(ColorFinding("context", "supported_with_conditions", "Explicit dress requirements take precedence over generic color tendencies.", claim_refs=refs, conditions=("Color alone cannot verify garment-level compliance with the requirement.",)))
        conditions.append("Explicit requirements remain a hard context boundary; verify the garments themselves.")
    if occasion:
        findings.append(ColorFinding("context", "supported_with_conditions", f"Occasion '{occasion}' is treated as context, not as an invented cultural or venue color rule.", claim_refs=refs))
        conditions.append("Occasion guidance is conditional and does not create a universal color rule.")
    if context.preferred_occasions:
        findings.append(ColorFinding("context", "not_assessed", "Stored preferred occasions are not treated as the current occasion.", claim_refs=refs))
    if budget_state == "no_purchase":
        findings.append(ColorFinding("context", "supported_with_conditions", "No purchase is assumed; only available owned garments may be suggested.", claim_refs=refs))
        conditions.append("Do not recommend purchases under a zero-budget or no-purchase boundary.")
    elif budget_state == "confirmed":
        findings.append(ColorFinding("context", "supported_with_conditions", f"A maximum budget of {context.max_budget:g} is present; price evidence is required before an affordability claim.", claim_refs=refs))
        conditions.append("Availability and affordability remain separate from color compatibility.")
    if not requirements and not occasion:
        findings.append(ColorFinding("context", "not_assessed", "No current occasion or dress requirement was supplied; color-only coordination is used.", claim_refs=refs))
    status = "supported_with_conditions" if conditions else "not_assessed"
    data = {
        "occasion": {"state": "temporary" if occasion else "not_supplied", "value": occasion},
        "dress_requirements": {"state": "unknown" if context.dress_requirements is None and not request.dress_requirements else "confirmed" if requirements else "cleared", "values": list(requirements)},
        "budget": {"state": budget_state, "max": context.max_budget, "currency": context.budget_currency},
        "preferred_occasions": list(context.preferred_occasions),
        "no_purchase": bool(context.no_purchase or context.max_budget == 0),
    }
    return _dimension(
        "context", status, tuple(findings), tuple(conditions),
        ("No cultural, venue, or affordability rule is invented from missing context.",),
        refs,
    ), data


def _material_dimension(index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...], request: ColorRequest) -> ColorDimension:
    refs = gate.rule_refs(MATERIAL_RULE)
    if not refs:
        return _dimension("material_lighting", "not_assessed", limitations=("Material/finish/lighting claims are unavailable; no finish conclusion is inferred.",))
    if not views:
        return _dimension("material_lighting", "not_assessed", claim_refs=refs)
    findings = []
    conditions = []
    limitations = []
    if any(not view.item.material for view in views):
        limitations.append("Material is missing for at least one garment; finish and texture effects remain uncertain.")
    if any((view.item.finish or (view.resolved.identity or {}).get("finish")) == "metallic_appearance" for view in views):
        conditions.append("A metallic-appearance finish can change perceived color; verify it in context.")
        findings.append(ColorFinding("material_lighting", "supported_with_conditions", "A metallic-appearance finish is present.", claim_refs=refs))
    if not request.lighting or request.lighting.casefold() in {"unknown", "unspecified"}:
        limitations.append("Lighting is not supplied; perceived color and contrast may shift.")
    else:
        conditions.append(f"Lighting context is {request.lighting}; color appearance remains environment-dependent.")
    findings.append(ColorFinding("material_lighting", "supported_with_conditions", "Material, finish, texture, and lighting can change the perceived result.", claim_refs=refs))
    status = "supported_with_conditions" if conditions or limitations else "supported"
    return _dimension("material_lighting", status, tuple(findings), tuple(conditions), tuple(limitations), refs)


def _appearance_values(context: ColorUserContext) -> dict[str, tuple[str | None, str | None, bool]]:
    return {
        "skin_tone": (context.skin_tone, context.skin_tone_source, context.skin_tone_confirmed),
        "undertone": (context.undertone, context.undertone_source, context.undertone_confirmed),
        "hair_color": (context.hair_color, context.hair_color_source, context.hair_color_confirmed),
        "beard_color": (context.beard_color, context.beard_color_source, context.beard_color_confirmed),
        "eye_color": (context.eye_color, context.eye_color_source, context.eye_color_confirmed),
    }


def _personal_harmony_dimension(gate: ColorKnowledgeGate, context: ColorUserContext) -> tuple[ColorDimension, dict]:
    refs = gate.rule_refs(HARMONY_RULE)
    values = _appearance_values(context)
    appearance = {key: _appearance_info(*value) for key, value in values.items()}
    appearance["consent"] = {"state": "confirmed" if context.appearance_consent else "unknown", "value": context.appearance_consent}
    if not refs:
        return _dimension("personal_harmony", "not_assessed", limitations=("Personal-harmony claims are unavailable; no suitability conclusion is inferred.",)), appearance
    supplied = [key for key, (value, _, _) in values.items() if value]
    if not supplied:
        return _dimension(
            "personal_harmony", "not_assessed",
            findings=(ColorFinding("personal_harmony", "not_assessed", "No appearance inputs were supplied; ordinary color coordination does not require them.", claim_refs=refs),),
            claim_refs=refs,
        ), appearance
    findings = (
        ColorFinding("personal_harmony", "withheld", "Personal color suitability is withheld; no skin-tone, undertone, seasonal, or attractiveness judgment is made.", claim_refs=refs, conditions=("General color coordination may continue without a personal suitability conclusion.",)),
        ColorFinding("personal_harmony", "withheld", "Appearance inputs are projected but not used as a suitability verdict.", claim_refs=refs),
    )
    conditions = ("Consent, POL-13, and evidence requirements remain unresolved; do not convert this into a suitability score.",)
    if not context.appearance_consent:
        conditions += ("Appearance consent is not established.",)
    return _dimension(
        "personal_harmony", "withheld", findings, conditions,
        ("No personalized skin-tone suitability, inferred undertone, seasonal classification, invented eye color, or attractiveness judgment is produced.",),
        refs,
    ), appearance


def _appearance_coordination_dimension(gate: ColorKnowledgeGate, views: tuple[_ItemView, ...], context: ColorUserContext) -> ColorDimension:
    refs = gate.rule_refs(APPEARANCE_RULE)
    if not refs:
        return _dimension("appearance_coordination", "not_assessed", limitations=("Appearance-coordination claims are unavailable; no near-face conclusion is inferred.",))
    values = _appearance_values(context)
    supplied = [key for key, (value, _, _) in values.items() if value]
    near_face = [view for view in views if view.role in {"base", "support"} or view.item.category in {"tops", "outerwear"}]
    if not supplied:
        return _dimension(
            "appearance_coordination", "not_assessed",
            findings=(ColorFinding("appearance_coordination", "not_assessed", "No appearance inputs were supplied; no appearance coordination is required for this color evaluation.", claim_refs=refs),),
            claim_refs=refs,
        )
    if not near_face:
        return _dimension(
            "appearance_coordination", "withheld",
            findings=(ColorFinding("appearance_coordination", "withheld", "Appearance inputs are present, but no near-face placement was identified; personal suitability remains withheld.", claim_refs=refs),),
            claim_refs=refs,
        )
    return _dimension(
        "appearance_coordination", "withheld",
        findings=(ColorFinding("appearance_coordination", "withheld", "Near-face placement is noted, but personal color suitability is withheld and general coordination only is supported.", claim_refs=refs),),
        conditions=("Do not present a personal appearance judgment as fact.",),
        claim_refs=refs,
    )


def _is_available(item: ColorWardrobeItem) -> bool:
    return item.available is True and item.owned is not False


def _alternative_for(
    index: Mapping[str, Any], view: _ItemView, context: ColorUserContext, request: ColorRequest,
    refs: tuple[dict, ...], blocked: set[str], disliked: set[str],
) -> tuple[ColorAlternative | None, tuple[dict, ...]]:
    if not view.known:
        return None, ()
    candidates = []
    for alternative in color_access.color_alternatives(index, view.canonical):
        candidates.append(("relationship_alternative", alternative, alternative.get("canonical_id")))
    anchors = _neutral_anchors(index)
    for anchor in sorted(anchors):
        candidates.append(("neutral_anchor", {}, anchor))
    for kind, relationship, target in candidates:
        if not target or target in blocked or target in disliked:
            continue
        for item in context.wardrobe:
            if not _is_available(item):
                continue
            if view.item.item_id and item.item_id == view.item.item_id:
                continue
            item_view = _view(index, item)
            if item_view.canonical != target:
                continue
            if view.role and item_view.role and item_view.role != view.role:
                continue
            if context.max_budget is not None and item.owned is not True:
                continue
            evidence = ()
            if relationship:
                evidence = (_evidence_ref(relationship),)
            return ColorAlternative(
                replaces_item_id=view.item.item_id,
                replaces_color=view.item.color,
                alternative_item_id=item.item_id,
                alternative_color=item.color,
                alternative_canonical_id=item_view.canonical,
                kind=kind,
                available=item.available,
                owned=item.owned,
                affordability="owned" if item.owned is True else "not_verified",
                reason=(
                    f"{item_view.canonical} is an available alternative direction, not an exact match."
                    if kind == "relationship_alternative"
                    else f"{item_view.canonical} is an available neutral anchor, not an exact match."
                ),
                claim_refs=refs,
                evidence_refs=evidence,
            ), evidence
    return None, ()


def _alternatives_dimension(
    index: Mapping[str, Any], gate: ColorKnowledgeGate, views: tuple[_ItemView, ...],
    context: ColorUserContext, request: ColorRequest, preferred: dict,
) -> tuple[ColorDimension, tuple[ColorAlternative, ...]]:
    refs = gate.rule_refs(ALTERNATIVE_RULE)
    if not refs:
        return _dimension("alternatives", "not_assessed", limitations=("Alternative claims are unavailable; no alternative is fabricated.",)), ()
    exclusions = set(_resolve_group(index, context.color_exclusions if request.preference_mode == "saved" else request.exclusions if request.preference_mode == "current" else _merge_groups(context.color_exclusions, request.exclusions))[0])
    disliked = set(_resolve_group(index, _merge_groups(context.disliked_colors, request.temporary_disliked_colors) if request.preference_mode != "current" else request.temporary_disliked_colors)[0])
    unwanted = [view for view in views if view.known and (view.canonical in exclusions or view.canonical in disliked)]
    if not unwanted and not request.wants_alternatives:
        return _dimension("alternatives", "not_assessed", claim_refs=refs), ()
    if not views:
        return _dimension("alternatives", "needs_information", limitations=("No outfit items were supplied for alternatives.",), claim_refs=refs), ()
    alternatives = []
    limitations = []
    for view in unwanted:
        if request.keep_item_id and view.item.item_id == request.keep_item_id:
            limitations.append("The selected garment is preserved; no replacement is generated for it.")
            continue
        alternative, evidence = _alternative_for(index, view, context, request, refs, exclusions, disliked)
        if alternative is not None:
            alternatives.append(alternative)
        else:
            limitations.append(f"No supported available alternative was found for {view.item.color}.")
    if not alternatives:
        return _dimension(
            "alternatives", "no_alternative",
            findings=(ColorFinding("alternatives", "no_alternative", "No supported available alternative was found; no product or ownership was invented.", claim_refs=refs),),
            limitations=tuple(limitations),
            claim_refs=refs,
        ), ()
    findings = (ColorFinding(
        "alternatives", "supported_with_conditions",
        "Alternatives are related directions, not exact matches; constraints and availability were rechecked.",
        claim_refs=refs,
        conditions=("Every alternative must be rechecked against exclusions, preferences, availability, and context.",),
    ),)
    return _dimension(
        "alternatives", "supported_with_conditions", findings,
        ("Alternatives are not exact matches and do not create ownership, price, or availability claims.",),
        tuple(limitations), refs,
        tuple(_unique(tuple(ref for alt in alternatives for ref in alt.evidence_refs))),
    ), tuple(alternatives)


def _evidence_dimension(gate: ColorKnowledgeGate) -> ColorDimension:
    refs = gate.rule_refs(EVIDENCE_RULE)
    if not refs:
        return _unavailable("evidence", EVIDENCE_RULE)
    return _dimension(
        "evidence", "supported_with_conditions",
        findings=(ColorFinding(
            "evidence", "supported_with_conditions",
            "Color conclusions use limited K9.1 evidence and exact claim references; no universal suitability score is produced.",
            claim_refs=refs,
        ),),
        conditions=("Draft color claims remain internal and customer-ineligible.",),
        limitations=("Limited support is not upgraded into authorized ranking evidence.",),
        claim_refs=refs,
    )


def _evolution_dimension(gate: ColorKnowledgeGate, context: ColorUserContext, request: ColorRequest) -> ColorDimension:
    refs = gate.rule_refs(EVOLUTION_RULE)
    if not refs:
        return _dimension("evolution", "not_assessed", limitations=("Evolution claims are unavailable; no persistence conclusion is inferred.",))
    findings = (ColorFinding(
        "evolution", "supported",
        "This evaluation is read-only: temporary requests and answers are not persisted as durable preferences.",
        claim_refs=refs,
    ),)
    conditions = ("A single interaction is not treated as evidence of a permanent preference.",)
    if request.temporary_preferred_colors is not None or request.temporary_disliked_colors is not None or request.exclusions is not None:
        conditions += ("The temporary request applies to this evaluation only.",)
    if context.source == "returning_owner":
        findings += (ColorFinding("evolution", "supported", "Existing owner preferences were read, not modified.", claim_refs=refs),)
    return _dimension("evolution", "supported", findings, conditions, claim_refs=refs)


def _questions(views: tuple[_ItemView, ...], preference_conflicts: tuple[str, ...]) -> tuple[ColorQuestion, ...]:
    grouped: dict[str, list[_ItemView]] = {}
    for view in views:
        if view.known:
            continue
        key = view.resolved.raw.casefold()
        grouped.setdefault(key, []).append(view)
    questions = []
    for index, (raw, members) in enumerate(grouped.items(), start=1):
        first = members[0].resolved
        if first.resolution == "ambiguous":
            prompt = f"Which color is '{members[0].item.color}'? Choose one of: {', '.join(first.canonical_ids)}."
            options = first.canonical_ids
        else:
            prompt = f"What color is '{members[0].item.color}'? Use a named color; do not guess from an image."
            options = ()
        questions.append(ColorQuestion(
            question_id=f"color-{index}",
            prompt=prompt,
            reason="An unresolved color blocks dependent color conclusions.",
            affects=("identity", "relationships", "composition"),
            kind="color",
            options=tuple(options),
            raw_value=members[0].item.color,
            item_ids=tuple(item.item.item_id for item in members if item.item.item_id),
        ))
    if preference_conflicts:
        questions.append(ColorQuestion(
            question_id="preference-conflict",
            prompt="Saved preferences conflict with the current request. Should the saved preference or the current request take precedence?",
            reason="The repository does not establish precedence for this conflict.",
            affects=("preferences", "alternatives"),
            kind="preference",
            options=("keep_saved", "use_current"),
        ))
    return tuple(questions[:3])


def _overall_status(dimensions: Mapping[str, ColorDimension], views: tuple[_ItemView, ...], request: ColorRequest) -> str:
    if not views and not request.palette:
        return "needs_information"
    statuses = [dimension.status for dimension in dimensions.values()]
    if "knowledge_unavailable" in statuses:
        return "knowledge_unavailable"
    if "blocked" in statuses:
        return "blocked"
    if "conflict" in statuses:
        return "conflict"
    if "no_alternative" in statuses:
        return "no_alternative"
    if "needs_information" in statuses:
        return "needs_information"
    if "partial" in statuses:
        return "partial"
    if any(status in {"supported_with_conditions", "withheld", "not_aligned", "conditional"} for status in statuses):
        return "supported_with_conditions"
    return "supported"


def _information(context: ColorUserContext, request: ColorRequest, views: tuple[_ItemView, ...], appearance: dict) -> dict:
    return {
        "user_model": {
            "source": context.source,
            "preferred_colors": _group_info(context.preferred_colors, "owner_profile"),
            "disliked_colors": _group_info(context.disliked_colors, "owner_profile"),
            "color_exclusions": _group_info(context.color_exclusions, "owner_profile"),
            "style_identity": {"state": "confirmed" if context.style_identity else "unknown", "value": context.style_identity},
            "aesthetics": {"state": "confirmed" if context.aesthetics else "unknown", "values": list(context.aesthetics)},
            "goals": {"state": "confirmed" if context.goals else "unknown", "values": list(context.goals)},
            "preferred_occasions": {"state": "confirmed" if context.preferred_occasions else "unknown", "values": list(context.preferred_occasions)},
            "dress_requirements": _group_info(context.dress_requirements, "owner_lifestyle"),
            "budget": {"state": "unknown" if context.max_budget is None else "confirmed", "max": context.max_budget, "currency": context.budget_currency},
            "wardrobe_count": len(context.wardrobe),
            "appearance": appearance,
            "conflicts": list(context.conflicts),
            "personal_suitability_used": False,
        },
        "temporary_request": {
            "preferred_colors": {"state": "not_requested" if request.temporary_preferred_colors is None else "temporary", "values": list(request.temporary_preferred_colors or ())},
            "disliked_colors": {"state": "not_requested" if request.temporary_disliked_colors is None else "temporary", "values": list(request.temporary_disliked_colors or ())},
            "exclusions": {"state": "not_requested" if request.exclusions is None else "temporary", "values": list(request.exclusions or ())},
            "occasion": request.occasion,
            "desired_effect": request.desired_effect,
        },
        "consumed": [
            "preferred_colors", "disliked_colors", "color_exclusions", "style_identity",
            "aesthetics", "goals", "dress_requirements", "wardrobe", "budget",
        ],
        "projected": ["appearance"] if any(
            value.get("value")
            for key, value in appearance.items()
            if key != "consent" and isinstance(value, dict)
        ) else [],
        "persistence": {"writes": 0, "temporary_answers_persisted": False},
    }


def _eligibility(gate: ColorKnowledgeGate) -> dict:
    return {
        "customer_eligible": False,
        "authorization": _DRAFT_AUTHORIZATION,
        "evidence_strength": "limited",
        "reason": "K9.1 color claims are draft; this is internal synthetic evaluation only.",
        "gate": {
            "unavailable_doc_ids": sorted(gate.unavailable_doc_ids),
            "unavailable_claim_ids": [list(value) for value in sorted(gate.unavailable_claim_ids)],
            "unavailable_evidence_doc_ids": sorted(gate.unavailable_evidence_doc_ids),
        },
    }


def evaluate(
    index: Mapping[str, Any],
    request: ColorRequest,
    context: ColorUserContext | None = None,
    gate: ColorKnowledgeGate | None = None,
) -> ColorEvaluation:
    context = context or ColorUserContext()
    gate = gate or ColorKnowledgeGate.internal(index)
    views = _views(index, request)
    palette = _palette_result(index, gate, request.palette, views)
    preference_dimension, preference_data, preference_conflicts = _preferences_dimension(
        index, gate, views, context, request
    )
    context_dimension, context_data = _context_dimension(gate, context, request)
    harmony_dimension, appearance = _personal_harmony_dimension(gate, context)
    alternative_dimension, alternatives = _alternatives_dimension(
        index, gate, views, context, request, preference_data
    )
    dimensions = {
        "identity": _identity_dimension(index, gate, views),
        "relationships": _relationships_dimension(index, gate, views),
        "personal_harmony": harmony_dimension,
        "visual_effects": _visual_dimension(index, gate, views, palette, context, request),
        "composition": _composition_dimension(index, gate, views),
        "material_lighting": _material_dimension(index, gate, views, request),
        "appearance_coordination": _appearance_coordination_dimension(gate, views, context),
        "preferences": preference_dimension,
        "context": context_dimension,
        "alternatives": alternative_dimension,
        "evidence": _evidence_dimension(gate),
        "evolution": _evolution_dimension(gate, context, request),
    }
    questions = _questions(views, preference_conflicts)
    limitations = []
    claim_refs = []
    evidence_refs = []
    for dimension in dimensions.values():
        limitations.extend(dimension.limitations)
        claim_refs.extend(dimension.claim_refs)
        evidence_refs.extend(dimension.evidence_refs)
    limitations.extend(palette.get("limitations") or ())
    if palette.get("claim_ref"):
        claim_refs.append(palette["claim_ref"])
    evidence = tuple(
        dict(value) for value in _unique(tuple(dict(ref) for ref in claim_refs))
    )
    learning = {
        "temporary_only": True,
        "persisted": False,
        "temporary_answers_applied": False,
        "durable_updates": 0,
        "boundary": "Existing explicit preference update paths are not called by this evaluator.",
    }
    return ColorEvaluation(
        status=_overall_status(dimensions, views, request),
        dimensions=dimensions,
        resolved_items=tuple(view.to_dict() for view in views),
        palette=palette,
        preferences=preference_data,
        context=context_data,
        appearance=appearance,
        alternatives=alternatives,
        questions=questions,
        limitations=_unique(tuple(limitations)),
        information=_information(context, request, views, appearance),
        eligibility=_eligibility(gate),
        evidence=evidence,
        learning=learning,
        coverage={key: dimensions[key].status for key in SUBJECTS},
    )


@lru_cache(maxsize=1)
def default_index() -> dict:
    return corpus.build_index(corpus.load_documents())


def evaluate_color(
    request: ColorRequest,
    context: ColorUserContext | None = None,
    gate: ColorKnowledgeGate | None = None,
    index: Mapping[str, Any] | None = None,
) -> ColorEvaluation:
    index = index or default_index()
    return evaluate(index, request, context, gate)


@dataclass(frozen=True)
class ColorInteraction:
    index: Mapping[str, Any]
    request: ColorRequest
    context: ColorUserContext
    gate: ColorKnowledgeGate
    evaluation: ColorEvaluation
    answers: tuple[tuple[str, str], ...] = ()

    @classmethod
    def create(
        cls,
        request: ColorRequest,
        context: ColorUserContext | None = None,
        gate: ColorKnowledgeGate | None = None,
        index: Mapping[str, Any] | None = None,
    ) -> "ColorInteraction":
        index = index or default_index()
        context = context or ColorUserContext()
        gate = gate or ColorKnowledgeGate.internal(index)
        return cls(index, request, context, gate, evaluate(index, request, context, gate))

    def answer(self, question_id: str, value: str) -> "ColorInteraction":
        question = next((item for item in self.evaluation.questions if item.question_id == question_id), None)
        if question is None:
            raise ValueError(f"Unknown question: {question_id}")
        if question.kind == "color":
            resolved = _resolve(self.index, value)
            if not resolved.known:
                raise ValueError("The answer did not resolve to an exact or alias color identity.")
            new_items = []
            for item in self.request.items:
                same_color = (
                    question.raw_value is not None
                    and item.color.casefold() == question.raw_value.casefold()
                )
                if same_color or (item.item_id and item.item_id in question.item_ids):
                    new_items.append(replace(item, color=value))
                else:
                    new_items.append(item)
            request = replace(self.request, items=tuple(new_items))
        elif question.kind == "preference":
            if value not in question.options:
                raise ValueError("Unsupported preference answer.")
            request = replace(self.request, preference_mode="saved" if value == "keep_saved" else "current")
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


__all__ = [
    "ColorAlternative",
    "ColorDimension",
    "ColorEvaluation",
    "ColorFinding",
    "ColorInteraction",
    "ColorKnowledgeGate",
    "ColorQuestion",
    "ColorRequest",
    "ColorUserContext",
    "ColorWardrobeItem",
    "ResolvedColor",
    "SUBJECTS",
    "default_index",
    "evaluate",
    "evaluate_color",
]
