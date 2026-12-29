# VC-02A — Master Content Architecture

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**Goal:** One manual-first, template-driven architecture spanning Home, Discover, AI Stylist, Wardrobe, and Profile without product-specific coding or duplicate fashion entities.

---

## 1. Five Content Families

| Family ID | Name | Primary Purpose | Example Categories | Commerce / Offer Link | M3 Entity Link |
|---|---|---|---|---|---|
| **A** | Commercial Products | Real, verifiable purchasable items with optional variants & retailer offers | Clothing, Footwear, Accessories, Grooming products & tools | Optional 1:N `product_variants` + `retailer_offers` | Links to `garment`, `footwear`, `accessory`, `bag`, `jewelry`, `grooming` |
| **B** | Appearance References | Visual & structural references for human appearance & style language | Hairstyles, Beard & moustache, Color palettes, Fashion aesthetics | None (never fabricated) | Links to `hair`, `grooming`, `color`, `aesthetic` |
| **C** | Composite Looks | Curated multi-component ensembles referencing Family A/B items | Complete outfits, Hair & beard combinations | Derived from component offers only | Links to `outfit`, `occasion`, `aesthetic`, `hair`, `grooming` |
| **D** | Educational Content | Structured practical guidance, routines, and appearance education | Face education, Body/fit/silhouette, Grooming routines, Practical styling guides, Occasion & lifestyle guides | Optional referenced products/tools | Links to `face`, `fit`, `silhouette`, `grooming`, `occasion`, `climate`, `culture`, `rule` |
| **E** | Trend Observations | Time- & region-bounded manual trend observations with evidence provenance | Fashion & grooming trends | Optional linked examples (A/B/C) | Links to any canonical entity + trend evidence |

---

## 2. Shared Identity Contract (All Families)

Every catalogue entry shares a single immutable identity and governance envelope:

- `entry_id` (UUID, immutable primary key)
- `collection_code` (stable human key, e.g., `FV-CLO-0001`, unique, never recycled)
- `content_family` (`A` | `B` | `C` | `D` | `E`)
- `primary_category` (canonical primary category from `VC02_CATEGORY_INVENTORY.csv`)
- `primary_subcategory` (canonical subcategory; prevents double counting)
- `secondary_tags[]` (overlapping descriptive facets, e.g., `curly`, `short`, `indian_climate`)
- `title` (concise customer-facing title)
- `subtitle` (optional short supporting line)
- `short_description` (card-level summary, ≤ 160 chars)
- `surface_targets[]` (`home`, `discover`, `ai_stylist`, `wardrobe`, `profile`)
- `review_status` (`pending_review` | `approved` | `rejected` | `rights_check_required`) — reuses migration `0052`
- `publication_status` (`not_published` | `published` | `unpublished`) — reuses migration `0052`
- `version` (monotonic integer, incremented on published edits)
- `source_layer` (`verified_fact` | `visual_observation` | `general_knowledge` | `editorial_judgment`)
- `created_by`, `updated_by`, `reviewed_by`, `reviewed_at`, `published_at`, `unpublished_at`
- `created_at`, `updated_at`

**Invariant:** Publication of a catalogue entry **never** changes the `status` or evidence eligibility of any M3 knowledge document.

---

## 3. Category-Specific Extensions

| Family | Extension Payload | Core Unique Fields |
|---|---|---|
| **A — Commercial Products** | `product_ext` | `brand`, `model_or_style_code`, `fit`, `silhouette`, `materials[]`, `pattern`, `colors[]`, `care_notes`, `seasonality[]`, `formality_level`, `indian_context_fit`, `ingredients_verified` (grooming), `variants[]`, `offers[]` |
| **B — Appearance References** | `appearance_ext` | `length_band`, `texture_compatibility[]`, `density_requirement`, `fade_height`, `styling_finish`, `maintenance_level`, `change_level`, `barber_instructions[]`, `palette_hex_swatches[]`, `contrast_level`, `undertone_notes`, `characteristic_colors[]`, `characteristic_garments[]` |
| **C — Composite Looks** | `look_ext` | `occasion_context`, `formality_level`, `climate_suitability[]`, `layering_count`, `estimated_budget_band` (derived from verified offers or `unknown`), `change_level`, `preparation_notes[]`, `components[]` (typed FK refs to Family A/B/D entries) |
| **D — Educational Content** | `education_ext` | `guide_format` (`explainer` | `routine` | `checklist` | `playbook`), `difficulty_level`, `time_required_min`, `frequency`, `steps[]`, `common_mistakes[]`, `do_list[]`, `dont_list[]`, `reading_time_min`, `evidence_basis_note` |
| **E — Trend Observations** | `trend_ext` | `trend_scope` (`india_metro` | `india_pan` | `global`), `season_window`, `observed_at`, `trend_stage` (`emerging` | `steady` | `declining` | `unknown`), `source_citations[]`, `evidence_confidence` (`low` | `medium` | `high`), `non_fabricated_demand_flag` (always respects `DEMAND_SIGNAL_AVAILABLE = False`) |

---

## 4. Complete Domain Coverage & Canonical Mapping

| # | Required Domain | Content Family | M3 `entity_kind` Mapping | Flutter Discover `Category` |
|---|---|---|---|---|
| 1 | Face and appearance education | D | `face` (7 merged terms) | Editorial / Education (new template) |
| 2 | Hairstyles | B | `hair` (50 merged terms) | `Category.hair` |
| 3 | Beard and moustache | B | `grooming` (38 merged terms) | `Category.beard` |
| 4 | Grooming routines, products and tools | A (products/tools), D (routines) | `grooming` (38 merged terms) | `Category.grooming` |
| 5 | Colors and palettes | B | `color` (30 merged terms) | Color Palette reference (new template) |
| 6 | Body, fit and silhouette | D | `fit` (8), `silhouette` (13) | Education template |
| 7 | Clothing | A | `garment` (121), `garment_construction` (15), `textile` (12), `material` (10), `pattern` (9) | `Category.clothing` |
| 8 | Footwear | A | `footwear` (28 merged terms) | `Category.footwear` |
| 9 | Accessories | A | `accessory` (39), `bag` (2), `jewelry` (1) | `Category.accessories` |
| 10 | Complete outfits | C | `outfit` (30 merged terms) | `Category.fullLooks` / `Category.outfits` |
| 11 | Hair and beard combinations | C | `hair` + `grooming` | Combo template (under `hair` / `beard`) |
| 12 | Fashion aesthetics | B | `aesthetic` (38 merged terms) | `Category.outfits` / Aesthetic template |
| 13 | Occasions and lifestyle | D | `occasion` (49), `climate` (6), `culture` (3) | Guide template |
| 14 | Practical styling guides | D | `rule` (310 merged rules) | Guide template |
| 15 | Fashion and grooming trends | E | Cross-entity + trend evidence | Trending (`AdaptiveTrendingView`) |

---

## 5. Anti-Duplication Rules

1. **One canonical concept, many instances:** Adding 5 Oxford shirts from 5 brands creates 5 Family A entries linking to the single M3 entity `term-oxford-shirt`. It never creates 5 M3 terms.
2. **Primary category ≠ descriptive tag:** A short curly crop has exactly one `primary_subcategory` (e.g., `Short` OR `Curly and wavy` — policy: primary by *cut length* or *dominant texture* per workbook guide) and records the other trait in `secondary_tags[]`.
3. **Cross-brand separation:** Identical-looking products from different brands remain distinct Family A entries (`brand` + `model_or_style_code` / `gtin` / `source_product_id`).
4. **No duplicate collection of M3 knowledge:** Collectors link to existing M3 `doc_id`s; they do not rewrite canonical definitions inside catalogue spreadsheets.
