# VC-07A — First 15-Slot Pilot Collection Kit

**Source of truth:** `VC02_FIRST_100_COLLECTION_PLAN.csv` (all 15 slots in `VC07A_FIRST_15_SLOTS.csv` count toward the First-100 quota).
**Strict rule:** Do **not** fabricate products, prices, links, or images. Every published entry requires verified source metadata and approved media rights.

## 1. Startup Commands (Both Founders)
```bash
# Terminal 1 — FastAPI backend (isolated DB)
export FANSIVIBE_OPERATOR_API_KEY="<32+-char-key>"
export FANSIVIBE_ADMIN_ACTOR_SECRET="<hmac-secret>"
cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Private Admin Studio
export FANSIVIBE_OPERATOR_API_KEY="<same-key>"
export FANSIVIBE_ADMIN_ACTOR_SECRET="<same-secret>"
export ADMIN_STUDIO_PASSWORD="<founder-passcode>"
export ADMIN_STUDIO_ACTORS="founder,cofounder"
node admin_studio/server.mjs
```
Open `http://127.0.0.1:4173` and sign in with your founder actor name (`founder` or `cofounder`).

## 2. Master Collection Workbook
- Download inside Admin Studio (**Screen 10 — Bulk Import → Download XLSX Template**) or directly from `docs/architecture/validation_catalogue/FANSIVIBE_MASTER_COLLECTION_WORKBOOK_V1.xlsx` (25 sheets, no formulas allowed).
- Always run **Dry-Run Validate** before **Confirm Import**. Imported rows always land as `pending_review` / `not_published`.

## 3. Collection Checklists
- **Required fields:** `collection_code`, `content_family`, `primary_category`, `primary_subcategory`, `title`, `short_description` (≥10 chars), `source_layer`. Leave unknown attributes blank (never invent).
- **Image rights:** Record `provider`, `source_page_url`, `license_label`, `license_source_url`, `attribution_text`, and `rights_status = approved_for_public` ONLY when verified. No unauthorized retailer image copying.
- **Retailer offers (Family A only):** Record verified HTTPS `product_url`, actual `price`, `currency` (`INR`), `in_stock`, and UTC `last_checked_at`. Offers expire after **14 days** (`stale`).
- **Knowledge mapping:** Search existing M3 `doc_id`s in **Screen 8**; never alter M3 status or recollect canonical definitions.
- **Review & publish:** Validate → Approve → Preview customer card → Publish.

## 4. Progress Tracking
Track completion live in **Admin Studio → Screen 1 (Dashboard)** across all 15 pilot slots (`FV100-001`, `023`, `031`, `037`, `057`, `041`, `049`, `053`, `055`, `054`, `072`, `082`, `086`, `091`, `093`).
