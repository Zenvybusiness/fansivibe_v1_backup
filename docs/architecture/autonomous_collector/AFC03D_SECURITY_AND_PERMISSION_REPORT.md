# AFC-03D — Security and Permission Report

**Date:** 2026-12-31  
**Scope:** Amazon India SiteStripe Short Link workflow, browser session safety, and promotional channel authorization.

---

## 1. Strict Security Boundaries Enforced
- **No credential extraction:** Browser cookies, passwords, OTP codes, local storage auth tokens, and session files are **never** exported, logged, committed, or transmitted to the backend.
- **No auth/challenge bypass:** Login, CAPTCHA solving, OTP entry, 2FA, and anti-bot challenges are **never** automated. Encountering any of these stops immediately (`LOGIN_EXPIRED` / `SECURITY_CHALLENGE`).
- **Loopback-only CDP:** Any future authorized CDP session binds exclusively to `127.0.0.1` on an ephemeral port using a dedicated founder-controlled browser profile — never the founder's personal daily profile or `0.0.0.0`.
- **No SSRF / unsafe URLs:** Every captured URL and expanded destination passes existing `validate_safe_url()` (HTTPS-only, public host enforcement).
- **No artificial affiliate traffic:** No automated click loops, hidden iframes, or repeated HTTP GET/HEAD probing of `amzn.to` links.
- **No live secrets in code or reports:** Zero Amazon passwords, API keys, or session cookies stored in repo or backup.

---

## 2. Permission & Compliance Gaps Requiring Founder Resolution

| Item | Status | Required Action |
|---|---|---|
| **Amazon permission for unattended SiteStripe automation** | **NOT PERMITTED** | Keep unattended automation **disabled**. Use founder-operated SiteStripe fallback until/unless Amazon provides written authorization or Creators API access is unlocked. |
| **Tracking ID `fansivibestor-21` channel approval** | **UNCONFIRMED** | Confirm in Amazon Associates Central that `fansivibestor-21` is approved for the intended promotional channel. *(Note: existing AFC-03A unit tests use placeholder `fansivibe-21`.)* |
| **Amazon Mobile Application Policy approval** | **REQUIRED BEFORE APP LAUNCH** | Ensure the Fansivibe mobile app is separately approved by Amazon Associates (Google Play / Apple App Store / Amazon Appstore listing, free download, no WebViews of Amazon, no price tracking/alerts/history, original content). |
| **Mandatory affiliate disclosure** | **REQUIRED IN UI** | Display *"As an Amazon Associate, I earn from qualifying purchases."* near customer-facing affiliate buying links. |
| **Creators API eligibility** | **PENDING** | Unlock after 10 qualifying sales / 30 days to replace manual SiteStripe with official programmatic links. |
