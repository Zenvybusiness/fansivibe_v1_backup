# Final Founder Decision Register

Date: 2026-12-28 | HEAD: `ae20b747`  
All independently executable implementation and verification tasks (IMP-01–IMP-14, FC-01/FC-01R, FC-02) are complete. **`FDR-01`, `FDR-03`, `FDR-04`, `FDR-05`, `FDR-06`, and `FDR-07` now have founder-selected directions recorded in `DECISIONS.md` (`DEC-069`–`DEC-074`) and `FC_02_FOUNDER_DECISION_IMPLEMENTATION.md`.** Remaining actions are external credentials, hardware, infrastructure, legal sign-off, and final go-live authorization.

## 1. Release-Critical Blockers

| ID | Decision Required | Current Situation | Recommended Option | Risk if Deferred |
|---|---|---|---|---|
| **FDR-01** | **FD-DB02 — Migration `0046` downgrade policy** | `0046` downgrade is restricted; deployment history/downgrade floor unresolved; never executed | Keep `0046` forward-only in production (rely on `pg_dump`/`pg_restore` + forward-fix migrations) | Blocks any rollback plan relying on `alembic downgrade` below `0047` |
| **FDR-02** | **Founder release authorization (`G16`)** | All local/PG16/live-Ollama gates verified; prod launch not authorized | Authorize launch only after FDR-03–FDR-08 close (or waive specific non-blocking items in writing) | No production launch permitted |

## 2. External Provider Authorizations

| ID | Provider / Requirement | Current Situation | Recommended Option | Cost / Resource Implication |
|---|---|---|---|---|
| **FDR-03** | **Cloudflare R2 live media storage** | Fake/local storage verified; no isolated R2 bucket credentials provided | Provision staging/prod R2 buckets with least-privilege keys & run live upload/delete/presign check | Low metered R2 storage/egress |
| **FDR-04** | **External VTON provider (`UX-P03` / `J28`)** | Mock/contract/reliability verified; `flutter_to_fastapi_integration_test.dart` PASS (`3/3`) | Keep disabled (`FANSIVIBE_TRYON_PROVIDER=off`) for v1 launch, OR authorize test credit budget for live provider QA | Per-image GPU/API cost |
| **FDR-05** | **External Identity Provider (IdP)** | Local JWT/Argon2 auth & session store verified | Confirm whether v1 launches with built-in email/password auth or requires Google/Apple Sign-In | Dev/OAuth app setup |
| **FDR-06** | **Live Ollama `llama3.1:8b` reasoning smoke test** | `qwen3-vl:4b-instruct` installed & 4/4 live vision/extraction tests PASS; `llama3.1:8b` absent | Either authorize pulling `llama3.1:8b` (~4.9 GB) to run `test_live_ollama_reasoning_smoke`, or re-baseline to the approved prod reasoning model | Disk/VRAM only |
| **FDR-07** | **Live weather & trend providers (`DEC-060` / `J08`)** | Graceful degradation verified; no live trend provider active | Keep curated/editorial trends separated from measured trends for v1; authorize providers separately when ready | API subscription cost |

## 3. Physical-Device & Platform Requirements

| ID | Requirement | Current Situation | Recommended Option |
|---|---|---|---|
| **FDR-08** | **Physical Android & iOS QA (`J23` / `PR16` / `PR17`)** | Web & Android debug APK builds PASS; no physical devices or macOS/Xcode available on Linux host | Execute camera capture, permissions, background/resume, TalkBack/VoiceOver, and iOS Xcode signing on real devices |
| **FDR-09** | **Windows-only ingest tests (`test_gg3_o2_operational_ingest.py`)** | 2 Windows named-pipe/ACL tests skipped on Linux (guards intact) | Run on an authorized Windows host only if Windows local ingest broker is used in production |

## 4. Infrastructure, Budget, Legal & Optional Expansions

- **FDR-10 (Prod infra & monitoring):** Approve hosting, TLS/domain, daily encrypted backup storage/schedule (FD-P04D-01: RPO 24h / RTO 4h / 30d retention), alerting, and monthly budget.
- **FDR-11 (Legal & privacy):** Jurisdiction-specific Terms, Privacy Policy, consent copy, and data-retention review.
- **FDR-12 (Optional future expansion — NOT v1 blocker):** Buyhatke-style multi-retailer offer comparison & affiliate redirects (separate approved scope).
- **FDR-13 (K8–K14 guidance gates):** Remain `7/7 dormant_fail_closed` until founder-issued approval receipts exist.
- **FDR-14 (DEC-061 wear-to-preference suggestions):** Keep wear strictly `meaning="observation"` until founder approves any customer-reviewed suggestion rule.
