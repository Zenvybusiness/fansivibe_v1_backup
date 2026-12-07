from __future__ import annotations

import pytest

from app.data.ffo import aesthetic_access
from app.data.ffo import corpus


@pytest.fixture(scope="module")
def docs() -> list[dict]:
    return corpus.load_documents()


@pytest.fixture(scope="module")
def index(docs: list[dict]) -> dict:
    return corpus.build_index(docs)


def test_all_16_subjects_covered_and_draft_customer_ineligible(index: dict) -> None:
    coverage = aesthetic_access.subject_coverage(index)
    assert len(coverage) == 16
    assert tuple(coverage.keys()) == aesthetic_access.K12_SUBJECTS
    for subject, info in coverage.items():
        assert info["present"] is True, subject
        assert info["status"] == "draft", subject
        assert info["customer_eligible"] is False, subject
        assert info["claim_count"] >= 1, subject
        claims = aesthetic_access.subject_claims(index, subject)
        assert len(claims) == info["claim_count"]
        for ref in claims:
            assert ref["customer_eligible"] is False
            assert ref["claim"]["support"] == "limited"
        assert len(aesthetic_access.evidence_refs(index, subject)) >= 1


def test_published_knowledge_and_digest_preserved(docs: list[dict], index: dict) -> None:
    published_docs = [d for d in docs if d["status"] == "published"]
    assert len(published_docs) == 66
    assert (
        corpus.content_digest(published_docs)
        == "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )
    for cid in ("classic", "minimalist", "punk", "quiet-luxury", "streetwear", "y2k"):
        identity = aesthetic_access.concept_identity(index, cid, "aesthetic")
        assert identity is not None
        assert identity["status"] == "published"
        assert set(identity["payload"].keys()) == {"name"}
    for cid in ("british-tailoring", "indian-fashion", "japanese-streetwear"):
        identity = aesthetic_access.concept_identity(index, cid, "culture")
        assert identity is not None
        assert identity["status"] == "published"


def test_new_k12_documents_are_draft_inferred_null_confidence(docs: list[dict]) -> None:
    k12_docs = [d for d in docs if d["doc_id"].startswith(("rule-k12-", "rel-k12-"))]
    assert len(k12_docs) == 22
    for doc in k12_docs:
        assert doc["status"] == "draft"
        assert doc["provenance"]["source_type"] == "INFERRED"
        assert doc["provenance"]["confidence"] is None


def test_18_essential_aesthetic_profiles_structured_and_conditional(index: dict) -> None:
    expected = (
        "classic", "minimalist", "streetwear", "quiet-luxury", "preppy", "contemporary",
        "athleisure", "sporty", "utility-workwear", "bohemian", "punk", "grunge",
        "vintage-inspired", "retro-inspired", "y2k", "romantic", "traditional-inspired",
        "contemporary-fusion",
    )
    for cid in expected:
        profile = aesthetic_access.aesthetic_visual_profile(index, cid)
        assert profile is not None, cid
        assert profile.status == "draft"
        assert profile.customer_eligible is False
        assert profile.conditional is True
        assert profile.color
        assert profile.garment_structure
        assert profile.fit_and_silhouette
        assert profile.material_and_texture
        assert profile.pattern
        assert profile.outfit_composition
        assert profile.footwear_and_accessories


def test_exact_alias_related_ambiguous_and_unknown_resolution(index: dict) -> None:
    exact = aesthetic_access.resolve_aesthetic_concept(index, "minimalist")
    assert exact["resolution"] == "exact"
    assert exact["canonical_id"] == "minimalist"
    assert exact["customer_eligible"] is True

    alias = aesthetic_access.resolve_aesthetic_concept(index, "quiet luxury style")
    assert alias["resolution"] == "alias"
    assert alias["canonical_id"] == "quiet-luxury"

    unknown = aesthetic_access.resolve_aesthetic_concept(index, "nonexistent-aesthetic-xyz")
    assert unknown["resolution"] == "unknown"
    assert unknown["identity"] is None
    assert unknown["customer_eligible"] is False

    # Operational labels should not be falsely classified as canonical aesthetics
    assert aesthetic_access.resolve_aesthetic_concept(index, "relaxed")["resolution"] == "unknown"
    assert aesthetic_access.resolve_aesthetic_concept(index, "bold")["resolution"] == "unknown"
    assert aesthetic_access.resolve_aesthetic_concept(index, "trendy")["resolution"] == "unknown"


def test_grunge_vs_punk_and_historical_audit(index: dict) -> None:
    grunge = aesthetic_access.resolve_aesthetic_concept(index, "grunge")
    punk = aesthetic_access.resolve_aesthetic_concept(index, "punk")
    assert grunge["canonical_id"] == "grunge"
    assert punk["canonical_id"] == "punk"
    assert grunge["customer_eligible"] is False
    assert punk["customer_eligible"] is True

    rels = aesthetic_access.aesthetic_relationships(index, canonical_id="grunge")
    grunge_punk = next(r for r in rels if r["doc_id"] == "rel-grunge-influenced-punk")
    assert grunge_punk["requires_review"] is True
    assert "questionable" in (grunge_punk["audit_note"] or "").lower()

    # modernism and hip-hop must not be classified as clothing aesthetics
    mod = aesthetic_access.resolve_style_concept(index, "modernism")
    hiphop = aesthetic_access.resolve_style_concept(index, "hip-hop")
    assert mod["concept_kind"] == "external_art_movement"
    assert hiphop["concept_kind"] == "external_cultural_movement"
    assert aesthetic_access.resolve_aesthetic_concept(index, "modernism")["resolution"] == "unknown"
    assert aesthetic_access.resolve_aesthetic_concept(index, "hip-hop")["resolution"] == "unknown"


def test_quiet_luxury_vs_old_money_and_cultural_distinction(index: dict) -> None:
    ql = aesthetic_access.resolve_style_concept(index, "quiet-luxury")
    om = aesthetic_access.resolve_style_concept(index, "old-money-inspired")
    assert ql["concept_kind"] == "aesthetic"
    assert om["concept_kind"] == "substyle"
    assert "quiet-luxury" in om["distinct_from"]

    indian = aesthetic_access.resolve_style_concept(index, "indian-fashion")
    assert indian["concept_kind"] == "cultural_tradition"
    assert indian["canonical_id"] == "indian-fashion"
    assert aesthetic_access.resolve_aesthetic_concept(index, "indian-fashion")["resolution"] == "unknown"


def test_relaxed_ambiguity_and_minimalist_multi_silhouette(index: dict) -> None:
    relaxed = aesthetic_access.resolve_style_concept(index, "relaxed")
    assert relaxed["resolution"] == "ambiguous"
    assert "fit" in relaxed["possible_kinds"]
    assert "visual_expression" in relaxed["possible_kinds"]

    minimalist = aesthetic_access.aesthetic_visual_profile(index, "minimalist")
    assert minimalist is not None
    silhouettes = set(minimalist.fit_and_silhouette["silhouettes"])
    assert {"straight", "wide", "tailored"} <= silhouettes
    assert "relaxed" in minimalist.fit_and_silhouette["fit_range"]

    claim = aesthetic_access.claim_refs(
        index, "visual_aesthetic_characteristics", "minimalist-no-slim-monochrome-price-requirement"
    )[0]["claim"]
    assert "does not require monochrome colors, slim fit, or expensive garments" in claim["statement"]


def test_garment_and_outfit_footwear_accessory_contributions(index: dict) -> None:
    shirt = aesthetic_access.garment_aesthetic_relationships(index, "shirt")[0]
    assert {"classic", "minimalist", "preppy", "contemporary"} <= set(shirt["possible_aesthetics"])

    outfit_info = aesthetic_access.outfit_aesthetic_relationships(index)
    assert "dominant_visual_anchor" in outfit_info["interpretation_roles"]
    sneakers = outfit_info["footwear_contributions"]["sneakers"]
    assert "minimalist" in sneakers["possible_aesthetics"]
    assert "do not automatically establish streetwear" in sneakers["note"]


def test_conditional_blending_and_desired_expression(index: dict) -> None:
    blending = aesthetic_access.aesthetic_blending_relationships(index, "minimalist")
    assert any(set(ex["pair"]) == {"minimalist", "streetwear"} for ex in blending["conditional_examples"])
    assert any(r["doc_id"] == "rel-k12-minimalist-contrasts-with-punk" for r in blending["relationships"])

    polished = aesthetic_access.resolve_visual_expression(index, "polished")
    assert polished is not None
    assert polished.expression_id == "polished"
    assert polished.customer_eligible is False
    assert "classic" in polished.possible_supporting_aesthetics
    assert any("does not necessarily require formal" in lim for lim in polished.practical_limitations)

    simple = aesthetic_access.resolve_visual_expression(index, "visually simple")
    assert simple is not None
    assert simple.expression_id == "clean"
    assert simple.resolution == "alias"


def test_transformation_knowledge_and_complete_appearance_boundaries(index: dict) -> None:
    transforms = aesthetic_access.aesthetic_transformation_relationships(index)
    assert len(transforms) >= 13
    more_polished = aesthetic_access.aesthetic_transformation_relationships(index, "more-polished")[0]
    assert "selected_and_pinned_garments" in more_polished["preserve"]

    appearance_doc = index["by_id"]["rule-k12-complete-appearance-aesthetic"]
    assert appearance_doc["payload"]["boundaries"]["k7_on_hold"] is True
    assert appearance_doc["payload"]["boundaries"]["no_hairstyle_suitability_invention"] is True
