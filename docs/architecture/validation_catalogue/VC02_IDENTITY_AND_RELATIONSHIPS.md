# VC-02D — Identity and Relationship Architecture

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1

---

## 1. Entity Relationship Diagram

```mermaid
flowchart LR
    M3["Canonical M3 Knowledge Entity\n(doc_id, status: draft|reviewed|published)"]
    CE["Catalogue Entry Envelope\n(entry_id, collection_code, family A-E)"]
    PROD["Commercial Product\n(products.id)"]
    VAR["Product Variant\n(product_variants.id)"]
    RET["Retailer\n(retailers.id)"]
    OFF["Retailer Offer\n(retailer_offers.id)"]
    HIST["Offer Price History\n(offer_price_history.id)"]
    APP["Appearance Reference\n(visual_items.id / ext)"]
    LOOK["Complete Look\n(looks.code / entry_id)"]
    COMP["Look Component\n(look_components join)"]
    EDU["Educational Guide\n(Family D ext)"]
    TREND["Trend Observation\n(Family E ext)"]
    MEDIA["Media Asset & Provenance\n(visual_assets + visual_provenance)"]
    SAVE["Customer Save\n(saved_looks.id, user-scoped)"]
    WARD["Customer Wardrobe Item\n(wardrobe_items.id, user-scoped)"]

    CE -->|"1:N mapped via catalogue_knowledge_mappings"| M3
    CE -->|"A: 1:1"| PROD
    PROD -->|"1:N"| VAR
    PROD -->|"1:N"| OFF
    VAR -->|"0:1 -> N"| OFF
    RET -->|"1:N"| OFF
    OFF -->|"1:N"| HIST
    CE -->|"B: 1:1"| APP
    CE -->|"C: 1:1"| LOOK
    LOOK -->|"1:N"| COMP
    COMP -->|"refs A/B/D"| CE
    CE -->|"D: 1:1"| EDU
    CE -->|"E: 1:1"| TREND
    CE -->|"1:N (primary, side, back, detail)"| MEDIA
    SAVE -->|"soft ref + snapshot"| CE
    WARD -.->|"optional match / inspiration ref"| CE
```

---

## 2. Core Identity & Cardinality Rules

| Entity | Stable ID Format | Uniqueness / Natural Key | Cardinality & Notes |
|---|---|---|---|
| Canonical M3 knowledge entity | Existing `doc_id` (e.g., `term-oxford-shirt`) | Immutable M3 corpus key | 1 M3 entity → **0..N** catalogue entries. Never duplicated per product or photo. |
| Catalogue entry | `entry_id` (UUID v4) + `collection_code` (`FV-{FAM/CAT}-{SEQ}`) | `UNIQUE(collection_code)` | Master envelope across Families A–E; owns lifecycle (`review_status`, `publication_status`, `version`). |
| Commercial product | `products.id` (UUID) | Cross-brand **not** merged; `product_source_map(source, source_product_id)` deduplicates identical retailer listings | 1 product → **0..N** variants, **0..N** offers. Similar items from different brands are always separate products. |
| Product variant | `product_variants.id` (UUID) | `(product_id, sku)` or `(product_id, size, color)` | Represents verified size/color/SKU combinations only. Never invent missing sizes. |
| Retailer offer | `retailer_offers.id` (UUID) | `(retailer_id, source_product_id)` | Tracks current price, original price, currency, availability, `last_checked_at`. Price changes append to `offer_price_history`. |
| Media asset | `visual_assets.id` (UUID) + deterministic R2 key `visuals/{provider}/{provider_asset_id}/{role}.{ext}` | `UNIQUE(object_key)` + SHA-256 content digest | Relaxed from 1:1 to **1:N** per catalogue entry (`asset_role`: `primary`, `side`, `back`, `detail`, `swatch`, `diagram`). Provenance lives in `visual_provenance` (1:1 per asset/source). |
| Appearance reference | `visual_items.id` (UUID) | `(provider, provider_asset_id)` or manual UUID | Family B: hairstyles, beard/moustache, color palettes, aesthetics. |
| Complete look | `looks.code` (TEXT) / `entry_id` | `UNIQUE(code)` | Family C: complete outfits and hair+beard combos. |
| Look component | `(look_entry_id, component_entry_id, slot_name)` | Composite PK / unique | References existing Family A/B/D `entry_id`s whenever possible; fallback `placeholder_label` permitted only for draft/editorial concepts. |
| Educational guide | `entry_id` (UUID) | `collection_code` | Family D: face, body/fit, routines, styling guides, occasion guides. |
| Trend observation | `entry_id` (UUID) | `collection_code` | Family E: bounded by `trend_scope`, `season_window`, `observed_at`. |
| Customer save | `saved_looks.id` (UUID) | Owner-scoped `(user_id, look_id, idempotency_key)` | Stores an immutable `snapshot` JSONB at save time so unpublishing an entry never destroys a customer's saved reference. |
| Customer wardrobe item | `wardrobe_items.id` (UUID) | Owner-scoped `user_id` | Strictly private customer data; may store optional read-only `reference_entry_id` without ever exposing customer data to catalogue or other users. |

---

## 3. Duplicate Detection Strategy

1. **Exact provider asset match:** `(provider, provider_asset_id)` or identical `checksum_sha256` merges categories/tags rather than duplicating image storage (existing `visual_catalogue_import.py` behavior).
2. **Product dedup:** Exact `product_source_map(source, source_product_id)` or exact `gtin` within the **same** `brand`. Fuzzy `(brand, normalized_title)` raises a **warning** for human review — never auto-merges.
3. **Cross-brand rule:** Same garment title across different brands (e.g., "White Oxford Shirt" from Brand X vs Brand Y) is **never** treated as the same product; both link to `term-oxford-shirt`.
4. **Look composition check:** Warn if two Family C looks share 100% identical `(component_entry_id)` sets for the same `occasion_context`.

---

## 4. Update Behavior, Versioning & Referential Integrity

- **Published edits:** Editing a `published` entry increments `version` (`v1 → v2`), appends a JSON snapshot to `catalogue_revisions`, and keeps the entry live unless a rights/safety check fails (which forces `rights_check_required` and immediate unpublish).
- **Soft delete / unpublish:** Published entries are **never** hard-deleted while referenced by `look_components` or `saved_looks`. Unpublishing flips `publication_status = 'unpublished'`, removes the item from live Discovery queries, and preserves historical `saved_looks.snapshot` for the customer with a neutral "No longer in live catalogue" badge.
- **Referential checks on publish:**
  - Family C look cannot publish if any **required** `look_component` points to a `rejected` or missing entry.
  - Any entry with `rights_status` in `{'needs_rights_check', 'rights_check_required', 'rejected'}` cannot publish.
  - `catalogue_knowledge_mappings` pointing to a nonexistent M3 `doc_id` blocks publication.
- **Idempotency:** Bulk imports upsert on `collection_code` (or `(provider, provider_asset_id)` for media). Re-running the same workbook produces zero duplicate rows.
