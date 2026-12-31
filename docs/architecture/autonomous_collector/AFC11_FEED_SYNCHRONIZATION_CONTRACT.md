# AFC-11 — Feed Synchronization Contract

**Date:** 2026-12-31  
**Module:** [feed_sync.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/feed_sync.py)

- **Streaming CSV (`parse_csv_feed`):** Stable `source_product_id`, dedup, missing fields preserved as `None`, affiliate URL preserved verbatim.
- **XXE-safe XML (`parse_xml_feed`):** Explicitly rejects `<!DOCTYPE` / `<!ENTITY` declarations (zero new dependencies).
- **Partial/failed feed safety (`diff_feed_snapshot`):** Sets `mass_withdrawal_suppressed=True` and `withdrawn_ids=[]` whenever `feed_complete=False`.
- Live Admitad feeds remain **not activated** pending mobile-app approval.
