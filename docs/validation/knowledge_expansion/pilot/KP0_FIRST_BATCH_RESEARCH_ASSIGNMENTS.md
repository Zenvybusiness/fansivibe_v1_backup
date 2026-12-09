# KP0 First Research Batch — Assignments (8 records, not yet researched)

Batch rule: 5–10 records (KE3). Each row: fill ONLY the listed fields in
`KP0_pilot_workbook.xlsx` copy for this batch; everything else stays blank/UNKNOWN.
Evidence: add rows to `15_Evidence` first (EV-IDs), then reference from claim rows.
Review: essential claims need domain reviewer (R3) before any ingestion step.

| # | Record (existing ID · sheet) | Objective | Fields to complete | Evidence needed | Reviewer | Expected importer behavior |
|---|---|---|---|---|---|---|
| B1 | `term-dark-denim-jeans` · 05_Garments (published) | attribute completion: fit/silhouette/length values from sources | fit, silhouette, length, material_ref | garment construction source(s) with locators | garment reviewer | update proposal, draft-demoted |
| B2 | `term-jacket` · 05_Garments (draft) | complete category/construction/use_case-adjacent payload | category, construction, formality (hold-expected for garment) | construction reference | garment reviewer | update; formality held RG-06 |
| B3 | `term-hair-buzz` · 02_Hairstyles (draft) | construction/length feasibility completion | construction, current_length_req, texture_compat, maintenance (hold-expected) | barbering education source | licensed barber | update; maintenance held RG-06 |
| B4 | `term-beige` · 04_Colors_Palettes (published) | semantic_family + undertone relation evidence | color_family, undertone_relations (linked rules) | color-theory source | color reviewer | update proposal draft-demoted |
| B5 | `rule-color-palette-vocabulary` new palette entry · 04 (palette class) | define ONE new palette from existing member colors | proposed_new_identity (founder-approved name first), member_color_refs (existing canonical colors only), member_roles, description | coordination sources per member pairing | color reviewer | grouped payload entry once identity approved (synthetic name for dry-run rehearsal only) |
| B6 | `rule-k11-garment-combination` formula · 08_Outfits | express ONE reusable formula from existing rule | proposed formula_id (founder-approved), required/optional components (existing refs), compatibility_conditions (rule refs) | composition sources | stylist reviewer | formulas[] entry on templates-rule proposal |
| B7 | `term-daily-work` · 10_Occasions_Lifestyle (draft) | dress/practical requirements completion | dress_requirements, practical_conditions | occasion/dress-code sources with cultural scoping | occasion reviewer | update proposal |
| B8 | `term-chelsea-boots` · 06_Footwear (published) | sole/formality/comfort completion | sole_heel, formality, comfort_practical | footwear construction reference | footwear reviewer | update proposal draft-demoted |

Batch acceptance: `KE3_BATCH_ACCEPTANCE_CHECKLIST.md` gates 1–12. Unknowns stay
UNKNOWN; unsupported fields (RG-06) stay blank with `notes_unresolved` naming the gap.
No source is pre-verified: registry candidates in `KE3_source_registry.csv` marked
unverified must actually be inspected before citation.
