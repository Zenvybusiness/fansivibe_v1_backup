# R9F-C — Personalized Ranking, Conflict Resolution and Recommendation Explanations

## Changes

- D6’s existing compatibility ranking, budget gate, hard feasibility holds, and exact component-preference tie-break remain the ranking contract. No new weight or score was added. The tie-break uses only supported component preference findings after compatibility score, price, and slot count tie.
- D7 now adds a grounded score reason when that tie-break actually decides the selected look: “Matched explicit component preferences resolved an otherwise tied compatibility, price and slot count.” The separate preference findings still expose consumed personal fields and evaluation status. Existing D7 finding objects retain missing personal/candidate fields and held dimensions.
- No new knowledge or ranking policy was added. Ordinary dislikes remain soft; explicit exclusions and supported hard constraints remain holds.

## Six matched scenarios

| Scenario | Actual selection and explanation | Before → after / verdict |
|---|---|---|
| 1. Color and aesthetic preferences | In the existing same-wardrobe counterfactual, navy preference selected wardrobe shirt `…02c7`; white preference selected `…02ca`. The existing aesthetic counterfactual ranked the classic-tagged top at style match 15, versus 7.5 for the untagged counterpart when classic was requested. D7 exposes the preference finding; when a tied look is selected by component preferences, the new grounded tie reason appears. | Selection policy is unchanged; explanation improved only when the tie-break fired. General preference-weighted outfit scoring remains unapproved. |
| 2. Occasion/lifestyle | With the same candidates and a brown preference, no walking requirement allowed the brown shoe candidate. Adding a walking request held that candidate’s `activity_suitability` as `supported_constraint` and selected the shoe with verified supportive functional data. | The D6 hard-finding handoff introduced in R9F-B changes the candidate set; R9F-C adds no new score. |
| 3. Preferred but hard-incompatible candidate | The brown shoe remained preferred, but its explicit unsupportive walking attribute caused a hold. The supported shoe was selected. | Hard finding wins before tie-break. Verified in the combined suite. |
| 4. Dislike versus exclusion | Existing product-path checks retain all candidates for a disliked color while an explicitly excluded leather material is removed. D7 dispositions distinguish retained items from held exclusions and include the recorded evaluation findings. | Existing behavior preserved; no dislike penalty was added. |
| 5. Budget/maintenance | Existing budget-cap scenarios exclude combinations whose known catalog spend is over the cap. No added maintenance ranking was performed: the current maintenance result is conditional/unknown when item effort is unverified. | Budget behavior is existing hard gating. No approved preference weight maps maintenance to an outfit score. |
| 6. Insufficient information | Existing physical feasibility returns unknown or policy-blocked with missing personal/candidate fields; D7 findings preserve those `DimensionEvaluation` fields. Missing required outfit slots remain reported by R9F-A. | No fit or comfort guarantee was added. There is no dedicated customer-facing clarification-question contract in this D6/D7 path. |

## Selection and explanation limits

D6 outfit ranking already uses Complete Look compatibility, deterministic price/slot/identity order, budget gates, hard holds, and the narrow component-preference tie-break. Occasion and requested aesthetic reach the existing assembler. There is no approved aggregation policy for D5’s product personalization scores across outfit components, or for turning maintenance, lifestyle relevance, ordinary dislikes, or wardrobe complementarity into new outfit ranking points. Adding such weights would be a new policy, so those findings remain explanatory or hard constraints only.

D7 records the actual mechanism and findings. This change explicitly explains the preference tie-break; alternative candidate findings continue to show evaluation/hold status and missing information. D7 does not synthesize a natural-language clarification prompt because no such contract exists here. Popularity and draft knowledge remain outside customer ranking.

## Verification

- Targeted activity-conflict and explicit-preference explanation tests: **2 passed**.
- Combined R9F-A/B/C affected suite (`test_recommendation_intelligence.py`, `test_explanation_intelligence.py`, `test_r9e3_combined_outfit_intelligence.py`): **20 passed**. Includes generated outfits, missing required slots, activity/physical hard holds, explicit preference tie-break and explanation, exclusions, corpus boundary, and empty-input regression. One non-fatal pytest cache permission warning.
- `archive-verify`: **34/34 passed**. Customer boundary remains unchanged.
- Counts unchanged: 489 authoritative, 617 active draft overlay, 1,011 merged, 34 verified archives. No new knowledge, production activation, commit, or push.

## Files changed for R9F-C

- `backend/app/application/explanation_intelligence.py`
- `backend/tests/test_recommendation_intelligence.py`
- `CURRENT_STATE.md`
- `R9F_C_PERSONALIZED_RANKING.md`
