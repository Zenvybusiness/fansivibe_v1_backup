# AFC-05 — Image Rights & Provenance Contract

**Date:** 2026-12-30

- Reuses `BLOCKED_RIGHTS_STATUSES` from [catalogue_contract.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/catalogue_contract.py).
- **Only** `rights_status == "approved_for_public"` **AND** `allow_r2_upload is True` passes `validate_visual_rights()`.
- `rights_check_required`, `internal_evidence_only` (screenshots), `unknown`, `restricted`, `withdrawn`, and missing statuses fail closed with `RIGHTS_BLOCKED`.
- Affiliate membership or public URL reachability **never** implies rehosting permission.
- Every processed asset records `sha256`, `ahash`, `source_id`, `source_url`, `rights_status`, `alt_text`, and `processed_at`.
