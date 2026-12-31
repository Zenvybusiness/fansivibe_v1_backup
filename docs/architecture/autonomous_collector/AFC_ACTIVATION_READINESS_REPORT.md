# FANSIVIBE — AFC Operational Activation Readiness Report

- **Date:** 2026-12-31
- **Status:** **`READY FOR FOUNDER ACTIVATION DECISION`** *(stopped at the activation approval gate — zero persistent migrations, zero live R2 writes, zero persistent campaign execution, zero commits/pushes)*
- **Preserved Milestone Statuses:**
  - `AFC-12F` (Operational Autonomous Fashion Collector): **`PASS`** (disposable PG16 `30/30` + real Qwen3-VL + lease recovery + revocation)
  - `AFC-12B` (Customer App & Physical Android Walkthrough): **`PARTIAL PASS`**
  - `AFC-12C` (Commercial Affiliate / Amazon / Admitad): **`BLOCKED`**
  - `AFC-13`: **`NOT STARTED`**

---

## 1. Visual Intelligence Resource Policy & Mandatory Eligibility Gate
- **Reused model:** Pinned local `qwen3-vl:4b-instruct` (`num_ctx=4096`, `num_predict=120`, zero new model downloads).
- **Shared GPU coordinator audit:** No global cross-process GPU coordinator currently exists between interactive AI Stylist ([llm_backend.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/llm_backend.py)) and the AFC worker. Per instructions, unrelated Stylist infrastructure was **not** modified.
  - **Architectural dependency noted:** Cross-process Stylist-priority preemption requires a future shared GPU lock/queue contract coordinated with the cofounder owning `llm_backend.py`.
- **Implemented inside AFC:**
  - [orchestration_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/orchestration_service.py#L419-L492): Added worker-local `_VISUAL_ASSESS_SEM = threading.Semaphore(1)` and `assess_image_visual_relevance()` enforcing max `1` concurrent assessment with explicit fail-closed statuses: `passed`, `rejected_irrelevant`, `uncertain_needs_review`, `deferred_gpu_busy`, `deferred_gpu_unavailable`, `assessment_error`.
  - [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py#L402-L429): Added `_is_visual_eligibility_satisfied()` and enforced it in **both** `is_entry_customer_eligible()` and `publish_entry()` (`422 VISUAL_ELIGIBILITY_REQUIRED`). Even founder approval cannot accidentally publish a `wikimedia_commons` reference without `status == "passed"`.
- **Note:** Interactive `visual_assess_fn` is passed explicitly in worker runners pending founder GPU-priority approval.

## 2. Existing Collection Center Operator Evidence
- Reused existing DEC-082 Combined Content Studio → Advanced Management → Collection Center ([app.js](file:///home/tony/projects/fansivibe_v1_backup/admin_studio/public/app.js#L1203)):
  - `#cmp-src` includes `wikimedia_commons (noncommercial CC/PD)`.
  - `POST /campaigns` auto-enqueues a discovery job for `wikimedia_commons` with **zero founder-supplied individual URLs**.
  - Existing pause, resume, `run-next`, review, and publish controls reused (no parallel admin UI).
- `node --check admin_studio/public/app.js` → **`APP_JS_OK`**.
- **Prior Brave 158 CDP evidence reused:** `docs/architecture/autonomous_collector/afc10_2_acceptance/01_control_center_campaigns.png` (`CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`). A live Brave click-through specifically for the new `wikimedia_commons` option was **not** re-run in this turn.

## 3. Scheduled Operation & Maintenance Readiness
- **Reused AFC-12F verified evidence ([AFC12F_OPS_EVIDENCE.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC12F_OPS_EVIDENCE.json)):**
  - `30/30` genuine CC/PD attributed references acquired via persistent worker (`0` auto-published), `30/30` real image bytes downloaded (`37,571,151` bytes), expired lease recovered (`crashed-worker-01` → `afc12f-worker-02`), dedup rerun `duplicate_count=6` (`31 → 31`).
  - `revoke_and_delete_source_data("wikimedia_commons")`: cancelled `1` campaign / `8` jobs, withdrew `30` entries / `30` visual items / `30` assets (`0` remaining local files), revoked API → `404`, independent `FK-INDEP-001` → `200`.

## 4. Persistent PostgreSQL Readiness Audit (STRICTLY READ-ONLY)
- **Container / host:** `fansivibe-vc03-postgres16` (`127.0.0.1:55433`, **no credentials printed**)
- **Intended database:** `fansivibe_catalogue_dev` (owner: `fansivibe_catalogue_migrator`, app role: `fansivibe_catalogue_app`)
- **Current Alembic revision:** **`0054`**
- **Required migration chain:** `0054` → **`0054b_appearance_asset_roles`** → **`0055_acquisition_orchestration`**
  - **IMPORTANT:** Untracked migration `0056_password_reset_tokens` also exists in `backend/alembic/versions/` with `down_revision = "0055_acquisition_orchestration"`. To avoid unintentionally applying cofounder auth schema changes, run **`alembic upgrade 0055_acquisition_orchestration`** explicitly (not `upgrade head`) unless `0056` is also approved.
- **Existing row counts:**
  - `catalogue_entries`: `0`
  - `products`: `0`
  - `retailer_offers`: `0`
  - `visual_items`: `0`
  - `visual_assets`: `0`
  - `visual_provenance`: `0`
  - **`users`: `4`** *(non-empty user table — mandatory `pg_dump` backup required before migrating)*
- **Rollback / recovery strategy:** Take verified `pg_dump -Fc` snapshot before migrating; downgrading `0055_acquisition_orchestration` drops `acquisition_campaigns` / `acquisition_jobs` (lossy for campaign/job history once populated).

## 5. R2 Storage Readiness Audit (Read-Only)
- **Existing adapter:** [production_visual_asset_storage.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/infrastructure/external/production_visual_asset_storage.py) reusing `ObjectStoragePort` (Cloudflare R2 in staging/production, local/fake in dev/tests).
- **Deterministic object keys:** `visuals/{provider}/{provider_asset_id}/original.{jpg|png|webp}` and `.../thumbnail.{jpg|png|webp}` (bounded `15 MB` guard, SHA-256 checksum verified).
- **Estimated storage (using AFC-12F real average `~1.25 MB/image`, `37.57 MB / 30 images`, plus ~`15%` thumbnail overhead ≈ `1.44 MB/ref`):**
  - `100` references: **`~144 MB`** (`~0.14 GB`)
  - `400` references: **`~576 MB`** (`~0.56 GB`)
  - `1,000` references: **`~1.44 GB`**
- **Required authorization:** Founder must explicitly authorize R2 bucket/prefix writes, cache-invalidation/CDN purge behavior for revoked assets, and `AFC_LOCAL_VISUAL_DIR` vs live R2 cutover. **Zero live R2 objects were touched.**

## 6. Proposed Initial Persistent Collection Campaign (NOT EXECUTED)
- **Mode:** `mode_2` (autonomous collection + mandatory founder approval, **zero auto-publish**)
- **Source:** `wikimedia_commons` (noncommercial CC/PD only; Amazon, Admitad, Myntra remain **disabled**; zero prices/ASINs/affiliate links)
- **Mandatory gates:** canonical taxonomy + license/attribution allowlist + image magic bytes/dimensions/SHA-256/perceptual `aHash` + M3 enrichment + **`_visual_assessment.status == "passed"`**
- **Target allocation (`100` references total — quality gates never weakened to hit counts):**

| Canonical Category | Target | Primary Wikimedia Source |
|---|---:|---|
| `Clothing` | `25` | `Category:Dress shirts`, `Category:Jackets`, `Category:Trousers` |
| `Hairstyles` | `20` | `Category:Short hair`, `Category:Curly hair`, `Category:Long hair` |
| `Complete outfits` | `20` | `Category:Men in suits`, `Category:Street fashion` |
| `Beard and grooming` | `10` | `Category:Full beards`, `Category:Mustaches` |
| `Footwear` | `10` | `Category:Loafers`, `Category:Boots`, `Category:Sneakers` |
| `Accessories` | `10` | `Category:Wristwatches`, `Category:Sunglasses`, `Category:Neckties` |
| `Appearance education and trends` | `5` | `Category:Plain weave`, `Category:Twill` |

## 7. Exact Founder Approvals Required to Activate
1. **`pg_dump` backup + migration approval:** Approve running `alembic upgrade 0055_acquisition_orchestration` on `fansivibe_catalogue_dev` (explicitly decide whether to include or defer `0056_password_reset_tokens`).
2. **R2 storage approval:** Authorize Cloudflare R2 namespace `visuals/wikimedia_commons/...` (or approve starting with isolated persistent local storage first).
3. **GPU policy approval:** Confirm whether background worker runs Qwen3-VL visual assessment only during off-peak/idle windows (until a shared lock with `llm_backend.py` is approved with the cofounder).
4. **Campaign execution approval:** Approve launching the `100`-reference `mode_2` Wikimedia Commons campaign above.

## 8. Verification, Changed Files & Remaining Gaps
- **Changed files (this turn):**
  - [orchestration_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/orchestration_service.py) *(added `_VISUAL_ASSESS_SEM`, `assess_image_visual_relevance()`)*
  - [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py) *(added `_is_visual_eligibility_satisfied()` enforced in `is_entry_customer_eligible()` & `publish_entry()`)*
  - [test_afc12d_wikimedia_adapter.py](file:///home/tony/projects/fansivibe_v1_backup/backend/tests/test_afc12d_wikimedia_adapter.py) *(added `test_05_mandatory_visual_eligibility_gate_fails_closed`)*
  - [AFC_ACTIVATION_READINESS_REPORT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC_ACTIVATION_READINESS_REPORT.md)
  - [CURRENT_STATE.md](file:///home/tony/projects/fansivibe_v1_backup/CURRENT_STATE.md)
- **Checks run:**
  - Backup `scratch/afc_activation_backup_20261231/SHA256SUMS.txt` → `OK`
  - `py_compile` + `pytest backend/tests/test_afc*.py -q` → **`55 passed in 2.74s`**
  - `node --check admin_studio/public/app.js` → **`APP_JS_OK`**
  - Read-only PG16 inspection of `fansivibe_catalogue_dev` → `version_num = 0054`, `users = 4`, catalogue tables `= 0`
- **Remaining defects / gaps:** No cross-process GPU lock shared with `llm_backend.py`; live Brave CDP click-through of `#cmp-src → wikimedia_commons` not re-run in this turn; live R2 not exercised.
