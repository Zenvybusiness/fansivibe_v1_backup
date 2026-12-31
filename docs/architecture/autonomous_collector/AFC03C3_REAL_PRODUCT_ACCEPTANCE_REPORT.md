# AFC-03C.3 — First Genuine NOBERO Product Acceptance Report

**Date:** 2026-12-31  
**Product:** NOBERO — Men's Oxford Solid Cotton Shirt (`ASIN: B0H8SWQBNL`)  
**Short Link:** `https://link.amazon/B04AKHWdS`  
**Expected Tracking ID:** `fansivibestor-21` (visually confirmed in SiteStripe dialog: Store ID `fansivibestor-21`, Tracking ID `fansivibestor-21`, **Short Link** selected with *"Deeplinking is enabled for short link."*)

---

## 1. Separate Acceptance Verdicts

| Criterion | Verdict | Evidence & Reason |
|---|---|---|
| **Short Link domain support (`link.amazon`)** | **`PASS`** | Exact host `"link.amazon"` supported in [affiliate_verification.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/affiliate_verification.py); lookalikes & `http://` rejected (`test_08_link_amazon_supported_and_lookalikes_rejected`). |
| **Affiliate destination verification** | **`PARTIAL` (Fail-Closed)** | `https://link.amazon/B04AKHWdS` preserved verbatim (`FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `customer_eligible=False`, `buy_url=None`). Zero automated redirect probing. Independent proof awaits **Creators API** (10 sales / 30 days). |
| **Actual Qwen extraction acceptance** | **`PASS`** | Executed real **`qwen3-vl:4b-instruct`** (`num_ctx=4096`, `num_predict=512`, sequential 1-image) on the **PII-redacted** `1920x1080` `amazon_screenshot.png` with empty `product_info={}` in **`14.74s`** (`verification_status="unverified_ocr"`, `internal_evidence_only=True`). |
| **Product attribute correctness** | **`PASS` (6/6 Extracted Exact, 0 Hallucinations)** | See Section 2 below. Unknown fields (`pattern`, `currency`) remained `null`. |
| **Visual rights and processing** | **`VISUAL_RIGHTS_PENDING`** | `product_image.jpg` (`415x634` JPEG) matches the Amazon listing hero photo with **no written ownership/license evidence**; rejected by `validate_visual_rights` (`rights_blocked:rights_check_required`). Zero unauthorized storage, rehosting, or publication. |
| **PostgreSQL draft persistence** | **`PASS` (Disposable PG16)** | `fansivibe_afc03c3_studio_test` (`0001` → `0054b_appearance_asset_roles`, dropped cleanly): `AMZ_PH_COUNT=0`, `AMZ_STATUS=FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`, `AMZ_BUY_URL=None`, `PUBLISH_ERR_COUNT=2`. `fansivibe_catalogue_dev` untouched. |
| **Combined Content Studio browser acceptance** | **`PASS` (Brave 158 CDP)** | **`AFC03C3_STUDIO_CDP_PASSED=true`**, **`CONSOLE_ERRORS=0`**, **`PAGE_ERRORS=0`**. Displays real Qwen-extracted draft, `"No image"` placeholder (`VISUAL_RIGHTS_PENDING`), exact `https://link.amazon/B04AKHWdS`, and `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION` warning. **3 screenshots captured.** |
| **Customer publication eligibility** | **`BLOCKED` (Fail-Closed)** | `AMAZON_MOBILE_APP_APPROVED=false`, unverified short-link destination (`buy_url=None`), and `VISUAL_RIGHTS_PENDING` (`PUBLISH_ERR_COUNT=2`). |

---

## 2. Actual Qwen3-VL Extraction vs Reference Metadata (`14.74s`, `product_info={}`)

| Field | Qwen Extracted (`unverified_ocr`) | Reference Metadata | Match |
|---|---|---|---|
| `title` | `NOBERO Men's Oxford Solid Cotton Shirt for Men | Regular Fit | Full Sleeve Shirt | Business Casual & Office Wear` | Matches listing | **Exact** |
| `brand` | `NOBERO` | `NOBERO` | **Exact** |
| `color` | `Coral Dust` | `Coral Dust` | **Exact** |
| `material` | `Cotton` | `Cotton` | **Exact** |
| `fit` | `Regular Fit` | `Regular Fit` | **Exact** |
| `price` | `1299` | `INR 1299` | **Exact** |
| `pattern` | `null` | `Solid` | **Conservative (no hallucination)** |
| `currency` | `null` | `INR` | **Conservative (no hallucination)** |

**PII Redaction:** Both `Deliver to` personal location regions (top-left navbar and right Buy Box) were blacked out in scratch copy `nobero_amazon_screenshot_redacted.png` before running `qwen3-vl:4b-instruct`.

---

## 3. Real Combined Content Studio Screenshots (`afc03c3_nobero_acceptance/`)
- [01_nobero_products_library.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc03c3_nobero_acceptance/01_nobero_products_library.png) — Products library card (`No image` because `VISUAL_RIGHTS_PENDING`, `Pending review`).
- [02_nobero_draft_editor_top.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc03c3_nobero_acceptance/02_nobero_draft_editor_top.png) — `01 — IDENTITY` with real Qwen-extracted title & brand `NOBERO`.
- [03_nobero_commerce_link_amazon.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc03c3_nobero_acceptance/03_nobero_commerce_link_amazon.png) — `05 — COMMERCE` with `https://link.amazon/B04AKHWdS` and `FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`.

## 4. Minor UI Polish Made
- Updated `Expanded Destination URL` label in [app.js](file:///home/tony/projects/fansivibe_v1_backup/admin_studio/public/app.js#L643) to list `amzn.to / amzn.in / link.amazon` (internal only).

**Boundaries honored:** Preserved unrelated `style_domain_screen.dart` / `style_domain_test.dart` edits. Zero unauthorized image processing/rehosting, zero redirect probing, zero persistent DB/R2 writes, zero migrations, zero auto-publish, zero commits/pushes, **`AFC-06` NOT STARTED**.
