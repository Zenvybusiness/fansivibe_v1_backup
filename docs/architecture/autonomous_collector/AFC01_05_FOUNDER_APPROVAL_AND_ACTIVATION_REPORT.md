# AFC-01–05 — Founder Approval & Source Activation Report

**Date:** 2026-12-30  
**Status:** **`ARCHITECTURE APPROVED (DEC-083) — STOPPED AT INDIVIDUAL SOURCE ACTIVATION GATE`**  
*(Zero AFC-06 work, zero unauthorized activations, zero migrations, zero persistent DB writes, zero live R2 writes, zero model downloads, zero auto-publication, zero commits/pushes.)*

## A. Founder Decisions (`DEC-083` in `DECISIONS.md`)
All seven (**`AFC-D1`–`AFC-D7`**) recorded as **`APPROVED`** in [AFC01_FOUNDER_DECISIONS.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC01_FOUNDER_DECISIONS.md) and `DECISIONS.md` (`DEC-083`).

## B. Source Investigation Highlights (2026-12-30 Live Docs Check)
- **Amazon India Associates:** PA-API 5.0 phased out → **Creators API (OAuth 2.0)** requires **≥10 qualifying sales in past 30 days** (`AssociateNotEligible` 403 otherwise). Manual SiteStripe only until eligible.
- **Flipkart Affiliate Direct:** New open self-registration heavily restricted/paused (`affiliate.flipkart.com`); existing active accounts still work.
- **🏆 Recommended Primary — Admitad India (`admitad.com`):** Open, ₹0 fixed cost, hosts **Myntra / AJIO / Flipkart** with downloadable **CSV / XML / TSV Product Feeds**.
- **#2 Fallback — Cuelinks (`developers.cuelinks.com/pub_api/v3`):** Open, ₹0, JSON campaign discovery + affiliate link conversion (`clnk.in`).
- **Best Image Rights — Direct Indian D2C menswear brands:** Written MOU/email permission gives clean R2 rehosting + attribution.

## C. Dedicated Regression Gap Closed
- Ran legacy visual storage & DB tests (`test_visual_asset_storage.py`, `test_production_visual_storage.py`, `test_visual_catalogue_db.py`, `test_visual_catalogue_saves.py`): caught & fixed a real SQLite FK fixture regression in `test_visual_catalogue_db.py` (added stub `product_variants` + `catalogue_entries` tables). Result: **`16 passed, 2 skipped, 1 warning in 2.29s`**.
- Prior AFC/WP/VC baseline: **`52 passed, 1 warning in 5.81s`**.

## D. Stage Verdicts
- **AFC-01:** **`PASS` (Architecture Approved — `DEC-083`)**
- **AFC-02:** **`PASS`** (Planner `12/12` + PG16 `PASSED`)
- **AFC-03:** **`BLOCKED — PENDING SOURCE ENROLLMENT`**
- **AFC-04:** **`BLOCKED — PENDING LIVE URLs & REAL SCREENSHOTS`**
- **AFC-05:** **`PARTIAL — LIVE VISUALS & R2 BLOCKED`** (rights evidence + local/R2 separation fixed)
- **AFC-06:** **`NOT STARTED`**

## E. Shortest Founder Action Sequence
1. Register on **`https://www.admitad.com/`** → apply to Myntra/AJIO/Flipkart → grab Product Feed CSV/XML URL (and optionally check **Amazon Associates → Tools → Creators API** for 10-sales/30d eligibility).
2. Send the D2C outreach email in [AFC01_SOURCE_ENROLLMENT_CHECKLIST.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/AFC01_SOURCE_ENROLLMENT_CHECKLIST.md) to 3–5 small Indian shirt brands for written image + catalog permission.
3. Supply 2–3 real screenshots (`B0GQRCK5K2`, `SHTHSANGKYNUMQHY` specs, `47183710`) for real `qwen3-vl:4b-instruct` OCR benchmarking.
4. Keep credentials strictly in `~/.config/fansivibe/catalogue-pilot.env` (`0600`) — never paste secrets in chat.
