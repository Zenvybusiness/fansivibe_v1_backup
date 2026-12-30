# AFC-02 — Discovery Task Contract (for AFC-03)

**Date:** 2026-12-30  
**Schema:** `schema_version: "1.0"`  
**Example artifact:** [example_five_shirt_campaign.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/example_five_shirt_campaign.json)

```json
{
  "schema_version": "1.0",
  "task_id": "TASK-...",
  "slot_id": "SLOT-...",
  "primary_category": "Clothing",
  "primary_subcategory": "Shirts",
  "research_query": "men white regular fit smart casual shirts under INR 999 IN",
  "is_discovered_product": false,
  "search_constraints": {
    "market": "IN", "currency": "INR", "budget_min_inr": 0, "budget_max_inr": 999,
    "style": "smart_casual", "occasion": "office", "color": "white", "fit": "regular"
  },
  "source_status": "SOURCE_BLOCKED",
  "approved_autonomous_sources": [],
  "assisted_fallback_sources": ["founder_studio", "research_package"],
  "source_authorization_required": true,
  "required_product_facts": ["brand", "title", "primary_category", "primary_subcategory", "short_description", "material", "fit", "color"],
  "identity_evidence_requirements": ["brand", "source_product_id", "article_id_or_gtin_when_available"],
  "image_rights_requirements": ["approved_for_public", "per_asset_provenance"],
  "buying_link_requirements": ["https_only", "product_specific_url", "utc_last_checked_at"],
  "limits": { "max_attempts": 3, "max_candidates_per_task": 5 },
  "completion_conditions": ["permitted_source_accessed_or_blocked_recorded", "json_v1_package_validated", "no_auto_publish"]
}
```

**Hard invariant:** `is_discovered_product` is ALWAYS `false`. A generated research query is **never** treated as a discovered or collected product.
