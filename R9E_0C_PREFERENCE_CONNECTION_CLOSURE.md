# R9E-0C — Personalized Recommendation Connection Closure

## Preferred-color path and matched results

The existing path is: Module 2 `ExplicitStylePreferences` (`preferredColors`) → `ContextBuilder`/`DecisionContext.preferences.explicit_style_preferences.preferred_colors` → D4/D5 candidate personalization evaluation → D6 outfit combination ranking → D7 findings and ranking mechanism. Candidate color identities use the existing D3 resolution. No preference is inferred when the field is absent.

The same supplied wardrobe and office request were compared in three internal runs: navy preference, white preference, and no color preference. Each run contained navy shirt 711, beige chinos 712, brown loafers 713, white T-shirt 714, white sneakers 715, and leather jacket 716. The supported outerwear exclusion was present in all three runs.

| Module 2 color input | D5 component finding | D6 rank 1 | Compatibility and ranking reason |
|---|---|---|---|
| Navy | Shirt 711: consumed `preferences.explicit_style_preferences.preferred_colors`; reason `exact_preferred_color`. | `look_3ca4d7338bc5ebfc`: navy shirt 711 + beige chinos 712 + brown loafers 713. | 75.5. Existing deterministic winner; no tie-break flag was needed. |
| White | T-shirt 714: consumed the same field; reason `exact_preferred_color`. | `look_3eefc36b755f019d`: white T-shirt 714 + beige chinos 712 + brown loafers 713. | 75.5. Equal compatibility, spend, and slot count; D5 component preference broke the tie. D7 mechanism: `compatibility_tie_then_component_preference`. |
| No declared color | Preferred-color field was not consumed; no positive color-preference finding. | `look_3ca4d7338bc5ebfc`: navy shirt 711 + beige chinos 712 + brown loafers 713. | 75.5. Existing deterministic order by look identity remained. |

The compatibility reasons were identical in the three selected looks: complete top and bottom foundation, coordinated footwear, balanced neutral-anchored color coordination, natural-fiber synergy, seasonal cohesion, and office occasion. D6 did not add a color preference score. It uses the existing D5 component-level `supported_compatible` findings only after compatibility score, catalog spend, and slot completeness tie. D5 continues to report partial component alignment as partial; D7 explains the tie-break mechanism. Hard holds and higher compatibility remain ahead of this soft tie-break.

This is a small, bounded D5 → D6 connection, not a general preference weight. The navy case already won the deterministic tie, so its rank stayed stable. The white case changed only because its preferred component had more positive D5 matches than the existing tied winner. The no-preference case did not activate the tie-break.

## Exclusion and grooming boundaries

- Verified category exclusion remains `excludedGarmentCategories: ["outerwear"]`. The jacket was present in the input wardrobe and D6 held it with `exclusions_and_boundaries=supported_incompatible`, reason `excluded_garment_category`, before look assembly. This excludes the category, including other outerwear candidates.
- No `excludedMaterials: ["leather"]` was used. Leather-material exclusion is a different supported field and would also apply to leather loafers. The tested outerwear category exclusion leaves the brown loafers eligible.
- The existing user model has no exact-item exclusion field for “this leather jacket only.” The test does not claim one. Excluded look IDs are distinct from item exclusion.
- D7 grooming remains `informational_only_suitability_unverified` when candidate-level `customer_eligible` is false. It returns no personalized rank or score. Draft grooming guidance remains inactive.

## Regression and safeguards

The final requested affected suite passed: **82 passed** across `test_recommendation_intelligence.py`, `test_explanation_intelligence.py`, `test_grooming_combined_quality.py`, `test_shared_decision_quality.py`, and `test_r4_dev_decision_integration.py` (one non-fatal Windows pytest cache permission warning).

The suite also exercised the resolver-backed overlay loading and `customer_boundary()` check. Registered archive batches verified; customer eligibility remained unchanged, and controlled development evaluations remained customer-ineligible. Production and staging development-injection rejection tests passed.

## Remaining limits

- The preference tie-break reads existing D5 component statuses only for an exact compatibility/spend/completeness tie. It does not alter a higher-compatibility or cheaper/better-complete result.
- Category exclusion is broad to the requested category; exact individual garment exclusion is not modeled.
- No real production catalog or customer-facing route was activated or evaluated.
