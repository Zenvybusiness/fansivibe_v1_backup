# AFC-12B.2 — Catalogue API 404 Resolution

**Date:** 2026-12-31  
**Root Cause:** **Test script URL mismatch — ZERO application bug.**

- The `AFC-12B.1` CDP script requested `/v1/catalogue/entries`, which does **not** exist on the published router (`/entries` is admin-only under `/v1/admin/catalogue/entries`).
- The actual published router ([published_catalogue.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/api/routers/published_catalogue.py#L39)) uses `APIRouter(prefix="/v1/catalogue")`, which **matches `unified_catalogue_client.dart` exactly**:
  - `GET /v1/catalogue` → **`200`** (`['SYNTH-SHIRT-12B2', 'SYNTH-REF-12B2']`; `NOBERO-BLOCKED-12B2` excluded!)
  - `GET /v1/catalogue/SYNTH-SHIRT-12B2` → **`200`** (`buy_url = "https://www.flipkart.com/synth/p/itm12b2"`)
  - `POST /v1/catalogue/SYNTH-SHIRT-12B2/stylist-context` → **`200`**
  - `GET /v1/catalogue/SYNTH-REF-12B2` → **`200`** (`offers = []`)
  - `GET /v1/catalogue/NOBERO-BLOCKED-12B2` → **`404`** (blocked!)
  - `GET /v1/catalogue/candidates` → **`200`**
  - After withdrawal (`rights_check_required`): `GET /v1/catalogue/SYNTH-SHIRT-12B2` → **`404`**!
- **`AFC12B2_API_ALL=PASSED`** · **`PG16_DROPPED_CLEANLY=true`**.
