# VC-07B — First Real Catalogue Entry (`FV100-001`) & Founder Activation Guide

**Current verified progress:** Real catalogue entries collected = **`0`** | Published = **`0`**.
**Environment status:** **ACTIVATED & VERIFIED (local Ubuntu laptop only)** — see `VC07B_OPERATIONAL_ACTIVATION_REPORT.md`.

---

## 1. Activated Persistent Collection Environment
| Component | Active Configuration | Isolation & Safety |
|---|---|---|
| **Database** | `fansivibe_catalogue_dev` inside `fansivibe-vc03-postgres16` (`127.0.0.1:55433`, PG `16.16`) | Migrated cleanly via Alembic to **`0053 (head)`**. Separate `fansivibe_catalogue_migrator` (owner) & least-privilege `fansivibe_catalogue_app` runtime role. Denied access to `fansivibe_vc03_test` & `fansivibe_vc03_fresh_test`. |
| **Media storage** | Cloudflare R2 bucket **`fansivibe-media-dev`** (`MEDIA_STORAGE_PROVIDER=r2`, `R2_REGION=auto`, private) | Adapter key format: `visuals/{provider}/{provider_asset_id}/original\|thumbnail.{ext}`. `0` objects under `visuals/catalogue_pilot/`. Read-only check PASS; zero synthetic uploads. |
| **Secret config** | `~/.config/fansivibe/catalogue-pilot.env` (`chmod 600`, dir `0700`, outside Git) | Separate migrator file: `~/.config/fansivibe/catalogue-pilot-migrator.env` (`chmod 600`). Zero secrets in repository or logs. |
| **Access** | Local-only: FastAPI `127.0.0.1:8000` + Admin Studio `127.0.0.1:4173` | `ADMIN_STUDIO_ACTORS=founder` initially (`cofounder` supported later). `HttpOnly; SameSite=Strict` cookie + CSRF + HMAC `X-Admin-Actor`. |
| **Backup** | `pg_dump -Fc` + `pg_restore --list` + SHA-256 under `~/.local/share/fansivibe/backups/catalogue/` (`0600`) | First baseline dump verified (`206,056B`). Proposed retention: **30 days** (no auto-deletion). |

---

## 2. Founder Startup & Shutdown Instructions
1. *(After laptop reboot only)* ensure the PG16 container is running:
   ```bash
   docker start fansivibe-vc03-postgres16
   ```
2. Start FastAPI + Private Admin Studio:
   ```bash
   bash backend/scripts/start_admin_studio.sh
   ```
3. Open **`http://127.0.0.1:4173`** in your browser.
4. Sign in with username **`founder`** and the password stored in `~/.config/fansivibe/catalogue-pilot.env` (read it locally without sharing):
   ```bash
   grep '^ADMIN_STUDIO_PASSWORD=' ~/.config/fansivibe/catalogue-pilot.env
   ```
5. Press **`Ctrl+C`** in the terminal to stop both services cleanly. Persistent PostgreSQL and R2 data remain untouched.

---

## 3. Field-by-Field Checklist for First Real Entry — `FV100-001`
*(Source: `VC07A_FIRST_15_SLOTS.csv` — zero invented data; fill only verified facts.)*

| Step (Admin Studio) | Field | Value / Requirement |
|---|---|---|
| **Screen 3 — Create Draft** | `collection_code` | `FV100-001` |
| | `content_family` | `A` (Commercial product) |
| | `primary_category` / `subcategory` | `Clothing` / `Shirts` |
| | `title` | Actual verified Oxford shirt product title (brand + model) |
| | `short_description` | Concise factual description (≥10 chars; no fit guarantee claims) |
| | `source_layer` | `verified_fact` / `editorial_judgment` |
| **Screen 4 — Dynamic Form** | Attributes | `prod_brand`, `prod_colors`, `prod_fit`, `prod_materials`, `prod_formality`, plus relevant construction/style details *(leave unknowns blank)* |
| **Screen 5 — Media & Rights** | Images required | Authorized **`primary`** + **`detail`** images (JPEG/PNG/WebP, ≤15 MB each) |
| | Provenance & rights | `provider`, `source_page_url`, `license_label`, `license_source_url`, `attribution_text`, `rights_status = approved_for_public` |
| **Screen 6 — Variants** | Size / color / SKU | Real available size variants (separate entity from product & offers) |
| **Screen 7 — Retailer Offers** | Manual HTTPS offer (INR) | `retailer_slug`, verified HTTPS `product_url`, verified INR `price`, `in_stock` (if verified), UTC `last_checked_at` (**14-day max freshness policy**) |
| | Affiliate mode | Deferred — plain verified HTTPS retailer URL only |
| **Screen 8 — Knowledge Mapper** | Authoritative M3 `doc_id` | **`term-oxford-shirt`** *(read-only link; note overlay status drift preserved)* |
| **Screen 12 — Preview** | Template | **`clothing`** |
| **Screen 11 — Review & Publish** | Publication gate | Validate → approve → publish ONLY after real info & authorized assets are verified → check `GET /v1/catalogue/FV100-001` |

---

## 4. First 15 Pilot Slot Assignment Sheet (`0 / 15` Collected)
*(Cofounder access can be enabled in a later separately authorized shared-access phase.)*

| Owner | Pilot Codes |
|---|---|
| `founder` | `FV100-001`, `FV100-023`, `FV100-031`, `FV100-037`, `FV100-057`, `FV100-055`, `FV100-072`, `FV100-093` |
| `cofounder` *(deferred)* | `FV100-041`, `FV100-049`, `FV100-053`, `FV100-054`, `FV100-082`, `FV100-086`, `FV100-091` |

---

## 5. Manual Daily Backup Command & Restore Reference
```bash
BACKUP_DIR="$HOME/.local/share/fansivibe/backups/catalogue"
mkdir -p "$BACKUP_DIR" && chmod 700 "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DUMP="$BACKUP_DIR/fansivibe_catalogue_dev_${STAMP}.dump"
umask 077
docker exec fansivibe-vc03-postgres16 sh -c 'pg_dump -Fc -U vc03_admin fansivibe_catalogue_dev' > "$DUMP"
docker exec -i fansivibe-vc03-postgres16 pg_restore --list < "$DUMP" > /dev/null
sha256sum "$DUMP" > "${DUMP}.sha256"
```
**Restore rule:** Always restore into a **separate** verification/recovery database (never overwrite `fansivibe_catalogue_dev`). **R2 recovery note:** Database backups do not protect R2 image objects; keep source originals offline and enable R2 versioning before bulk collection.
