from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from app.application.fashion_evaluation import evaluate_fashion_candidates_internal
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope, RequestContext
from app.domain.services.fashion_evaluation import FashionCandidateInput
from scripts import dev_knowledge as dk

OUT = Path(__file__).resolve().parents[2] / "docs/validation/knowledge_expansion/ke9bc/r9e2bc"
FW = "rule-k11-footwear"
ACC = "rule-k11-accessories"


def test_four_combined_scenarios_consume_sourced_draft_claims_without_customer_activation(tmp_path):
    base, overlay, merged, index, base_ids = dk.merged(dk.DEFAULT_ROOT)
    dk.customer_boundary(dk.DEFAULT_ROOT, base, overlay, index, base_ids)
    original = {doc["doc_id"]: doc for doc in base}
    before = [original[doc["doc_id"]] if doc["doc_id"] in {FW, ACC} else doc for doc in merged]
    cases = (
        ("office_coordination", "office", None, (),
         (FashionCandidateInput(candidate_id="loafer", fashion_category="footwear", canonical_id="loafers", occasion="office", knowledge_rule_ids=(FW,)),
          FashionCandidateInput(candidate_id="belt", fashion_category="accessory", canonical_id="leather-belt", occasion="office", knowledge_rule_ids=(ACC,)))),
        ("walking_travel", "travel", "hiking", (),
         (FashionCandidateInput(candidate_id="shoe", fashion_category="footwear", canonical_id="white-sneakers", occasion="hiking", activity="hiking", knowledge_rule_ids=(FW,)),
          FashionCandidateInput(candidate_id="pack", fashion_category="accessory", canonical_id="canvas-tote", accessory_family="bag", knowledge_rule_ids=(ACC,)))),
        ("weather_constraints", "outdoor travel", "hiking", ("wet trail; traction required",),
         (FashionCandidateInput(candidate_id="shoe", fashion_category="footwear", canonical_id="white-sneakers", occasion="hiking", activity="hiking", knowledge_rule_ids=(FW,)),
          FashionCandidateInput(candidate_id="bag", fashion_category="accessory", canonical_id="canvas-tote", accessory_family="bag", knowledge_rule_ids=(ACC,)))),
        ("missing_specs", "travel", None, (),
         (FashionCandidateInput(candidate_id="shoe", fashion_category="footwear", canonical_id="white-sneakers", knowledge_rule_ids=(FW,)),
          FashionCandidateInput(candidate_id="bag", fashion_category="accessory", canonical_id="canvas-tote", accessory_family="bag", knowledge_rule_ids=(ACC,)))),
    )
    traces = []
    for name, occasion, activity, restrictions, candidates in cases:
        context = ContextBuilder.build(owner=OwnerScope(is_authenticated=True, owner_id=f"r9e2bc-{name}"),
            preferences={"practical_restrictions": "; ".join(restrictions)} if restrictions else {},
            request_context=RequestContext(occasion=occasion, activity=activity))
        def run(docs):
            return evaluate_fashion_candidates_internal(context, candidates, corpus_documents=docs,
                isolated_inspection=True, usage_purpose="internal_inspection")
        baseline, prior, development = run(base), run(before), run(merged)
        new_claim_fields = []
        items = []
        for e in development.evaluations:
            component = e.footwear_evaluation or e.accessory_evaluation
            assert component is not None
            assert component.customer_eligible is False and e.customer_eligible is False
            dims = component.as_dimension_map()
            fields = [field for dim in dims.values() for field in dim.consumed_knowledge_fields if ".claims.draft-r9e2bc-" in field]
            assert fields, (name, e.candidate_id)
            new_claim_fields.extend(fields)
            items.append({"candidate": e.candidate_id, "classification": e.classification,
                "customer_eligible": e.customer_eligible,
                "dimension_statuses": {key: dim.status for key, dim in dims.items()},
                "new_claim_fields": fields,
                "evidence_notes": [note for dim in dims.values() for note in dim.evidence_notes if "draft_" in note]})
        assert all(not any(".claims.draft-r9e2bc-" in field for d in (x.footwear_evaluation, x.accessory_evaluation) if d for dim in d.as_dimension_map().values() for field in dim.consumed_knowledge_fields) for x in baseline.evaluations)
        assert all(not any(".claims.draft-r9e2bc-" in field for d in (x.footwear_evaluation, x.accessory_evaluation) if d for dim in d.as_dimension_map().values() for field in dim.consumed_knowledge_fields) for x in prior.evaluations)
        for old, new in zip(prior.evaluations, development.evaluations):
            old_result = old.footwear_evaluation or old.accessory_evaluation
            new_result = new.footwear_evaluation or new.accessory_evaluation
            assert {k: v.status for k, v in old_result.as_dimension_map().items()} == {k: v.status for k, v in new_result.as_dimension_map().items()}
        traces.append({"scenario": name, "customer_context": {"occasion": occasion, "activity": activity, "practical_restrictions": restrictions},
            "candidate_inputs_supplied": [c.candidate_id for c in candidates], "baseline_customer_eligible": [e.customer_eligible for e in baseline.evaluations],
            "development": items, "ranking_change": False, "outcome": "clarification only; statuses and customer eligibility unchanged"})
    (tmp_path / "scenario_results.json").write_text(json.dumps(traces, indent=2) + "\n", encoding="utf-8")

