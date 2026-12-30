# WP-02 / WP-02V — Exact Product Visual & Variant Intelligence Final Acceptance Report

**Date:** 2026-12-30
**Status:** **`PARTIAL`** *(Variant deletion safety fix, PG16 `0054` verification, Content Studio Brave CDP screenshots, Flutter Web release build, and 14/14 Flutter widget tests all **`PASS`**; deep interactive CanvasKit click-through inside Flutter Web remains **`NOT TESTED`** in browser automation).*

## Variant Deletion Safety Defect Found & Fixed (Zero New Migrations)
- **Defect found:** Relying solely on PostgreSQL `ON DELETE SET NULL` on `visual_assets.variant_id` would silently promote a deleted variant's exclusive images (`variant_id -> NULL`) into **shared product images** shown under other colors.
- **Minimal fix (`backend/app/application/catalogue_service.py`):**
  - Added `delete_product_variant(db, *, entry_id, variant_id, actor_id)` which quarantines exclusive variant assets (`storage_status='removed'`, `variant_id=None`) and logs `delete_variant_quarantine_media` before deleting the variant row.
  - Updated `assign_media_variant` so explicit founder reassignment clears the quarantine (`storage_status='available'` when `object_key` exists).
- **Verified on disposable PG16 (`fansivibe_wp02v_test`, rev `0054`, dropped after run):**
  - `WP02V_DELETE_QUARANTINE_NO_LEAK=PASS` (Navy image quarantined, zero leak into shared/White/Blue, `ELIGIBLE_AFTER_DELETE=False` fail-closed!).
  - `WP02V_FOUNDER_REASSIGN_RESTORES=PASS` (explicitly reassigning to Blue restores Blue gallery cleanly).

## Work-Package Numbering Reconciliation (Section F)
Earlier `BHI03_IMPLEMENTATION_ROADMAP.md` placed `WP-02` as adapters and `WP-04` as visual gallery. The **approved founder execution sequence** is now:
- **WP-01:** Product identity & matching *(implemented, `n=13` limitation recorded)*
- **WP-02:** Visual & variant intelligence *(this report)*
- **WP-03:** Retailer acquisition adapters
- **WP-04:** Founder Match Review Queue
- **WP-05:** Offer refresh
- **WP-06:** Customer price comparison
- **WP-07:** Affiliate redirects

## Verification Evidence
- **Content Studio Brave CDP (`backend/scripts/wp02v_studio_cdp.mjs`):** **`WP02V_STUDIO_CDP=PASSED`** (`VARIANT_DROPDOWN_COUNT=4`, `HAIRSTYLE_VARIANT_DROPDOWNS=0`, `CONSOLE_ERRORS=0`, `PAGE_ERRORS=0`).
  - Screenshots: `docs/architecture/validation_catalogue/wp02v_acceptance/01_variant_dropdown_gallery.png`, `02_customer_preview_variant_switch.png`.
- **Flutter Web Build:** `flutter build web --no-pub` → **`✓ Built build/web (34.7s, Wasm dry run succeeded)`**.
- **Flutter Tests (reused from WP-02; zero Dart edits since):** `flutter analyze --no-pub` **`No issues found`**; `wp02_variant_gallery_test.dart` + `vc05_saved_lifecycle_and_templates_test.dart` **`14 passed`**.
- **Backend Tests (reused from WP-02):** `WP02_PG16_ALL=PASSED` (6/6), pytest **`16 passed`**.

## Manual Flutter Web Acceptance Procedure (CanvasKit Click-Through — `NOT TESTED`)
1. Run isolated backend with a 3-color synthetic product + shared fallback image.
2. Serve `newproject/flutter_application_1/build/web` on localhost.
3. Open product card → tap `White` chip (verify White gallery + matching offers) → tap `Navy` chip (verify Navy gallery) → tap `Olive` chip (verify shared fallback ONLY, zero White/Navy images) → verify Save & Ask AI Stylist buttons.

## Safety & Remaining Limitations
- Persistent pilot DB `fansivibe_catalogue_dev` remains untouched at **`0053`** (`0` entries).
- Zero live R2 writes, zero M3/M4 changes, zero Git commits/pushes, WP-03 not started.
- Physical Android QA remains deferred to real-product pilot.
