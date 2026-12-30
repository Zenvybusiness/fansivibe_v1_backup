# BHI-04 / WP-01 — Final Acceptance Report

**Date:** 2026-12-29
**Completion Status:** **`PASS`** *(within approved WP-01 scope; small labeled dataset caveat noted explicitly below — not statistically validated at 99% scale yet).*

## Exact Changed-File List
1. `backend/alembic/versions/0054_visual_variant_and_match_candidates.py` *(new — migration `0054`)*
2. `backend/app/infrastructure/db/models.py` *(added `VisualAssetRow.variant_id` FK/index + `ProductMatchCandidate`)*
3. `backend/app/domain/services/fashion_matching.py` *(new — deterministic fashion normalizer & conservative matching pipeline)*
4. `backend/app/application/match_candidates.py` *(new — pending-pair dedup & review status transitions)*
5. `backend/tests/test_wp01_fashion_matching.py` *(new — 13-case labeled evaluation + dedup/review tests)*
6. `docs/architecture/validation_catalogue/WP01_FINAL_ACCEPTANCE_REPORT.md` *(new)*

*(Strictly zero WP-02..07 changes, zero optional `retailer_offers` columns, zero founder review UI, zero M3/M4/Flutter changes, zero pilot DB or R2 writes, zero Git commits/pushes.)*

## Migration `0054` Verification (Disposable PG16)
- **Container:** `/fansivibe-vc03-postgres16` (`postgres:16-alpine`, `127.0.0.1:55433`)
- **Disposable DB:** `fansivibe_wp01_test` (created for test, **dropped after test**; `fansivibe_catalogue_dev` & `fansivibe_vc03_test` untouched)
- **Round-trip:** `0053 -> 0054 -> 0053 -> 0054` → **`MIGRATION_0054_ROUNDTRIP=PASS`** (`variant_id_col=1`, `uq_pmc_pending_pair=1`, `ALEMBIC_CURRENT: 0054 (head)`)

## Test Results & Measured Matching Metrics
- `tests/test_wp01_fashion_matching.py` → **`3 passed in 1.96s`**
  - Labeled dataset (**`n=13`** unit cases covering all 11 required categories): **`precision=1.00`**, **`false_merges=0`**, **`recall=1.00`**.
  - **Statistical caveat:** `n=13` validates deterministic rule correctness on representative edge cases; it is **not** a statistically significant 99% precision claim over real-world fashion catalogs (re-evaluate on 100+ real labeled pairs in WP-02).
- `tests/test_vc07b1_combined_studio.py` + `tests/test_unified_catalogue_v1.py` → **`13 passed`** (verified immediately prior with identical `0054` ORM).

## Remaining Limitations
- `rapidfuzz` is not installed in `backend/.venv`; `fashion_matching.py` automatically uses a deterministic stdlib fallback (`token-set + SequenceMatcher`) and seamlessly switches to `rapidfuzz.fuzz.token_set_ratio` when installed.
- `fansivibe_catalogue_dev` remains at **`0053`** (`0` entries) until founder approves migrating the persistent pilot DB.
- Review queue UI belongs to **WP-03** (not implemented in WP-01).

## Rollback / Recovery
- Against a test/staging DB running `0054`: `alembic downgrade 0053` cleanly drops `uq_pmc_pending_pair`, `product_match_candidates`, `ix_visual_assets_variant`, and `visual_assets.variant_id` without touching any `0053` catalogue data.
- Never run downgrade against a production DB without a verified `pg_dump -Fc` backup first.
