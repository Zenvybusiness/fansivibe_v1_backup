# AFC-08 — Compliance Gate Acceptance

**Date:** 2026-12-31

## Hard Non-Bypassable Blockers Enforced
- `MISSING_VISUAL_RIGHTS` (blocks when `accepted_images_count < 1`)
- `HARD_IDENTITY_CONFLICT` (blocks when `identity_resolution.status == "CONFLICT"` or `conflict_reasons` non-empty)
- `INVALID_VARIANT_OWNERSHIP` (blocks when `variant_valid == False`)
- Affiliate blocker (passes through exact status when `affiliate_verification.customer_eligible == False`, e.g. `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `CHANNEL_NOT_APPROVED`)
- `SOURCE_TAKEDOWN_REQUIRED` (blocks when `source_governance.takedown_required == True`)
- `AD_SPACE_NOT_AUTHORIZED` (blocks when `source_governance.ad_space_authorized == False`)

## Test Evidence (`test_afc08_quality_and_content.py`)
- `test_01_nobero_quality_gates_block_missing_rights_and_unapproved_app`: **`PASS`** (idempotent; `publication_eligible=False`; `MISSING_VISUAL_RIGHTS`, `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `AD_SPACE_NOT_AUTHORIZED`; OCR `price` excluded from `specifications`; `care_guidance=None`).
- `test_02_synthetic_rights_cleared_admitad_like_fixture_passes_gates`: **`PASS`** (`hard_compliance_blockers=[]`, `publication_eligible=True`, `auto_publish_allowed=False`).
- `test_03_takedown_and_hard_identity_conflict_cannot_be_bypassed`: **`PASS`** (blocks even with `3` accepted images and `VERIFIED` affiliate link).
