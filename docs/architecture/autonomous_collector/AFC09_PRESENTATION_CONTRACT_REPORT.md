# AFC-09 — Presentation Contract Report

**Date:** 2026-12-31  
**Reused Serializer:** `serialize_entry_detail()` and `is_entry_customer_eligible()` in [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) (zero duplicate serializers, zero UI redesign, zero migrations).

- **Real privacy/security leak caught & fixed:** `serialize_entry_detail(..., customer_view=True)` now strips internal keys (`amazon_affiliate_verifications`, `ocr_evidence`, `acquired_visual_refs`, `unverified_observations`, `admin_notes`) from `extension_payload` before returning customer-facing payloads.
- Verified `personalized_suitability = None` (reserved for M4 runtime) and `demand_signal_available = False` (zero fabricated popularity).
- Verified WP-02 `variant_galleries`, D1 `knowledge_mappings` filtering, and commercial `buy_url` gating (never falls back to raw `product_url` for Amazon).
