# AC-01 — Unified Collection Contract (Backward-Compatible JSON v1.0)

**Date:** 2026-12-30  
**Migration Impact:** **`ZERO NEW TABLES / ZERO NEW MIGRATIONS`** (reuses `catalogue_import_batches`, `product_observations`, `product_source_map`, `catalogue_entries`, `visual_assets`, `visual_provenance`, `product_match_candidates`).

## 1. Backward Compatibility with WP-03 JSON v1.0
Existing [WP03_COLLECTION_PACKAGE_CONTRACT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/validation_catalogue/WP03_COLLECTION_PACKAGE_CONTRACT.md) remains 100% valid. AC-01 proposes an **optional additive `collection_metadata` & `field_evidence` block** per item inside JSON v1.0 (ignored safely by current WP-03 validator until AC-02/AC-04 reads it):

```json
{
  "schema_version": "1.0",
  "source_id": "research_package",
  "items": [
    {
      "source_product_id": "FK-SHTHSANGKYNUMQHY",
      "title": "Screwed Men Striped Formal Beige Shirt",
      "brand": "Screwed",
      "primary_category": "Clothing",
      "primary_subcategory": "Shirts",
      "short_description": "Factual verified description.",
      "specifications": { "color": "Sand Beige", "pattern": "Striped" },
      "variants": [{ "color": "Sand Beige", "size": "M", "sku": "SHTHSANGKYNUMQHY-M" }],
      "offers": [{ "retailer_slug": "flipkart", "product_url": "https://...", "price": 398, "currency": "INR", "in_stock": true, "last_checked_at": "2026-12-29T19:10:38Z" }],
      "visual_refs": [{ "source_url": "https://...", "asset_role": "primary", "rights_status": "rights_check_required" }],
      "field_evidence": {
        "brand": {
          "raw_value": "Screwed",
          "normalized_value": "screwed",
          "source_type": "url_json_ld",
          "source_url": "https://www.flipkart.com/...",
          "observed_at": "2026-12-29T19:10:38Z",
          "extraction_method": "deterministic_json_ld",
          "verification_status": "verified_source",
          "evidence_ref": "jsonld.brand.name",
          "founder_corrected": false
        },
        "material": {
          "raw_value": null,
          "normalized_value": null,
          "source_type": "url_html_snippet",
          "verification_status": "missing",
          "evidence_ref": null,
          "conflict_note": "Description mentions 'Oxford fabric'; exact fiber composition % missing."
        }
      },
      "conflicts": [],
      "missing_fields": ["material", "fit", "collar", "sleeve", "gtin"]
    }
  ]
}
```

## 2. Field Mapping to Existing PostgreSQL Tables
| Requirement | Existing Storage Target | New Migration Needed? |
|---|---|---|
| Original & normalized field values | `product_observations.raw_payload_json` / `catalogue_entries.details_json` | **No** |
| Source type, URL, timestamp, extraction method | `product_source_map` + `product_observations` | **No** |
| Verification status, missing fields, conflicts | `product_observations` + `catalogue_import_batches` summary JSON | **No** |
| Image usage rights & provenance | `visual_provenance` (`rights_status`, `source_page_url`, `attribution_text`) | **No** |
| Duplicate / uncertain match candidates | `product_match_candidates` (migration `0054`) | **No** |
| Founder corrections & audit trail | `catalogue_audit_events` + `catalogue_entries` revision history | **No** |

## 3. Allowed `source_type` & `verification_status` Enums
- **`source_type`:** `url_json_ld`, `url_meta_og`, `url_ssr_html`, `screenshot_ocr`, `supplier_xlsx`, `supplier_csv`, `supplier_json`, `founder_manual`, `authorized_api`, `approved_feed`.
- **`verification_status`:** `verified_founder`, `verified_source`, `unverified_ocr`, `needs_manual_confirm`, `missing`, `conflict`.
- **Conflict rule:** If two sources disagree on `brand`, `article_id`, `gtin`, `price`, `material`, or `color`, **both raw values are preserved** and `verification_status` is set to `"conflict"` — never silently overwritten.
- **Screenshot media rule:** Screenshot evidence uses `rights_status: "internal_evidence_only"` and is **rejected** by customer media eligibility checks.
