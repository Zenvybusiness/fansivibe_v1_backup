from __future__ import annotations

import pytest

from app.data.ffo import corpus
from app.data.ffo import outfit_access


def test_only_explicitly_verified_evidence_backed_substitution_mappings_are_executable():
    prose = {"role": "footwear", "replacement_categories": ["sneakers"]}
    draft = {**prose, "review_status": "draft", "eligibility_status": "customer_eligible", "evidence_refs": ["x"]}
    verified = {
        **prose, "original_category": "formal_shoes", "review_status": "verified",
        "eligibility_status": "customer_eligible", "evidence_refs": ["local:rule-1"],
        "conditions": ["casual_office"], "compatibility_constraints": ["dress_code_allows"],
    }
    rows = outfit_access._validated_substitutions([prose, draft, verified])
    assert len(rows) == 1
    assert rows[0].role == "footwear" and rows[0].replacement_categories == ("sneakers",)


@pytest.fixture(scope="module")
def index() -> dict:
    return corpus.build_index(corpus.load_documents())


def _formula(index: dict, formula_id: str) -> outfit_access.FlexibleOutfitFormula:
    return next(formula for formula in outfit_access.reusable_outfit_formulas(index) if formula.formula_id == formula_id)


def _claim(index: dict, subject: str, claim_id: str) -> dict:
    return outfit_access.claim_refs(index, subject, claim_id)[0]["claim"]


def test_a_separates_based_outfit_formula(index: dict) -> None:
    formula = _formula(index, "everyday-separates")
    required = {role.role for role in formula.roles if role.required}
    assert {"top", "bottom"} <= required
    assert not {"full_body_garment", "traditional_component"} & required


def test_b_full_body_garment_formula_without_separate_top_and_bottom(index: dict) -> None:
    formula = _formula(index, "full-body-garment-outfit")
    roles = {role.role: role for role in formula.roles}
    assert roles["full_body_garment"].required
    assert "top" not in roles
    assert "bottom" not in roles


def test_c_traditional_multi_piece_composition(index: dict) -> None:
    formula = _formula(index, "traditional-multi-piece")
    roles = {role.role for role in formula.roles}
    assert "traditional_component" in roles
    required = {role.role for role in formula.roles if role.required}
    assert "traditional_component" in required
    assert not {"top", "bottom"} & required


def test_d_multiple_layers_with_conditional_feasibility(index: dict) -> None:
    formula = _formula(index, "layered-outfit")
    roles = {role.role for role in formula.roles}
    assert {"base_garment", "intermediate_layer", "outer_layer"} <= roles
    layering = outfit_access.layering_relationships(index)
    assert any(relationship["doc_id"] == "rel-k11-base-intermediate-layered-with" for relationship in layering)
    assert any(relationship["doc_id"] == "rel-k11-intermediate-outer-layered-with" for relationship in layering)
    statement = _claim(index, "layering", "layer-ordering-conditional")["statement"]
    assert "when ease" in statement


def test_e_multiple_optional_accessories(index: dict) -> None:
    formula = _formula(index, "everyday-separates")
    optional_accessories = [role for role in formula.roles if not role.required]
    optional_roles = {role.role for role in optional_accessories}
    assert {"functional_accessory", "decorative_accessory", "optional_accent"} <= optional_roles
    assert all(role.maximum is None for role in optional_accessories if "accessory" in role.role or role.role == "optional_accent")
    claim = _claim(index, "accessories", "multiple-accessory-coordination")
    assert "No arbitrary count rule" in claim["limitations"][0]


def test_f_belt_versus_watch_identity_distinction(index: dict) -> None:
    belt = outfit_access.resolve_accessory_concept(index, "belt")
    watch = outfit_access.resolve_accessory_concept(index, "watch")
    assert belt["canonical_id"] == "belt"
    assert watch["canonical_id"] == "watch"
    assert belt["canonical_id"] != watch["canonical_id"]


def test_g_footwear_subtype_distinction(index: dict) -> None:
    sneakers = outfit_access.resolve_footwear_concept(index, "sneakers")
    loafers = outfit_access.resolve_footwear_concept(index, "loafers")
    heels = outfit_access.resolve_footwear_concept(index, "heels")
    assert len({sneakers["canonical_id"], loafers["canonical_id"], heels["canonical_id"]}) == 3
    assert outfit_access.resolve_footwear_concept(index, "formal lace-up shoes")["canonical_id"] == "formal-lace-up-shoes"


def test_h_unknown_accessory_subtype_remains_unknown(index: dict) -> None:
    result = outfit_access.resolve_accessory_concept(index, "mystery-gizmo")
    assert result["resolution"] == "unknown"
    assert result["identity"] is None
    assert result["canonical_ids"] == ()
    assert result.get("canonical_id") is None


def test_i_fit_versus_silhouette_separation(index: dict) -> None:
    claim = _claim(index, "fit_silhouette_proportion", "fitted-relaxed-conditional")
    assert any("Fit class does not establish silhouette" in limitation for limitation in claim["limitations"])
    assert outfit_access.resolve_outfit_concept(index, "slim fit", entity_kind="fit")["resolution"] != "unknown"


def test_j_material_identity_versus_physical_property_separation(index: dict) -> None:
    claim = _claim(index, "material_texture_pattern", "material-pattern-identity-separation")
    assert "one label cannot prove another property" in claim["statement"]
    assert "Unknown attributes remain unknown." in claim["limitations"]


def test_k_transformation_preserving_selected_garments(index: dict) -> None:
    transformations = {item["transformation_id"]: item for item in outfit_access.transformation_relationships(index)}
    transformation = transformations["preserve-selected-garments"]
    assert any("selected garments" in item for item in transformation["preserve"])
    assert any("pinned items" in item for item in transformation["preserve"])
    assert any("re-evaluate" in item or "check" in item for item in transformation.get("required_evidence", [])) or _claim(index, "refinement_transformation_alternatives", "transformation-requires-reevaluation")


def test_l_missing_optional_accessory_does_not_establish_incomplete_outfit(index: dict) -> None:
    claim = _claim(index, "wardrobe_based_creation", "required-optional-missing")
    assert "missing optional accents" in claim["statement"]
    assert "do not make an outfit incomplete" in claim["statement"]
    optional = [role for role in _formula(index, "everyday-separates").roles if not role.required]
    assert optional


def test_m_knowledge_only_formula_does_not_imply_ownership_or_availability(index: dict) -> None:
    formula = _formula(index, "everyday-separates")
    claim = _claim(index, "outfit_templates_formulas", "formula-conditional-not-owned")
    limitations = (*formula.practical_limitations, *claim["limitations"])
    assert any("ownership" in limitation or "No ownership" in limitation for limitation in limitations)
    assert any("availability" in limitation or "No ownership, availability" in limitation for limitation in limitations)
    assert "No invented owned item or verified replacement." not in formula.practical_limitations


def test_n_k9_k10_references_resolve_without_duplication(index: dict) -> None:
    evidence = outfit_access.evidence_refs(index, "outfit_color_coordination", "color-role-reuse")
    assert any(reference.get("doc_id") == "rule-color-outfit-composition" for reference in evidence if reference.get("kind") == "local")
    chelsea = outfit_access.resolve_outfit_concept(index, "Chelsea boots", entity_kind="footwear")
    assert chelsea["canonical_ids"] == ("chelsea-boots",)
    assert chelsea["identity"]["canonical_id"] == "chelsea-boots"
    assert not any(doc["doc_id"] == "term-k11-chelsea-boots" for doc in index["by_id"].values())


def test_o_draft_k11_knowledge_remains_customer_ineligible(index: dict) -> None:
    coverage = outfit_access.subject_coverage(index)
    assert len(coverage) == 16
    assert set(coverage) == set(outfit_access.K11_SUBJECTS)
    for subject in coverage.values():
        assert subject["present"]
        assert subject["status"] == "draft"
        assert not subject["customer_eligible"]
        assert subject["claim_count"] >= 1
        for claim in subject["claims"]:
            assert claim["reference"]["customer_eligible"] is False
    canonical = corpus.customer_canonical_index(index)
    assert not any(str(doc_id).startswith(("rule-k11-", "rel-k11-")) for doc_id, _ in canonical["by_canonical"])


def test_p_feedback_knowledge_does_not_imply_automatic_permanent_learning(index: dict) -> None:
    claims = outfit_access.subject_claims(index, "feedback_history_learning")
    statements = "\n".join(claim["claim"]["statement"] for claim in claims)
    limitations = "\n".join(limitation for claim in claims for limitation in claim["claim"].get("limitations", ()))
    assert "Outfit viewed" in statements or "viewed" in statements
    assert "saved" in statements
    assert "liked" in statements
    assert "disliked" in statements
    assert "actually worn" in statements
    assert "comfort" in statements
    assert "temporary" in statements
    assert "persistent" in statements
    assert "corrected" in statements or "correction" in statements
    assert "reversed" in statements or "reversal" in statements
    assert "No automatic preference learning is added." in limitations
    no_single = _claim(index, "feedback_history_learning", "no-single-event-permanent-preference")
    assert "Permanent preference cannot be inferred" in no_single["statement"]
    assert "one save" in no_single["statement"]
    assert "one wear event" in no_single["statement"]
    assert "one rejected combination" in no_single["statement"]


def test_sixteen_approved_subject_rules_and_conditional_relationships(index: dict) -> None:
    k11_docs = [doc for doc in index["by_id"].values() if str(doc["doc_id"]).startswith(("rule-k11-", "rel-k11-"))]
    k11_rules = [doc for doc in k11_docs if doc["doc_type"] == "rule"]
    k11_relationships = [doc for doc in k11_docs if doc["doc_type"] == "relationship"]
    assert len(k11_rules) == 16
    assert len(k11_relationships) == 4
    assert len(outfit_access.K11_SUBJECTS) == 16
    assert len(set(outfit_access.SUBJECT_RULES.values())) == 16
    assert all(doc["status"] == "draft" for doc in k11_docs)
    assert all(doc["provenance"]["source_type"] == "INFERRED" for doc in k11_docs)
    assert all(doc["provenance"]["confidence"] is None for doc in k11_docs)


def test_operational_categories_are_not_confused_with_knowledge_roles(index: dict) -> None:
    assert outfit_access.resolve_composition_role("accessories")["resolution"] == "unknown"
    assert outfit_access.resolve_composition_role("outerwear")["canonical_id"] == "outer_layer"
    outerwear_claim = _claim(index, "garment_combination", "main-outer-layered-with")
    assert "An outerwear record does not establish layer order or layering feasibility." in outerwear_claim["limitations"]
    assert outfit_access.resolve_accessory_concept(index, "accessories")["resolution"] == "unknown"
    assert outfit_access.resolve_outfit_concept(index, "saree", entity_kind="garment")["resolution"] == "unknown"
