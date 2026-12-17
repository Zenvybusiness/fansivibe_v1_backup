# D06-C — Discover Authorized Catalogue Sourcing and Publication Readiness

**Date:** 18 December 2026  
**Branch:** `d03-r1-discover-categories` (isolated Discover development branch; **not merged into `main`**)  
**Status:** Sourcing Plan & Publication Rejection Gates Complete — **Stopped before catalogue ingestion or publication**

---

## 1. Phase 1 — Authorized Content Source Options & Licensing Requirements

Fansivibe strictly separates **illustrative fashion references** (`looks`, `CatalogKnowledgeSource`, editorial inspiration) from **exact commercial product records** (`products`, `retailer_offers`).

| Source Option | Applicable Categories | Commercial-Use & License Terms | Attribution & Rights Holder | Modification & Subject-Release Restrictions |
| :--- | :--- | :--- | :--- | :--- |
| **1. Commissioned / First-Party Photography** | Hairstyles, Beards, Outfits, Category Tiles | Full commercial display, mobile/web delivery, cropping/resizing owned by Fansivibe | Fansivibe (or studio work-for-hire agreement) | Signed model/talent release required for all recognizable faces; stored in private R2 (`R2_*`) |
| **2. Licensed Stock / Open-License Photography (e.g. Wikimedia Commons)** | Hairstyles, Beards | Must verify per-file license (`CC0 1.0`, `PD`, `CC BY 2.0`, `CC BY-SA 3.0`) permits commercial display | Creator attribution required for `CC BY*`; `CC BY-SA` requires share-alike notice if derivative | **Subject/model release required** for recognizable faces (`real-pompadour-reference-01`, `real-induction-cut-v81`, `real-high-and-tight-v81` currently lack model release -> **blocked from prod**) |
| **3. Appropriately Disclosed AI-Generated Editorial Examples** | Outfits (`WP1`–`WP4`), Editorial Moodboards | First-party generated editorial examples; **must display `"AI-generated example"`** label | Fansivibe (generated 2026-12-04 via built-in imagegen, zero customer/catalog inputs) | Never used for real commercial products, never claimed as real photographs or physical fit proof |
| **4. Customer-Authorized Imagery** | Personal Wardrobe / Try-On only | Owner-scoped private use only (`user_id` isolated) | Customer retains rights | **Never** published into public Discover catalogue |
| **5. Authorized Commercial Feeds (`AmazonProductAdapter`)** | Clothing, Sneakers, Grooming, Accessories, Bags, Watches, Jewelry | PA-API 5.0 / Rainforest API affiliate terms | Merchant / Brand / Amazon | **Direct CDN hotlinks only** (`m.media-amazon.com`); never download, mirror, or re-host on R2 |

---

## 2. Phase 2 — Initial Hairstyle, Beard & Outfit Catalogue Coverage Plan

### 2.1 Authoritative Backend `looks` (4 Hairstyles + 4 Beards) & Priority Outfits (4–6)

| Canonical ID | Category | Title & Key Fashion Attributes | Professional Knowledge & Detail Readiness | Matching Visual Evidence | Publication Eligibility | Related Refs & Actions |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `textured_quiff` | `hair` | **Textured Quiff** — Medium top, tapered sides, matte dry separation | `CatalogKnowledgeSource`: `stylingTips`, `maintenance`, `bestFor` (**Ready**) | `tq-soft-blend-01` (4 synthetic views, `internal_only`) | **Blocked** (needs cleared photo or barber-reviewed asset) | Related: `classic_pompadour`, `side_part`; Action: `Show to barber` |
| `classic_pompadour` | `hair` | **Classic Pompadour** — Volume front, swept back, clean sides | `CatalogKnowledgeSource` (**Ready**) | `real-pompadour-reference-01` (`CC BY-SA 3.0`, no model release) | **Blocked** (model release missing) | Related: `textured_quiff`; Action: `Show to barber` |
| `side_part` | `hair` | **Side Part** — Structured parting, neat taper, office/formal | `CatalogKnowledgeSource` (**Ready**) | None (`image_ref` = `NULL`) | **Blocked** (missing visual) | Related: `classic_pompadour`; Action: `Show to barber` |
| `brushed_up_undercut` | `hair` | **Brushed Up Undercut** — Disconnected sides, lifted crown | `CatalogKnowledgeSource` (**Ready**) | None (`image_ref` = `NULL`) | **Blocked** (missing visual) | Related: `textured_quiff`; Action: `Show to barber` |
| `classic_stubble` | `beard` | **Classic Stubble** — Short uniform 3mm stubble, natural cheek line | `CatalogKnowledgeSource` (`GROOMING_LOOKS`, **Ready**) | None (`image_ref` = `NULL`) | **Blocked** (missing visual) | Related: `structured_goatee`; Action: `Trim guide` |
| `structured_goatee` | `beard` | **Structured Goatee** — Defined chin & moustache, clean cheeks | `CatalogKnowledgeSource` (**Ready**) | None (`image_ref` = `NULL`) | **Blocked** (missing visual) | Related: `goatee_with_mustache`; Action: `Trim guide` |
| `full_beard` | `beard` | **Full Beard** — Rounded full coverage, cheek/neck contour | `CatalogKnowledgeSource` (**Ready**) | None (`image_ref` = `NULL`) | **Blocked** (missing visual) | Related: `classic_stubble`; Action: `Trim guide` |
| `goatee_with_mustache` | `beard` | **Goatee with Mustache** — Connected chin + upper lip | `CatalogKnowledgeSource` (**Ready**) | None (`image_ref` = `NULL`) | **Blocked** (missing visual) | Related: `structured_goatee`; Action: `Trim guide` |
| `city-layers` | `outfits` | **City Layers** — Navy overshirt, cream tee, charcoal trousers | `discover_2_catalogue.dart` + `CompleteLooks` slot contract | `wp1_city_layers_v1_768.webp` (AI-generated example) | **Conditional** (eligible only with `"AI-generated example"` label & R2 upload) | Related: `effortless`, `quiet-classic`; Action: `Build with Wardrobe` |
| `courtyard` | `outfits` | **Courtyard Fusion** — Festive/fusion layering | `discover_2_catalogue.dart` | `wp2_courtyard_celebration_v1_768.webp` (AI-generated) | **Conditional** (with AI-example label) | Related: `modern-kurta`; Action: `Build with Wardrobe` |
| `coastal` | `outfits` | **Coastal Neutrals** — Soft-contrast light tailoring | `discover_2_catalogue.dart` | `wp1_soft_contrast_v2_768.webp` (AI-generated) | **Conditional** (with AI-example label) | Related: `city-layers`; Action: `Build with Wardrobe` |
| `court-side` | `outfits` | **Court-Side Layers** — Smart-casual weekend layers | `discover_2_catalogue.dart` | `wp4_inspiration_weekend_640.webp` (AI-generated) | **Conditional** (with AI-example label) | Related: `street-uniform`; Action: `Build with Wardrobe` |

---

## 3. Reference-to-Image Provenance Matrix & Data Readiness

- **Hairstyles (4 backend / 12 Discover 2.0):** Knowledge text is **100% ready** for the 4 backend `HAIRSTYLE_LOOKS`. **0 / 4** have production-cleared visuals (`real-cornrows-reference-01-long-cornrows` [PD-user] and `real-ponytail-reference-01-ponytail` [CC0 1.0] have no recognizable face, but are not in the 4 core `HAIRSTYLE_LOOKS` codes). **Missing:** 4–12 cleared hairstyle photos with model releases.
- **Beards (4 backend / 6 Discover 2.0):** Knowledge text is **100% ready** for the 4 backend `GROOMING_LOOKS`. **0 / 4** have cleared visuals. **Missing:** 4–6 cleared beard contour photos with model releases.
- **Outfits (8 Discover 2.0 + `CompleteLooks`):** **4+** `WP1`–`WP4` AI-generated editorial WEBPs are available as **conditional editorial examples** (requires `"AI-generated example"` disclosure). **Missing:** Cleared real-photo lookbook assets if non-AI editorial photos are desired.
- **Category Thumbnails (10 tiles):** All 10 `discover_cat_*.jpg` / `editorial_look_streetwear.jpg` tiles currently have `rights = unknown-not-recorded` -> **0 / 10 cleared**.

---

## 4. Phase 3 — Minimal Image Acquisition, Storage & Publication Workflow

1. **No Prohibited Mirroring:** Commercial product images (`AmazonProductAdapter`) stay on merchant CDNs (`products.image_urls`); never downloaded or re-hosted on R2.
2. **Cleared Editorial / Knowledge Visuals on R2:**
   - Validate image bytes via `visual_assets.py` (format, dimensions, SHA-256) and attach `Provenance` + `PhotoSource` (`publication="granted"`, `expires_at` if time-limited).
   - Upload to private R2 bucket via `CloudflareR2StorageAdapter` (`ObjectStoragePort`).
   - Write `looks.image_ref` JSONB with `publication: "granted"`, `objectKey` (or approved `https://` CDN URL), `canonical_id`, and `expires_at` (if applicable).
3. **D06-B Resolver Gate Preserved:** `resolve_look_image_url` ([discover.py](../../backend/app/application/discover.py)) enforces `publication == "granted"`, non-expired `expires_at`, non-synthetic/non-fixture flags, and HTTPS-only delivery in production/staging.

---

## 5. Phase 4 — Publication Validation Tests & Release Blockers

Added [test_d06_c_publication_readiness.py](../../backend/tests/test_d06_c_publication_readiness.py) verifying all 8 rejection gates:
- Rejects missing/uncertain rights (`publication: "pending"` / `"unknown"`, `permission: "internal_only"`).
- Rejects expired, naive, or malformed `expires_at` timestamps (added `expires_at` enforcement in `resolve_look_image_url`).
- Rejects synthetic/fixture representations (`is_synthetic: True`, `is_fixture: True`, `include_synthetic=False`).
- Rejects incorrect category mappings (`ProductFilterCriteria` strict category isolation).
- Rejects unsupported reference details (`_validate_entry` raises `KnowledgeError` on missing `stylingTips`/`maintenance`/`bestFor`).
- Rejects unapproved local assets (`assets/images/...` in prod) and insecure/malformed URLs (`http://`, `javascript:`, `data:`, `file:`, credentials, whitespace, >2000 chars).

### Release Blockers
1. **Zero commercially cleared Hairstyle & Beard photos** (model releases missing).
2. **Zero cleared Category Thumbnail tiles** (`discover_cat_*.jpg` unrecorded rights).
3. **R2 storage credentials (`R2_*`) & external commercial feeds (`AMAZON_*`)** deferred.

---

## 6. Decisions Requiring Founder Approval

1. **Hairstyle & Beard Visual Sourcing:** Approve commissioning/licensing 8–12 Hairstyle & Beard photos with signed model releases (or approve `CC0` back-view assets where applicable).
2. **AI-Generated Editorial Outfits (`WP1`–`WP4`):** Approve publishing `WP1`–`WP4` outfit editorials with explicit `"AI-generated example"` badges and updating `ke0/visual_references.csv`.
3. **Category Tiles:** Approve replacing or licensing the 10 `discover_cat_*` thumbnail images.
4. **Next Execution Gate:** Authorize `R2_*` configuration + staged ingestion into `fansivibe_test` once cleared assets are provided.
