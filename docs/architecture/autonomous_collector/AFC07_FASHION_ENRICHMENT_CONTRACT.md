# AFC-07 — Fashion Enrichment Contract (`afc07.enrichment.v1`)

**Date:** 2026-12-31

## Output Structure
- `schema_version`: `"afc07.enrichment.v1"`
- `category` / `subcategory` / `enrichment_scope` (`"clothing"` · `"footwear"` · `"non_clothing"`)
- `provenance_buckets`:
  1. `verified_facts`
  2. `unverified_observations` (e.g. `unverified_ocr`)
  3. `m3_knowledge_refs` (`doc_id`, `label`, `entity_kind`, `source_layer`, `provenance="existing_m3_authoritative"`)
  4. `derived_general_guidance` (`style_classification`, `occasion_suitability`, `formality_level`, `seasonal_suitability`, `layering_compatibility`, `compatible_colors`, `compatible_garments`, `compatible_footwear`, `compatible_accessories`, `outfit_compositions`, `fit_guarantee=False`, `personal_recommendation=False`)
  5. `unknown_attributes` (explicitly tracks missing `cotton_percentage`, `fabric_gsm`, `body_measurements`, `pattern`, `fit`, `size`)
- `conflicts`: detects field mismatches between `verified_facts` and `unverified_observations`
- `confidence`: `"medium"` · `"low"` · `"unknown"`
- `limitations`: general product intelligence only; no guaranteed physical fit (`POL-14`); derived styling guidance is not a manufacturer fact
- Safety flags: `promotes_to_m3=False`, `authorizes_publication=False`, `modifies_affiliate_status=False`, `modifies_visual_rights=False`
