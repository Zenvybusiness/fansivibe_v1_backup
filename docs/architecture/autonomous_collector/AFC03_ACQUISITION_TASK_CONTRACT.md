# AFC-03 — Acquisition Task Contract (for AFC-04)

**Date:** 2026-12-30  
**Schema:** `schema_version: "1.0"` (hands off directly to WP-03 JSON v1.0 collection package target).

```json
{
  "schema_version": "1.0",
  "acquisition_task_id": "ACQ-...",
  "candidate_id": "CAND-...",
  "slot_id": "SLOT-...",
  "source_id": "approved_brand_fixture",
  "source_url": "https://brand.example.com/p/sh-101",
  "source_authorization": "AUTHORIZED",
  "required_product_facts": ["brand", "title", "primary_category", "primary_subcategory", "short_description", "material", "fit", "color"],
  "required_variant_info": ["color", "size", "sku"],
  "required_offer_info": ["price", "currency", "in_stock", "last_checked_at"],
  "visual_requirements": ["approved_for_public_only", "no_unlicensed_rehosting"],
  "evidence_refs": ["approved_brand_fixture:SH-101"],
  "limits": { "max_attempts": 2, "timeout_s": 10 },
  "failure_policy": "fail_closed_route_to_exception_queue",
  "target_package_schema": "1.0",
  "auto_publish_allowed": false
}
```
