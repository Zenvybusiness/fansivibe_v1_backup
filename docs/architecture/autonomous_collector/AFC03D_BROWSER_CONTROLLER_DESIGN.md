# AFC-03D — Browser Controller Design

**Date:** 2026-12-31  
**Status:** **`DESIGNED & SIMULATED ONLY — LIVE AMAZON EXECUTION BLOCKED PENDING AUTHORIZATION`**

---

## 1. Playwright vs Chromium CDP Evaluation

| Criterion | Chromium / Brave CDP (Recommended) | Playwright |
|---|---|---|
| **Already installed in workspace?** | **Yes** (`/usr/bin/brave-browser`, reused by `backend/scripts/afc03a2_amazon_cdp.mjs`) | **No** (not installed in Python or Node; would add dependency + browser download) |
| **Determinism & selector control** | Full `Runtime.evaluate` / `Page.navigate` control with zero LLM calls | High (wrapper over CDP) |
| **Founder-controlled dedicated session** | Attach to founder-started dedicated profile over loopback (`127.0.0.1`) | Requires launch/connect boilerplate |
| **No new dependencies (Ponytail rule)** | **Zero new packages** | Adds Playwright dependency |

**Recommendation:** Use **Chromium / Brave CDP over `127.0.0.1`** if and when live execution is authorized. Do **not** install Playwright. Do **not** use `qwen3-vl:4b-instruct` for deterministic button interactions.

---

## 2. Deterministic 9-Step Sequence (No Qwen, No Auth Automation)

1. Receive verified canonical Amazon product URL (`https://www.amazon.in/dp/<ASIN>`), `ASIN`, optional `expected_variant_asin`, `expected_store_id`, and `expected_tracking_id` (`fansivibestor-21`, pending channel confirmation).
2. Navigate dedicated browser tab to the product URL.
3. Preflight DOM checks (fail-closed): no password/login form, no CAPTCHA challenge, SiteStripe wrapper present, DOM ASIN matches expected ASIN.
4. Locate SiteStripe **Get Link** button and open the affiliate link dialog.
5. Confirm configured **Store ID** and **Tracking ID** match expected values.
6. Select **Short Link** radio button (never default silently to Full Link).
7. Capture the Amazon-generated `amzn.to` / `amzn.in` Short Link.
8. Pass captured link to existing `verify_amazon_affiliate_link()` / `POST /entries/{entry_id}/offers/{offer_id}/verify-amazon` (never fabricate proof; internal destination recorded as provenance only, never automated click replay).
9. Return the verified Short Link record to the existing Combined Content Studio (`05 — COMMERCE`) draft workflow (`auto_publish=false`).

---

## 3. Fail-Closed Failure Handling Matrix

| Condition | Code | Behavior |
|---|---|---|
| SiteStripe unavailable | `SITESTRIPE_UNAVAILABLE` | Stop immediately; keep offer unverified; prompt founder fallback. |
| Login expired | `LOGIN_EXPIRED` | Stop immediately; never automate login/OTP; ask founder to sign in manually. |
| Security challenge / CAPTCHA | `SECURITY_CHALLENGE` | Stop immediately; never bypass or solve; wait for founder. |
| Tracking ID mismatch | `TRACKING_ID_MISMATCH` | Stop immediately; never save or substitute another tag. |
| Short-link generation unavailable | `SHORT_LINK_UNAVAILABLE` | Stop immediately; never silently substitute Full Link or plain `product_url`. |
| ASIN or variant mismatch | `ASIN_MISMATCH` / `VARIANT_MISMATCH` | Stop immediately; reject in both controller and `affiliate_verification.py`. |
| Destination verification unavailable | `UNVERIFIED_SHORT_LINK` | Stop fail-closed; block `customer_eligible=True`. |
| Browser layout changed | `BROWSER_LAYOUT_CHANGED` | Stop immediately; report missing selector; never guess with Qwen. |
| Duplicate product or offer | `IDEMPOTENT_DUPLICATE` | Return existing captured link for matching `(ASIN, tracking_id, "short")` without duplicating offers. |
| Source authorization unavailable | `SOURCE_AUTHORIZATION_UNAVAILABLE` | Refuse execution before opening browser or touching any page. |

**Invariant:** Never fabricate an affiliate link. Never silently substitute a normal product URL. Never auto-publish.

---

## 4. Reference Simulation Artifacts
- Python DOM state-machine harness (verified inside sandbox): `/home/tony/.gemini/antigravity-cli/brain/6ec21c09-b43f-4137-9f19-3589687cdf65/scratch/afc03d_sim_sitestripe_test.py`
- Host Brave CDP simulation script (ready to run against local `127.0.0.1` mock; Brave binary `/opt/brave.com/brave/brave-browser` not mounted inside isolated sandbox): `/home/tony/.gemini/antigravity-cli/brain/6ec21c09-b43f-4137-9f19-3589687cdf65/scratch/afc03d_sim_sitestripe_cdp.mjs`
