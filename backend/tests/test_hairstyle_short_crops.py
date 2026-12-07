from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.application.hairstyle_pilot import RequestContext, evaluate_hairstyles
from app.data.ffo import corpus
from app.infrastructure.external.knowledge import CatalogKnowledgeSource


def evaluate(goal, *, request=RequestContext(), appearance=None, observations=None, knowledge=None):
    preferences = {
        "daily_styling_minutes": 0,
        "structured_goals": [{"category": "hair", "status": "planned", "desiredOutcome": goal}],
    }
    result = evaluate_hairstyles(
        appearance or {}, preferences, request=request, observations=observations, knowledge=knowledge,
        include_short_crops=True,
    )
    return result, {row["canonical_id"]: row for row in result["evaluations"]}


def test_batch_has_independent_terms_named_variations_and_draft_pins():
    docs = corpus.load_documents()
    index = corpus.build_index(docs)
    catalog = [p for p in CatalogKnowledgeSource().retrieve_internal_hairstyle_profiles() if p.get("catalog_batch")]
    assert len(catalog) == 15
    assert sum(p["catalog_classification"] == "named_variation" for p in catalog) == 8
    assert sum(p["catalog_classification"] == "independent" for p in catalog) == 6
    assert sum(p["catalog_classification"] == "supporting_family" for p in catalog) == 1
    for p in catalog:
        term = index["by_id"][p["doc_id"]]
        assert term["status"] == "draft" and not corpus.is_customer_evidence(term, index)
        assert any(c["essential"] and c["revision"] == 1 and c["claim"]["evidence"] for c in p["claims"])
    french = index["by_canonical"]["term", "hair-french-crop"]
    assert french["version"] == 1 and "catalog_batch" not in french["payload"]


def test_stale_parent_is_rejected():
    docs = corpus.load_documents()
    variation = next(d for d in docs if d.get("canonical_id") == "hair-ivy-league")
    changed = deepcopy(variation)
    changed["payload"]["variant_of"]["revision"] += 1
    with pytest.raises(corpus.CorpusError, match="stale named-variation parent"):
        corpus.build_index([changed if d is variation else d for d in docs])


def test_length_and_high_side_boundaries_are_explicit_conflicts():
    result, rows = evaluate("very short all over", request=RequestContext(
        excluded_features=("very short all over", "very short sides"),
    ))
    for identity in ("hair-induction-cut", "hair-high-and-tight"):
        row = rows[identity]
        assert row["decision_status"] == "known_conflict"
        assert row["dimensions"]["transformation"]["status"] == "known_conflict"
        assert not any(identity in q["canonical_ids"] for q in result["follow_up_questions"])
        assert row["missing_information"]


def test_span_of_short_top_checks_and_conditional_ivy_option():
    result, rows = evaluate("retained front")
    assert {"crew_front_length_retained", "ivy_top_reaches_part"} <= {q["id"] for q in result["follow_up_questions"]}
    crew = rows["hair-crew-cut"]
    assert crew["dimensions"]["physical_feasibility"]["status"] == "insufficient_information"
    assert crew["alternatives"][0]["status"] == "conditional"
    assert any("chosen part" in reason for reason in crew["alternatives"][0]["unresolved_requirements"])
    _, blocked = evaluate("retained front", request=RequestContext(excluded_features=("partable top",)))
    assert not blocked["hair-crew-cut"]["alternatives"]
    _, flat = evaluate("flat top plane")
    assert "flat_top_holds_plane" in flat["hair-flat-top"]["missing_information"]


def test_crop_checks_are_shared_only_where_conditions_match():
    result, rows = evaluate("Forehead coverage", appearance={"hair_type": "curly"}, observations={
        "hairType": {"value": "straight", "status": "estimated", "source": "run"},
    })
    check = next(q for q in result["follow_up_questions"] if q["id"] == "dry_fringe_reaches_target")
    assert set(check["canonical_ids"]) == {"hair-french-crop", "hair-caesar", "hair-textured-crop"}
    assert any(q["id"] == "dry_curly_fringe_reaches_target" for q in result["follow_up_questions"])
    assert len(result["follow_up_questions"]) <= 3
    for id in (*check["canonical_ids"], "hair-forward-curly-crop"):
        row = rows[id]
        assert row["dimensions"]["goal_alignment"]["status"] == "aligned"
        assert row["dimensions"]["physical_feasibility"]["status"] == "insufficient_information"
        assert row["dimensions"]["practical_suitability"]["status"] == "uncertain_effort"
        assert row["used_inputs"]["daily_styling_minutes"] == 0
        assert row["used_inputs"]["appearance_context"]["hairType"]["conflict"]["value"] == "straight"
        assert not row["customer_eligible"] and not row["training_eligible"]
        assert not row["visual_references"]


def test_missing_construction_claim_blocks_new_interpretation():
    profiles = CatalogKnowledgeSource().retrieve_internal_hairstyle_profiles()
    flat = next(p for p in profiles if p["canonical_id"] == "hair-flat-top")
    flat["claims"] = [pin for pin in flat["claims"] if not pin["essential"]]
    _, rows = evaluate("flat top plane", knowledge=SimpleNamespace(retrieve_internal_hairstyle_profiles=lambda: profiles))
    assert rows["hair-flat-top"]["decision_status"] == "knowledge_unavailable"
