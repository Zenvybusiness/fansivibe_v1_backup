# AFC-03D — SiteStripe Automation Feasibility Report

**Date:** 2026-12-31  
**Retailer:** Amazon India (`amazon.in`)  
**Expected Tracking ID:** `fansivibestor-21` *(subject to founder confirmation for intended promotional channel — note prior test fixtures used `fansivibe-21`)*  
**Overall Verdict:** **`UNATTENDED AUTOMATION: NOT PERMITTED (BLOCKED)` · `BROWSER-ASSISTED MANUAL SITESTRIPE: PERMITTED & READY`**

> **Core rule:** Technical feasibility is **not** authorization. No live Amazon interactions were performed during AFC-03D.

---

## 1. Policy Findings (`affiliate-program.amazon.in`)

| Topic | Policy Status | Evidence & Impact |
|---|---|---|
| **Browser-assisted SiteStripe link generation** | **Permitted** | SiteStripe is Amazon's official built-in toolbar for approved associates to generate Special Links (including Short Links) while manually browsing `amazon.in`. |
| **Unattended SiteStripe interaction** | **Not Permitted** | Amazon India's Associates Program Operating Agreement and Participation Requirements prohibit automated robots, spiders, scrapers, or unauthorized software interacting with Amazon sites to extract data or drive front-end workflows. Amazon's Agent Terms further require explicit self-identification and forbid disguising automated browsers/scripts as human sessions. |
| **Authenticated browser session reuse (for automation)** | **Not Permitted** | Reusing an authenticated founder session in headless/unattended scripts violates automated access restrictions and introduces credential/account-termination risk. Founder-operated interactive browsing remains allowed. |
| **Amazon-generated short affiliate links (`amzn.to`)** | **Permitted** | Official SiteStripe Short Links (`amzn.to`) are authorized Special Links with embedded Associate tracking and satisfy Amazon's linking transparency requirement (*"You will not use a link shortening service in a manner that makes it unclear that you are linking to an Amazon Site"*). |
| **Short-link destination verification** | **Restricted (No automated clicks)** | Automated scripts/bots repeatedly following `amzn.to` redirects risk triggering Amazon's artificial click/traffic prohibitions (click fraud / 24h cookie-window abuse). Verification must rely on format checks + single human/capture provenance or future official API — never automated redirect loops. |
| **Mobile application promotional permissions** | **Requires Separate Approval** | Amazon India's Mobile Application Policy requires **separate approval** for mobile apps (and recommends a dedicated Associates account/tracking ID). Eligible apps must be free on Google Play / Apple App Store / Amazon Appstore, contain substantive original content, never host Amazon pages in WebViews, never emulate Amazon's shopping app, and never offer price tracking/alerts/history. Violations cause automatic Operating Agreement termination. |

---

## 2. Feasibility vs Authorization Decision Matrix

| Capability | Technically Feasible? | Authorized Today? | Decision |
|---|---|---|---|
| Founder manually opens `amazon.in`, clicks SiteStripe Get Link → Short Link, pastes into Studio (`05 — COMMERCE`) | Yes | **Yes** | **Active baseline (preserved)** |
| Local CDP controller reading a **founder-operated** browser page (no login/CAPTCHA/OTP automation, no unattended loop) | Yes (`Brave CDP` already installed) | **Not authorized for unattended use** | **Gated behind explicit Amazon policy/written approval** |
| Unattended headless SiteStripe batch link generator | Yes | **No (Prohibited)** | **Blocked — do not run live** |
| Automated HTTP GET/HEAD expansion of `amzn.to` links | Yes | **No (Risk of artificial affiliate clicks)** | **Blocked — use capture-time attestation** |
| Future Creators API / PA-API programmatic links | Yes | **Pending (10 qualifying sales / 30 days)** | **Long-term compliant automation path** |

---

## 3. Exact Blockers Preventing Unattended Automation
1. **No Amazon permission for unattended SiteStripe automation:** Operating Agreement & automated access restrictions prohibit bots/headless browsers operating SiteStripe.
2. **No Creators API credentials:** Account does not yet have API credentials (requires 10 qualifying sales / 30 days).
3. **Channel authorization unconfirmed for `fansivibestor-21`:** Founder must confirm whether `fansivibestor-21` is registered and approved for the **mobile app** promotional channel (vs website/social) under Amazon's Mobile Application Policy.
4. **No non-click automated expansion API for `amzn.to`:** Without API access, blindly expanding short links risks generating artificial affiliate clicks.

## 4. Recommended Path Forward
- **Now:** Preserve the founder-operated SiteStripe **Short Link** fallback in Combined Content Studio (`05 — COMMERCE`) reusing `affiliate_verification.py`, `catalogue_service.py`, and `admin_catalogue.py`.
- **Do not** run unattended live Amazon CDP automation unless Amazon grants explicit written authorization.
- **Next milestone:** Confirm `fansivibestor-21` channel approval (especially Google Play / mobile app status), then switch to **Creators API** once eligible (10 qualifying sales / 30 days).
