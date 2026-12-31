# AFC-12A — Source Governance Acceptance

**Date:** 2026-12-31

- 14-dimension fail-closed `RetailerPermissionProfile` verified: unknown source/permission returns `False`; non-matching `traffic_type` returns `False`.
- Amazon: `price_history_retention=False` (`0` rows written), `customer_publication=False`, `image_resize_or_modify=False`.
- Myntra: `image_resize_or_modify=False` (original-only), `virtual_tryon=False`, `feed_acquisition=False` (pending mobile-app approval).
- Live Admitad feeds and unattended Amazon discovery/SiteStripe remain **disabled**.
