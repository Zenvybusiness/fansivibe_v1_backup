# AFC-03C.1 — Compliance Remediation Report

**Date:** 2026-12-31  
**Zero migrations · Zero persistent DB writes · Zero live R2 writes · Zero duplicate engines.**

---

## Status of All Four Gaps (Reported Separately)

| # | Gap | Status | Exact Code Changes |
|---|---|---|---|
| **1** | **Amazon `OfferPriceHistory` writes** | **`PASS` (Code + Static Audit; PG16 host test pending)** | Added `is_amazon_retailer(slug, url)` in [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py). Guarded `OfferPriceHistory` inserts in **all 3 paths**: [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) (`add_offer`) and [repositories.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/infrastructure/db/repositories.py) (`_upsert_retailer_offer` insert & update). Existing historical records are untouched. Non-Amazon price history continues working normally. |
| **2** | **Server-side tracking ID (`fansivibestor-21`)** | **`PASS` (Fail-Closed Server Enforcement)** | Reused existing `Settings.amazon_associate_tag` (`AMAZON_ASSOCIATE_TAG`) in [settings.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/config/settings.py) (default `None` so missing config fails closed with `MISSING_TRACKING_ID_CONFIG`). [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) & [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py) **never** trust client-supplied `expected_tag` as authoritative and reject mismatched client tags (`422 TAG_MISMATCH`). Updated [test_afc03a_amazon_affiliate.py](file:///home/tony/projects/fansivibe_v1_backup/backend/tests/test_afc03a_amazon_affiliate.py) to `fansivibestor-21`. |
| **3** | **Mobile application approval gate** | **`PASS` (Default `NOT APPROVED` Enforced)** | Added `amazon_mobile_app_approved: bool = False` (`AMAZON_MOBILE_APP_APPROVED`) and `amazon_mobile_app_approval_evidence_ref: str | None = None` (`AMAZON_MOBILE_APP_APPROVAL_EVIDENCE_REF`) in [settings.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/config/settings.py). Effective approval requires **both** `True` and non-empty evidence ref. Separate from tracking ID config. Blocks customer-facing Amazon offers (`CHANNEL_NOT_APPROVED`, `customer_eligible=False`, `buy_url=None`) and commercial publish when no eligible offers remain, while preserving non-Amazon offers and draft/internal preview. |
| **4** | **Amazon Short Link destination trust boundary** | **`PARTIAL` (Fail-Closed Remediation `PASS`; Independent Resolver `BLOCKED` Externally)** | [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py) now separates `destination_verification_level` (`"unverified"`, `"founder_attested"`, `"independent"`, `"direct_url"`). Caller-supplied `expanded_destination_url` alone returns `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION` (`customer_eligible=False`, `buy_url=None`)—never misrepresented as independent verification. Zero automated redirect probing or artificial clicks. Full automated destination verification remains **externally blocked** until **Creators API** credentials are unlocked (10 qualifying sales / 30 days). |

## Remaining Environment Verification Notes
- Disposable PostgreSQL 16 (`docker`) and host Brave CDP (`/opt/brave.com/brave/brave-browser`) are not mounted inside the isolated sandbox; run the host PG16 check in `AFC03C1_FIRST_PRODUCT_ACCEPTANCE_GUIDE.md`.
- Do **not** set `AMAZON_MOBILE_APP_APPROVED=true` using simulated evidence.
