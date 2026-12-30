"""Focused tests for the internal K10.2 garment decision evaluator."""

from __future__ import annotations

from app.application import garment_intelligence as garment


def _item(**overrides):
    values = {
        "item_id": "item-1",
        "name": "Test trousers",
        "category": "bottoms",
        "subcategory": "trousers",
        "fit": "relaxed",
        "silhouette": "wide",
        "material": "cotton",
    }
    values.update(overrides)
    return garment.GarmentItem(**values)


def _measurement(point, value, **overrides):
    values = {
        "point": point,
        "value": value,
        "unit": "cm",
        "definition": "circumference",
        "kind": "garment",
    }
    values.update(overrides)
    return garment.GarmentMeasurement(**values)


def _evaluate(request=None, context=None, gate=None):
    return garment.evaluate_garment(
        request or garment.GarmentRequest(), context=context, gate=gate,
    )


def test_guest_general_guidance_needs_no_account_or_body_data():
    result = _evaluate(garment.GarmentRequest(items=(_item(),)))
    assert result.status == "supported_with_conditions"
    assert result.dimensions["size_fit"].status == "not_assessed"
    assert result.information["user_model"]["source"] == "guest"
    assert result.eligibility["customer_eligible"] is False
    assert result.learning["persisted"] is False
    assert tuple(result.coverage) == garment.K10_SUBJECTS


def test_optional_missing_material_does_not_make_identity_guidance_negative():
    result = _evaluate(garment.GarmentRequest(items=(
        _item(material=None, silhouette=None),
    )))
    assert result.dimensions["garment_identity"].status == "supported"
    assert result.dimensions["materials"].status == "needs_information"
    assert result.status == "supported_with_conditions"


def test_fit_labels_are_distinct_and_not_silhouettes():
    result = _evaluate(garment.GarmentRequest(items=(
        _item(fit="slim"), _item(item_id="item-2", fit="regular", silhouette=None),
        _item(item_id="item-3", fit="relaxed", silhouette=None),
    )))
    assert result.dimensions["fit"].status == "supported"
    assert "slim-fit" in result.resolved_items[0]["fit"]["canonical_ids"]
    assert result.resolved_items[1]["fit"]["canonical_ids"] == ("regular-fit",)
    assert result.resolved_items[2]["fit"]["canonical_ids"] == ("relaxed-fit",)
    assert result.dimensions["silhouette"].status == "conditional"


def test_tailored_fit_is_not_collapsed_to_slim():
    result = _evaluate(garment.GarmentRequest(items=(_item(fit="tailored"),)))
    assert result.dimensions["fit"].status == "supported"
    assert "tailored-fit" in result.resolved_items[0]["fit"]["canonical_ids"]
    assert "slim-fit" not in result.resolved_items[0]["fit"]["canonical_ids"]


def test_wide_leg_silhouette_does_not_imply_loose_waist():
    result = _evaluate(garment.GarmentRequest(items=(_item(fit="regular", silhouette="wide"),)))
    assert result.dimensions["fit"].status == "supported"
    silhouette = result.dimensions["silhouette"]
    assert silhouette.status == "conditional"
    assert any("loose waist" in value for value in silhouette.limitations)
    assert all("waist" not in finding.statement.casefold() for finding in silhouette.findings)


def test_structured_visual_claim_requires_construction_evidence():
    missing = _evaluate(garment.GarmentRequest(
        items=(_item(),), desired_effect="structured",
    ))
    assert missing.dimensions["visual_effects"].status == "conditional"
    assert any(f.status == "needs_information" for f in missing.dimensions["visual_effects"].findings)

    supplied = _evaluate(garment.GarmentRequest(
        items=(_item(construction=("dart",)),), desired_effect="structured",
    ))
    assert any("construction" in f.statement.casefold() for f in supplied.dimensions["visual_effects"].findings)


def test_category_specific_fit_precedes_general_fit_only_in_its_category():
    context = garment.GarmentUserContext(
        preferred_fits=("slim",),
        preferred_fits_by_category={"bottoms": "relaxed"},
    )
    bottoms = _evaluate(garment.GarmentRequest(items=(_item(category="bottoms"),)), context)
    assert bottoms.information["user_model"]["effective_fit"]["effective_fit"] == "relaxed"
    assert bottoms.information["user_model"]["effective_fit"]["source"] == "category_specific"

    tops = _evaluate(garment.GarmentRequest(items=(_item(category="tops"),)), context)
    assert tops.information["user_model"]["effective_fit"]["effective_fit"] == "slim"
    assert tops.information["user_model"]["effective_fit"]["source"] == "general"


def test_multi_item_outfit_applies_each_category_preference():
    context = garment.GarmentUserContext(
        preferred_fits_by_category={"bottoms": "relaxed", "tops": "fitted"},
    )
    result = _evaluate(garment.GarmentRequest(items=(
        _item(category="bottoms"), _item(item_id="item-2", category="tops", subcategory="shirt"),
    )), context)
    entries = result.information["user_model"]["effective_fit"]["items"]
    assert [(entry["category"], entry["effective_fit"]) for entry in entries] == [
        ("bottoms", "relaxed"), ("tops", "fitted"),
    ]
    assert result.dimensions["preferences"].status == "supported"


def test_stored_silhouette_preference_is_consumed_without_fit_inference():
    context = garment.GarmentUserContext(preferred_silhouettes=("wide",))
    result = _evaluate(garment.GarmentRequest(items=(_item(silhouette="wide"),)), context)
    assert any(
        "matches stored silhouette preferences" in finding.statement
        for finding in result.dimensions["preferences"].findings
    )
    assert result.dimensions["silhouette"].status == "conditional"


def test_temporary_fit_conflict_wins_for_one_evaluation_and_is_not_persisted():
    context = garment.GarmentUserContext(preferred_fits_by_category={"bottoms": "slim"})
    result = _evaluate(garment.GarmentRequest(
        items=(_item(),), temporary_preferred_fit="relaxed",
    ), context)
    assert result.dimensions["fit"].status == "conflict"
    assert result.status == "conflict"
    assert result.information["user_model"]["effective_fit"]["effective_fit"] == "relaxed"
    assert result.learning["persisted"] is False
    assert context.preferred_fits_by_category == {"bottoms": "slim"}


def test_size_label_alone_does_not_establish_physical_fit():
    result = _evaluate(garment.GarmentRequest(
        items=(_item(size_label="M"),), physical_fit_requested=True,
    ))
    assert result.dimensions["size_fit"].status == "needs_information"
    assert any("not a measurement" in f.statement for f in result.dimensions["size_fit"].findings)


def test_confirmed_measurement_is_preferred_over_unconfirmed_duplicate():
    context = garment.GarmentUserContext(measurements=(
        _measurement("waist", 90, kind="body", confirmed=False),
        _measurement("waist", 80, kind="body", confirmed=True),
    ))
    result = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(_measurement("waist", 95),)),),
        physical_fit_requested=True,
    ), context)
    statement = " ".join(f.statement for f in result.dimensions["size_fit"].findings)
    assert "15.0 cm" in statement
    assert " 5.0 cm" not in statement


def test_compatible_circumference_is_descriptive_only():
    context = garment.GarmentUserContext(measurements=(
        _measurement("waist", 80, kind="body", confirmed=True),
    ))
    result = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(_measurement("waist", 92),)),),
        physical_fit_requested=True,
    ), context)
    assert result.dimensions["size_fit"].status in {"conditional", "evidence_insufficient"}
    statement = " ".join(f.statement for f in result.dimensions["size_fit"].findings)
    assert "12.0 cm" in statement
    assert "not proof of suitable fit" in statement


def test_compatible_length_measurements_are_descriptive_only():
    context = garment.GarmentUserContext(measurements=(
        _measurement("inseam", 80, kind="body", definition="length", confirmed=True),
    ))
    result = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(
            _measurement("inseam", 82, definition="length"),
        )),),
        physical_fit_requested=True,
    ), context)
    statement = " ".join(f.statement for f in result.dimensions["size_fit"].findings)
    assert "2.0 cm" in statement
    assert "not proof of suitable fit" in statement


def test_flat_width_and_body_circumference_are_not_compared():
    context = garment.GarmentUserContext(measurements=(
        _measurement("waist", 80, kind="body", confirmed=True),
    ))
    result = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(_measurement("waist", 46, definition="flat_width"),)),),
        physical_fit_requested=True,
    ), context)
    assert result.dimensions["size_fit"].status == "evidence_insufficient"
    assert any("incompatible" in f.statement for f in result.dimensions["size_fit"].findings)


def test_missing_garment_or_body_measurements_are_reported_not_invented():
    context = garment.GarmentUserContext(measurements=(
        _measurement("waist", 80, kind="body", confirmed=True),
    ))
    no_garment = _evaluate(garment.GarmentRequest(
        items=(_item(),), physical_fit_requested=True,
    ), context)
    assert "garment_measurements" in no_garment.information["missing"]
    assert no_garment.dimensions["size_fit"].status == "needs_information"

    no_body = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(_measurement("waist", 90),)),),
        physical_fit_requested=True,
    ))
    assert "body_measurements" in no_body.information["missing"]


def test_unknown_stretch_brand_chart_and_virtual_tryon_are_not_fit_proof():
    result = _evaluate(garment.GarmentRequest(
        items=(_item(),), physical_fit_requested=True,
    ))
    assert any("Stretch is unknown" in f.statement for f in result.dimensions["size_fit"].findings)

    chart = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(
            _measurement("waist", 90, source="brand_body_chart"),
        )),),
        physical_fit_requested=True,
    ), garment.GarmentUserContext(measurements=(
        _measurement("waist", 80, kind="body", confirmed=True),
    )))
    assert chart.dimensions["size_fit"].status == "needs_information"
    assert any(
        "brand body-size chart" in f.statement
        for f in chart.dimensions["size_fit"].findings
    )

    tryon = _evaluate(garment.GarmentRequest(
        items=(_item(),), physical_fit_requested=True, virtual_tryon=True,
    ))
    assert tryon.dimensions["size_fit"].status == "evidence_insufficient"
    assert tryon.status != "knowledge_unavailable"
    assert any("Virtual try-on" in f.statement for f in tryon.dimensions["size_fit"].findings)


def test_cotton_and_denim_do_not_become_fiber_stretch_or_comfort_claims():
    result = _evaluate(garment.GarmentRequest(
        items=(_item(material="cotton", stretch=None, properties={}),),
        movement_required=True,
    ))
    assert result.dimensions["comfort"].status == "needs_information"
    assert any("fiber identity alone" in f.statement for f in result.dimensions["comfort"].findings)
    assert all("silk" not in f.statement.casefold() for f in result.dimensions["comfort"].findings)

    denim = _evaluate(garment.GarmentRequest(items=(_item(material="denim"),)))
    assert "denim" not in denim.resolved_items[0]["material"]["canonical_ids"]
    assert denim.dimensions["materials"].status == "needs_information"


def test_physical_visual_and_practical_dimensions_stay_separate():
    context = garment.GarmentUserContext(measurements=(
        _measurement("waist", 80, kind="body", confirmed=True),
    ))
    result = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(_measurement("waist", 92),)),),
        physical_fit_requested=True, desired_effect="structured",
    ), context)
    assert result.dimensions["visual_effects"].status == "conditional"
    assert result.physical_fit["status"] in {
        "conditional", "withheld", "evidence_insufficient", "needs_information",
    }
    assert result.visual["status"] == "conditional"
    assert result.practical["status"] == "conditional"


def test_owned_only_and_zero_budget_filter_product_alternatives():
    target = _item()
    owned = _item(item_id="owned-1", name="Owned trousers", owned=True, available=True)
    product = _item(item_id="product-1", name="Product trousers", price=20.0, currency="USD")
    context = garment.GarmentUserContext(wardrobe=(owned,))

    owned_only = _evaluate(garment.GarmentRequest(
        items=(target,), wants_alternatives=True, owned_only=True,
        candidate_items=(product,),
    ), context)
    assert all(item.kind != "product" for item in owned_only.alternatives)
    assert any(item.alternative_item_id == "owned-1" for item in owned_only.alternatives)

    no_purchase = _evaluate(garment.GarmentRequest(
        items=(target,), wants_alternatives=True, no_purchase=True,
        candidate_items=(product,),
    ), garment.GarmentUserContext(max_budget=0))
    assert all(item.kind != "product" for item in no_purchase.alternatives)
    assert no_purchase.dimensions["alternatives"].status in {"conditional", "no_alternative"}


def test_alternative_reports_preserves_limits_and_unknown_fit():
    result = _evaluate(garment.GarmentRequest(
        items=(_item(fit="slim"),), wants_alternatives=True,
        preserve=("category",), desired_changes=("more room",),
    ))
    assert result.dimensions["alternatives"].status == "conditional"
    assert result.alternatives
    for alternative in result.alternatives:
        assert alternative.physical_fit_unknown is True
        assert alternative.limitations
        assert alternative.evidence_required
        assert "category" in alternative.preserves


def test_alternative_requirement_assessment_keeps_unknowns_and_conflicts():
    target = _item(fit="slim")
    candidate = _item(
        item_id="owned-2", name="Relaxed trousers", fit="relaxed",
        owned=True, available=True,
    )
    result = _evaluate(garment.GarmentRequest(
        items=(target,),
        wants_alternatives=True,
        temporary_preferred_fit="slim",
        movement_required=True,
        desired_effect="look taller",
    ), garment.GarmentUserContext(wardrobe=(candidate,)))
    alternative = next(
        item for item in result.alternatives
        if item.alternative_item_id == "owned-2"
    )
    assessment = {
        entry["requirement"]: entry["status"]
        for entry in alternative.requirement_assessment
    }
    assert assessment["fit_direction"] == "conflict"
    assert assessment["movement"] == "insufficient"
    assert assessment["visual_effect"] == "insufficient"
    assert alternative.physical_fit_unknown is True
    assert any("differs from requested" in line for line in alternative.limitations)


def test_uninterpreted_owner_boundaries_are_context_not_hard_rules():
    context = garment.GarmentUserContext.from_owner({
        "preferences": {
            "appearanceBoundaries": "No sleeveless at work",
            "practicalRestrictions": "Avoid loose cuffs near machinery",
        },
    })
    assert context.appearance_boundaries == "No sleeveless at work"
    assert context.practical_restrictions == "Avoid loose cuffs near machinery"
    result = _evaluate(garment.GarmentRequest(items=(_item(),)), context)
    user_model = result.information["user_model"]
    assert user_model["appearance_boundaries"]["state"] == "provided_uninterpreted"
    assert user_model["practical_restrictions"]["state"] == "provided_uninterpreted"
    statements = " ".join(
        finding.statement for finding in result.dimensions["context"].findings
    )
    assert "not converted into deterministic hard restrictions" in statements
    assert "No sleeveless at work" not in str(result.to_dict())


def test_feedback_learning_is_temporary_and_item_specific():
    result = _evaluate(garment.GarmentRequest(items=(_item(),), feedback="waist felt tight"))
    assert result.dimensions["learning"].status == "conditional"
    assert any("item-specific" in f.statement for f in result.dimensions["learning"].findings)
    assert result.learning["durable_updates"] == 0


def test_owner_context_consumes_stored_context_without_reenforcing_it():
    profile = {
        "preferences": {
            "preferred_fits": ["slim"],
            "preferred_fits_by_category": {"bottoms": "relaxed"},
            "clothing_sizes": [
                {"category": "bottoms", "sizeSystem": "alpha", "sizeLabel": "M", "brand": "Example"},
            ],
        },
        "style_profile": {
            "waist_circumference_cm": 80,
            "height_cm": 180,
            "body_shape": "rectangle",
        },
    }
    context = garment.GarmentUserContext.from_owner(profile)
    assert context.source == "returning_owner"
    assert context.preferred_fits_by_category == {"bottoms": "relaxed"}
    assert context.measurements[0].point == "waist"
    assert context.measurements[0].confirmed is True
    result = _evaluate(garment.GarmentRequest(
        items=(_item(measurements=(_measurement("waist", 92),)),),
        physical_fit_requested=True,
    ), context)
    assert result.information["user_model"]["clothing_sizes"]["state"] == "contextual_label_only"
    assert result.information["user_model"]["body_shape"]["state"] == "projected_not_used_for_fit"
    assert result.dimensions["preferences"].status == "supported"


def test_k9_color_integration_stays_color_only():
    result = _evaluate(garment.GarmentRequest(items=(
        _item(color="navy"), _item(item_id="item-2", category="tops", subcategory="shirt", color="white"),
    )))
    assert result.color["status"] != "not_assessed"
    assert result.color["findings"]
    assert "does not establish physical fit" in result.color["findings"][0]["statement"]
    assert "score" not in result.to_dict()


def test_questions_are_capped_at_three():
    result = _evaluate(garment.GarmentRequest(
        wants_alternatives=True, physical_fit_requested=True,
    ), garment.GarmentUserContext(
        wardrobe=(_item(item_id="owned-1", owned=True),),
    ))
    assert len(result.questions) <= 3


def test_missing_required_claims_withhold_dependent_conclusions():
    index = garment.default_index()
    gate = garment.GarmentKnowledgeGate(
        index=index,
        unavailable_doc_ids=frozenset({garment.SUBJECT_RULES["size_fit"]}),
    )
    result = _evaluate(garment.GarmentRequest(
        items=(_item(),), physical_fit_requested=True,
    ), gate=gate)
    assert result.dimensions["size_fit"].status == "withheld"
    assert result.status == "knowledge_unavailable"


def test_one_missing_claim_withholds_the_dependent_subject():
    index = garment.default_index()
    rule_id = garment.SUBJECT_RULES["fit"]
    rule = index["by_id"][rule_id]
    claim_id = rule["claims"][0]["claim_id"]
    gate = garment.GarmentKnowledgeGate(
        index=index,
        unavailable_claim_ids=frozenset({(rule_id, claim_id)}),
    )
    result = _evaluate(garment.GarmentRequest(items=(_item(),)), gate=gate)
    assert result.dimensions["fit"].status == "withheld"
    assert result.status == "knowledge_unavailable"


def test_interaction_answers_and_corrections_re_evaluate_without_writes():
    context = garment.GarmentUserContext(
        wardrobe=(_item(item_id="owned-2", owned=True),),
    )
    interaction = garment.GarmentInteraction.create(
        garment.GarmentRequest(
            items=(_item(fit="regular"),), wants_alternatives=True,
        ),
        context,
    )
    assert any(q.question_id == "alternatives_scope" for q in interaction.evaluation.questions)
    answered = interaction.answer("alternatives_scope", "owned_only")
    assert answered.request.owned_only is True
    assert answered.evaluation.learning["temporary_answers_applied"] is True

    corrected = answered.correct_item("item-1", fit="relaxed")
    assert corrected.evaluation.resolved_items[0]["fit"]["canonical_ids"] == ("relaxed-fit",)
    assert corrected.evaluation.learning["persisted"] is False
    assert context.preferred_fits == ()
