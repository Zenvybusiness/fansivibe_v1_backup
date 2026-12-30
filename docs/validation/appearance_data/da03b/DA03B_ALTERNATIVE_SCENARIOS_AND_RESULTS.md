# DA-03B Alternative Scenarios and Results

**Execution:** 16 focused existing backend tests; command used the explicit test-node selection recorded below. Result: **16 passed in 48.32s**. These are synthetic/isolated evaluator cases, not evidence of real inventory or customer eligibility. No previous ADI scenario suite was repeated.

| # | Scenario | Observed boundary/result | Executed test |
|---:|---|---|---|
| 1 | Hairstyle length is insufficient or unknown for a dry-front target | General length or image estimate does not establish front reach; keep target unresolved. | `test_hairstyle_pilot.py::test_general_length_and_image_estimate_cannot_resolve_dry_front_reach` |
| 2 | Hairstyle candidate fails the requested target check | Candidate alternative is withheld; original goal is not weakened. | `test_hairstyle_pilot.py::test_alternative_with_failed_target_check_is_withheld` |
| 3 | Beard growth/coverage does not support preserving a protected region | Conflicting alternative is rejected; only an evaluator-supported different canonical style may remain. No growth forecast. | `test_grooming_pilot.py::test_26_alternative_with_protected_region_is_rejected` |
| 4 | Zero budget and owned-only garment alternatives | Product alternatives are filtered; an owned option may remain. | `test_garment_intelligence.py::test_owned_only_and_zero_budget_filter_product_alternatives` |
| 5 | Candidate has unknown fit and other limits | Alternative report preserves unknown fit and original limits instead of claiming a match. | `test_garment_intelligence.py::test_alternative_reports_preserves_limits_and_unknown_fit` |
| 6 | Outfit slot replacement under budget with owned wardrobe component | A returned alternative is re-evaluated, preserves the unchanged slot, passes the supplied budget case, and excluded IDs are removed. | `test_recommendation_intelligence.py::test_retrieval_budget_and_reevaluated_slot_alternatives` |
| 7 | Explicit material exclusion plus candidate material unknown | Verified conflicting material is held; missing material remains unknown, not compatible. | `test_recommendation_intelligence.py::test_d4_exclusions_hold_verified_conflicts_and_unknown_but_dislikes_remain_ranked` |
| 8 | Explicit color/material exclusion | Excluded candidate is rejected and alternative respects the hard exclusion. | `test_color_intelligence.py::test_explicit_exclusion_is_hard_and_alternative_respects_it` |
| 9 | No-purchase wardrobe transformation | Replacement must come from actually supplied owned candidates. | `test_k11_outfit_intelligence.py::test_o_no_purchase_transformation_using_actual_owned_candidates` |
| 10 | No-purchase request proposes unowned garment | Unowned replacement is blocked/conflicted. | `test_k11_outfit_intelligence.py::test_o_no_purchase_rejects_unowned_replacement` |
| 11 | Zero budget with unknown availability | Unknown availability is not converted into a verified state or fabricated purchase. | `test_k11_outfit_intelligence.py::test_p_zero_budget_and_unknown_availability` |
| 12 | Selected garment is pinned/preserved | Replacing it violates the preserved-item constraint and returns conflict. | `test_k11_outfit_intelligence.py::test_q_selected_garment_preserved_during_refinement` |
| 13 | Replacement changes color/material/silhouette in an outfit | Revised outfit is independently evaluated across color, material, fit/silhouette, occasion/practicality and evidence dimensions. | `test_k11_outfit_intelligence.py::test_s_alternative_re_evaluated_across_relevant_outfit_dimensions` |
| 14 | No candidate satisfies the requested change | Existing API returns `no_alternative`; no fallback candidate is invented. | `test_k11_outfit_intelligence.py::test_t_no_valid_alternative_returns_no_alternative` |
| 15 | No-purchase API receives candidates with unknown price or unavailable status | Unowned products are not returned as valid alternatives; outcome remains no alternative or conditional per the evaluator. | `test_garment_guidance_api.py::test_alternatives_respect_no_purchase_unknown_price_and_unavailable` |
| 16 | Alternative has missing required facts or conflicting requirements | Missing requirements stay unknown and conflicts stay conflicts. | `test_garment_intelligence.py::test_alternative_requirement_assessment_keeps_unknowns_and_conflicts` |

## Coverage not claimed

These cases do not establish current commercial availability, garment or footwear dimensions, real wardrobe ownership, professional hairstyle/beard suitability, rights-cleared images, or customer-facing activation. Occasion behavior is re-evaluated in scenario 13, but no extra real-world event facts are asserted. Footwear/accessory physical fit remains behind POL-14/M4-8. Existing draft FFO alternative relationships remain ineligible; the suite does not make them rankable.
