# AFC-09 — Discover Integration Report

**Date:** 2026-12-31  
- Reuses existing Discover architecture (`For You`, `Trending`, `Explore by Category`, `Complete Looks`) and `unified_catalogue_client.dart` offer gate without redesign.
- **Commercial vs noncommercial separation verified on PG16 (`fansivibe_afc09_test`):**
  - Family A commercial draft (`NOBERO-AFC09-01`) with sole unverified Amazon offer → excluded from `customer_view`, publish blocked.
  - Family A synthetic rights-cleared non-Amazon product (`SYNTH-FK-AFC09-01`) → eligible `buy_url`.
  - Family B noncommercial reference (`SYNTH-REF-AFC09-01`) → publishable with zero offers required.
- `demand_signal_available = False` preserved (no fabricated trend rankings or popularity).
- Live Admitad feeds remain **not activated** (mobile app approval pending).
