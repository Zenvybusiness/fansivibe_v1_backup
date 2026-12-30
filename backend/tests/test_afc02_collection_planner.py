"""AFC-02 — Autonomous Collection Planning Engine acceptance tests (isolated SQLite, zero pilot DB writes)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import uuid

import pytest

from app.domain.services.collection_planner import (
    CollectionObjective,
    CollectionPlannerError,
    analyze_catalogue_coverage,
    generate_collection_plan,
)
from app.infrastructure.db.models import (
    CatalogueEntry,
    CatalogueKnowledgeMapping,
    RetailerOffer,
)


class _StubResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _StubSession:
    def __init__(self, entries, offers, mappings):
        self._data = {
            CatalogueEntry.__table__.name: entries,
            RetailerOffer.__table__.name: offers,
            CatalogueKnowledgeMapping.__table__.name: mappings,
        }

    def execute(self, stmt):
        tbl = stmt.get_final_froms()[0].name
        return _StubResult(self._data[tbl])


def test_01_five_shirt_campaign_no_urls_and_source_blocked():
    obj = CollectionObjective(
        name="Five Men's Shirts Pilot",
        target_count=5,
        categories=(("Clothing", "Shirts"),),
        knowledge_doc_ids=("term-oxford-shirt",),
    )
    plan = generate_collection_plan(obj)
    assert plan["status"] == "SOURCE_BLOCKED"
    assert plan["auto_publish_enabled"] is False
    assert len(plan["slots"]) == 5
    assert len(plan["discovery_tasks"]) == 5
    assert plan["source_capabilities"]["autonomous_discovery_ready"] is False
    assert "term-oxford-shirt" in plan["knowledge_drift_doc_ids"]
    for task in plan["discovery_tasks"]:
        assert task["is_discovered_product"] is False
        assert task["source_status"] == "SOURCE_BLOCKED"
        assert task["source_authorization_required"] is True
        assert "no_auto_publish" in task["completion_conditions"]


def test_02_multi_category_campaign():
    obj = CollectionObjective(
        name="Smart Casual Starter",
        target_count=6,
        categories=(
            ("Clothing", "Shirts"),
            ("Clothing", "Trousers and chinos"),
            ("Footwear", "Sneakers"),
        ),
    )
    plan = generate_collection_plan(obj)
    assert plan["category_distribution"] == {
        "Clothing / Shirts": 2,
        "Clothing / Trousers and chinos": 2,
        "Footwear / Sneakers": 2,
    }


def test_03_budget_constrained_campaign():
    obj = CollectionObjective(
        name="Budget Sneakers",
        target_count=3,
        categories=(("Footwear", "Sneakers"),),
        budget_min_inr=700,
        budget_max_inr=1800,
    )
    plan = generate_collection_plan(obj)
    assert all(s["budget_min_inr"] == 700 and s["budget_max_inr"] == 1800 for s in plan["slots"])
    assert all(s["budget_segment"] == "constrained" for s in plan["slots"])


def test_04_coverage_analysis_draft_vs_published_and_missing_categories():
    prod_id = uuid.uuid4()
    pub_entry_id = uuid.uuid4()
    db = _StubSession(
        entries=[
            SimpleNamespace(
                id=pub_entry_id,
                collection_code="FV-PUB-1",
                primary_category="Clothing",
                primary_subcategory="Shirts",
                extension_payload={"color": "white", "fit": "regular", "occasions": ["office"]},
                review_status="approved",
                publication_status="published",
                target_product_id=prod_id,
            ),
            SimpleNamespace(
                id=uuid.uuid4(),
                collection_code="FV-DRF-1",
                primary_category="Footwear",
                primary_subcategory="Sneakers",
                extension_payload={"color": "black"},
                review_status="draft",
                publication_status="not_published",
                target_product_id=None,
            ),
            SimpleNamespace(
                id=uuid.uuid4(),
                collection_code="FV-UNV-1",
                primary_category="Clothing",
                primary_subcategory="Shirts",
                extension_payload={},
                review_status="approved",
                publication_status="rights_takedown",
                target_product_id=None,
            ),
        ],
        offers=[
            SimpleNamespace(
                product_id=prod_id,
                price=Decimal("1200.00"),
                in_stock=True,
                last_checked_at=datetime.now(timezone.utc),
            )
        ],
        mappings=[
            SimpleNamespace(entry_id=pub_entry_id, canonical_doc_id="term-oxford-shirt"),
        ],
    )

    obj = CollectionObjective(
        name="Coverage Check",
        target_count=2,
        categories=(("Clothing", "Shirts"), ("Footwear", "Sneakers")),
    )
    cov = analyze_catalogue_coverage(db, obj)
    assert cov["counts"] == {"published": 1, "draft": 1, "unavailable": 1}
    assert cov["published_by_category"] == {"Clothing / Shirts": 1}
    assert cov["draft_by_category"] == {"Footwear / Sneakers": 1}
    assert cov["missing_categories"] == ["Footwear / Sneakers"]
    assert cov["budget_distribution_published"]["mid_range"] == 1
    assert "budget" in cov["missing_budget_segments"]
    assert cov["missing_knowledge_mapping_published"] == []


def test_05_duplicate_slot_prevention():
    obj = CollectionObjective(
        name="Dedup Campaign",
        target_count=3,
        categories=(("Clothing", "Shirts"),),
        styles=("smart_casual",),
        colors=("white",),
        fits=("regular",),
        budget_min_inr=500,
        budget_max_inr=1500,
    )
    plan = generate_collection_plan(obj)
    assert len(plan["slots"]) == 1
    assert len(plan["skipped_duplicate_slots"]) == 2


def test_06_deterministic_plan_generation():
    obj = CollectionObjective(
        name="Determinism Check",
        target_count=5,
        categories=(("Clothing", "Shirts"),),
    )
    assert generate_collection_plan(obj) == generate_collection_plan(obj)


@pytest.mark.parametrize("bad_kwargs", [
    {"categories": (("Nonexistent", "Item"),)},
    {"budget_min_inr": -10},
    {"budget_min_inr": 2000, "budget_max_inr": 500},
    {"target_count": 0},
    {"knowledge_doc_ids": ("term-does-not-exist",)},
    {"approved_source_ids": ("unknown_source",)},
])
def test_07_validation_rejects_invalid_objectives(bad_kwargs):
    defaults = {"name": "Invalid", "target_count": 1, "categories": (("Clothing", "Shirts"),)}
    defaults.update(bad_kwargs)
    with pytest.raises(CollectionPlannerError):
        generate_collection_plan(CollectionObjective(**defaults))
