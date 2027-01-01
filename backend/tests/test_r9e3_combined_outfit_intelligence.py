from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.application.decision_composition import build_shared_decision_session
from app.application.recommendation_intelligence import recommend_outfits_internal
from app.domain.ports.repositories import CatalogProductRecord
from app.domain.services.candidate_filters import filter_candidate
from app.domain.services.decision_context import OwnerScope, RequestContext
from scripts import dev_knowledge as dk

NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)
OWNER = UUID(int=983)
OUT = Path(__file__).resolve().parents[2] / "docs/validation/knowledge_expansion/ke9e"


class Catalog:
    def __init__(self, items): self.items = items
    def count_candidates(self, criteria): return sum(filter_candidate(x, criteria) for x in self.items)
    def get_candidates(self, criteria, *, sort_order, offset, limit):
        return [x for x in self.items if filter_candidate(x, criteria)][offset:offset + limit]


def product(key, category, subcategory, color, material, tags=()):
    attrs = {"color": color, "material": material}
    if tags: attrs["style_tags"] = list(tags)
    return CatalogProductRecord(id=UUID(int=key), title=f"{color} {subcategory}", brand="Fixture",
        category=category, subcategory=subcategory, attributes=attrs, price=40.0,
        currency="INR", availability=True, created_at=NOW)


def session(preferences=None, docs=None):
    value = build_shared_decision_session(owner=OwnerScope.authenticated(str(OWNER)), preferences=preferences or {}, evaluation_time=NOW)
    if docs is not None:
        value = replace(value, development_knowledge_documents=tuple(docs))
    return value


def test_five_matched_outfit_scenarios_preserve_selection_gates_and_trace_d3_inputs(tmp_path):
    base, overlay, merged, index, base_ids = dk.merged(dk.DEFAULT_ROOT)
    dk.customer_boundary(dk.DEFAULT_ROOT, base, overlay, index, base_ids)
    cases = (
        ("office_wardrobe", {}, RequestContext(occasion="office"), None,
         (product(1,"tops","oxford shirt","navy","cotton"), product(2,"bottoms","chinos","beige","cotton"), product(3,"footwear","loafers","brown","leather"))),
        ("date_aesthetic", {}, RequestContext(occasion="date"), "classic",
         (product(11,"tops","shirt","burgundy","cotton",("classic",)), product(12,"bottoms","trousers","black","wool"), product(13,"footwear","loafers","black","leather"))),
        ("hot_weather", {"maintenance_preference":"low"}, RequestContext(occasion="casual", activity="walking"), None,
         (product(21,"tops","t-shirt","white","cotton"), product(22,"bottoms","shorts","beige","linen"), product(23,"footwear","sneakers","white","canvas"))),
        ("travel_low_maintenance", {"maintenance_preference":"low"}, RequestContext(occasion="travel", activity="walking"), None,
         (product(31,"tops","shirt","blue","cotton"), product(32,"bottoms","trousers","navy","cotton"), product(33,"footwear","sneakers","white","canvas"))),
        ("indian_formal_incomplete", {}, RequestContext(occasion="Indian wedding"), None,
         (product(41,"tops","kurta","cream","cotton"), product(42,"bottoms","churidar","cream","cotton"))),
    )
    results=[]
    for name, preferences, request, aesthetic, items in cases:
        baseline = recommend_outfits_internal(session(preferences), RetrieveProductCandidates(Catalog(items)),
            request_context=request, target_aesthetic=aesthetic)
        development = recommend_outfits_internal(session(preferences, merged), RetrieveProductCandidates(Catalog(items)),
            request_context=request, target_aesthetic=aesthetic)
        def signature(result):
            return [(entry.look.look_id, entry.look.compatibility_score,
                {slot: str(item.item_id) for slot,item in entry.look.slots.items()}) for entry in result.ranked]
        assert signature(baseline) == signature(development), name
        outfit_rows=[]
        for entry in development.ranked:
            evaluation=entry.assessment.fashion.outfit_evaluation
            outfit_rows.append({"look_id":entry.look.look_id,
                "selected_items":{slot:{"id":str(item.item_id),"title":item.title,"category":item.category,"color":item.color,"material":item.material} for slot,item in entry.look.slots.items()},
                "ranking_points":entry.look.compatibility_score,
                "d3_outfit_status":evaluation.outfit_component_compatibility.status if evaluation else None,
                "d3_completeness":evaluation.outfit_composition_completeness.status if evaluation else None,
                "d3_colors_consumed":[item.raw_color for item in evaluation.color_evaluation.color_identities] if evaluation and evaluation.color_evaluation else [],
                "d3_aesthetic_request":list(evaluation.aesthetic_evaluation.characteristics_summary.explicit_labels) if evaluation else [],
                "d3_consumed_rules":list(evaluation.consumed_rules) if evaluation else [],
                "d3_consumed_knowledge_fields":list(dict.fromkeys(field for dimension in (
                    evaluation.outfit_component_compatibility,
                    evaluation.outfit_composition_completeness,
                    evaluation.outfit_formula_evaluation,
                    evaluation.outfit_aesthetic_compatibility,
                    evaluation.outfit_physical_feasibility,
                    evaluation.outfit_practical_suitability,
                    evaluation.personal_outfit_preference_alignment,
                    evaluation.knowledge_eligibility,
                ) for field in dimension.consumed_knowledge_fields)) if evaluation else [],
                "holds":[hold.dimension for hold in entry.assessment.holds]})
        results.append({"scenario":name,"context":{"occasion":request.occasion,"activity":request.activity,"maintenance_preference":preferences.get("maintenance_preference"),"target_aesthetic":aesthetic},
            "supplied_candidates":[{"id":str(item.id),"category":item.category,"title":item.title} for item in items],
            "baseline_status":baseline.status,"development_status":development.status,
            "baseline_ranked_ids":[row[0] for row in signature(baseline)],
            "development_ranked_ids":[row[0] for row in signature(development)],
            "selected":outfit_rows,"ranking_changed":False,
            "limitations":["Existing D6 ranking is the operational compatibility score; no K11 rule is promoted into ranking.","Indian event requirements remain unknown without host/venue dress requirements."] if name=="indian_formal_incomplete" else []})
    (tmp_path/"scenario_results.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
