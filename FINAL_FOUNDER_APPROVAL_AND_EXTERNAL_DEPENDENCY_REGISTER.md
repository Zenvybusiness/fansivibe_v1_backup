# Final Founder Approval & External Dependency Register

Date: 2026-12-28 | **Authoritative consolidated list — public release remains `NOT PRODUCTION READY`.**

| ID | Decision / Dependency | Status | Exact Required Action / Authorization | Affected Gates |
|---|---|---|---|---|
| **FDR-01** | Forward-only migration policy (`DEC-069` / `FD-DB02`) | **Policy Approved** | Operationalize encrypted daily off-site backup (`FD-P04D-01`) | `PG05`, `PG15` |
| **FDR-02** | Final release authorization | **BLOCKED** | Explicit founder sign-off after all mandatory gates pass | **`PG16`** |
| **FDR-03** | Cloudflare R2 (`DEC-070`, `DEC-076`) | **Blocked (live)** | Authorize isolated staging bucket & run [R2_STAGING_ACCEPTANCE_REGISTER.md](file:///home/tony/projects/fansivibe_v1_backup/R2_STAGING_ACCEPTANCE_REGISTER.md) | `PG06`, `PG07`, `PG12`, `PG14` |
| **FDR-04** | External VTON (`DEC-071`, `J28`) | **Deferred from V1** | Keep `FANSIVIBE_TRYON_ENABLED=false` & `FANSIVIBE_TRYON_PROVIDER=off` | `PG02` (scoped) |
| **FDR-05** | Built-in auth vs Social IdP (`DEC-072`) | **Decided (built-in)** | Keep email/password only; Google/Apple deferred (Guideline 4.8 satisfied) | `PG06`, `PG11` |
| **FDR-06** | Production AI model (`DEC-073`, `DEC-075`) | **Dev/staging approved; Prod PENDING** | Select final prod reasoning/vision model & approve smoke test (`llama3.1:8b` still `BLOCKED`) | `PG03`, `PG09`, `PG10`, `PG12` |
| **FDR-07** | Curated discovery & live weather (`DEC-074`, `DEC-077`) | **Live deferred from V1** | Keep curated labels & zero fabricated weather | `PG02` (scoped) |
| **FDR-08** | Physical Android/iOS, camera (`J23`), TalkBack/VoiceOver, Xcode | **NOT VERIFIED** | Execute [PHYSICAL_DEVICE_AND_ACCESSIBILITY_TEST_PLAN.md](file:///home/tony/projects/fansivibe_v1_backup/PHYSICAL_DEVICE_AND_ACCESSIBILITY_TEST_PLAN.md) on real hardware + macOS | `PG02`, `PG11`, `PG12`, `PG14` |
| **FDR-09** | Windows-only ingest tests (`test_gg3_o2_operational_ingest.py`) | **BLOCKED (Linux)** | Confirm Linux-only prod deployment (waive) or run on Windows host | `PG06`, `PG12` |
| **FDR-10** | Prod infra, DB, DNS/TLS/WAF, monitoring, backups, budget, SLOs | **PENDING** | Select hosting tier & approve budget (`FC_04_FOUNDER_INFRASTRUCTURE_DECISION_REGISTER.md`) | `PG06`, `PG09`, `PG10`, `PG13`–`PG15` |
| **FDR-11** | Legal, privacy, entity info & store disclosures | **PENDING** | Supply placeholders in `CUSTOMER_PRIVACY_AND_LEGAL_READINESS_REGISTER.md` & complete legal review | `PG07`, `PG14`, `PG16` |
| **FDR-12–14** | Retailer/affiliate, K8–K14 gates, wear-to-preference promotion | **Out of V1 / Dormant** | Do not activate without separate future approval | None (V1) |
