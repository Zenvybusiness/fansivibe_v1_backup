"""Focused tests for the K10.1 garment and fit knowledge foundation."""

from __future__ import annotations

from app.data.ffo import corpus, garment_access


def _index() -> dict:
    return corpus.build_index(corpus.load_documents())


def _new_docs(index: dict) -> list[dict]:
    return [
        doc for doc in index["by_id"].values()
        if doc.get("provenance", {}).get("source")
        == "K10.1 essential garment and fit knowledge synthesis; see claims"
    ]


def test_all_k10_subjects_have_exact_rule_coverage():
    index = _index()
    assert garment_access.K10_SUBJECTS == tuple(garment_access.SUBJECT_RULES)
    assert len(garment_access.K10_SUBJECTS) == 14
    coverage = garment_access.subject_coverage(index)
    assert tuple(coverage) == garment_access.K10_SUBJECTS
    for subject, entry in coverage.items():
        assert entry["present"] is True, subject
        assert entry["status"] == "draft", subject
        assert entry["customer_eligible"] is False, subject
        assert entry["claim_count"] >= 2, subject
        for item in entry["claims"]:
            assert item["issue"] is None, subject
            assert item["reference"]["revision"] == 1, subject
            assert item["reference"]["customer_eligible"] is False, subject
            assert item["claim"]["support"] == "limited", subject
            assert item["claim"].get("limitations"), subject
            assert item["claim"].get("uncertainty"), subject
            assert item["claim"].get("applicability", {}).get("conditions"), subject
            assert item["evidence"], subject
            assert all(
                ref["resolved"]
                for ref in item["evidence"]
                if ref["kind"] == "local"
            ), subject


def test_new_knowledge_is_draft_and_customer_ineligible():
    index = _index()
    new_docs = _new_docs(index)
    assert len(new_docs) == 88
    assert {doc["doc_type"] for doc in new_docs} == {"term", "relationship", "rule"}
    assert all(doc["status"] == "draft" for doc in new_docs)
    assert all(
        doc["provenance"]["source_type"] == "INFERRED"
        and doc["provenance"]["confidence"] is None
        for doc in new_docs
    )
    assert all(not corpus.is_customer_evidence(doc, index) for doc in new_docs)

    customer = corpus.customer_canonical_index(index)
    for doc in new_docs:
        if doc["doc_type"] == "term":
            assert ("term", doc["canonical_id"]) not in customer["by_canonical"]
    assert index["by_canonical"][("term", "slim-fit")]["status"] == "published"
    assert ("term", "slim-fit") in customer["by_canonical"]


def test_construction_schema_and_concepts_are_distinct_from_garments():
    index = _index()
    construction = garment_access.concepts(index, "garment_construction")
    assert len(construction) == 15
    assert {item["payload"]["family"] for item in construction} == {
        "sleeve", "shoulder", "panel", "shaping", "cut", "rise", "closure", "hem",
    }
    for item in construction:
        assert item["status"] == "draft"
        assert item["payload"]["definition"]
        assert item["payload"]["applies_to"]
        assert item["payload"]["limitations"]

    assert garment_access.resolve_garment_concept(
        index, "drop shoulder",
    )["canonical_ids"] == ("drop-shoulder",)
    assert garment_access.resolve_garment_concept(
        index, "drop shoulder", entity_kind="garment",
    )["resolution"] == "unknown"
    assert garment_access.resolve_garment_concept(
        index, "shirt", entity_kind="garment",
    )["canonical_ids"] == ("shirt",)


def test_fit_and_silhouette_remain_separate_axes():
    index = _index()
    assert garment_access.resolve_garment_concept(
        index, "slim", entity_kind="fit",
    )["canonical_ids"] == ("slim-fit",)
    assert garment_access.resolve_garment_concept(
        index, "slim", entity_kind="silhouette",
    )["resolution"] == "unknown"
    assert garment_access.resolve_garment_concept(
        index, "wide", entity_kind="silhouette",
    )["canonical_ids"] == ("wide-silhouette",)
    assert garment_access.resolve_garment_concept(
        index, "wide", entity_kind="fit",
    )["resolution"] == "unknown"
    assert garment_access.resolve_garment_concept(
        index, "tailored fit", entity_kind="fit",
    )["canonical_ids"] == ("tailored-fit",)
    assert garment_access.resolve_garment_concept(
        index, "oversized", entity_kind="silhouette",
    )["canonical_ids"] == ("oversized",)
    assert garment_access.resolve_garment_concept(
        index, "oversized fit", entity_kind="fit",
    )["canonical_ids"] == ("oversized-fit",)

    wide = garment_access.concept_identity(index, "wide-silhouette", "silhouette")
    relaxed = garment_access.concept_identity(index, "relaxed-fit", "fit")
    assert wide is not None and relaxed is not None
    assert wide["payload"]["note"]
    assert relaxed["payload"]["physical_fit"] == "roomy with ease"


def test_operational_fit_values_map_without_colliding_with_silhouette():
    index = _index()
    cases = (
        ("profile", "compression", "compression-fit"),
        ("profile", "fitted", "fitted-fit"),
        ("profile", "loose", "loose-fit"),
        ("profile", "oversized", "oversized-fit"),
        ("builder", "tailored", "tailored-fit"),
        ("builder", "slim", "slim-fit"),
    )
    for source, value, canonical_id in cases:
        result = garment_access.resolve_operational_fit(
            index, value, source=source,
        )
        assert result["resolution"] == "operational_fit_value"
        assert result["source"] == source
        assert result["canonical_ids"] == (canonical_id,)
        assert result["identity"]["entity_kind"] == "fit"
    assert garment_access.resolve_operational_fit(
        index, "oversized", source="profile",
    )["identity"]["entity_kind"] != "silhouette"


def test_fiber_textile_and_pattern_identities_are_not_conflated():
    index = _index()
    assert garment_access.concept_identity(index, "denim", "textile") is not None
    assert garment_access.concept_identity(index, "denim", "material") is None
    assert garment_access.concept_identity(index, "cotton", "material") is not None
    assert garment_access.concept_identity(index, "cotton", "textile") is None
    assert garment_access.concept_identity(index, "satin", "textile") is not None
    assert garment_access.concept_identity(index, "silk", "material") is not None
    assert garment_access.concept_identity(index, "stripe", "pattern") is not None
    assert garment_access.concept_identity(index, "stripe", "textile") is None
    assert garment_access.concept_identity(index, "jersey", "textile") is not None
    assert garment_access.concept_identity(index, "jersey", "material") is None


def test_measurement_contract_separates_ownership_and_ease():
    index = _index()
    contract = garment_access.measurement_contract(index)
    assert contract is not None
    assert contract["status"] == "draft"
    assert contract["customer_eligible"] is False
    when = contract["payload"]["when"]
    assert {"shoulder", "waist", "hip", "inseam", "garment length"} <= set(
        when["measurement_points"]
    )
    assert when["ownership"]["body"].startswith("Module 2")
    assert when["ownership"]["garment"].startswith("product and wardrobe")
    assert "same measurement point" in when["ease"]
    assert contract["claims"]
    assert all(item["issue"] is None for item in contract["claims"])


def test_alternatives_expose_conditions_and_tradeoffs():
    index = _index()
    alternatives = [
        doc for doc in _new_docs(index)
        if doc["doc_type"] == "relationship" and doc.get("role") == "alternative"
    ]
    assert len(alternatives) == 5
    for doc in alternatives:
        assert doc["status"] == "draft"
        assert doc["alternative_kind"]
        assert doc["conditions"]["condition"]
        assert doc["limitations"]
        assert ("term", doc["subject"]) in index["by_canonical"]
        assert ("term", doc["object"]) in index["by_canonical"]
        assert doc.get("claims")
        for claim in doc["claims"]:
            assert claim["limitations"]
            assert claim["applicability"]["conditions"]
            assert claim["evidence"]

    slim_alternatives = garment_access.concept_alternatives(index, "slim-fit")
    assert len(slim_alternatives) == 1
    assert slim_alternatives[0]["canonical_id"] == "regular-fit"
    assert slim_alternatives[0]["target"]["status"] == "published"
    assert slim_alternatives[0]["claims"][0]["issue"] is None
    assert slim_alternatives[0]["limitations"]


def test_existing_published_garment_knowledge_is_unchanged():
    index = _index()
    assert index["by_canonical"][("term", "slim-fit")]["payload"] == {
        "name": "slim",
        "physical_fit": "close to body",
    }
    assert index["by_canonical"][("term", "wide_leg_jeans")]["status"] == "published"
    assert index["by_id"]["rule-fitted-wide-balanced"]["status"] == "published"
    assert index["by_id"]["rule-neckline-contrast-below-jaw"]["status"] == "draft"

    assert garment_access.resolve_garment_concept(
        index, "wide_leg_jeans",
    )["canonical_ids"] == ("wide_leg_jeans",)
    assert garment_access.resolve_garment_concept(
        index, "baggy jeans",
    )["canonical_ids"] == ("wide_leg_jeans",)


def test_unknown_concepts_are_not_silently_mapped():
    index = _index()
    result = garment_access.resolve_garment_concept(index, "anti-gravity lapel")
    assert result["resolution"] == "unknown"
    assert result["canonical_ids"] == ()
    assert result["identity"] is None
