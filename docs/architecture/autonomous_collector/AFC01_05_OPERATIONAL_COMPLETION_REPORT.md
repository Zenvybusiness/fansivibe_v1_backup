# AFC-01 through AFC-05 — Mandatory Operational Completion Report

**Date:** 2026-12-30  
**Policy:** **`AFC-06 NOT STARTED`** — stopped at exact external founder dependencies after resolving every safely resolvable engineering gap.  
**Safety check:** Zero unauthorized access, zero bypasses, zero migrations, zero persistent DB writes (`fansivibe_catalogue_dev` at `0054`, `0` entries), zero live R2 writes (`fansivibe-media-dev` untouched), zero model downloads, zero auto-publication, zero commits/pushes.

---

## 1. Real Defect Fixed in `visual_acquisition.py` (Task 3)
Found and patched **two real governance gaps** in [visual_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/visual_acquisition.py):
1. **Bare Boolean rights check:** `validate_visual_rights()` previously accepted `approved_for_public` + `allow_r2_upload=True` with zero license evidence. **Fixed:** now requires non-empty `rights_evidence_ref`, `license_label`, or `attribution_text` (`missing_rights_evidence` fails closed).
2. **Conflated local vs R2 permission:** **Fixed:** separated `require_r2_upload=False` (allows authorized local isolated processing with evidence while `allow_r2_upload=False`) from live R2 eligibility (`r2_upload_eligible: bool` tracked independently per asset, staying `False` unless explicitly authorized).

### Full Regression Verification
- **`pytest` (`AFC-02..05` + `WP-01..04` + `test_unified_catalogue_v1` + `test_vc07b1_combined_studio`):** **`52 passed, 1 warning in 5.81s`**.
- **Disposable PG16 AFC-02 coverage check (earlier run, DB dropped):** **`PG16_COVERAGE_TEST=PASSED`**.
- **Synthetic local Ollama OCR (`qwen3-vl:4b-instruct`, `num_ctx=4096`):** **`9/9` fields exact, `0` hallucinations, `13.62s` cold load**.

---

## 2. Shortest Legitimate Path to ONE Operational Real Source (Task 2)
Zero affiliate/search/retailer keys exist in `backend/.env` or `~/.config/fansivibe/catalogue-pilot.env`.

| Priority | Option | Cost | Retailer API Key? | Image Rights | Fastest Activation Step |
|---|---|---|---|---|---|
| **1 (Fastest)** | **Direct D2C Indian menswear brand (written permission)** | ₹0 | **No** | **Licensed by email/MOU** (cleanest R2 upload path) | Email 3–5 small Indian D2C shirt brands requesting consent to index JSON-LD/catalog JSON + product photos with attribution & link-back. |
| **2 (Broadest)** | **Affiliate network (CueLinks / Optimise / Admitad)** | ₹0 (rev-share) | **No direct retailer key** | Per merchant program terms | Register Fansivibe website/app → request Myntra/AJIO/Flipkart campaigns → download authorized product CSV/JSON feed for Mode C / AFC-03. |
| **3 (Official)** | **Flipkart Affiliate API** | ₹0 (rev-share) | Yes (free token) | Per API terms | Apply at `affiliate.flipkart.com` → add token to `~/.config/fansivibe/catalogue-pilot.env` (never Git). |
| **4 (Official)** | **Amazon Associates / PA-API** | ₹0 (rev-share) | Yes (requires qualifying sales first) | PA-API license only (no R2 rehost) | Longer unlock; treat as secondary offer source later. |

---

## 3. Exact Controlled R2 Acceptance Procedure (Task 7 — Zero Live Writes Performed)
Before any live write to `fansivibe-media-dev` (`MEDIA_STORAGE_PROVIDER=r2`, `R2_REGION=auto`):
1. Founder supplies 1–5 real **authorized** product image files + written rights evidence (`rights_evidence_ref`).
2. Proposed isolated object keys (existing adapter format, zero overwrites):
   - `visuals/{source_id}/{candidate_id}-{sha256[:12]}/original.{ext}`
   - `visuals/{source_id}/{candidate_id}-{sha256[:12]}/thumbnail.webp`
3. Upload strictly after explicit founder approval of the exact file list & byte counts.
4. Verify SHA-256 read-back match on both original and WebP thumbnail, private bucket ACL (no public URL leak), and draft exclusion (`401`/`403`/`404`).
5. Rollback/cleanup: delete **only** the newly uploaded keys listed in the acceptance manifest (never touch existing bucket objects).

---

## 4. Stage-by-Stage Mandatory Completion Gate Verdicts (Task 9)

| Stage | Original Blocker | Resolution | Actual Evidence | Verdict | Remaining Founder Action |
|---|---|---|---|---|---|
| **AFC-01** | `AFC-D1`–`AFC-D7` pending | Documented clearly in `AFC01_FOUNDER_DECISIONS.md` | 14 docs + 8 AC-01 docs | **`AWAITING FOUNDER`** | Approve/revise `AFC-D1`–`AFC-D7` |
| **AFC-02** | ORM attr mismatch on PG16 | Fixed `extension_payload` & `target_product_id` | `12/12` pytest + PG16 `PASSED` | **`PASS`** | None |
| **AFC-03** | Zero authorized live discovery sources | Infra complete; source options mapped above | `6/6` pytest; `0` keys in env | **`BLOCKED`** | Enroll ≥1 source (`AFC-D1`) |
| **AFC-04** | Depends on AFC-03 URLs + real screenshots | Infra complete; synthetic OCR benchmarked | `8/8` pytest + `9/9` synthetic PNG (`13.62s`) | **`BLOCKED`** | Enroll source + supply 2–3 real screenshots |
| **AFC-05** | Bare Boolean & local/R2 conflation in rights gate | **Fixed & verified** | `52/52` regression pytest; `0` live R2 writes | **`PARTIAL — LIVE BLOCKED`** | Supply real authorized photos + approve R2 scope |
| **AFC-06** | Upstream mandatory gate incomplete | **NOT STARTED** | — | **`NOT STARTED`** | Unblock AFC-01..05 first |

**Stopped cleanly at exact external founder approvals (`AFC-D1`–`AFC-D7`, ≥1 authorized source, 2–3 real screenshots, explicit R2 upload approval).**
