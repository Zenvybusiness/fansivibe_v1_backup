from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from app.application.trend_guidance import (
    TrendEvaluationGate,
    TrendEvaluationRequest,
    evaluate_trend_guidance,
)
from app.application.trend_intelligence import TrendObservationInput, TrendSubjectAttributes
from app.domain.services.search_interest import STATUS_MISSING
from scripts import dev_knowledge as dk

NOW = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "docs/validation/knowledge_expansion/ke13/r9e4/trend_observations.json"
OUT = DATA.with_name("scenario_results.json")
OWNER = UUID(int=9830404)


class UserState:
    def __init__(self, profile): self.profile = profile
    def get_profile(self, _owner): return self.profile


class Wardrobe:
    def __init__(self, items=()): self.items = tuple(items)
    def get_for_user(self, *, user_id, page, page_size):
        assert str(user_id) == str(OWNER)
        return list(self.items[(page - 1) * page_size:page * page_size]), len(self.items)


def observation(row):
    date = datetime.fromisoformat(row["observation_date"]).replace(tzinfo=timezone.utc)
    return TrendObservationInput(
        term=row["canonical_subjects"][0],
        source=row["publisher"],
        underlying_source=row["publisher"],
        source_identifier=row["id"],
        signal_kind="media_attention",
        observed_at=date,
        period_start=date,
        period_end=date,
        aggregation_interval="editorial_publication",
        unit="unquantified_editorial_observation",
        value=None,
        value_status=STATUS_MISSING,
        geo_scope="unknown",
        geo_scope_type="unknown",
        retrieved_at=NOW,
        metadata={"source_url": row["url"], "source_title": row["source_title"], "no_popularity_measure": True},
    )


def evaluate(row, *, index, attrs, profile=None, wardrobe=()):
    return evaluate_trend_guidance(
        TrendEvaluationRequest(concept_query=row["canonical_subjects"][0], subject_attributes=attrs),
        injected_observations=[observation(row)],
        user_state_repository=UserState(profile) if profile is not None else None,
        wardrobe_repository=Wardrobe(wardrobe) if profile is not None else None,
        owner_id=OWNER if profile is not None else None,
        evaluation_time=NOW,
        gate=TrendEvaluationGate(allow_internal_evaluation=True, allow_isolated_fixtures=True),
        index=index,
    )


def test_collection_only_sources_and_four_controlled_personal_trend_scenarios(tmp_path):
    base, overlay, merged, merged_index, base_ids = dk.merged(dk.DEFAULT_ROOT)
    dk.customer_boundary(dk.DEFAULT_ROOT, base, overlay, merged_index, base_ids)
    assert len(base) == 489
    assert len(overlay) == 618  # updated from 617 after DQ-01 overlay batch
    assert len(merged) == 1011

    inventory = json.loads(DATA.read_text(encoding="utf-8"))
    assert len(inventory["observations"]) == 10
    rows = {item["id"]: item for item in inventory["observations"]}
    recent = rows["R9E4-OBS-10"]
    stale = rows["R9E4-OBS-08"]

    matched = evaluate(
        recent,
        index=merged_index,
        attrs=TrendSubjectAttributes(categories=("trousers",), fits=("wide",)),
        profile={"preferences": {"preferred_categories": ["trousers"], "preferred_fits": ["wide"]}},
        wardrobe=({"id": "wardrobe-trousers", "category": "trousers"},),
    )
    excluded = evaluate(
        recent,
        index=merged_index,
        attrs=TrendSubjectAttributes(categories=("trousers",), fits=("wide",)),
        profile={"preferences": {"excluded_categories": ["trousers"]}},
    )
    old = evaluate(stale, index=merged_index, attrs=TrendSubjectAttributes(categories=("outerwear",)))
    unknown = evaluate(recent, index=merged_index, attrs=TrendSubjectAttributes(categories=("trousers",)))

    assert matched.evaluation.personal_relevance.relevance_status == "high"
    assert matched.evaluation.personal_relevance.wardrobe_compatibility == "complementary"
    assert matched.evaluation.freshness.status == "aging"
    assert not matched.customer_eligible and not matched.release_authorized
    assert excluded.evaluation.personal_relevance.relevance_status == "excluded"
    assert excluded.evaluation.personal_relevance.hard_exclusions
    assert old.evaluation.freshness.status == "stale"
    assert unknown.evaluation.personal_relevance.relevance_status == "unknown"
    assert all(not result.evaluation.trend_strength for result in (matched, excluded, old, unknown))
    assert all(not result.customer_eligible and not result.release_authorized for result in (matched, excluded, old, unknown))

    scenarios = []
    for label, row, result in (
        ("recent_editorial_match", recent, matched),
        ("reported_direction_with_explicit_exclusion", recent, excluded),
        ("stale_runway_editorial", stale, old),
        ("recent_editorial_missing_preferences", recent, unknown),
    ):
        ev = result.evaluation
        scenarios.append({
            "scenario": label,
            "observation_id": row["id"],
            "source_title": row["source_title"],
            "source_url": row["url"],
            "source_publication_date": row["published_at"],
            "observation_date": row["observation_date"],
            "observation_kind": "editorial media attention; unquantified",
            "subject_resolution": {"classification": ev.concept_resolution.classification, "ids": list(ev.concept_resolution.canonical_ids)},
            "freshness": ev.freshness.status,
            "lifecycle": ev.lifecycle.stage,
            "trend_strength": ev.trend_strength,
            "evidence_sufficiency": ev.evidence_agreement.sufficiency,
            "personal_relevance": ev.personal_relevance.relevance_status,
            "wardrobe_compatibility": ev.personal_relevance.wardrobe_compatibility,
            "reasons": list(ev.personal_relevance.supporting_reasons),
            "hard_exclusions": list(ev.personal_relevance.hard_exclusions),
            "missing_information": list(ev.personal_relevance.missing_information),
            "knowledge_refs": [ref["reference"]["doc_id"] for ref in ev.knowledge_refs if ref.get("reference")],
            "customer_eligible": result.customer_eligible,
            "release_authorized": result.release_authorized,
            "ranking_effect": "none; K14.3 returns personal relevance separately and no D6 trend ranking is connected",
        })
    (tmp_path / "scenario_results.json").write_text(json.dumps(scenarios, indent=2) + "\n", encoding="utf-8")
