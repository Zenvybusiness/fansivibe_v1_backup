# AFC-11 — Retailer Permission Matrix

**Date:** 2026-12-31  
**Rule:** Unknown source or unknown permission always fails closed (`False`). Website/Instagram approval never authorizes `mobile_app`.

| Source | Feed Acq | Storage | Display | Img Transform | Price History | Affiliate Display | Publish |
|---|---|---|---|---|---|---|---|
| `amazon_in_assisted` | `False` | `True` | `False` | **`False`** | **`False`** | `False` (needs app approval + proof) | `False` |
| `admitad_myntra` | `False` (pending) | `False` | `False` | **`False` (original-only)** | `False` | `False` | `False` |
| `synthetic_authorized_feed` | `True` (test only) | `True` | `True` | `True` (test only) | `True` | `True` | `False` (Mode 2) |
