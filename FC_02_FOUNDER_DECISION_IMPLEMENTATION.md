# FC-02 — Founder Product and Technical Decision Implementation Report

Date: 2026-12-28 | Branch: `main` | HEAD: `ae20b747e5019e227e066a2de7958303c04d5953`  
Pre-edit backup: `scratch/backup_fc02/` (`SHA256SUMS.txt` OK).  
**No commit, push, deployment, external account/bucket creation, credential creation, provider activation, model download, spending, or `0046` downgrade performed.**  
Public release status: **`NOT PRODUCTION READY`**.

## 1. Recorded Founder Decisions (`DEC-069`–`DEC-074`)

| FDR ID | Decision ID | Founder-Selected Direction | Original Technical Status | V1 Scope Applicability | Source / Config Changes Needed | Remaining Next Action (FC-03+) |
|---|---|---|---|---|---|---|
| **FDR-01** | `DEC-069` | Forward-only production migration policy (subject to safety verification) | `PG05 PARTIAL` (`FD-DB02` downgrade prohibited; `0046` guard intact) | **Included in V1 (forward-only)** | None — `0046_wardrobe_close02a_r1.py:90` already fails closed | Provision encrypted daily off-site PG backup schedule (`FD-P04D-01`: RPO 24h / RTO 4h / 30d) & staging restore drill |
| **FDR-03** | `DEC-070` | Cloudflare R2 for media storage (isolated staging acceptance first) | `MP05/MP09 PARTIAL` (adapter & fail-closed factory verified; live R2 untested) | **Included in V1 (staging-first)** | None — `storage.py:545` already forbids fake storage in staging/prod | Founder supplies isolated staging R2 credentials & bucket (`FC_03_PROVIDER_ACCEPTANCE_READINESS.md`) |
| **FDR-04** | `DEC-071` | Defer external VTON from V1 (`UX-P03` / `J28`) | `J28 PARTIAL` (mock/contract verified; external VTON off) | **Explicitly deferred from V1** | Set `FANSIVIBE_TRYON_ENABLED=false` & `FANSIVIBE_TRYON_PROVIDER=off` in V1 staging/prod env (verified fail-closed) | Revisit post-V1 if/when external VTON vendor budget & QA are approved |
| **FDR-05** | `DEC-072` | Retain built-in email/password auth; review Google & Apple Sign-In separately | Local JWT/Argon2/rate-limit/isolation PASS | **Built-in auth Included in V1; Social IdP deferred/optional** | None required for V1 email/password launch | Decide if Google/Apple Sign-In is desired later (**Apple Guideline 4.8 note:** Sign in with Apple is only mandatory if a third-party social login such as Google is enabled) |
| **FDR-06** | `DEC-073` | Evaluate production reasoning model before model selection or download | `test_live_ollama_reasoning_smoke` BLOCKED (`llama3.1:8b` not installed) | **Model selection pending evaluation** | None — zero model downloads performed | Review [PRODUCTION_REASONING_MODEL_EVALUATION.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_REASONING_MODEL_EVALUATION.md) & approve target model + acceptance test |
| **FDR-07** | `DEC-074` | Retain curated fashion discovery; evaluate live weather separately; live trends not required for V1 | `J08 PARTIAL` (DEC-060; zero fabricated trends or weather) | **Curated discovery Included in V1; Live trends deferred; Live weather pending eval** | None — `WeatherContext` optional everywhere | Optional post-V1 or separate weather-provider approval |

## 2. Verification Evidence Executed in FC-02

- **FDR-04 V1 VTON-off startup check:**
  - `validate_production_startup(Settings(environment="production", tryon_enabled=False, tryon_provider="off", ...))` → **`FDR04_VTON_OFF_PROD_STARTUP_OK=True`**.
  - `validate_production_startup(Settings(environment="production", tryon_enabled=True, tryon_provider="mock", ...))` → **rejected with `ValueError: Production requires FANSIVIBE_TRYON_PROVIDER='genlook' when Virtual Try-On is enabled.`**
- **FDR-03 R2 fail-closed check:** Inspected `backend/app/infrastructure/external/storage.py:545-575` (`create_storage_adapter`) — raises `StorageConfigurationError` when any required `R2_*` var is missing or when staging/production attempts non-R2 storage.
- **FDR-01 migration safety check:** Confirmed `backend/alembic/versions/0046_wardrobe_close02a_r1.py:90` refuses to drop `wardrobe_items.attributes` when populated (`RuntimeError`); `0049` wear attribution FK and `0052` head preserved; `backend/tests/test_pg_backup.py` + `test_tryon_reliability_and_security.py` → **`18 passed, 27 skipped (PG16 env not set in this quick check; all 27 passed in imp12_backend_full_junit.xml)`**.
- **FDR-05 social auth review:** `backend/app/api/routers/auth.py:54` defines `_SOCIAL_PROVIDERS = ("google", "apple")`. Built-in email/password auth covers V1 requirements; Google/Apple Sign-In are not required under App Store Guideline 4.8 as long as no third-party social login is activated.
- **FDR-06 hardware & Ollama inspection:** `20` CPU cores, `15 GiB` RAM (`6.9 GiB` available), `NVIDIA GeForce RTX 3050 6GB Laptop GPU` (`6,144 MiB` total / `5,792 MiB` free). Only `qwen3-vl:4b-instruct` (`3.3 GB`, `4.4B`, `Q4_K_M`, capabilities `["completion", "vision", "tools"]`) is installed. Noted existing config default drift: `settings.py:115` (`qwen2.5vl:3b`) vs `llm_backend.py:45` (`qwen3-vl:4b-instruct`) vs `settings.py:79` (`llama3.2-vision`).

## 3. Preserved Boundaries & Unresolved Decisions

- Preserved untouched: `FDR-12` (retailer/affiliate expansion), `FDR-13` (`7/7` K8–K14 dormant fail-closed), `FDR-14` (`DEC-061` wear-to-preference).
- Unresolved founder-controlled items: **`FDR-02` / `PG16` release authorization**, **`FDR-08`** (physical Android/iOS/TalkBack/VoiceOver/Xcode), **`FDR-09`** (Windows-only ingest tests), **`FDR-10`** (prod infra/TLS/monitoring/backup schedule/budget), **`FDR-11`** (legal/privacy review).
- Carried-forward local evidence gaps: valid-schema `POST /v1/outfits/generate` 2xx benchmark, `POST /v1/assistant/chat` benchmark, live browser E2E, live Android emulator loopback test, and 310 individual prose-row mapping (currently exact prefix totals + 64 individual `PA01–PA64` + 16 individual `PG01–PG16`).

## 4. FC-03 Readiness

**READY FOR FC-03** (isolated staging provider acceptance preparation complete in [FC_03_PROVIDER_ACCEPTANCE_READINESS.md](file:///home/tony/projects/fansivibe_v1_backup/FC_03_PROVIDER_ACCEPTANCE_READINESS.md)). FC-03 **not** started.
