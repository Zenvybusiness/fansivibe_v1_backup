# AFC-12A — Deletion & Restore Safety Report

**Date:** 2026-12-31

- `revoke_and_delete_source_data()` immediately cancels campaigns/jobs (fences stale workers), marks affected `catalogue_entries` as `rights_check_required` (`is_entry_customer_eligible()==False`), deletes revoked source's `product_source_map` / `product_observations` / `retailer_offers`, preserves independent retailers (`flipkart`), user wardrobe, and M3 knowledge, and logs minimal non-content audit via `_record_audit()`.
- **Backup limitation:** Historical DB backups/snapshots retain deleted source data until rotated; restore runbooks must replay active revocations before restoring customer traffic.
