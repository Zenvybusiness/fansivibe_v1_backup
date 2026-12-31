# AFC-08 — Content Generation Contract (`afc08.quality_content.v1`)

**Date:** 2026-12-31

- `generated_content`:
  - `customer_title`, `summary`, `highlights` (derived strictly from verified facts + title)
  - `specifications` (verified manufacturer/listing facts ONLY — never OCR observations)
  - `styling_guidance` (`source_layer="derived_general_guidance"`, `occasion_suitability`, `outfit_pairings`, `color_compatibility`, `compatible_garments`, `compatible_footwear`, `fit_guarantee=False`, `personal_recommendation=False`)
  - `care_guidance` (`None` unless supported — never fabricated)
  - `m3_knowledge_refs` (eligible authoritative M3 docs only)
  - `missing_information` (`unknown_attributes`)
  - `conflicts`
- Never fabricates ratings, reviews, discounts, availability, fit guarantees, or M2/M4 personalized recommendations.
- Never auto-publishes (`auto_publish_allowed=False`).
