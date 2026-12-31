# FANSIVIBE — AFC Founder Review & Controlled Customer Delivery Preparation

- **Date:** 2026-12-31
- **Status:** **`STOPPED AT FOUNDER CONTENT SELECTION GATE`** *(read-only verification — zero entries approved or published, zero new collection campaigns, zero persistent DB/R2 mutations, zero commits/pushes)*
- **Preserved Milestone Statuses:**
  - `AFC-12F`: **`PASS`**
  - `AFC-12B`: **`PARTIAL PASS`**
  - `AFC-12C`: **`BLOCKED`**
  - `AFC-13`: **`NOT STARTED`**

---

## A. Current Persistent Catalogue State (Verified Read-Only)
- **Database:** `fansivibe_catalogue_dev` (`fansivibe-vc03-postgres16`, `127.0.0.1:55433`)
- **Alembic revision:** **`0055_acquisition_orchestration`** (`0056_password_reset_tokens` deferred/unapplied)
- **Users preserved:** **`4`**
- **Campaign:** **`FANSIVIBE-INITIAL-100`** (`id=958c2441-2337-4094-bacf-e56082e08d25`, `status=queued`, `target_quantity=100`, `mode_2`, `wikimedia_commons`)
- **Entries:** **`132`** (`132/132` `pending_review` / `not_published`)
- **Visual assessment breakdown:** **`101 passed`**, **`25 rejected_irrelevant`**, **`6 uncertain_needs_review`**, **`0 assessment_error`**
- **Private R2 storage (`fansivibe-media-dev`):** **`132`** objects strictly under `visuals/wikimedia_commons/`, **`198,391,448` bytes (`189.2 MB`)**

## B. Actual Founder Access & Review Instructions
1. **Start backend API** (with `DATABASE_URL` pointing to `fansivibe_catalogue_dev` on `127.0.0.1:55433`, plus your local operator API key/actor secret — do not commit or share secrets):
   ```bash
   cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Start existing Combined Content Studio** (separate terminal):
   ```bash
   ADMIN_STUDIO_PORT=4173 \
   ADMIN_STUDIO_BACKEND_URL=http://127.0.0.1:8000 \
   FANSIVIBE_OPERATOR_API_KEY=<your-local-operator-key> \
   ADMIN_STUDIO_ACTORS=founder \
   node admin_studio/server.mjs
   ```
3. **Open:** `http://127.0.0.1:4173` and sign in as **`founder`** using your configured passcode.
4. **Navigate to the visually passed review queue:**
   - Click **All Content** (left sidebar) → set **Visual assessment** dropdown to **`VA: Passed`** (`Showing 101 of 132`).
   - Optionally filter by **Category** or **Review status** (`Pending review`).
5. **Inspect & review each entry:**
   - Click **Preview** on a card to view the crisp private R2 hero image, `Visual assessment (Qwen3-VL)` (status, clarity, note), and `Source & Attribution` (source, license, author, rights status, source page link).
   - Click the card itself to open the full Content Studio editor to correct title/description/category or submit explicit **Approve** / **Reject** review actions.
6. **Verified live Studio previews:** See [01_studio_dashboard_132.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc_initial_review_acceptance/01_studio_dashboard_132.png), [02_beard_styles_real_r2_images.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc_initial_review_acceptance/02_beard_styles_real_r2_images.png), [03_all_content_va_passed.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc_initial_review_acceptance/03_all_content_va_passed.png), [04_detail_preview_real_r2.png](file:///home/tony/projects/fansivibe_v1_backup/docs/architecture/autonomous_collector/afc_initial_review_acceptance/04_detail_preview_real_r2.png) (`consoleErrors=0`, `pageErrors=0`).

## C. Representative Founder Review Shortlist (19 Diverse `VA: Passed` Candidates — NOT Approved)

| # | Code | Entry ID | Category / Subcategory | Title | Clarity & Qwen Note | License / Attribution | Notes |
|---:|---|---|---|---|---|---|---|
| 1 | `WM-73524551` | `0fe9334f-7f9f-4a78-a45f-2fd646f42239` | Clothing / Jackets and blazers | Blue tailored jacket | `good` — well presented | `CC BY-SA 4.0` / サフィル | Clean modern garment |
| 2 | `WM-1434071` | `d71db214-bc3f-4fca-a6be-ffccddeac910` | Clothing / Jackets and blazers | Blazer | `good` — gold buttons & watch | `Public domain` / Qz10 | Clean tailored blazer |
| 3 | `WM-370842` | `489211a4-e197-4552-ba9e-6594f2f7030f` | Clothing / Jackets and blazers | Bomber jacket | `good` — classic bomber | `Public domain` / Unknown | Classic outerwear |
| 4 | `WM-22835743` | `b435a00c-9ed5-4624-8bf0-4329283939d0` | Clothing / Jackets and blazers | Boardjacket | `good` — brown quilted jacket | `CC BY-SA 3.0` / Jasonlee9102 | Casual outerwear |
| 5 | `WM-133877446` | `b6d101ce` *(see DB)* | Hairstyles / Curly and wavy | Wavy hair (51213255008) | `good` — soft voluminous curls | `CC BY 2.0` | Clear hair reference |
| 6 | `WM-2111547` | `6f0ad8a5` *(see DB)* | Hairstyles / Curly and wavy | Afro | `good` — afro clearly visible | `CC BY-SA 3.0` | Clear style example |
| 7 | `WM-2192718` | `a5586a76` *(see DB)* | Hairstyles / Curly and wavy | Aaron Neville 1990 | `good` — curly hair, 90s style | `CC BY 2.0` | Distinct curly profile |
| 8 | `WM-112789535` | `ceb5fe99` *(see DB)* | Complete outfits / Streetwear | Alyssa Baby | `good` — streetwear & accessories | `CC BY-SA 2.0` | Modern streetwear |
| 9 | `WM-112789537` | `cc25358f` *(see DB)* | Complete outfits / Streetwear | Alyssa in Gold | `good` — streetwear ensemble | `CC BY-SA 2.0` | Check visual similarity vs #8 |
| 10 | `WM-205751091` | `d213171f` *(see DB)* | Complete outfits / Office and interview | PT-ABM-AJS-1089 (1928) | `good` — suit and tie, formal | `Public domain` | Historical formal suit |
| 11 | `WM-3913540` | `5dd3229a-d895-4b76-a2f6-ee77781c82be` | Beard and grooming / Beard styles | Beard3 | `good` — well-defined, clear focus | `CC BY-SA 3.0` / KF | Modern beard close-up |
| 12 | `WM-970495` | `ded670dc-2d63-457c-b898-1efb12d4156c` | Beard and grooming / Beard styles | IsaacErbBowman23 | `good` — full classic beard | `Public domain` / W.J. Topley | Clear portrait |
| 13 | `WM-134725803` | `230a3665-a7a9-49a1-b163-476b9883d38e` | Beard and grooming / Moustache styles | Barnett A. Hook portrait | `good` — well-defined moustache | `Public domain` / Kern Bros | Clear moustache |
| 14 | `WM-38974755` | `19a963c1` *(see DB)* | Footwear / Loafers | Brown Loafers From the '90s | `good` — brown 90s loafers | `CC BY-SA 4.0` | Clear footwear shot |
| 15 | `WM-115654530` | `a3db2059` *(see DB)* | Footwear / Sneakers | 187's-shoes-double quarter | `good` — black/red high-top | `CC BY-SA 4.0` | Clean product angle |
| 16 | `WM-130663406` | `92d90842` *(see DB)* | Footwear / Sneakers | 2023 Adidas Yeezy Boost 350 V2 | `good` — sneaker design clear | `CC BY-SA 4.0` | Modern sneaker |
| 17 | `WM-2801515` | `8a590d25` *(see DB)* | Accessories / Belts | Belts | `good` — three distinct belts | `CC BY-SA 3.0` | Clear accessory set |
| 18 | `WM-4469278` | `05d7dab0` *(see DB)* | Accessories / Eyewear | 2008-07-27 Sunglasses | `good` — classic oversized | `CC BY-SA 4.0` | Well-presented eyewear |
| 19 | `WM-20770380` | `84e994c8` *(see DB)* | Accessories / Watches | "WIN" wristwatch | `good` — well-lit & focused | `Public domain` | Clean watch shot |
| 20 | `WM-3224397` | `094c09f4` *(see DB)* | Appearance education / Fashion aesthetics | Carbon fabric yc 3k 200 twill | `good` — textured twill weave | `CC BY 3.0` | Educational textile |

*(Full UUIDs for all entries are visible directly inside Content Studio and `fansivibe_catalogue_dev`.)*

## D. Suspected Near-Duplicate Groups (Flagged — Nothing Deleted)
- **Confirmed title + visual crop group (`Hairstyles / Curly and wavy`):**
  - `WM-1447147` (`LaurynHill`), `WM-2165884` (`LaurynHill cropped`), `WM-2660768` (`LaurynHill crop`) — all `passed`. `aHash` Hamming distance between `WM-2165884` and `WM-2660768` is **`9`** (above the strict `<= 4` automatic dedup threshold). **Recommendation:** Keep at most one (`WM-1447147` or `WM-2165884`) and reject the other two during founder review.
- **Same-subject series (review before approving both):**
  - `WM-112789535` (`Alyssa Baby`) & `WM-112789537` (`Alyssa in Gold`) — `Streetwear`
  - `WM-205751091`..`WM-205756094` (`PT-ABM-AJS-*`, 1928–1930s archival suit portraits) — `Office and interview`
  - `WM-115654429` (`1977's-shoes-with box`) & `WM-115654530` (`187's-shoes-double quarter`) — `aHash` dist **`10`**
- **Future targeted improvement (not implemented now):** Adding a `dHash`/perceptual crop-resistant embedding or normalized-title grouping check in `_execute_wikimedia_job()` will catch heavy crops without flagging unrelated black-and-white/studio portraits (`aHash` dist `5–8` produced false-positive pairs like wristwatch vs 80s hair).

## E. Publication Governance Verification (Read-Only Gate Check)
Verified directly against [catalogue_service.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_service.py):
- `publish_entry()` checks `_is_visual_eligibility_satisfied()` → **`True`**
- `is_entry_customer_eligible()` checks `_is_visual_eligibility_satisfied()` & `_is_provenance_public_eligible()` → **`True`**
- `serialize_entry_detail(..., customer_view=True)` strips all `_*` internal keys → **`True`**
- Pure gate matrix verified:
  - `VA: passed` → `True`
  - `VA: rejected_irrelevant` → **`False`**
  - `VA: uncertain_needs_review` → **`False`**
  - `VA: missing` → **`False`**
  - `approved_for_public_attribution_required` (attribution + license present) → **`True`**
  - `approved_for_public_attribution_required` (missing attribution) → **`False`**
  - `approved_for_public_attribution_required` (missing license) → **`False`**
  - `rights_check_required` → **`False`**
- **Customer isolation verified:** `GET /v1/catalogue?limit=200` → **`0`** published items; unauthenticated `/signed-url` → **`401`**.

## F. Customer Delivery Readiness & One Real Pre-Delivery Blocker Found
- **Existing customer endpoints:** `GET /v1/catalogue`, `GET /v1/catalogue/{code}`, `POST /v1/catalogue/{code}/stylist-context`, and customer media route `/v1/catalogue/media/{asset_id}/content`.
- **REAL BLOCKER FOUND (`catalogue_service.py:1305`):**
  - `get_media_content(..., customer_only=True)` currently requires `prov.rights_status.strip().lower() == "approved_for_public"` strictly, instead of calling `_is_provenance_public_eligible(prov)` (which also permits `approved_for_public_attribution_required` when attribution + license are present).
  - **Impact:** Once the founder approves and publishes Wikimedia CC/PD references, customer image requests to `/v1/catalogue/media/{asset_id}/content` will return **`404`** until that single line reuses `_is_provenance_public_eligible(prov)`.
- **Focused customer delivery acceptance checklist (to execute AFTER founder approves specific entry IDs AND `catalogue_service.py:1305` is fixed):**
  1. Publish only the founder-selected subset through existing governed `approve` + `publish` controls.
  2. Verify `/v1/catalogue/media/{asset_id}/content` returns HTTP `200` with matching image bytes from private R2 (and `404` for unpublished/rejected/uncertain assets).
  3. Verify Discover category placement, attribution/license rendering, and `offers == []` (zero invented prices/availability/affiliate links).
  4. Verify **Ask AI Stylist** handoff (`POST /v1/catalogue/{code}/stylist-context`) and confirm actual Stylist retrieval uses the selected visual reference cleanly.
  5. Verify withdrawal immediately returns `404` from customer API and media routes.

## G. Exact Founder Authorization Required to Proceed
1. **Explicit entry selection:** Reply with the exact entry IDs (or collection codes, e.g. from Section C) you approve for controlled publication.
2. **Pre-delivery fix authorization:** Approve updating the one-line check in `catalogue_service.py:1305` (`get_media_content`) to reuse `_is_provenance_public_eligible(prov)` so approved CC/PD images serve to customers without `404`.
3. **Optional cleanup decision:** Confirm whether to reject the duplicate `LaurynHill` crops (`WM-2165884`, `WM-2660768`).

## H. Remaining Technical Blockers
1. `catalogue_service.py:1305` customer media gate (`approved_for_public` vs `_is_provenance_public_eligible`) blocks customer delivery of attribution-required CC/PD images.
2. `Complete outfits` remains `-6` (`14/20` visually passed).
3. Heavy-crop near-duplicate detection (`aHash` misses `WM-2165884` vs `WM-2660768` at dist `9`).
4. No cross-process GPU lock shared with `llm_backend.py`.
5. `AFC-12C` commercial sources remain disabled; migration `0056_password_reset_tokens` remains deferred.
