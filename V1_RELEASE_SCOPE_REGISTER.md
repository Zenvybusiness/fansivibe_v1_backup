# Fansivibe V1 Release Scope Register

Date: 2026-12-28 | HEAD: `ae20b747` | Authoritative baseline: `D01–D08`, `DEC-054`–`DEC-074`  
*Separate from the original D01–D08 expected-product architecture — zero original requirements deleted or renamed.*

## 1. Release Scope Classification Summary

| Area / IDs | Original Implementation Verdict | Original Technical Acceptance | V1 Release Applicability | Founder Deferral | Remaining Work / Release Implication |
|---|---|---|---|---|---|
| **All 5 Tabs (`227/227` features)** — Home (`27`), Discover (`47`), AI Stylist (`58`), My Looks (`44`), Me (`51`) | `COMPLETE` | `227/227` local/PG16/live-HTTP | **Included in V1** (except items noted below) | None | Physical Android/iOS QA & iOS Xcode build (`FDR-08`) |
| **Shared Intelligence (`41/41` M2–M5, `8/8` QG)** | `COMPLETE` | `PASS` (digest `f36119c1...` intact) | **Included in V1** | None | Prod reasoning model selection (`FDR-06`) |
| **Systems (`S01–S24`), Domains (`DD01–DD24`), `CC01–CC18`, `CF01–CF18`, 10 cross-tab** | `COMPLETE` | `PASS` (local/PG16/live-HTTP) | **Included in V1** | None | Staging/prod infra (`FDR-10`) |
| **Database Migrations (`0001→0052`, `FD-DB02`)** | `COMPLETE` (`0046` guarded) | `PG05 PARTIAL` (`0046` downgrade never run) | **Included in V1 (forward-only policy, `FDR-01`)** | No downgrade below `0047` | Prod encrypted daily backup schedule (`FD-P04D-01`) |
| **Media Storage (`Cloudflare R2`, `FDR-03`)** | `COMPLETE` (adapter/fail-closed) | `PARTIAL` (fake/local verified only) | **Included in V1 — requires external acceptance** | None | Staging/prod R2 bucket & live acceptance (`FC-03`) |
| **External Virtual Try-On (`J28`, `UX-P03`, `FDR-04`)** | `COMPLETE` (mock/contract) | **`PARTIAL`** (external provider off) | **Explicitly deferred from V1** | **Yes (`DEC-071`)** | Keep `FANSIVIBE_TRYON_ENABLED=false` & `FANSIVIBE_TRYON_PROVIDER=off` |
| **Built-in Email/Password Auth (`FDR-05`)** | `COMPLETE` | `PASS` (local/PG16/`fc01r`) | **Included in V1** | None | Prod TLS/secrets/rate-limit monitoring (`FDR-10`) |
| **Google & Apple Sign-In (`FDR-05`)** | `COMPLETE` (UI + contract) | `NOT ACTIVATED` | **Deferred / optional for V1** (no third-party social login active) | **Yes (`DEC-072`)** | Review separately before activating any social login (App Store 4.8) |
| **Production Reasoning Model (`FDR-06`)** | `COMPLETE` (adapter) | `BLOCKED` (`llama3.1:8b` missing) | **Requires founder decision** | None | Approve target model & acceptance test (`PRODUCTION_REASONING_MODEL_EVALUATION.md`) |
| **Curated Fashion Discovery (`J08`, `DEC-060`, `FDR-07`)** | `COMPLETE` | `PASS` (curated, honest labels) | **Included in V1 with approved limitations** | None | Live trend providers deferred |
| **Verified Live Trend Providers (`J08`, `DEC-060`, `FDR-07`)** | N/A (not activated) | **`PARTIAL`** (no live trend feed) | **Explicitly deferred from V1** | **Yes (`DEC-074`)** | Post-V1 if approved |
| **Live Weather Provider (`FDR-07`)** | Optional `WeatherContext` | `PASS` (graceful unavailable) | **Explicitly deferred from V1** | **Yes (`DEC-077`)** | Zero fabricated weather; customer-provided context retained |
| **Physical Camera (`J23`) & Android/iOS (`PR16`/`PR17`)** | `COMPLETE` (code/debug APK/web) | **`NOT VERIFIED`** | **Requires physical-device acceptance** | None | Real Android/iOS camera, TalkBack/VoiceOver, Xcode (`FDR-08`) |
| **Windows Ingest Broker (`test_gg3_o2_operational_ingest.py`)** | `COMPLETE` (guards intact) | **`BLOCKED`** (2 Windows-only tests) | **Requires founder decision (`FDR-09`)** | Conditional | Only required if Windows broker is deployed |
| **Retailer/Affiliate Comparison (`FDR-12`)** | Foundation only | Out of V1 scope | **Explicitly deferred from V1** | Yes (existing) | Separate future scope |
| **K8–K14 Guidance Gates (`FDR-13`)** | `7/7 dormant_fail_closed` | `PASS` (dormant) | **Deferred (dormant)** | Yes (existing) | Keep dormant until founder approval receipts |
| **Wear-to-Preference Promotion (`FDR-14` / `DEC-061`)** | `meaning="observation"` | `PASS` (safeguarded) | **Deferred (observation-only)** | Yes (existing) | No silent promotion |
| **Prod Infra, Legal & Go-Live (`FDR-10`, `FDR-11`, `PG16`)** | Runbooks/Docker/backup script | `PARTIAL` / `BLOCKED` | **Requires production acceptance & founder sign-off** | None | Mandatory before public release |
