# VC-07B — First Real Catalogue Entry (`FV100-001`) & Founder Activation Guide

**Current verified progress:** Real catalogue entries collected = **`0`** | Published = **`0`**.
**Status:** **STOPPED AT FOUNDER AUTHORIZATION BOUNDARY** (no DB provisioned, no R2 writes performed, no real product data invented).

---

## 1. Proposed Persistent Collection Environment (Awaiting Approval)
| Component | Recommendation | Isolation & Safety |
|---|---|---|
| **Database** | Dedicated persistent PostgreSQL 16 DB (e.g., `fansivibe_catalogue_dev` — **NOT** `fansivibe_vc03_test` or `fansivibe_vc03_fresh_test`) | Never mixed with disposable acceptance fixtures; migrated cleanly via `alembic upgrade head` to **`0053`** |
| **Media storage** | Existing authorized dev bucket `fansivibe-media-dev` under catalogue prefix `visuals/<provider>/` (or `MEDIA_STORAGE_PROVIDER=fake` local disk until R2 pilot write is approved) | Separate from `users/` private media; SHA-256 deduplicated; original + WebP thumbnail |
| **Backup & recovery** | Daily `pg_dump -Fc` snapshot of the persistent catalogue DB + immutable `catalogue_revisions` & `catalogue_audit_events` | Zero silent overwrites; R2 object versioning recommended before bulk 100-entry run |
| **Two-founder access** | Both founders connect through `admin_studio/server.mjs` using `ADMIN_STUDIO_ACTORS=founder,cofounder` | HMAC-signed `X-Admin-Actor` attribution, `HttpOnly; SameSite=Strict` cookie, CSRF token, `expected_version` `409` concurrency guard |

---

## 2. Single Founder Startup Command
Create `~/.config/fansivibe/catalogue-pilot.env` (outside Git, `chmod 600`) with the keys listed by the script, then run:
```bash
bash backend/scripts/start_admin_studio.sh
```
Open **`http://127.0.0.1:4173`** and sign in with `founder` or `cofounder`. *(Script refuses to run against disposable acceptance DB names and exits cleanly on `Ctrl+C`.)*

---

## 3. Field-by-Field Guide for First Real Entry — `FV100-001`
*(Source: `VC07A_FIRST_15_SLOTS.csv` — zero invented data; fill only verified facts.)*

| Step (Admin Studio) | Field | Value / Requirement |
|---|---|---|
| **Screen 3 — Create Draft** | `collection_code` | `FV100-001` |
| | `content_family` | `A` (Commercial product) |
| | `primary_category` / `subcategory` | `Clothing` / `Shirts` |
| | `title` | Real verified Oxford shirt name (e.g., exact brand + model) |
| | `short_description` | Concise factual description (≥10 chars; no claims of fit guarantee) |
| | `source_layer` | `verified_fact` / `editorial_judgment` (honest source) |
| **Screen 4 — Dynamic Form** | Required attributes | `prod_brand`, `prod_colors`, `prod_fit`, `prod_materials`, `prod_formality` *(leave any unknown blank)* |
| **Screen 5 — Media & Rights** | Images required | **`primary`** + **`detail`** (JPEG/PNG/WebP, ≤15 MB each) |
| | Provenance required | `provider`, `source_page_url`, `license_label`, `license_source_url`, `attribution_text`, `rights_status = approved_for_public` *(authorized brand/studio/original shot ONLY)* |
| **Screen 6 — Variants** | SKU / size / color | Real product variants (kept separate from canonical product & retailer offers) |
| **Screen 7 — Retailer Offers** | Verified offer (INR) | `retailer_slug`, verified HTTPS `product_url`, real `price`, `currency=INR`, `in_stock`, UTC `last_checked_at` (**14-day TTL**; core scenario: under INR 1500) |
| | Affiliate status | Use approved affiliate link ONLY if enrolled; otherwise plain verified retailer URL |
| **Screen 8 — Knowledge Mapper** | Authoritative M3 `doc_id` | **`term-oxford-shirt`** *(read-only link; note status drift in overlay vs authoritative archive — D1 preserved)* |
| **Screen 12 — Preview** | Template / actions | Renders **`clothing`** template · Actions: Open Detail, Save/Unsave, Ask AI Stylist, Compare Offers, Open Authorized Link |
| **Screen 11 — Review & Publish** | Acceptance | Validate → Second founder (`cofounder`) approves → Publish → verify `GET /v1/catalogue/FV100-001` |

---

## 4. First 15 Pilot Slot Assignment Sheet (`0 / 15` Collected)
No Git commit or Flutter code change is required for each new catalogue entry.

| Owner (Assign) | Pilot Codes |
|---|---|
| `founder` | `FV100-001`, `FV100-023`, `FV100-031`, `FV100-037`, `FV100-057`, `FV100-055`, `FV100-072`, `FV100-093` |
| `cofounder` | `FV100-041`, `FV100-049`, `FV100-053`, `FV100-054`, `FV100-082`, `FV100-086`, `FV100-091` |

*(Rule: author drafts & attaches provenance → the **other** founder reviews facts, rights, D4 offer freshness, and M3 mapping before approving & publishing.)*

---

## 5. Exact Founder Approvals Required to Start Collection
1. Approve the **persistent catalogue database name & host** (outside disposable acceptance DBs).
2. Approve **media storage target**: local disk (`MEDIA_STORAGE_PROVIDER=fake`) for pilot vs writing real catalogue assets to `fansivibe-media-dev` (`visuals/<provider>/`).
3. Supply the **real `FV100-001` product details**, authorized **`primary` + `detail` images**, provenance/license proof, and verified retailer URL + INR price.
4. Confirm whether any **approved affiliate program** is active (otherwise manual HTTPS retailer URLs only).
