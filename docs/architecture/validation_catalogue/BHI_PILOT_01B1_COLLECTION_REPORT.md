# BHI-PILOT-01B.1 — API-Free Real Product Collection Report

**Date:** 2026-12-30 (`2026-12-29T19:10:38Z`)
**Status:** **`STOPPED AT FOUNDER REVIEW GATE`** *(3 JSON v1.0 research packages prepared and dry-run validated; `0` DB imports into `fansivibe_catalogue_dev`; `0` images downloaded/rehosted; `0` live R2 writes; `0` products published; `0` API keys used).*

## 1. Environment Readiness (Verified)
- **Content Studio & Backend:** Already restarted and live on `127.0.0.1:4173` (`pid=2054528`) and `127.0.0.1:8000` (`pid=2054527`); unrelated Tailscale `uvicorn` (`pid=24923`) left untouched.
- **WP-03 / WP-04 routes active (auth-protected `401`, not `404`):**
  - `GET /v1/admin/catalogue/acquisition/sources` → `401`
  - `GET /v1/admin/catalogue/match-candidates` → `401`
  - `GET /v1/admin/catalogue/entries` → `401`
- **Persistent DB (`fansivibe_catalogue_dev`):** Revision **`0054`**, **`0` entries**.

## 2. Permitted Research Summary (3 Separate Product Identities)

| Product | Access Result | Brand | Title | Price / MRP (INR) | Seller | Color | Sizes | Visual Refs | Package Validation |
|---|---|---|---|---|---|---|---|---|---|
| **Amazon** `B0GQRCK5K2` | **BLOCKED** — HTTP `503` robot/automated-access gate (`3,793B`, no bypass attempted); web search returned no attributes | *Unverified* | *Unverified* | *Unverified* | *Unverified* | *Unverified* | *Unverified* | `0` | `valid=True`, `errors=0`, `warnings=5` |
| **Flipkart** `SHTHSANGKYNUMQHY` | **ACCESSIBLE** — HTTP `200` (`schema.org/Product` JSON-LD + SSR HTML) | **Screwed** | Screwed Men Striped Formal Beige Shirt | **₹398** / **₹1,299** (`InStock`, free shipping, 10-day free return) | **US Pitchers** | **Sand Beige** | **M, L, XL, 2XL** | **5** Flipkart CDN URLs (`rights_check_required`) | `valid=True`, `errors=0`, `warnings=8` |
| **Myntra** `47183710` | **PARTIAL** — Direct HTTP/2 `curl (92)` CDN `INTERNAL_ERROR` (no evasion attempted); search-indexed metadata collected | **WROGN** | WROGN Men Checked Casual Shirt | *Unverified live* (search snippet ~₹1,200) | *Unverified* | *Unverified* | `40` (search snippet; full matrix unverified) | `0` | `valid=True`, `errors=0`, `warnings=1` |

### Flipkart Reverification vs Prior 30 Dec 2026 Observations
- **Confirmed live:** Brand `Screwed`, Title `Screwed Men Striped Formal Beige Shirt`, Color `Sand Beige`, Sizes `M, L, XL, 2XL`, Price `INR 398`, MRP `INR 1299`, Seller `US Pitchers`, Listing ID `SHTHSANGKYNUMQHY`, Availability `InStock`, Rating `3.5/5` (`4 ratings`, `1 review`).
- **New finding (embedded `__INITIAL_STATE__` description snippet):** `"Crafted in Oxford fabric"` (also `scr-oxf-strp` in CDN filenames).
- **Still unverified (needs founder screenshot):** `Fit: Slim`, `Collar: Spread`, exact fiber composition %, sleeve length, and care instructions.
- **Note:** Temp HTML/header probe files in `/tmp/` were deleted immediately after extraction.

## 3. M3 / M4 Fashion Intelligence Mapping
- **Existing authoritative ref:** `term-oxford-shirt` (note preserved overlay status drift: `published` in authoritative archive vs `draft` in `dev_knowledge` overlay).
- **Discipline enforced:**
  - **Amazon `B0GQRCK5K2`:** **No mapping assigned** (insufficient facts). `FV-CLO-SH-001` **remains unfilled**.
  - **Flipkart `SHTHSANGKYNUMQHY`:** `term-oxford-shirt` listed as a **candidate only** pending founder confirmation of Oxford fabric/composition % on the live spec table.
  - **Myntra `47183710`:** `term-oxford-shirt` listed as a **candidate only** pending live page confirmation of `"100% Cotton (Oxford weave)"`.
- Zero M3/M4 policy changes made.

## 4. WP-01 Pairwise Matching Verification (Zero Incorrect Merges)

| Pair | Status | Score | `auto_merge_allowed` | Conflict Reasons |
|---|---|---|---|---|
| Amazon `B0GQRCK5K2` ↔ Flipkart `SHTHSANGKYNUMQHY` | **`NO_MATCH`** | `0.2064` | **`False`** | `()` |
| Amazon `B0GQRCK5K2` ↔ Myntra `47183710` | **`NO_MATCH`** | `0.2146` | **`False`** | `()` |
| Flipkart `SHTHSANGKYNUMQHY` ↔ Myntra `47183710` | **`CONFLICT`** | `0.2958` | **`False`** | `('article_id_mismatch', 'brand_mismatch')` |

All three listings remain strictly separate product identities. (Note: `score=0.2958 < 0.45` also means WP-03 suppresses this unrelated conflict from creating Match Review Queue noise while blocking any merge.)

## 5. Visual Collection & Image Permission Blockers
- **Zero images downloaded, rehosted, or uploaded to R2.**
- **Flipkart `SHTHSANGKYNUMQHY`** exposed **5** HTTPS CDN reference URLs (`rukmini1.flixcart.com`, recorded as `rights_status: "rights_check_required"` in [02_flipkart_SHTHSANGKYNUMQHY.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/validation_catalogue/pilot_01b1_packages/02_flipkart_SHTHSANGKYNUMQHY.json)).
- **Amazon & Myntra:** `0` image reference URLs collected (pages blocked).
- **Blocker:** Written retailer/brand permission or founder-owned original photography is required before uploading any visual asset to `fansivibe-media-dev`.

## 6. Prepared Deliverables
1. [01_amazon_B0GQRCK5K2.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/validation_catalogue/pilot_01b1_packages/01_amazon_B0GQRCK5K2.json)
2. [02_flipkart_SHTHSANGKYNUMQHY.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/validation_catalogue/pilot_01b1_packages/02_flipkart_SHTHSANGKYNUMQHY.json)
3. [03_myntra_47183710.json](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/validation_catalogue/pilot_01b1_packages/03_myntra_47183710.json)
4. This report: [BHI_PILOT_01B1_COLLECTION_REPORT.md](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/validation_catalogue/BHI_PILOT_01B1_COLLECTION_REPORT.md)

## 7. Collection Efficiency Summary
- **Fields automatically obtained:** Amazon `0` (blocked), Flipkart `12+` verified core/offer/variant/media-ref fields from JSON-LD + SSR HTML, Myntra `6` search-indexed attributes (live price/MRP/color/images missing).
- **Fields requiring manual founder input:**
  - **Amazon:** All fields (screenshot/supplier sheet).
  - **Flipkart:** Fit, collar, sleeve length, exact fiber composition %, care instructions, and authorized image files.
  - **Myntra:** Live INR price, MRP, seller, color, full size matrix, stock status, and authorized image files.
- **Collection approach time:** ~1 minute for live HTTP probe, structured extraction, package creation, WP-03 validation, and WP-01 matching (dominated by anti-bot/CDN blockers on Amazon & Myntra).

## 8. Exact Remaining Founder Actions
1. Supply screenshots (or authorized supplier spec sheets) for **Amazon `B0GQRCK5K2`** and **Myntra `47183710`** if you want those packages completed.
2. Confirm Flipkart **`SHTHSANGKYNUMQHY`** live spec table (fit, collar, sleeve, fiber composition %) and decide whether it fills `FV-CLO-SH-001` or stays a separate shirt slot (`FV-CLO-SH-FK-001`).
3. Supply **authorized/owned image files** (or written retailer/brand usage permission) and explicitly approve R2 upload scope before importing or publishing any item.
