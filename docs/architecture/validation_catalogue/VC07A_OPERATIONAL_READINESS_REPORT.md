# VC-07A — Pilot Collection Operational Readiness Report

**Status:** **READY FOR FOUNDER-AUTHORIZED PILOT (Zero real entries collected or published yet).**
**Scope:** Reuses existing `admin_studio/`, `FANSIVIBE_MASTER_COLLECTION_WORKBOOK_V1.xlsx`, `VC07A_PILOT_COLLECTION_KIT.md`, `VC07A_FIRST_15_SLOTS.csv`, and `VC02_FIRST_100_COLLECTION_PLAN.csv`. No parallel catalogue, no scraping, no fabricated data, no R2 writes.

---

## 1. Founder Admin Studio Startup & Operating Guide (Zero Secrets)
```bash
# Terminal 1 — FastAPI backend (authorized isolated dev/test DB)
export FANSIVIBE_OPERATOR_API_KEY="<your-32+-char-operator-key>"
export FANSIVIBE_ADMIN_ACTOR_SECRET="<your-actor-hmac-secret>"
export DATABASE_URL="<your-authorized-isolated-db-url>"
export MEDIA_STORAGE_PROVIDER="fake"   # switch to "r2" ONLY when authorized bucket is confirmed
cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Private Admin Studio proxy (zero secrets in browser)
export FANSIVIBE_OPERATOR_API_KEY="<same-operator-key>"
export FANSIVIBE_ADMIN_ACTOR_SECRET="<same-actor-hmac-secret>"
export ADMIN_STUDIO_PASSWORD="<founder-passcode>"
export ADMIN_STUDIO_ACTORS="founder,cofounder"
node admin_studio/server.mjs
```
1. Open `http://127.0.0.1:4173` and sign in as `founder` or `cofounder` (`HttpOnly; SameSite=Strict` + CSRF token).
2. **Screen 3 (Create/Edit):** Create draft using the assigned `collection_code` from `VC07A_FIRST_15_SLOTS.csv`.
3. **Screen 4 (Dynamic Forms):** Fill only verified family attributes; leave unknowns blank.
4. **Screen 5 (Media & Rights):** Upload authorized JPEG/PNG/WebP (≤15 MB) with full provenance (`provider`, `source_page_url`, `license_label`, `license_source_url`, `attribution_text`, `rights_status`).
5. **Screens 6–7 (Variants & Offers, Family A only):** Add SKU/size/color variants and verified HTTPS retailer offers (INR, `last_checked_at` UTC; expires after **14 days**).
6. **Screen 8 (Knowledge Mapper):** Search and link existing M3 `doc_id`s (read-only; D1 preserved).
7. **Screen 9 (Look Composer, Family C only):** Link component `collection_code`s.
8. **Screen 12 (Customer Preview):** Verify customer-safe JSON (D1/D4 filtered, `demand_signal_available: false`).
9. **Screen 11 (Review & Publish):** Validate → Approve (second founder recommended) → Publish.
10. **Verify live:** Check `GET /v1/catalogue/{collection_code}` and customer app surfaces (Home / Discover / AI Stylist / Wardrobe / Profile).

---

## 2. First 15 Pilot Collection Slots (Reused from `VC07A_FIRST_15_SLOTS.csv`)
| Code | Family | Category / Subcategory | Template | M3 Mapping | Media Required | Offer / Action Notes |
|---|---|---|---|---|---|---|
| `FV100-001` | A | Clothing / Shirts | `clothing` | `term-oxford-shirt` | primary + detail | Commercial product; verified INR offer; compare/open link |
| `FV100-023` | A | Clothing / Indian and ethnic wear | `clothing` | `garment:cotton-straight-kurta` | primary | Commercial product; verified INR offer |
| `FV100-031` | A | Footwear / Sneakers | `footwear` | `footwear:minimal-white-sneaker` | primary | Commercial product; verified INR offer |
| `FV100-037` | A | Footwear / Sandals and slides | `footwear` | `footwear:kolhapuri-sandal` | primary | Tag `ethnic_footwear`; verified INR offer |
| `FV100-057` | A | Accessories / Watches | `accessory` | `accessory:minimal-dress-watch` | primary | Commercial product; verified INR offer |
| `FV100-055` | A | Beard and grooming / Grooming products and tools | `grooming_product` | `grooming:beard-trimmer` | primary | Commercial product; verified INR offer |
| `FV100-041` | B | Hairstyles / Short | `hairstyle` | `hair:textured-crop` | primary + side | Appearance ref; barber instructions |
| `FV100-049` | B | Beard and grooming / Beard styles | `beard_reference` | `grooming:short-stubble` | primary + side | Appearance ref; barber instructions |
| `FV100-082` | B | Appearance education and trends / Color palettes | `color_palette` | `color:neutral-office-capsule` | swatch/diagram | Founder swatch asset (`>=3` hex) |
| `FV100-086` | B | Appearance education and trends / Fashion aesthetics | `aesthetic` | `aesthetic:quiet-minimal` | primary | Authorized mood image |
| `FV100-053` | C | Beard and grooming / Hair and beard combinations | `hair_beard_combo` | `hair+grooming:crew-cut-plus-boxed-beard` | primary | Composite look (`LookComposer`) |
| `FV100-072` | C | Complete outfits / Office and interview | `complete_outfit` | `outfit:white-shirt-pleated-derby` | primary | Composite look + Wardrobe Match / Recreate |
| `FV100-054` | D | Beard and grooming / Grooming routines | `grooming_routine` | `grooming:humid-summer-daily-routine` | diagram/cover | Original editorial steps |
| `FV100-091` | D | Appearance education and trends / Body fit and silhouette | `appearance_education` | `fit:shirt-shoulder-collar-check` | diagram | POL-14 safe self-check guide |
| `FV100-093` | E | Appearance education and trends / Trend references | `trend_observation` | `trend:relaxed-tailoring-india` | primary | Cited sources; `DEMAND_SIGNAL_AVAILABLE=False` |

**Publication checklist (every slot):** Required fields complete · Unknowns left blank · Media rights `approved_for_public` with full provenance · Offers verified ≤14d (Family A) · M3 `doc_id` linked · Customer Preview clean · Reviewer approval recorded · Revision & Audit logged.

---

## 3. First 100 Collection Allocation (`VC02_FIRST_100_COLLECTION_PLAN.csv`)
| Family | Role | Count |
|---|---|---:|
| **A** | Commercial products | **50** |
| **B** | Appearance references | **21** |
| **C** | Composite looks | **16** |
| **D** | Educational content | **10** |
| **E** | Dated trend observations | **3** |
| **Total** | | **100** |

---

## 4. Source & Image-Rights Compliance Matrix
| Source Type | Allowed? | Requirement |
|---|---|---|
| Manually entered authorized retailer HTTPS link | **YES** | Verify product page manually; record UTC `last_checked_at` (14-day TTL) |
| Approved affiliate link | **YES (when enrolled)** | Use only real approved affiliate credentials; never invent tracking URLs |
| Authorized retailer API data | **YES (when licensed)** | Preserve API attribution & freshness timestamp |
| Manually collected original product info | **YES** | Never fabricate fit, fabric, stock, or prices |
| Founder-original / open-licensed images | **YES** | Record license label, URL, attribution, `approved_for_public` |
| Automated scraping (Amazon, Flipkart, Meesho, etc.) | **NO** | Prohibited without approved compliant acquisition method |
| Copying/rehosting unpermitted retailer images | **NO** | Prohibited; triggers `rights_check_required` block |

---

## 5. Two-Founder Concurrent Collection Workflow
1. **Slot ownership:** Assign non-overlapping `collection_code`s before drafting (`founder` vs `cofounder`).
2. **Duplicate prevention:** Backend enforces unique `collection_code` (`409`), SHA-256 media dedup (`409`), and optimistic concurrency (`expected_version`, `409`).
3. **Workbook bulk import (Screen 10):** Always run **Dry-Run Validate** before **Confirm Import**; rows always land as `pending_review` / `not_published` drafts (formulas rejected).
4. **Peer review:** Author drafts & attaches provenance → **other founder** reviews rights, facts, D4 freshness, and M3 mapping → approves & publishes (logged via HMAC-verified `X-Admin-Actor` in `catalogue_audit_events` and `catalogue_revisions`).
5. **Takedown / expiry:** Flag `rights_check_required` immediately on any rights dispute (DEC-079 suppresses customer content); refresh Family A offers within 14 days.

---

## 6. Explicit Blockers Requiring Founder Decision Before First Real Entry
1. **Target database & R2 bucket authorization** for real pilot entries (staging/pilot DB + whether real pilot images upload to `fansivibe-media-dev` or a dedicated bucket).
2. **Authorized image sources** for the first 15 slots (founder-shot originals vs verified open-license/brand-approved assets).
3. **Retailer/affiliate enrollment** (manual retailer links only for pilot vs approved affiliate program credentials).
4. **Slot ownership split** between `founder` and `cofounder` for the first 15 pilot codes.

**First action once approved:** Start the two terminals in Section 1, sign in at `http://127.0.0.1:4173`, and create pilot slot **`FV100-001`** (`Oxford Shirt`, Family A) end-to-end through Screen 3 → 4 → 5 → 6 → 7 → 8 → 12 → 11.
