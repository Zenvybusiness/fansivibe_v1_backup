# R9E-0 — Personalized Recommendation Integration

## Changes

- [decision_composition.py](backend/app/application/decision_composition.py) adds an optional immutable `development_knowledge_documents` snapshot to the existing `SharedDecisionSession`. `None` means authoritative-only; an explicitly supplied empty or populated snapshot is used as supplied. Session construction and task-scoped replacement reject the injection when `FANSIVIBE_ENV` is `production` or `staging`.
- [contextual_evaluation.py](backend/app/application/contextual_evaluation.py) now passes that same snapshot through the existing D2/D3 evaluator and snapshot digest. It does not fall back to the authoritative resolver when development documents were explicitly provided.
- [explanation_intelligence.py](backend/app/application/explanation_intelligence.py) attributes D7 findings against the same active snapshot. When any grooming candidate is not customer-eligible, D7 returns its options as `general_information`, with no score or rank and an explicit `informational_only_suitability_unverified` status. This uses the candidate-level `customer_eligible` contract; it does not treat legacy operational ordering as a suitability result.
- The existing outfit assembly and D4 constraint checks remain the D6 path. The added test supplies the six wardrobe items and no catalog products; generated looks therefore come only from supplied wardrobe records.

## Exclusion semantics

The current Module 2 model can express `excludedGarmentCategories`, `excludedMaterials`, and excluded look IDs. This scenario uses `excludedGarmentCategories: ["outerwear"]`. D6 carries that through `DecisionContext` and the fashion personalization evaluation; the jacket candidate receives `exclusions_and_boundaries=supported_incompatible` with reason `excluded_garment_category`, becomes `held_before_assembly`, and does not enter the final look. The brown leather loafers remain eligible because no leather-material exclusion was set.

This is a category exclusion, so it excludes any outerwear item in the candidate pool. The current explicit preference model cannot say “exclude this one leather jacket while retaining other outerwear.” The trace does not claim item-specific exclusion semantics. The supplied scenario contains only one outerwear item.

## Complete outfit journey

Input context is the existing owner-scoped `DecisionContext`, with preferred aesthetic `smart_casual`, preferred colors navy and beige, office occasion, and the outerwear category exclusion. Supplied wardrobe candidates were navy shirt (701), beige chinos (702), brown leather loafers (703), white T-shirt (704), white sneakers (705), and black leather jacket (706). No automatic catalog candidate generation occurred; D6 generated outfit combinations from this bounded wardrobe pool.

| Stage | Actual result |
|---|---|
| Resolver snapshot | `dk.merged()` loaded and verified the registered archived overlay batches, then produced 1,002 active merged records. Superseded overlay batches were not merged. `customer_boundary()` passed: overlay records remain draft and customer canonical eligibility is unchanged. |
| Candidate evaluation | Supplied wardrobe candidates were evaluated with the shared context. The leather jacket was held before assembly for the supported outerwear category exclusion. Missing physical fit and availability information remained unknown. Face and measurement inputs were absent and not inferred. |
| D6 selection | After R9E-0C, both authoritative-only and development rank 1 use navy shirt `701`, beige chinos `702`, and brown leather loafers `703`. The navy component preference breaks a tie after compatibility score, spend, and slot completeness; development knowledge still does not change the top ranking relative to the authoritative baseline. |
| D3/D4 and personalization | Development D7 attribution across the evaluated candidate pool included `term-aesthetic-ke11-smart-casual`, `term-navy`, `term-beige`, `term-white`, `term-black`, `term-cotton`, `term-canvas`, and `term-leather`. Consumed fields included `term-navy.name`, `term-beige.name`, material family/canonical fields for cotton and leather, and the smart-casual aesthetic term. These are actual resolver/evaluator references; they did not alter the final rank. No outfit formula or occasion rule was attributed as consumed in this run. |
| D7 and D8 boundary | D7 explains the selected look from its actual compatibility result and carries the same knowledge snapshot digest as D6. The jacket explanation includes the supported incompatible exclusion finding; it also retains a separate unknown wardrobe availability finding. D6 assembly applies its rankability/hold checks before ranking. Every result remains `customer_eligible=false`. |

## Grooming regression

R9D’s legacy grooming candidate ordering is still preserved inside the D2.4 evaluation object for traceability. D7 no longer represents that order as personalized suitability when candidate-level eligibility is closed: status is `informational_only_suitability_unverified`, option dispositions are `general_information`, rank and score are absent, and the explanation states that the suitability evidence gate is closed. The request cannot be treated as a verified full-beard suitability recommendation. Grooming remains ineligible for customer use.

## Verification

- The first focused run found and exposed the candidate-level eligibility location, and showed that the category exclusion needed the supported `excludedGarmentCategories` spelling inside explicit style preferences. The test was corrected to keep the jacket in the supplied wardrobe and assert the actual D6 hold and reason.
- The resolver-backed integration test passed with the exact baseline/development top-look parity, jacket hold, consumed knowledge attribution, unchanged customer eligibility, and archive-backed active resolver load. The focused grooming test passed after the D7 correction.
- A D8 replay assertion was updated to reflect the new unranked informational grooming contract. Final focused test results are recorded in `CURRENT_STATE.md` after completion.
- No knowledge record, archive, customer eligibility, or production route was modified. No commit or push was made.

## Remaining limits

- The exact-item jacket exclusion is not representable by the current explicit preference contract; only category exclusion was verified.
- Candidate generation was bounded to the supplied wardrobe; no catalog retrieval candidates were used.
- The top ranking did not change between authoritative and development corpora. Development-only terms were consumed in candidate evaluations and explanation attribution, but no supported evidence caused a different final outfit.
- R9E-0C uses the count of existing D5 component-level `supported_compatible` preference findings only when compatibility score, catalog spend, and slot completeness tie. D7 marks the mechanism `compatibility_tie_then_component_preference`; it does not claim full outfit preference alignment. Higher compatibility and hard holds remain dominant.
- Grooming’s raw legacy ordering remains available inside the non-customer-eligible domain result; all D7 recommendation explanations now remove its rank and score when evidence eligibility is closed. Customer-facing production activation remains prohibited.
