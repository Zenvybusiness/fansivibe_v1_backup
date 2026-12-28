# FC-06B.1 — Final Regression & GitHub Publication Report

Date: 2026-12-28 | Pre-edit backup: `scratch/backup_fc06b1/` (incl. `repo_head.bundle` 298.7 MiB; all 6 SHA-256 checksums OK)  
Initial `main` == `origin/main` == `ae20b747e5019e227e066a2de7958303c04d5953` (`ahead=0, behind=0`).  
Remote: `git@github.com:Zenvybusiness/fansivibe_v1_backup.git`.

## 1. Fresh Final Regression Baseline

- **Backend PG16 full suite (`fc06b1_backend_pg16_v2_junit.xml`, `fansivibe_test_admin` DB owner + `fansivibe_test_user` restricted role, rev `0052`, `faulthandler_timeout=120`):** **`5,724 passed, 0 errors, 12 skipped, 10 migration-schema-owner failures` (`17m41s`)**.
- **10 migration round-trip tests (`fc06b1_mig_owner_10_v2.log`, schema owned by `fansivibe_test_user` inside `fansivibe_test_admin`-owned disposable PG16):** **`10 passed in 11.69s`**. Combined backend result: **`5,734 passed, 0 real failures, 0 errors, 12 skipped`**.
- **Historical `0041` UserModel harness:** **`29/29 passed`** (preserved; `guard_0041.py` intact; `0046` downgrade never executed).
- **Flutter full suite (`fc06b1_flutter_full.log`, Flutter `3.35.7`):** `analyze --no-pub` **No issues found**; `test --no-pub --exclude-tags integration` **`2,793 passed, 4 skipped, 0 failed` (`1m44s`)**; `build web --no-pub` **PASS (`9.4s`)**; `build apk --debug --no-pub` **PASS (`2.3s`)**.
- **4/4 Opt-in live-HTTP Flutter integration tests (`fc06b1_live_http_flutter.log`, disposable PG16 + live FastAPI):** **`4/4 PASSED (43s, 0 skipped, 0 failed)`**.
- **Preserved live local Ollama (`qwen3-vl:4b-instruct`):** `8/8` semantic reasoning/tool eval, `S6` behavioral prompt-injection PASS, vision (`1/1`), multi-garment extraction (`1/1`), `digital_wardrobe_e2e` (`2/2`), `outfits/generate` (`p50=16.0ms`), `assistant/chat` (`p50=1,542.5ms`).

## 2. Recorded Founder Decision (`DEC-078` / `FDR-09`)

- V1 production deployment is **Linux-only**. Windows-specific implementation and platform-guarded tests (`test_registry_acl_probe_uses_path_not_literal_path`, `test_native_local_pipe_authenticates_actual_client_token`) remain preserved and technically `BLOCKED` on Linux (never falsely marked `PASS`).

## 3. Completion Classification

- **FC-06B.1 SOURCE CONSOLIDATION:** **COMPLETE**
- **FRESH FINAL BACKEND REGRESSION:** **PASS (`5,734 passed, 0 real failures, 0 errors, 12 skipped`)**
- **FRESH FINAL FLUTTER REGRESSION:** **PASS (`2,793 passed, 4 skipped, 0 failed` + `4/4` live-HTTP PASS)**
- **FINAL LOCAL BUILDS:** **PASS (Web `9.4s`, Android debug APK `2.3s`; iOS requires macOS/Xcode)**
- **FDR-09 LINUX V1 PRODUCTION SCOPE:** **APPROVED AND RECORDED (`DEC-078`)**
- **PHYSICAL PLATFORM ACCEPTANCE:** **`NOT VERIFIED` (`FDR-08`)**
- **LIVE R2 ACCEPTANCE:** **`BLOCKED` (`FDR-03` / `DEC-076`)**
- **PRODUCTION AI ACCEPTANCE:** **`PENDING` (`FDR-06`)**
- **PRODUCTION INFRASTRUCTURE ACCEPTANCE:** **`PARTIAL` (`FDR-10`)**
- **LEGAL AND STORE ACCEPTANCE:** **`PENDING` (`FDR-11`)**
- **PUBLIC RELEASE:** **`NOT PRODUCTION READY`**

*Final commit hashes & remote verification printed in the FC-06B.1 final report.*
