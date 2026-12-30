# AFC-05 — Variant Association Contract

**Date:** 2026-12-30

- Reuses WP-02 `visual_assets.variant_id` ownership contract: any non-null `variant_id` outside `valid_variant_ids` is rejected (`INVALID_VARIANT_OWNERSHIP` → `VARIANT_REVIEW_REQUIRED`).
- Shared product images explicitly use `variant_id=None`.
- Uncertain images are never silently promoted into shared galleries.
- Preserves WP-02V deleted-variant quarantine (`storage_status='removed'`, `variant_id=None`) and rights-takedown guards.
