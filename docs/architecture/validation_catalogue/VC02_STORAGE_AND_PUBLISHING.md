# VC-02H — Storage and Publishing Contracts

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**Goal:** Reuse PostgreSQL tables and Cloudflare R2 (`ObjectStoragePort`) without duplicating storage clients or weakening privacy boundaries.

---

## 1. PostgreSQL Persistence Architecture (Reuse-First)

### Existing Tables Reused As-Is
- `products`, `product_source_map` — Family A core product identity & dedup
- `product_variants` — Verified size/color/SKU variants
- `retailers`, `retailer_offers`, `offer_price_history` — Offers, affiliate URLs, historical prices
- `visual_items`, `visual_assets`, `visual_provenance` — Visual references, R2 object keys, legal rights & attribution
- `looks`, `saved_looks` — Complete looks & owner-scoped customer saves (with immutable `snapshot`)
- `wardrobe_items` — Private customer wardrobe (strictly owner-scoped `OW-1`)
- `feedback_events`, `discovery_events`, `learning_signals` — Customer validation analytics
- `media_upload_authorizations` — Private user-photo uploads (separate from catalogue!)

### Minimal Proposed Schema Extensions (For VC-03 Migration — Do NOT Run Yet)
Do **not** create 14 separate tables for 14 categories. Add only the minimal glue:
1. **`catalogue_entries`** (thin unified envelope): `entry_id` (PK), `collection_code` (UNIQUE), `content_family` (`A–E`), `primary_category`, `primary_subcategory`, `secondary_tags` (JSONB), `title`, `subtitle`, `short_description`, `surface_targets` (JSONB), `review_status`, `publication_status`, `version`, `source_layer`, `extension_payload` (JSONB for B/D/E subtype fields), `target_product_id` (nullable FK → `products.id`), `target_visual_item_id` (nullable FK → `visual_items.id`), `target_look_code` (nullable FK → `looks.code`), audit timestamps & actors.
2. **`catalogue_knowledge_mappings`**: `(entry_id, canonical_doc_id, mapping_role)` linking catalogue entries to existing M3 `doc_id`s without mutating M3 status.
3. **`look_components`**: `(look_entry_id, component_entry_id, slot_name, is_required, sort_order, placeholder_label)` normalizing Family C composition.
4. **`catalogue_revisions`**: Append-only JSON snapshot log (`revision_id`, `entry_id`, `version`, `actor_id`, `action`, `diff_summary`, `snapshot_json`, `created_at`).
5. **Small alteration on `visual_assets`**: Drop 1:1 unique constraint `uq_visual_assets_visual_item_id`; add `catalogue_entry_id` (nullable FK), `asset_role` (`primary`/`side`/`back`/`detail`/`swatch`/`diagram`), and `sort_order`.

---

## 2. Cloudflare R2 Media Storage & Separation

| Namespace | Bucket Prefix | Access | Signed URL TTL | Reuse |
|---|---|---|---|---|
| **Public Catalogue Media** | `visuals/{provider}/{provider_asset_id}/{role}.{ext}` (and thumbnails) | Operator upload only; served via backend signed GET URLs | Short-lived signed URL (existing `ProductionVisualAssetStorage`) | Strictly separate from customer media |
| **Private Customer Media** | User-scoped staging/canonical keys via `/v1/media/uploads` | Owner-scoped JWT (`OW-1`) only | Short-lived signed URL scoped to owner | Untouched |

**Hard Media Rules:**
- **Zero unauthorized retailer copying/rehosting:** Never scrape or mirror copyrighted retailer imagery into R2 without written authorization or an approved open license.
- **Validation on upload:** Max 15 MB, allowed MIME signatures (`image/jpeg`, `image/png`, `image/webp`) verified by magic bytes (`_signature_content_type`), SHA-256 checksum recorded and deduplicated.
- **Derived assets:** Generate thumbnail (`thumbnail.{ext}`) via existing `app/workers/transcoder.py` alongside `original.{ext}`.

---

## 3. Publishing, Isolation & Lifecycle Contracts

- **Draft isolation:** Customer endpoints (`GET /v1/visual-catalogue`, `/v1/discovery/*`) enforce `review_status = 'approved' AND publication_status = 'published' AND rights_status NOT IN ('needs_rights_check', 'rights_check_required', 'rejected')`.
- **Admin auth:** Operator endpoints require `X-Operator-Key` (`require_operator_auth`) + `X-Actor-Id` header. Never accept user JWTs or dev tokens.
- **Unpublishing behavior:** Sets `publication_status = 'unpublished'`, immediately removes entry from customer feeds, and optionally removes R2 objects only if `delete_from_storage=true` (rights takedown).
- **Saved-entry behavior after unpublish:** `saved_looks.snapshot` preserves the user's saved title/metadata safely without broken crashes; UI renders a neutral "Removed from live catalogue" state and disables `Buy` / `View retailer offers`.
- **Offer freshness:** Every `retailer_offers` row tracks `last_checked_at`. Offers older than **14 days** are flagged `stale` (warning badge, excluded from strict price guarantees).
- **Import idempotency:** Re-uploading the same VC-02I workbook upserts by `collection_code` / `(provider, provider_asset_id)` / `(retailer_id, source_product_id)` and never creates duplicates.
- **Failure recovery:** Failed R2 uploads mark `visual_assets.storage_status = 'failed'`, prevent publication, and allow safe idempotent retry using the same deterministic object key and SHA-256 checksum.
