# VC-07B.1 — Combined Content Studio Plan

**Decision:** `DEC-081` (approved 2026-12-29)
**Objective:** Replace the fragmented 13-screen daily workflow with one cohesive, content-oriented studio on top of the existing FastAPI, PostgreSQL (`0053`), R2, and Flutter catalogue infrastructure.

## Implementation Batches

| Batch | Scope | Key Files |
|---|---|---|
| **CS-01** | Content-oriented 11-item navigation (`Dashboard`, `Products`, `Hairstyles`, `Beard Styles`, `Complete Outfits`, `Style Guides`, `Trends`, `All Content`, `Drafts`, `Bulk Import`, `Advanced Management`) + real DB dashboard KPIs & recent activity | `admin_studio/public/app.js`, `admin_studio/public/styles.css`, `backend/app/application/catalogue_service.py` |
| **CS-02** | Unified **Product Studio** combining identity, auto-suggested code, multi-image drag-and-drop gallery + rights/provenance, dynamic category specs, inline variants, inline manual HTTPS retailer offers (14-day TTL), read-only M3 knowledge links, and sticky actions | `admin_studio/public/app.js`, `backend/app/api/routers/admin_catalogue.py` |
| **CS-03** | Dedicated **Hairstyle Studio**, **Beard Studio**, **Complete Outfit Studio** (with look components), **Style Guide Studio**, and **Trend Studio** — noncommercial entries never require retailer offers | `admin_studio/public/app.js` |
| **CS-04** | Idempotent unified submission engine `POST /v1/admin/catalogue/entries/submit` with SHA-256 dedup, duplicate `collection_code` `409` protection, partial-failure safety (`incomplete` stays unpublished), governed `pending_review` vs authorized `publish`, and safe media detach (`DELETE /entries/{id}/media/{asset_id}`) | `backend/app/application/catalogue_service.py`, `backend/app/api/routers/admin_catalogue.py` |
| **CS-05** | Reuse existing Flutter Discover integration (`UnifiedCatalogueClient`, `unified_catalogue_card_section.dart`, `unified_catalogue_detail_screen.dart`) with zero per-entry generated Dart files and full `DEC-079` preservation | Existing Flutter Discover feature |
| **CS-06** | Isolated synthetic backend tests (`test_vc07b1_combined_studio.py`), regression (`test_unified_catalogue_v1.py`), and real Brave CDP acceptance (`vc07b1_brave_cdp_acceptance.mjs`) | `backend/tests/test_vc07b1_combined_studio.py`, `backend/scripts/vc07b1_brave_cdp_acceptance.mjs` |

## Safety Boundaries Preserved
- Zero modifications to `fansivibe_catalogue_dev` (`0053`, `0` entries).
- Zero live Cloudflare R2 writes during implementation/verification.
- Zero changes to authoritative M3 knowledge, M4 scoring, or Flutter source files.
- Affiliate integration remains deferred; manual HTTPS retailer links only.
