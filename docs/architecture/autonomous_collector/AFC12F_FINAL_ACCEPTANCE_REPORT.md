# AFC-12F — Operational Autonomous Fashion Collector (Final Acceptance Report)

- **Date:** 2026-12-31
- **Verdict:** **`PASS`** *(persistent PostgreSQL worker, real 30-ref Wikimedia Commons discovery, isolated image acquisition, perceptual/SHA-256 dedup, bounded Qwen3-VL visual inspection, lease recovery, and full source revocation verified on disposable PG16)*
- **Preserved Milestone Statuses:**
  - `AFC-12B` (Customer App & Physical Android Walkthrough): **`PARTIAL PASS`** (preserved unchanged)
  - `AFC-12C` (Commercial Affiliate / Amazon / Admitad): **`BLOCKED`** (preserved unchanged)
  - `AFC-13`: **`NOT STARTED`**

---

## A. Actual Campaign Execution Path
- Founder creates a `wikimedia_commons` campaign through the existing Collection Center (`POST /campaigns` in [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py#L700-L745)), which automatically enqueues a discovery job (`acquisition_jobs`) with **zero founder-supplied individual image URLs**.
- [orchestration_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/orchestration_service.py) dispatches `job.source_id == "wikimedia_commons"` inside `execute_next_job()` to `_execute_wikimedia_job()`, reusing migration `0055_acquisition_orchestration`, atomic `FOR UPDATE SKIP LOCKED` claiming, lease-token fencing, and strict `mode_2` (`review_status="pending_review"`, `publication_status="not_published"`, never auto-publishes).

## B. Scheduler & Worker Evidence
- Reused existing [afc_worker.py](file:///home/tony/projects/fansivibe_v1_backup/backend/scripts/afc_worker.py) and `run_worker_loop()` (zero Redis, zero Celery, zero new migrations).
- Real disposable PG16 execution (`fansivibe_afc12f_ops`, migrated `0001` → `0055_acquisition_orchestration`, dropped cleanly) recorded in [AFC12F_OPS_EVIDENCE.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC12F_OPS_EVIDENCE.json).

## C. Real Collected, Rejected & Duplicate Counts
- **Campaign:** `AFC12F-OPS-30` (target `30`)
- **Collected:** **`30 / 30`** unique real CC/PD attributed entries (`0` auto-published)
- **Images downloaded to isolated local storage:** **`30 / 30`** (**`37,571,151` bytes** / `35.8 MB`, magic bytes + dimensions + SHA-256 + 8×8 perceptual `aHash` verified; zero live R2 writes)
- **Deduplication rerun (`Category:Dress shirts`):** `before_count = 31`, `after_count = 31`, **`duplicate_count = 6`** (`0` duplicate rows created)
- **First-run per-slot rejection evidence:** `Category:Wristwatches` rejected `2` non-image/blocked-license items; `Category:Short hair` rejected `1` item cleanly before completing target.

## D. Visual Assessment Results (Real Local Ollama `qwen3-vl:4b-instruct`)
Bounded sequential single-image inference (`num_ctx=4096`, `num_predict=120`, zero new model downloads):

| Sample | Collection Code | Declared Category | Latency | Qwen Assessment |
|---|---|---|---:|---|
| Suit | `WM-205751064` | `Complete outfits / Office and interview` | `0.84s` | **`relevant: false, category_accurate: false, clarity: fair`** — *"Outdoor scene, not office or interview attire"* |
| Weave | `WM-1772838` | `Appearance education and trends / Practical styling guides` | `0.90s` | **`relevant: true, category_accurate: true, clarity: good`** — *"Textured fabric close-up for styling reference."* |
| Beard | `WM-970495` | `Beard and grooming / Beard styles` | `0.81s` | **`relevant: true, category_accurate: true, clarity: good`** — *"Full, textured beard style clearly visible"* |

## E. Classification Accuracy & Corrections
- Strict canonical validation `(primary_category, primary_subcategory) in valid_category_pairs()` enforced inside `_execute_wikimedia_job()` (zero unrelated fallbacks).
- `WIKIMEDIA_DEFAULT_SLOTS` maps `Category:Full beards → Beard and grooming / Beard styles` and `Category:Men in suits → Complete outfits / Office and interview`.
- Qwen visual inspection proved that Wikimedia category labels alone are **not** sufficient proof of fashion identity (`WM-205751064` flagged as an outdoor archival photo rather than office attire). All items remain `pending_review` for founder verification.

## F. Storage, Provenance & Real Bug Fixes
- Every accepted asset stores `VisualItem`, `VisualProvenance` (`source_page_url`, `license_label`, `attribution_text`, `rights_status="approved_for_public_attribution_required"`), and `VisualAssetRow` (`storage_status="available"`, `object_key`, `checksum_sha256`, `byte_size`, `pixel_width`, `pixel_height`).
- **Two real bugs caught & fixed during AFC-12F E2E:**
  1. `ck_acq_jobs_checkpoint` check constraint rejected `'discovered'` → updated `_execute_wikimedia_job()` to use the existing canonical `'acquired'` checkpoint (zero migration needed).
  2. `is_entry_customer_eligible()` and `serialize_entry_detail()` in [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py#L402-L429) previously rejected `approved_for_public_attribution_required` assets even when attribution and license metadata were present → added `_is_provenance_public_eligible()` (fails closed when attribution or license is missing).

## G. Founder-Operated Collection Center Evidence
- Reused existing DEC-082 Combined Content Studio → Advanced Management → Collection Center (`#cmp-src` includes `wikimedia_commons (noncommercial CC/PD)`, auto-enqueues discovery job on `POST /campaigns`). No parallel admin dashboard created.

## H. Worker Interruption & Recovery
- Job `0` (`Category:Dress shirts`) was forced into `running` with `lease_owner="crashed-worker-01"` and expired `lease_expires_at` (`now - 30s`).
- Worker `afc12f-worker-02` atomically recovered and completed the expired lease via `FOR UPDATE SKIP LOCKED` with zero lost work and zero duplicate entries.

## I. Maintenance & Source Withdrawal Evidence
- `revoke_and_delete_source_data(source_id="wikimedia_commons", actor_id="founder")` executed on PG16:
  - `campaigns_cancelled`: **`1`**
  - `jobs_cancelled`: **`8`**
  - `entries_withdrawn`: **`30`** (`rights_check_required` / `unpublished`)
  - `visual_items_withdrawn`: **`30`**
  - `visual_assets_removed`: **`30`** (`storage_status="removed"`)
  - `remaining_local_files_after_revoke`: **`0`**
  - Revoked customer API `GET /v1/catalogue/WM-205751064` → **`404`**
  - Independent `flipkart_authorized_fixture` (`FK-INDEP-001`) → **`200`** (strictly preserved)

## J. Discover & AI Stylist Integration
- Controlled founder approval of 2 representative entries (`draft_leaks = []`):
  - `GET /v1/catalogue?limit=50` → **`200`** (only approved/published subset + independent Flipkart entry returned)
  - `GET /v1/catalogue/{code}` → **`200`**, `offers == []`, `_visual_assessment` stripped
  - `POST /v1/catalogue/{code}/stylist-context` → **`200`**

## K. Exact Unresolved Blockers / Not Verified
- Live Brave CDP click-through of the Collection Center `#cmp-src` → `wikimedia_commons` flow was not re-executed in AFC-12F (backend API + PG16 worker exercised directly).
- `visual_assess_fn` is wired as an optional bounded hook in `execute_next_job()`; enabling automatic Qwen3-VL screening on every worker job is deferred behind an explicit GPU resource policy.
- Live R2 object storage mirroring was intentionally not executed (isolated local storage only).
- Commercial sources (`amazon_in`, `admitad_india`) remain blocked under `AFC-12C`; `AFC-12B` remains `PARTIAL PASS`; `AFC-13` is `NOT STARTED`.

## L. Changed Files & Regression Results
- **Changed files:**
  - [orchestration_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/orchestration_service.py)
  - [admin_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/admin_catalogue.py)
  - [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py)
  - [test_afc12d_wikimedia_adapter.py](file:///home/tony/projects/fansivibe_v1_backup/backend/tests/test_afc12d_wikimedia_adapter.py)
  - [AFC12F_OPS_EVIDENCE.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC12F_OPS_EVIDENCE.json)
  - [AFC12F_FINAL_ACCEPTANCE_REPORT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC12F_FINAL_ACCEPTANCE_REPORT.md)
  - [CURRENT_STATE.md](file:///home/tony/projects/fansivibe_v1_backup/CURRENT_STATE.md)
- **Verification:**
  - Checksum-verified backup: `scratch/afc12f_backup_20261231/SHA256SUMS.txt` (`OK`)
  - `py_compile` → passed
  - `pytest backend/tests/test_afc*.py -q` → passed (see final reply for exact post-edit count)
  - Disposable PG16 `fansivibe_afc12f_ops` → **`AFC12F_PG16_OPS=PASSED`**
