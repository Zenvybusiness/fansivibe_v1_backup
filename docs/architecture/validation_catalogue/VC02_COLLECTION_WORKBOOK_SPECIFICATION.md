# VC-02I — Master Collection Workbook Specification

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**File Format:** Single `.xlsx` workbook (compatible with Excel / Google Sheets / LibreOffice) designed for both manual collection and safe dry-run-first bulk import reusing `backend/app/data/ffo/excel_import.py` ZIP/XML safety checks (no formulas, 25 MB limit, allowlisted parts).

---

## 1. Workbook Sheet Inventory (25 Sheets)

| # | Sheet Name | Family / Role | Primary Key Column | Key Columns (Exact Field IDs from `VC02_FIELD_DICTIONARY.csv`) |
|---|---|---|---|---|
| 1 | `01_Instructions` | Guide | — | Human instructions, evidence-layer definitions (A–F), anti-duplication rules, no-fabrication rules |
| 2 | `02_Category_Vocabulary` | Controlled Vocab | `primary_subcategory` | Copy of `VC02_CATEGORY_INVENTORY.csv` driving data-validation dropdowns |
| 3 | `03_Clothing` | A | `collection_code` | Shared envelope + `prod_brand`, `prod_model_code`, `prod_fit`, `prod_silhouette`, `prod_materials`, `prod_colors`, `prod_pattern`, `prod_formality`, `prod_seasonality`, `prod_care_notes` |
| 4 | `04_Footwear` | A | `collection_code` | Shared envelope + `prod_brand`, `prod_model_code`, `prod_materials`, `prod_colors`, `prod_formality`, `prod_seasonality`, `prod_care_notes` |
| 5 | `05_Hairstyles` | B | `collection_code` | Shared envelope + `app_length_band`, `app_texture_compat`, `app_density_req`, `app_fade_height`, `app_styling_finish`, `app_maintenance_level`, `app_change_level`, `app_barber_instructions` |
| 6 | `06_Beard_Moustache` | B | `collection_code` | Shared envelope + `app_length_band`, `app_density_req`, `app_maintenance_level`, `app_change_level`, `app_barber_instructions` |
| 7 | `07_Grooming_Products` | A | `collection_code` | Shared envelope + `prod_brand`, `prod_model_code`, `prod_ingredients_verified`, `prod_seasonality`, `prod_care_notes` |
| 8 | `08_Grooming_Routines` | D | `collection_code` | Shared envelope + `edu_guide_format=routine`, `edu_difficulty`, `edu_time_required_min`, `edu_frequency`, `edu_steps`, `edu_do_list`, `edu_dont_list` |
| 9 | `09_Accessories` | A | `collection_code` | Shared envelope + `prod_brand`, `prod_model_code`, `prod_materials`, `prod_colors`, `prod_formality`, `prod_care_notes` |
| 10 | `10_Complete_Outfits` | C | `collection_code` | Shared envelope + `look_occasion_context`, `look_climate_suitability`, `look_layering_count` |
| 11 | `11_Hair_Beard_Combos` | C | `collection_code` | Shared envelope + `look_occasion_context`, `app_maintenance_level`, `app_barber_instructions` |
| 12 | `12_Color_Palettes` | B | `collection_code` | Shared envelope + `app_palette_hex_swatches`, `app_contrast_level`, `app_undertone_notes` |
| 13 | `13_Aesthetics` | B | `collection_code` | Shared envelope + `app_contrast_level`, `secondary_tags` (characteristic colors/garments) |
| 14 | `14_Face_Education` | D | `collection_code` | Shared envelope + `edu_guide_format=explainer`, `edu_steps`, `edu_do_list`, `edu_dont_list` |
| 15 | `15_Body_Fit_Education` | D | `collection_code` | Shared envelope + `edu_guide_format=explainer`, `edu_steps`, `edu_do_list`, `edu_dont_list` |
| 16 | `16_Styling_Guides` | D | `collection_code` | Shared envelope + `edu_guide_format`, `edu_difficulty`, `edu_time_required_min`, `edu_steps`, `edu_do_list`, `edu_dont_list` |
| 17 | `17_Occasion_Lifestyle` | D | `collection_code` | Shared envelope + `edu_guide_format=playbook`, `edu_steps`, `edu_do_list`, `edu_dont_list` |
| 18 | `18_Trends` | E | `collection_code` | Shared envelope + `trd_scope`, `trd_season_window`, `trd_stage`, `trd_source_citations`, `trd_evidence_confidence` |
| 19 | `19_Media_Assets_Rights` | Cross-cutting | `(collection_code, media_asset_role, sort_order)` | `media_provider`, `media_source_page_url`, `media_license_label`, `media_license_source_url`, `media_attribution_text`, `media_rights_status`, `local_filename_or_ref` |
| 20 | `20_Product_Variants` | A detail | `(collection_code, var_size, var_color)` | `var_sku`, `var_gtin`, `var_size`, `var_color` |
| 21 | `21_Retailer_Offers` | A detail | `(collection_code, off_retailer_slug, off_product_url)` | `off_retailer_slug`, `off_product_url`, `off_affiliate_url`, `off_price`, `off_original_price`, `off_currency`, `off_in_stock`, `off_last_checked_at` |
| 22 | `22_Knowledge_Mappings` | M3 link | `(collection_code, canonical_doc_id)` | `canonical_doc_id`, `mapping_role` (`primary` | `supporting` | `related`), `mapping_notes` |
| 23 | `23_Look_Components` | C detail | `(look_collection_code, slot_name, component_collection_code)` | `slot_name`, `component_collection_code`, `is_required`, `sort_order`, `placeholder_label` |
| 24 | `24_Review_Validation` | Governance | `collection_code` | `reviewer_name`, `review_decision`, `rights_verified`, `factuality_checked`, `rejection_reason`, `reviewed_at` |
| 25 | `25_Collection_Progress` | Read-only summary | `primary_subcategory` | Static snapshot counts imported/computed externally (no Excel formulas if importer rejects formulas) |

---

## 2. Import & Validation Rules

1. **No Excel formulas:** Importer rejects formula cells (consistent with KE4.1 `excel_import.py`). Summary sheet `25_Collection_Progress` uses exported values or Admin Studio dashboard instead of live formulas.
2. **Dry-run first:** Every workbook import runs in dry-run mode returning counts (`create`, `update`, `unchanged`, `duplicate_warning`, `error`) before any database write.
3. **Safe landing state:** Imported rows **always** enter PostgreSQL as `review_status = 'pending_review'` and `publication_status = 'not_published'`.
4. **Relationship integrity:**
   - Every row in sheets 19–23 must reference an existing `collection_code` in sheets 3–18 (or already in DB).
   - Every `canonical_doc_id` in sheet 22 must exist in the M3 corpus/overlay registry.
   - Do **not** recollect M3 canonical definitions inside this workbook.
5. **No invented data:** Unknown price, size, material, ingredient, or compatibility stays **blank** (never `"N/A"` disguised as a fact or guessed value).
