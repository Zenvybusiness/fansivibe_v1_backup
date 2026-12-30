# AC-01 — Assisted Product Collector: Final Architecture Report

**Date:** 2026-12-30  
**Status:** **`ARCHITECTURE & FEASIBILITY COMPLETE — STOPPED AT FOUNDER APPROVAL GATE`**  
*(Zero production code edits, zero DB changes, zero migrations, zero R2 writes, zero model downloads, zero API keys, zero commits/pushes, zero WP-05 work.)*

## 1. Executive Summary
1. **Everything we need to store, validate, match, review, and preview already exists** (`WP-01..WP-04`, `catalogue_workbook.py`, `DEC-082` Content Studio, PostgreSQL `0054`). **Zero new DB tables or migrations** are required for AC-02..AC-05.
2. **Local AI vision is already installed and feasible with guardrails:** Ollama is live at `127.0.0.1:11434` with **`qwen3-vl:4b-instruct`** (`3.3 GB` Q4_K_M, `vision` capable), fitting comfortably inside the host's **RTX 3050 6 GB GPU** (`5,792 MiB` free VRAM) when `num_ctx` is bounded (`4096–8192`) and screenshots are processed **1 at a time** (free host RAM is `3.6 GiB`).
3. **Config defect caught early:** `vision_appearance_adapter.py` and `vision_garment_adapter.py` default `FANSIVIBE_VISION_MODEL` to `llama3.2-vision` (not installed), whereas `llm_backend.py` defaults to `qwen3-vl:4b-instruct` (installed). AC-03 must explicitly pin `qwen3-vl:4b-instruct`.
4. **Honest 4-mode workflow:** Mode A (permitted public URL JSON-LD/SSR) handles accessible sites like Flipkart; Mode B (local `qwen3-vl:4b-instruct` screenshot OCR) unblocks gated sites like Amazon `503` and Myntra CDN errors; Mode C (supplier `.xlsx`/`.csv`/`.json`) reuses `catalogue_workbook.py`; Mode D preserves WP-03's future authorized API/feed adapters. All four emit **JSON v1.0** drafts (`not_published`) with per-field evidence.

## 2. Acceptance Benchmark Plan (for AC-06)
- **Dataset:** Start with the 3 real-product research packages (`AMZ-B0GQRCK5K2`, `FK-SHTHSANGKYNUMQHY`, `MYN-47183710`), add founder-supplied screenshots & supplier sheets, plus **at least 1 independently verified same-product cross-retailer pair** with matching article/variant evidence.
- **Metrics:** Required field completion %, exact accuracy vs manual ground truth, hallucinated/incorrect field count, missing-field detection recall, pairwise matching precision/false-merge rate, end-to-end collection time (URL/OCR/import), founder correction time vs manual entry, JSON v1.0 pass rate, access-block handling, and image-rights enforcement.
- **Statistical honesty:** Do **not** claim production-scale accuracy from a small pilot sample.

## 3. Founder Decision Register
| ID | Decision Needed | Recommended Option | Status |
|---|---|---|---|
| **AC-D1** | Approve zero-migration additive JSON v1.0 `field_evidence` envelope | **Approve** (stores in existing `product_observations` / `catalogue_import_batches`) | `PENDING FOUNDER` |
| **AC-D2** | Authorize **AC-02** (Mode A permitted URL extractor + DNS/redirect SSRF guard) | **Approve** (fail-closed, zero bypass) | `PENDING FOUNDER` |
| **AC-D3** | Authorize **AC-03** (Mode B local `qwen3-vl:4b-instruct` screenshot extractor) | **Approve** (sequential 1-image, bounded `num_ctx`, `unverified_ocr`, zero model downloads) | `PENDING FOUNDER` |
| **AC-D4** | Supply 2–3 real screenshots (Amazon `B0GQRCK5K2`, Flipkart spec table, Myntra `47183710`) for AC-03/AC-06 live OCR benchmark | **Needed from founder** | `PENDING FOUNDER` |
| **AC-D5** | Confirm Content Studio entry point inside existing **Bulk Import** tab (`DEC-082` preserved) | **Approve** | `PENDING FOUNDER` |

## 4. Complete Deliverable Set
1. [AC01_EXISTING_CAPABILITY_AUDIT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_EXISTING_CAPABILITY_AUDIT.md)
2. [AC01_ASSISTED_COLLECTION_ARCHITECTURE.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_ASSISTED_COLLECTION_ARCHITECTURE.md)
3. [AC01_LOCAL_VISION_FEASIBILITY.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_LOCAL_VISION_FEASIBILITY.md)
4. [AC01_COLLECTION_CONTRACT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_COLLECTION_CONTRACT.md)
5. [AC01_CONTENT_STUDIO_UX_SPEC.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_CONTENT_STUDIO_UX_SPEC.md)
6. [AC01_SECURITY_AND_SOURCE_POLICY.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_SECURITY_AND_SOURCE_POLICY.md)
7. [AC01_IMPLEMENTATION_ROADMAP.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_IMPLEMENTATION_ROADMAP.md)
8. [AC01_FINAL_ARCHITECTURE_REPORT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/assisted_collector/AC01_FINAL_ARCHITECTURE_REPORT.md)
