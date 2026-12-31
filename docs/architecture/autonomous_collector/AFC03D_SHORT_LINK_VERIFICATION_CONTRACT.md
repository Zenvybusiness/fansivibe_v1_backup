# AFC-03D — Short-Link Verification Contract

**Date:** 2026-12-31  
**Reused Production Engine:** [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py), [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py), [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py)  
**Migration Impact:** **None** (persisted in existing `retailer_offers.affiliate_url`, `catalogue_entries.extension_payload["amazon_affiliate_verifications"]`, and `catalogue_audit_events`).

---

## 1. Required Verification Record Fields

Every verified Amazon Short Link record preserves:

| Field | Visibility | Description |
|---|---|---|
| `original_product_url` | Internal / Offer | Verified canonical `https://www.amazon.in/dp/<ASIN>` URL |
| `verified_asin` | Internal | 10-character uppercase ASIN extracted from original URL |
| `variant_id` / `expected_variant_asin` | Internal | Exact selected variant identity (changing it invalidates verification) |
| `affiliate_url` (**customer `buy_url`**) | **Customer-facing** | Verified Amazon-generated Short Link (`https://amzn.to/...` or `https://amzn.in/...`) |
| `expanded_destination_url` | **Internal ONLY** | Expanded `amazon.in/dp/<ASIN>?tag=<id>` URL used for internal check; **never exposed as customer `buy_url`** |
| `expected_tracking_id` | Internal | Configured Associates Tracking ID (proposed: `fansivibestor-21`, pending founder channel confirmation) |
| `link_generation_method` | Internal | `manual_sitestripe_short_link` (active) · `assisted_cdp_short_link` (gated/simulated only) · `creators_api` (future) |
| `verified_at` | Internal | ISO-8601 UTC timestamp |
| `verification_status` | Internal / Studio | `VERIFIED`, `PENDING_FOUNDER_CONFIRMATION`, `UNVERIFIED_SHORT_LINK`, `PENDING_REVERIFICATION`, `ASIN_MISMATCH`, `VARIANT_MISMATCH`, `TAG_MISMATCH`, `INVALID_URL`, `INVALID_DESTINATION`, `MISSING_AFFILIATE_LINK` |
| `evidence_ref` | Internal | Audit event ID / capture provenance reference (e.g., `catalogue_audit_events.id` or manual capture note) |

---

## 2. Customer-Facing Link Rule
- Customer-facing `buy_url` **MUST** equal the verified Amazon-generated **Short Link** (`https://amzn.to/...` / `https://amzn.in/...`) when `customer_eligible == true`.
- `expanded_destination_url` **MUST** remain internal only.
- Unverified Amazon offers return `buy_url = null` and `customer_eligible = false` (never falling back to `product_url`).

---

## 3. Trust Boundary: Founder-Supplied Expanded Destination
- **Do NOT trust a founder-supplied `expanded_destination_url` alone as cryptographic proof** that an arbitrary short link resolves to that destination.
- In current `affiliate_verification.py`, `verify_amazon_affiliate_link()` requires `expanded_destination_url` + matching ASIN + matching variant ASIN + matching `tag` + explicit `founder_confirmed=True`. This prevents accidental typos/mismatches, **not** malicious or mis-copied short links.
- **Permitted verification without artificial affiliate clicks:**
  1. Do **not** run automated HTTP GET/HEAD redirect expansion against `amzn.to` (risks triggering Amazon artificial-click detection and 24-hour cookie distortion).
  2. When Amazon's SiteStripe toolbar generates a Short Link on the active `amazon.in/dp/<ASIN>` page, record the active page URL as `expanded_destination_url` **only** alongside `link_generation_method`, `verified_at`, `evidence_ref`, and explicit founder attestation (`founder_confirmed=True`).
  3. **Authoritative automated resolution proof** is deferred until official **Creators API / PA-API** credentials are active.

---

## 4. Preserved Gates (Zero Regressions)
- **Rights gate:** `rights_takedown=True` overrides all offers (`commercial_blocked=True`).
- **Publication gate:** Sole unverified Amazon offer blocks commercial publish (`validate_entry_payload(..., for_publish=True)`). Valid non-Amazon offers remain publishable while excluding unverified Amazon offers.
- **Invalidation gate:** Editing `product_url`, `affiliate_url`, or `variant_id` immediately invalidates verification (`PENDING_REVERIFICATION`).
- **Customer eligibility gate:** Flutter `unified_catalogue_client.dart` reads backend-gated `buy_url` and returns `null` when `customer_eligible == false`.
- **Mandatory disclosure:** Display *"As an Amazon Associate, I earn from qualifying purchases."* near customer-facing affiliate links.
