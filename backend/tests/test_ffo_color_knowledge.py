"""Focused tests for the K9.1 color knowledge foundation."""

from __future__ import annotations

from app.data.ffo import color_access, corpus


def _index() -> dict:
    return corpus.build_index(corpus.load_documents())


def test_all_operational_color_codes_have_canonical_coverage():
    index = _index()
    for code in color_access.OPERATIONAL_COLOR_CODES:
        identity = color_access.color_identity(index, code)
        assert identity is not None, code
        assert identity["canonical_id"] == code
        assert identity["database_code"] == code
        assert identity["database_valid"] is True
        assert color_access.resolve_color(index, code)["resolution"] == "exact"


def test_emerald_remains_distinct_from_olive():
    index = _index()
    emerald = color_access.color_identity(index, "emerald")
    olive = color_access.color_identity(index, "olive")
    assert emerald is not None and olive is not None
    assert emerald["semantic_family"] == "green"
    assert olive["semantic_family"] == "green"
    assert emerald["database_valid"] is False
    assert emerald["database_code"] is None
    assert olive["database_valid"] is True
    assert color_access.resolve_color(index, "emerald")["canonical_ids"] == ("emerald",)
    assert color_access.resolve_color(index, "olive")["canonical_ids"] == ("olive",)


def test_existing_aliases_and_new_exact_aliases_resolve():
    index = _index()
    wine = color_access.resolve_color(index, "wine")
    assert wine["canonical_ids"] == ("burgundy",)
    assert wine["resolution"] == "alias"
    assert color_access.resolve_color(index, "gray")["canonical_ids"] == ("grey",)


def test_unknown_color_is_not_silently_mapped():
    index = _index()
    result = color_access.resolve_color(index, "chartreuse")
    assert result["resolution"] == "unknown"
    assert result["identity"] is None
    assert result["canonical_ids"] == ()


def test_no_duplicate_color_canonical_identities():
    index = _index()
    canonicals = [
        doc["canonical_id"]
        for doc in index["by_id"].values()
        if doc["doc_type"] == "term" and doc.get("entity_kind") == "color"
    ]
    assert len(canonicals) == len(set(canonicals))
    assert set(color_access.OPERATIONAL_COLOR_CODES) <= set(canonicals)


def test_new_color_knowledge_is_draft_and_inspectable_but_not_customer_eligible():
    index = _index()
    new_ids = {
        "term-black", "term-white", "term-grey", "term-khaki", "term-cream",
        "term-light-blue", "term-blush", "term-tan", "term-silver", "term-gold",
        "term-indigo", "term-stone", "alias-gray",
        "rule-color-identity-and-fundamentals", "rule-color-palette-vocabulary",
    }
    for doc_id in new_ids:
        doc = index["by_id"][doc_id]
        assert doc["status"] == "draft", doc_id
        assert not corpus.is_customer_evidence(doc, index), doc_id

    assert color_access.color_identity(index, "navy")["customer_eligible"] is True
    assert color_access.color_identity(index, "black")["customer_eligible"] is False
    customer = corpus.customer_canonical_index(index)
    assert ("term", "black") not in customer["by_canonical"]
    assert ("term", "navy") in customer["by_canonical"]
    assert "gray" not in customer["aliases"]
    assert customer["aliases"]["wine"] == "burgundy"


def test_existing_published_color_terms_are_unchanged():
    index = _index()
    expected = {
        "beige": {"name": "beige", "relationships": ["NEUTRAL", "EARTH_TONE"], "semantic_family": "neutral"},
        "burgundy": {"name": "burgundy", "semantic_family": "red", "temperature": "warm"},
        "charcoal": {"name": "charcoal", "relationships": ["NEUTRAL"], "semantic_family": "grey"},
        "emerald": {"name": "emerald", "semantic_family": "green", "temperature": "cool"},
        "navy": {"name": "navy", "relationships": ["NEUTRAL"], "semantic_family": "blue"},
        "olive": {"name": "olive", "semantic_family": "green", "temperature": "warm"},
    }
    for canonical_id, payload in expected.items():
        term = index["by_canonical"][("term", canonical_id)]
        assert term["status"] == "published"
        assert term["payload"] == payload


def test_relationships_resolve_and_support_neutral_anchor_semantics():
    index = _index()
    relationships = [
        doc for doc in index["by_id"].values()
        if doc["doc_type"] == "relationship" and doc.get("entity_kind") == "color"
    ]
    for doc in relationships:
        assert ("term", doc["subject"]) in index["by_canonical"], doc["doc_id"]
        assert ("term", doc["object"]) in index["by_canonical"], doc["doc_id"]

    navy = color_access.color_identity(index, "navy")
    assert any(
        item["related_id"] == "beige" and item["rel_type"] == "PAIRS_WITH"
        for item in navy["related"]
    )
    assert any(item["canonical_id"] == "indigo" for item in color_access.color_alternatives(index, "navy"))
    assert color_access.color_identity(index, "beige")["database_valid"] is True


def test_palette_vocabulary_and_neutral_anchor_are_explicit():
    index = _index()
    palettes = color_access.palette_concepts(index)
    assert set(palettes["palettes"]) == {
        "monochrome", "warm", "cool", "earth_tones", "pastel",
        "high_contrast", "neutral_anchor",
    }
    assert "earth tones" in palettes["request_values"]
    anchor = palettes["palettes"]["neutral_anchor"]
    assert anchor["claim_reference"]["issue"] is None
    assert anchor["claim_reference"]["reference"]["doc_id"] == color_access.PALETTE_RULE_ID
    assert anchor["customer_eligible"] is False


def test_color_claims_resolve_with_revisions_evidence_and_limits():
    index = _index()
    claims = color_access.color_claims(index)
    assert len(claims) >= 40
    for item in claims:
        assert item["issue"] is None
        reference = item["reference"]
        assert reference["revision"] == 1
        assert reference["customer_eligible"] is False
        claim = item["claim"]
        assert claim["support"] in ("limited", "supported", "unknown")
        assert claim.get("limitations")
        assert claim.get("uncertainty")
        assert claim.get("applicability", {}).get("conditions")
        assert item["evidence"]
        assert all(
            ref["resolved"] for ref in item["evidence"] if ref["kind"] == "local"
        )

    ref = claims[0]["reference"]
    assert color_access.claim_reference(
        index, ref["doc_id"], ref["claim_id"], revision=99,
    )["issue"] == "revision_mismatch"
