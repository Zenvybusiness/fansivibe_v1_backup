# VC-02F — Admin Studio Specification

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**Goal:** Private, desktop-friendly founder workspace to create, validate, preview, review, publish, and track catalogue entries across all 5 content families **without editing Flutter or backend code**.

---

## 1. Access & Security Model (V1)

- **Deployment:** Private route/SPA (not linked in customer app, not indexed by search engines).
- **Auth (V1):** Reuses `require_operator_auth` (`X-Operator-Key` backed by `FANSIVIBE_OPERATOR_API_KEY`, failing closed with 503 if unconfigured). Every write requires a non-empty `X-Actor-Id` (founder name/email slug) stored in audit/revision logs.
- **Upgrade path:** Post-validation RBAC roles (`collector`, `reviewer`, `publisher`, `admin`) replace the single shared key.

---

## 2. Core Screens & Capabilities

| Screen | Purpose | Key Controls |
|---|---|---|
| **Dashboard** | Validation progress at a glance | Collection counts vs 1,000 target & First-100 target; status breakdown (`pending_review`, `approved`, `published`, `rights_check_required`, `rejected`); stale offer alerts (>14 days); unmapped M3 warnings |
| **Catalogue Library** | Browse, search, filter all 5 families | Filters: `family`, `primary_category`, `primary_subcategory`, `review_status`, `publication_status`, `rights_status`, `has_m3_mapping`, free-text `q`; bulk actions (`send_to_review`, `unpublish`, `export_csv`) |
| **Entry Editor (Dynamic Form)** | Category-specific creation/editing | Dynamically renders field groups from `VC02_FIELD_DICTIONARY.csv` based on selected `content_family` + `primary_subcategory`; autosaves `draft`; shows inline validation errors |
| **Media & Rights Manager** | Multi-image upload & provenance | Drag-drop multiple images (`primary`, `side`, `back`, `detail`, `swatch`, `diagram`), reorder, auto-compute SHA-256, duplicate checksum detection, mandatory provenance (`provider`, `source_page_url`, `license_label`, `license_source_url`, `rights_status`) |
| **Variants & Offers Drawer** | Family A commerce management | Inline CRUD for `product_variants` (SKU/GTIN/size/color) and `retailer_offers` (retailer, URL, affiliate URL, INR price, MRP, stock, `last_checked_at`); displays `offer_price_history` |
| **Knowledge Mapping Picker** | Link to existing M3 entities | Searches all 1,013 merged M3 docs; displays doc's actual status badge (`published` / `reviewed` / `draft`) so founders never assume a draft doc is live |
| **Complete-Look Composer** | Family C assembly | Slot-based builder (`top`, `bottom`, `footwear`, `outerwear`, `accessory`, `hair`, `beard`) picking existing Family A/B entries; shows derived budget band (or "Unknown — missing offers") |
| **Education & Routine Editor** | Family D authoring | Structured editor for `guide_format`, steps list (reorderable), Do/Don't lists, reading/routine time, linked M3 rule chips |
| **Trend Observation Editor** | Family E authoring | `trend_scope`, `season_window`, `trend_stage`, mandatory `source_citations[]`, `evidence_confidence` |
| **Bulk Excel/CSV Import** | Batch ingestion from VC-02I workbook | Upload `.xlsx`/`.csv` → mandatory **Dry Run** → preview created/updated/skipped/duplicate/error rows → explicit **Confirm Import** (always lands as `pending_review` / `not_published`) |
| **Customer Preview** | Live template check | Side-by-side preview using exact Discover card (`AspectRatio(1.05)`, title, subtitle, short description, badge) and detail-page sections for desktop & mobile width |
| **Review & Publishing Queue** | Governance gate | Diff view vs previous published `version`; mandatory checklist (rights approved, required fields present, no fabricated facts); actions: `Approve`, `Request Rights Check`, `Reject`, `Publish`, `Unpublish` |
| **Revision History** | Audit & rollback visibility | Chronological log of `version`, `actor`, timestamp, changed fields, and status transitions |

---

## 3. Exact Field Groups by Content Family

| Family | Form Tabs / Field Groups |
|---|---|
| **A (Commercial Products)** | 1. Identity & Category → 2. Media & Rights → 3. Product Specs & Materials → 4. Variants → 5. Retailer Offers → 6. M3 Knowledge Links → 7. Preview & Submit |
| **B (Appearance References)** | 1. Identity & Category → 2. Multi-View Media & Rights → 3. Visual Attributes / Palette Swatches → 4. Barber / Styling Notes → 5. M3 Knowledge Links → 6. Preview & Submit |
| **C (Composite Looks)** | 1. Identity & Occasion → 2. Cover Media & Rights → 3. Component Slots (A/B links) → 4. Climate & Layering → 5. M3 Knowledge Links → 6. Preview & Submit |
| **D (Educational Content)** | 1. Identity & Format → 2. Cover / Diagram Media & Rights → 3. Structured Steps & Checklists → 4. M3 Rule & Term Links → 5. Preview & Submit |
| **E (Trend Observations)** | 1. Identity & Scope → 2. Reference Media & Rights → 3. Time Window, Stage & Source Citations → 4. Linked Examples (A/B/C) → 5. Preview & Submit |

---

## 4. Publishing Workflow State Machine

```mermaid
stateDiagram-v2
    [*] --> Draft: Create / Bulk Import
    Draft --> PendingReview: Submit (passes schema validation)
    PendingReview --> RightsCheckRequired: Missing/unclear image rights
    RightsCheckRequired --> PendingReview: Rights evidence updated
    PendingReview --> Rejected: Quality / factuality fail
    Rejected --> Draft: Revise
    PendingReview --> Approved: Reviewer sign-off
    Approved --> Published: Operator Publish (no blocked rights, valid refs)
    Published --> Published: Edit (increments version, logs revision)
    Published --> Unpublished: Operator Unpublish / Rights Takedown
    Unpublished --> Approved: Re-verify & prepare re-publish
```

**Hard guard:** Bulk import **always** lands in `not_published` + `pending_review` (even if a workbook row says "approved").
