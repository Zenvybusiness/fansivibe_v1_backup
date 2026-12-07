from __future__ import annotations

import pytest

from app.data.ffo import corpus
from app.data.ffo import occasion_practical_access as k13_access


@pytest.fixture(scope="module")
def docs() -> list[dict]:
    return corpus.load_documents()


@pytest.fixture(scope="module")
def index(docs: list[dict]) -> dict:
    return corpus.build_index(docs)


def test_corpus_integrity_and_published_digest_preserved(docs: list[dict], index: dict) -> None:
    errors = [err for doc in docs for err in corpus.validate_document(doc)]
    assert errors == []

    published_docs = [d for d in docs if d["status"] == "published"]
    reviewed_docs = [d for d in docs if d["status"] == "reviewed"]
    assert len(published_docs) == 66
    assert len(reviewed_docs) == 9
    assert (
        corpus.content_digest(published_docs)
        == "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )

    k13_docs = [
        d
        for d in docs
        if d["doc_id"].startswith(("term-occasion-", "term-climate-", "rel-k13-", "rule-k13-"))
    ]
    assert len(k13_docs) == 52
    for doc in k13_docs:
        assert doc["status"] == "draft", doc["doc_id"]
        assert doc["provenance"]["source_type"] == "INFERRED", doc["doc_id"]
        assert doc["provenance"]["confidence"] is None, doc["doc_id"]
        assert corpus.is_customer_evidence(doc, index) is False, doc["doc_id"]


def test_all_16_subjects_have_structured_coverage_and_valid_refs(index: dict) -> None:
    coverage = k13_access.subject_coverage(index)
    assert len(coverage) == 16
    assert tuple(coverage.keys()) == k13_access.K13_SUBJECTS
    for subject, info in coverage.items():
        assert info["present"] is True, subject
        assert info["status"] == "draft", subject
        assert info["customer_eligible"] is False, subject
        assert info["claim_count"] >= 1, subject
        claims = k13_access.subject_claims(index, subject)
        assert len(claims) == info["claim_count"]
        for ref in claims:
            assert ref["customer_eligible"] is False
            assert ref["claim"]["support"] == "limited"
        ev_refs = k13_access.evidence_refs(index, subject)
        assert len(ev_refs) >= 1
        for ev in ev_refs:
            if ev["kind"] == "local":
                assert ev["doc_id"] in index["by_id"], ev["doc_id"]


def test_occasion_taxonomy_distinctions_and_operational_mappings(index: dict) -> None:
    interview = k13_access.resolve_occasion(index, "interview")
    office = k13_access.resolve_occasion(index, "office")
    assert interview["resolution"] == "exact"
    assert office["resolution"] == "exact"
    assert interview["canonical_id"] == "interview"
    assert office["canonical_id"] == "office"
    assert interview["canonical_id"] != office["canonical_id"]

    wedding = k13_access.resolve_occasion(index, "wedding")
    formal_event = k13_access.resolve_occasion(index, "formal-social-event")
    assert wedding["canonical_id"] == "wedding"
    assert formal_event["canonical_id"] == "formal-social-event"

    dinner = k13_access.resolve_occasion(index, "dinner")
    date = k13_access.resolve_occasion(index, "date")
    assert dinner["canonical_id"] == "dinner"
    assert date["canonical_id"] == "date"

    # Ambiguous labels must not silently collapse to a single canonical occasion
    assert k13_access.resolve_occasion(index, "formal")["resolution"] == "ambiguous"
    assert k13_access.resolve_occasion(index, "casual")["resolution"] == "ambiguous"
    assert k13_access.resolve_occasion(index, "evening")["resolution"] == "ambiguous"
    assert k13_access.resolve_occasion(index, "nonexistent-occasion-xyz")["resolution"] == "unknown"

    # Operational mappings preserve canonical meaning & mapping kind
    ai_interview = k13_access.resolve_operational_occasion(index, "ai_stylist_intent", "interview")
    assert ai_interview["canonical_id"] == "interview"
    assert ai_interview["legacy_code"] == "office"
    assert ai_interview["mapping_kind"] == "exact_equivalence"

    ko_formal = k13_access.resolve_operational_occasion(index, "KNOWLEDGE_OCCASIONS", "formal")
    assert ko_formal["mapping_kind"] == "ambiguous_mapping"

    m8_other = k13_access.resolve_operational_occasion(index, "M8_event_types", "other")
    assert m8_other["mapping_kind"] == "unsupported_mapping"

    dpa_business = k13_access.resolve_operational_occasion(index, "DailyPlanningActions", "business")
    assert dpa_business["canonical_id"] == "office"
    assert dpa_business["mapping_kind"] == "broader_operational_approximation"

    disc_evening = k13_access.resolve_operational_occasion(index, "discovery_filters", "evening")
    assert disc_evening["mapping_kind"] == "ambiguous_mapping"

    ls_modest = k13_access.resolve_operational_occasion(index, "lifestyle_dress_requirements", "modest_coverage")
    assert ls_modest["dress_code_id"] == "modest_coverage"
    assert ls_modest["mapping_kind"] == "exact_equivalence"


def test_dress_codes_precedence_and_formality_distinctions(index: dict) -> None:
    dc_reqs = k13_access.dress_code_requirements(index, "business_formal")
    assert dc_reqs["resolved_dress_code"] is not None
    assert dc_reqs["resolved_dress_code"].dress_code_id == "business_formal"
    assert "business_professional" in dc_reqs["available_dress_codes"]
    assert "business_formal" in dc_reqs["available_dress_codes"]
    assert "precedence_hierarchy" not in dc_reqs
    policy = dc_reqs["precedence_policy"]
    assert policy["situational_ordering"] == "no_universal_ordering_evaluate_together"
    assert set(policy["explicit_situational_requirements"]) == {
        "explicit_host_requirement",
        "explicit_employer_requirement",
        "explicit_venue_requirement",
    }
    assert policy["explicit_personal_boundaries"] == "independent_hard_requirements_never_silently_overridden"
    assert policy["safety_and_protective_requirements"] == "never_silently_relaxed"
    assert policy["unknown_information"] == "remains_unknown_not_lower_priority_requirement"

    ppe = k13_access.resolve_dress_code(index, "ppe")
    assert ppe is not None
    assert ppe.dress_code_id == "protective_clothing_required"
    assert any("must not certify" in lim.lower() for lim in ppe.limitations)

    formality = k13_access.formality_characteristics(index)
    assert "garment_construction" in formality["contributing_characteristics"]
    assert "shirt" in formality["category_non_determinism"]
    assert "polished_is_not_formal" in formality["semantic_distinctions"]
    assert "minimalist_is_not_office" in formality["semantic_distinctions"]
    assert "relaxed_is_not_casual_occasion" in formality["semantic_distinctions"]


def test_environmental_and_practical_knowledge_contracts(index: dict) -> None:
    climates = k13_access.climate_conditions(index)
    assert len(climates) == 6
    env = k13_access.environmental_requirements(index)
    assert "weather_observation" in env["concept_distinctions"]
    assert "climate" in env["concept_distinctions"]
    assert "season" in env["concept_distinctions"]
    assert "indoor_environment" in env["concept_distinctions"]
    assert any("unknown weather must remain unknown" in str(v).lower() for v in env["weather_information_boundary"].values())
    assert any("waterproof" in g.lower() for g in env["non_inference_guards"])

    lifestyle = k13_access.lifestyle_requirements(index)
    assert {"dailyRoutine", "workEnvironment", "regularActivities", "comfortRequirements", "dressRequirements", "lifestyleNote"} <= set(lifestyle["user_model_fields"])

    func = k13_access.functional_requirements(index)
    assert {"visual_suitability", "physical_fit", "movement_suitability", "customer_reported_comfort"} <= set(func["suitability_distinctions"])

    tm = k13_access.time_and_maintenance_requirements(index)
    assert set(tm["user_model_fields"]) == {"dailyStylingMinutes", "weeklyMaintenanceMinutes", "maintenancePreference"}
    assert "current_occasion_preparation_time" in tm["distinct_concepts"]
    assert "weekly_maintenance_tolerance" in tm["distinct_concepts"]

    res = k13_access.resource_requirements(index)
    assert "explicit_zero_budget" in res["budget_state_distinctions"]
    assert "missing_budget" in res["budget_state_distinctions"]
    assert "explicit_no_purchase" in res["budget_state_distinctions"]
    assert any("inr" in r.lower() for r in res["currency_rules"])
    assert "verified_owned" in res["ownership_states"]
    assert "in_laundry" in res["availability_reasons"]

    travel = k13_access.multi_context_requirements(index)
    assert "multiple_planned_occasions" in travel["multi_context_dimensions"]
    assert any("packing optimizer" in b.lower() for b in travel["boundaries"])

    conflicts = k13_access.practical_conflict_types(index)
    assert len(conflicts["conflict_categories"]) == 10
    assert "hard_requirement" in conflicts["requirement_levels"]

    evidence = k13_access.contextual_evidence_rules(index)
    assert "calendar_event" in evidence["information_sources"]
    assert "confirmed_persistent_lifestyle" in evidence["information_sources"]
    assert any("creating an event" in inv.lower() for inv in evidence["non_mutation_invariants"])


def test_k13_relationships_and_cultural_review_flag(index: dict) -> None:
    rels = k13_access.occasion_relationships(index)
    assert len(rels) == 8
    interview_office = [r for r in rels if r["doc_id"] == "rel-k13-interview-associated-with-office"]
    assert len(interview_office) == 1
    assert interview_office[0]["rel_type"] == "ASSOCIATED_WITH"
    assert "exact_equivalence" in interview_office[0]["payload"]["not_implied"]

    fest = [r for r in rels if r["doc_id"] == "rel-k13-indian-fashion-common-in-festival"]
    assert len(fest) == 1
    assert fest[0]["requires_review"] is True
