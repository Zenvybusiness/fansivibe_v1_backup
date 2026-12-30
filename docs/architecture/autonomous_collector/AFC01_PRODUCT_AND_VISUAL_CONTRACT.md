# AFC-01 — Product & Visual Contract

**Date:** 2026-12-30  
**Basis:** Reuses migration `0054`, WP-01..WP-04 contracts, and JSON v1.0 (`field_evidence` additive envelope from AC-01).

## 1. Product Record Completeness (Commercial Family A)
- **Identity:** `collection_code`, `source_id`, `source_product_id`, `brand`, `title`, `article_id` / model code, `gtin` (if available), `primary_category`, `primary_subcategory`.
- **Verified Specs (category-specific):** `material` (+ composition % if known), `fit`, `pattern`, `color`, `collar`, `sleeve`, `construction`, `size_chart` (optional). **Rule:** Unknown fields stay `null` — never invented.
- **Variants (`product_variants`):** Stable `sku`, `color`, `size`, `gtin`. Variant identity is checked independently before attaching offers or exclusive images.
- **Offers (`retailer_offers` + `offer_price_history`):** `retailer_slug`, HTTPS `product_url`, `seller`, `price`, `mrp`, `currency: "INR"`, `in_stock`, `last_checked_at` (UTC, 14-day TTL).
- **Evidence (`product_observations` + `product_source_map`):** `raw_value`, `normalized_value`, `source_type`, `source_url`, `extraction_method`, `verification_status`, `evidence_ref`, conflict pairs preserved side-by-side.

## 2. Visual Asset & Rights Contract (`visual_assets` + `visual_provenance`)
- **Variant association:** `visual_assets.variant_id` nullable FK to `product_variants.id`. Shared product images use `variant_id = NULL` (explicitly marked shared). Deleting a variant quarantines exclusive images (`storage_status='removed'`, `variant_id=None`).
- **Roles:** `primary`, `front`, `back`, `side`, `detail`, `texture`.
- **Rights gate:**
  - `approved_for_public` → eligible for R2 (`fansivibe-media-dev`) + thumbnail generation + customer delivery.
  - `rights_check_required` → URL reference only; **blocks customer publication** if no authorized primary image exists.
  - `internal_evidence_only` (screenshots) → **never eligible** for customer delivery or R2 public media.
  - Rights takedown overrides all variant/gallery associations immediately (`DEC-079`).
- **Duplicate detection:** SHA-256 content hash per uploaded asset.
- **Hard ban:** Never generate synthetic commercial product images to substitute for missing authorized photos.
