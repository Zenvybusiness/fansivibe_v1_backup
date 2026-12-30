"""BHI-04 / WP-01 Labeled Fashion Matching Evaluation & Persistence Tests.

Covers all 11 required scenario classes and verifies conservative matching invariants:
- Never auto-merges based solely on fuzzy title similarity.
- Different colors, sizes, materials, pack sizes, brands, or article IDs raise explicit conflicts.
- Reports exact measured metrics & sample sizes (no exaggerated statistical claims).
"""

from __future__ import annotations

from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
import pytest


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw):
    return "JSON"


from app.application.match_candidates import record_match_candidate, review_match_candidate
from app.domain.services.fashion_matching import (
    CONFLICT,
    EXACT_MATCH,
    NO_MATCH,
    POSSIBLE_MATCH,
    SIMILAR_PRODUCT,
    ProductMatchInput,
    classify_fashion_match,
    normalize_brand,
    normalize_color,
    normalize_material,
    normalize_size,
)
from app.infrastructure.db.models import CatalogueAuditEvent, Product, ProductMatchCandidate, ProductSourceMap, ProductVariant

# Labeled evaluation dataset: (case_id, candidate, target, same_src, expected_status, expected_auto_merge)
LABELED_CASES = [
    # 1. Confirmed exact product (same source identity)
    ("exact_src_1", ProductMatchInput("myntra", "M101", "Oxford Shirt", brand="H&M", category="Shirts", color="White", size="M"), ProductMatchInput("myntra", "M101", "Oxford Shirt", brand="H&M", category="Shirts", color="White", size="M"), True, EXACT_MATCH, True),
    # 2. Same product across retailers (verified GTIN)
    ("cross_gtin_1", ProductMatchInput("amazon", "A202", "Pure Cotton Oxford Shirt", brand="Hennes & Mauritz", category="Shirts", gtin="8901234567890", material="100% cotton", color="White", size="M"), ProductMatchInput("myntra", "M202", "Oxford Cotton Shirt Men", brand="H&M", category="Shirts", gtin="8901234567890", material="pure cotton", color="White", size="medium"), False, EXACT_MATCH, True),
    # 3. Different color variants
    ("diff_color_1", ProductMatchInput("amazon", "A301", "Oxford Shirt", brand="H&M", category="Shirts", gtin="8901234567890", color="Navy", size="M"), ProductMatchInput("myntra", "M301", "Oxford Shirt", brand="H&M", category="Shirts", gtin="8901234567890", color="White", size="M"), False, CONFLICT, False),
    # 4. Different size variants
    ("diff_size_1", ProductMatchInput("amazon", "A401", "Oxford Shirt", brand="H&M", category="Shirts", color="White", size="L"), ProductMatchInput("myntra", "M401", "Oxford Shirt", brand="H&M", category="Shirts", color="White", size="M"), False, CONFLICT, False),
    # 5. Similar-looking different products (same category, no matching brand)
    ("similar_1", ProductMatchInput("ajio", "J501", "Slim Fit White Cotton Casual Shirt", brand="Allen Solly", category="Shirts"), ProductMatchInput("myntra", "M501", "Regular Fit White Cotton Casual Shirt", brand="Arrow", category="Shirts"), False, CONFLICT, False),
    ("similar_2", ProductMatchInput("ajio", "J502", "White Oxford Button Down Shirt", category="Shirts"), ProductMatchInput("myntra", "M502", "White Oxford Casual Shirt", category="Shirts"), False, SIMILAR_PRODUCT, False),
    # 6. Same-brand different models (conflicting article IDs)
    ("diff_model_1", ProductMatchInput("amazon", "A601", "Classic Polo T-Shirt", brand="USPA", category="T-Shirts", article_id="USPA-101"), ProductMatchInput("myntra", "M601", "Classic Polo T-Shirt", brand="U.S. Polo Assn.", category="T-Shirts", article_id="USPA-202"), False, CONFLICT, False),
    # 7. Different-brand near-identical titles
    ("diff_brand_1", ProductMatchInput("flipkart", "F701", "Men Solid White Sneakers", brand="Puma", category="Sneakers"), ProductMatchInput("amazon", "A701", "Men Solid White Sneakers", brand="Nike", category="Sneakers"), False, CONFLICT, False),
    # 8. Missing identifiers (same normalized brand + similar title -> review queue, never auto-merge)
    ("missing_id_1", ProductMatchInput("amazon", "A801", "Levi's 511 Slim Fit Jeans", brand="Levis", category="Jeans"), ProductMatchInput("myntra", "M801", "511 Slim Fit Jeans", brand="Levi Strauss & Co", category="Jeans"), False, POSSIBLE_MATCH, False),
    # 9. Conflicting GTIN identifiers
    ("conflict_gtin_1", ProductMatchInput("amazon", "A901", "White Oxford Shirt", brand="H&M", category="Shirts", gtin="1111111111111"), ProductMatchInput("myntra", "M901", "White Oxford Shirt", brand="H&M", category="Shirts", gtin="2222222222222"), False, CONFLICT, False),
    # 10. Pack size mismatch
    ("pack_diff_1", ProductMatchInput("amazon", "A1001", "Cotton Crew T-Shirt Pack of 2", brand="H&M", category="T-Shirts"), ProductMatchInput("myntra", "M1001", "Cotton Crew T-Shirt", brand="H&M", category="T-Shirts"), False, CONFLICT, False),
    # 11. Material mismatch
    ("mat_diff_1", ProductMatchInput("amazon", "A1101", "White Oxford Shirt", brand="H&M", category="Shirts", material="100% cotton"), ProductMatchInput("myntra", "M1101", "White Oxford Shirt", brand="H&M", category="Shirts", material="poly-cotton"), False, CONFLICT, False),
    # 12. Invalid / missing source information
    ("invalid_1", ProductMatchInput("", "", "Oxford Shirt", brand="H&M"), ProductMatchInput("myntra", "M1201", "Oxford Shirt", brand="H&M"), False, NO_MATCH, False),
]


def test_normalization_preserves_distinctions():
    assert normalize_brand("Hennes & Mauritz") == normalize_brand("H&M") == "h&m"
    assert normalize_brand("USPA") == normalize_brand("U.S. Polo Assn.")
    assert normalize_material("100% cotton") == normalize_material("Pure Cotton") == "cotton"
    assert normalize_material("poly-cotton") != normalize_material("100% cotton")
    assert normalize_color("light blue") != normalize_color("navy blue")
    assert normalize_size("medium") == "M"
    assert normalize_size("uk 9") == "UK-9"


def test_labeled_fashion_matching_dataset_metrics():
    true_exact = 0
    auto_merged_exact = 0
    false_merges = 0
    candidates_expected = 0
    candidates_found = 0

    for case_id, cand, targ, same_src, exp_status, exp_auto in LABELED_CASES:
        res = classify_fashion_match(cand, targ, same_source_identity=same_src)
        assert res.status == exp_status, f"{case_id}: expected {exp_status}, got {res.status} ({res.conflict_reasons})"
        assert res.auto_merge_allowed is exp_auto, f"{case_id}: auto_merge mismatch"
        if exp_status == EXACT_MATCH:
            true_exact += 1
            if res.auto_merge_allowed:
                auto_merged_exact += 1
        elif res.auto_merge_allowed:
            false_merges += 1
        if exp_status in (EXACT_MATCH, POSSIBLE_MATCH):
            candidates_expected += 1
            if res.status in (EXACT_MATCH, POSSIBLE_MATCH):
                candidates_found += 1

    precision = auto_merged_exact / max(1, auto_merged_exact + false_merges)
    recall = candidates_found / max(1, candidates_expected)
    assert precision == 1.0
    assert false_merges == 0
    assert recall == 1.0
    print(f"WP01_EVAL n={len(LABELED_CASES)} precision={precision:.2f} false_merges={false_merges} recall={recall:.2f}")


def test_match_candidate_dedup_and_review_transitions(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'wp01.sqlite'}")
    meta = MetaData()
    Table("raw_source_records", meta, Column("id", Uuid, primary_key=True))
    for tbl in (Product.__table__, ProductVariant.__table__, ProductSourceMap.__table__, ProductMatchCandidate.__table__, CatalogueAuditEvent.__table__):
        c = tbl.to_metadata(meta)
        for col in c.columns:
            col.server_default = None
        c.constraints = {x for x in c.constraints if not (hasattr(x, "sqltext") and ("char_length" in str(x.sqltext) or "::" in str(x.sqltext)))}
    meta.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        from datetime import datetime, timezone
        from uuid import uuid4
        now = datetime.now(timezone.utc)
        prod = Product(
            id=uuid4(),
            title="Levi's 511 Slim Fit Jeans",
            brand="Levi's",
            category="Jeans",
            attributes={},
            image_urls=[],
            first_seen_at=now,
            last_verified_at=now,
            created_at=now,
            updated_at=now,
        )
        db.add(prod)
        db.commit()
        db.refresh(prod)

        ev = classify_fashion_match(
            ProductMatchInput("amazon", "A801", "Levi's 511 Slim Fit Jeans", brand="Levis", category="Jeans"),
            ProductMatchInput("myntra", "M801", "511 Slim Fit Jeans", brand="Levi Strauss & Co", category="Jeans"),
        )
        c1 = record_match_candidate(db, source_name="amazon", source_product_id="A801", candidate_product_id=prod.id, evaluation=ev)
        c2 = record_match_candidate(db, source_name="amazon", source_product_id="A801", candidate_product_id=prod.id, evaluation=ev)
        assert c1.id == c2.id  # duplicate pending pair prevented

        reviewed = review_match_candidate(db, candidate_id=c1.id, decision="approved_exact", reviewer_id="founder")
        assert reviewed.review_status == "approved_exact"
        assert reviewed.reviewer_id == "founder"
        assert reviewed.reviewed_at is not None

        with pytest.raises(ValueError):
            review_match_candidate(db, candidate_id=c1.id, decision="rejected", reviewer_id="cofounder")
    engine.dispose()
