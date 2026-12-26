from __future__ import annotations

from app.application import garment_intelligence as gi
from app.data.ffo import corpus
from scripts import dev_knowledge as dk


def test_r9e2a_five_matched_garment_scenarios_trace_new_claims_and_keep_gates():
    base, overlay, merged, dev_index, _ = dk.merged(dk.DEFAULT_ROOT)
    base_index = corpus.build_index(base)
    updated_ids = {
        "rule-construction-and-anatomy", "rule-evidence-confidence-and-limitations",
        "rule-garment-identity-and-taxonomy", "rule-visual-effects-and-appearance",
    }
    base_by_id = {doc["doc_id"]: doc for doc in base}
    pre_batch_dev = [base_by_id[doc["doc_id"]] if doc["doc_id"] in updated_ids else doc for doc in merged]
    pre_batch_index = corpus.build_index(pre_batch_dev)
    scenarios = (
        ("office", gi.GarmentRequest(items=(
            gi.GarmentItem(item_id="oxford", category="tops", subcategory="oxford shirt", material="cotton"),
            gi.GarmentItem(item_id="chinos", category="bottoms", subcategory="chinos", material="cotton twill"),
        ), occasion="office", visual_requested=True), gi.GarmentUserContext(dress_requirements=("smart-casual",))),
        ("hot", gi.GarmentRequest(items=(gi.GarmentItem(item_id="tee", category="tops", subcategory="t-shirt", material="cotton"),), practical_requested=True), gi.GarmentUserContext(comfort_requirements=("hot weather",))),
        ("movement", gi.GarmentRequest(items=(gi.GarmentItem(item_id="trousers", category="bottoms", subcategory="chinos"),), practical_requested=True), gi.GarmentUserContext(comfort_requirements=("unrestricted movement",), regular_activities=("walking",))),
        ("layering", gi.GarmentRequest(items=(
            gi.GarmentItem(item_id="tee", category="tops", subcategory="t-shirt"),
            gi.GarmentItem(item_id="blazer", category="outerwear", subcategory="blazer"),
        ), practical_requested=True), gi.GarmentUserContext(comfort_requirements=("layer without binding",))),
        ("missing_fit", gi.GarmentRequest(items=(gi.GarmentItem(item_id="shirt", category="tops", subcategory="oxford shirt"),), purpose="fit", desired_fit="regular", physical_fit_requested=True), gi.GarmentUserContext()),
    )

    for name, request, context in scenarios:
        baseline = gi.evaluate_garment(request, context, gi.GarmentKnowledgeGate.internal(base_index), base_index)
        before = gi.evaluate_garment(request, context, gi.GarmentKnowledgeGate.internal(pre_batch_index), pre_batch_index)
        after = gi.evaluate_garment(request, context, gi.GarmentKnowledgeGate.internal(dev_index), dev_index)
        assert before.status == after.status, name
        assert baseline.eligibility["customer_eligible"] is False
        assert after.eligibility["customer_eligible"] is False
        fields = {
            doc_id
            for dimension in after.dimensions.values()
            for ref in dimension.claim_refs
            for doc_id in (ref.get("doc_id"),)
        }
        new_claim_ids = {
            ref.get("claim_id")
            for dimension in after.dimensions.values()
            for ref in dimension.claim_refs
            if ref.get("claim_id", "").startswith("draft-r9e2a-")
        }
        assert new_claim_ids, name
        if name == "missing_fit":
            assert "body_measurements" in after.information["missing"] and "garment_measurements" in after.information["missing"]
            assert "rule-evidence-confidence-and-limitations" in fields

