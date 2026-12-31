# AFC-03C.1 — Assisted Collection Integration Report

**Date:** 2026-12-31  
**Reused Systems (Zero Duplicate Engines):** `AFC-02` planner · `AFC-04` `screenshot_product_extractor.py` (`qwen3-vl:4b-instruct`, `num_ctx=4096`, `num_predict=512`) · `AFC-05` `visual_acquisition.py` (`validate_visual_rights`) · `WP-01..03` `acquisition_service.py` · `affiliate_verification.py` · `DEC-082` Combined Content Studio.

---

## Integration Implemented
Added **`prepare_assisted_amazon_draft(...)`** in [acquisition_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/acquisition_service.py):
- Accepts permitted inputs:
  - `original_product_url`, `asin`, `expected_variant_asin`
  - `product_info` (founder-verified descriptors)
  - Optional `screenshot_bytes` → sequential single-image `qwen3-vl:4b-instruct` (`num_ctx=4096`, `num_predict=512`, `verification_status="unverified_ocr"`, `internal_evidence_only=True`)
  - Optional `authorized_images` → gated by `validate_visual_rights(..., require_r2_upload=False)`, preserves `variant_id`, rejects Amazon/unrighted images, keeps `r2_upload_eligible=False`
  - Optional `affiliate_short_link` + `expanded_destination_url` + `founder_confirmed` → verified through `verify_amazon_affiliate_link()` using server-side `get_settings().amazon_associate_tag` and `mobile_app_approved`.
- Unknown attributes (`title`, `brand`, `color`, `material`, `fit`, `pattern`, `price`, `currency`) remain **`None`**—never fabricated.
- Always returns `publication_status="not_published"`, `auto_publish_allowed=False`, `price_history_allowed=False`.
- Zero DB writes, zero R2 writes, zero migrations.
- Existing `DEC-082` Combined Content Studio (`05 — COMMERCE` + `POST /entries/{entry_id}/offers/{offer_id}/verify-amazon`) automatically inherits the server-side tracking ID, price-history exclusion, mobile app approval gate, and short-link trust-boundary checks.
