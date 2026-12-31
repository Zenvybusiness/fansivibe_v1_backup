# AFC-11 — Source Deletion Acceptance

**Date:** 2026-12-31  
**Disposable PG16 (`fansivibe_afc11_test`, dropped cleanly):**
- `revoke_and_delete_source_data(db, source_id="synth_revoked", actor_id="founder")`:
  - `campaigns_cancelled=1`, `jobs_cancelled=1`, `entries_withdrawn=1` (`rights_check_required`), `source_maps_deleted=1`, `offers_deleted=1`.
  - `is_entry_customer_eligible()` immediately returned **`False`**.
  - Independent `flipkart` `ProductSourceMap` (`1`) and `RetailerOffer` (`1`) strictly preserved.
  - Reuses existing `catalogue_service._record_audit()` for minimal non-content audit trail.
  - **`AFC11_REVOKE_DELETE_AND_PRESERVE_OTHER=PASS`**
- **Note on backups:** Historical DB backups/snapshots retain deleted data until rotated under retention policy; restore procedures must replay active revocation records before serving customers.
