# AFC-03A — Manual Amazon Affiliate Verification Contract

**Date:** 2026-12-30  
**Module:** [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py)  
**Migration impact:** **None** (reuses `retailers.affiliate_network`, `retailers.affiliate_url_template`, `retailer_offers.affiliate_url`, `catalogue_audit_events`).

## Deterministic Verification Rules (`verify_amazon_affiliate_link`)
1. Empty link → `MISSING_AFFILIATE_LINK` (`customer_eligible=False`).
2. Non-HTTPS or SSRF/unsafe IP → `INVALID_URL`.
3. Shortened URL (`amzn.to`, `amzn.in`, `a.co`) without `expanded_destination_url` → `UNVERIFIED_SHORT_LINK` (never trusted solely by domain).
4. Destination host not in `amazon.in` / `www.amazon.in` / `m.amazon.in` → `INVALID_DESTINATION`.
5. ASIN mismatch vs original URL → `ASIN_MISMATCH`; vs `expected_variant_asin` → `VARIANT_MISMATCH`.
6. Tracking `tag` mismatch when `expected_tag` configured → `TAG_MISMATCH`.
7. Without explicit `founder_confirmed=True` → `PENDING_FOUNDER_CONFIRMATION`.
8. All checks passed + `founder_confirmed=True` → **`VERIFIED`** (`customer_eligible=True`).

## Multi-Offer Gate (`filter_customer_eligible_offers`)
- `rights_takedown=True` overrides **all** offers immediately (`commercial_blocked=True`).
- Unverified Amazon offer excluded while valid non-Amazon HTTPS offers remain eligible (`commercial_blocked=False`).
- Sole unverified Amazon offer blocks commercial publish (`commercial_blocked=True`).
