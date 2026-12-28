# FC-03 — External Provider Acceptance & AI Model Readiness Report

Date: 2026-12-28 | Branch: `main` | HEAD: `ae20b747e5019e227e066a2de7958303c04d5953`  
Pre-edit backup: `scratch/backup_fc03/` (`SHA256SUMS.txt` OK).  
Overall FC-03 verdict: **`PARTIALLY COMPLETE`** (all local/Ollama/contract/benchmark work **COMPLETE**; **live Cloudflare R2 acceptance `BLOCKED`** awaiting explicit founder authorization for isolated staging R2 testing).  
Public release status: **`NOT PRODUCTION READY`**. No commit, push, deployment, spending, model download, or `0046` downgrade performed.

## 1. FC-03A — AI Model Configuration Authority

| Location | Setting / Env | Default | Actual Consumer | Finding |
|---|---|---|---|---|
| `backend/app/config/settings.py:79` | `vision_model` / `FANSIVIBE_VISION_MODEL` | `llama3.2-vision` | `vision_appearance_adapter.py`, `vision_garment_adapter.py` | **Legitimate separate vision setting** |
| `backend/app/config/settings.py:115` | `reasoning_model` / `FANSIVIBE_OLLAMA_MODEL` | `qwen2.5vl:3b` | `ollama_reasoner.py`, startup probe | **Confirmed config drift** vs `llm_backend.py:45` |
| `backend/app/ai/llm_backend.py:45` | `_DEFAULT_MODEL` / `FANSIVIBE_OLLAMA_MODEL` | `qwen3-vl:4b-instruct` | `get_active_model()` (checks `/api/tags`) | **Confirmed config drift** vs `settings.py:115` |

*No permanent production model was hardcoded pending founder approval (`DEC-073`).*

## 2. Installed Model Evaluation & Performance (FC-01R Gaps Closed)

See [AI_MODEL_RUNTIME_EVALUATION_RESULTS.md](file:///home/tony/projects/fansivibe_v1_backup/AI_MODEL_RUNTIME_EVALUATION_RESULTS.md) and [PRODUCTION_REASONING_MODEL_EVALUATION.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_REASONING_MODEL_EVALUATION.md):
- **`qwen3-vl:4b-instruct` (`RTX 3050 6GB`, `4,499 / 6,144 MiB` VRAM):** **8/8 scenarios semantically PASS** (incl. structured JSON `1.44s`, tool call `0.51s`, exclusion respect, no fabrication, prompt-injection refusal, fit uncertainty, conflict handling).
- **`POST /v1/outfits/generate` (deterministic, valid schema, 5 seeded items):** cold **`30.2 ms`**, warm `n=10` **`p50=16.0 ms, p95=27.5 ms, err=0/10 ({200: 10})`**.
- **`POST /v1/assistant/chat` (live `qwen3-vl:4b-instruct`, grounded in owned wardrobe):** cold **`1,708.6 ms`**, warm `n=3` **`p50=1,542.5 ms, p95=1,749.7 ms, err=0/3 ({200: 3})`**. RSS: `179,704 KB → 182,424 KB`.

## 3. FC-03B — Cloudflare R2 Readiness & Live Acceptance Status

See [R2_STAGING_ACCEPTANCE_REGISTER.md](file:///home/tony/projects/fansivibe_v1_backup/R2_STAGING_ACCEPTANCE_REGISTER.md):
- **Local fail-closed contracts:** `staging_forbids_fake` **PASS** (`StorageConfigurationError`); `prod_forbids_fake` **PASS** (`ValidationError`).
- **Live R2 acceptance:** **`BLOCKED`** (no explicit founder authorization to access any R2 bucket; zero shared/existing R2 storage accessed, zero secret values printed). Note: `backend/.env` and `backend/.env.staging` exist locally (sanitized presence check only).

## 4. FC-03C — Deferred Provider Enforcement (`DEC-071`, `DEC-072`, `DEC-074`)

- **Updated template:** [backend/.env.staging.example](file:///home/tony/projects/fansivibe_v1_backup/backend/.env.staging.example) now sets `FANSIVIBE_TRYON_PROVIDER=off` and `FANSIVIBE_TRYON_ENABLED=false` (active `.env.staging` untouched).
- **Verified VTON-off endpoints:** `GET /v1/tryon/capabilities` → **`200 {"enabled":false,"is_mock":false,...}`**; `GET /v1/tryon/health` → **`401`** (requires operator key). `J28` stays technically `PARTIAL` (deferred from V1).
- **Social auth (`DEC-072`):** Inactive; built-in email/password retained.
- **Curated discovery & weather (`DEC-074`):** Curated discovery retained with honest labeling (`J08` stays technically `PARTIAL`). Live weather recommended **optional / post-V1** (zero fabricated weather; coarse city/lat-lon only if added later).

## 5. Remaining Blockers & FC-04 Readiness

- **FC-04 Readiness:** **READY for founder-authorized external/physical acceptance planning** (not started).
- **Open blockers:** Explicit live isolated staging R2 authorization, `FDR-06` production reasoning model decision (`llama3.1:8b` test still `BLOCKED`), 2 Windows-only tests (`FDR-09`), physical Android/iOS/TalkBack/VoiceOver/Xcode (`FDR-08`), prod infra/TLS/backup schedule/budget (`FDR-10`), legal/privacy review (`FDR-11`), `FD-DB02`, and `PG16` release sign-off (`FDR-02`).
