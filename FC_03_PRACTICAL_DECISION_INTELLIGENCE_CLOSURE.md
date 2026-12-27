# FC-03 - Practical Decision Intelligence Closure

Date: 2026-12-27

## Closure summary

FC-03 delivered bounded, fail-closed changes across B4-B7. The four directions are not fully closed: physical-fit comparison is still descriptive, no reviewed K11 substitution mappings exist, maintenance has no positive evidence-bearing candidate status, and cross-feature routes do not yet consume K13's request-context projection. These limits are surfaced rather than treated as successful live intelligence.

DEC-062 through DEC-065 record the approved B4-B7 directions. DEC-056 and POL-14 still govern fit restrictions. No draft knowledge was published, no production route was activated, and no shared/production database was migrated.

## Workstream status

| Workstream | Existing mechanisms reused | Actual implementation | Route/use status | Closure |
|---|---|---|---|---|
| B4 physical fit | K10.3 `measurement_from_wire`, K10.2 `GarmentMeasurement`, body fields in `skin_body_profile`, existing JSONB `attributes`, existing D2.6 fit gates | Preserved measurement source and added verification status, measurement date, and variant ID; adapter reads backward-compatible `measurements` arrays from product/wardrobe attributes | Used by garment guidance mapping. No physical comparison is performed from these fields; customer fit remains unknown/conditional/evidence-insufficient | Partial; live fit blocked |
| B5 substitutions | `FlexibleOutfitFormula`, `OutfitRecommendations.substitutions(slot)`, Complete Looks assembler and re-evaluation | Added a typed `ValidatedSubstitution` contract that accepts only explicitly verified, customer-eligible mappings with role, original/replacement category, evidence and conditions. Existing one-slot alternatives can now exclude specified item IDs | Existing generated alternatives remain fully evaluated; typed mappings have no K11 records and do not yet drive targeted replacement retrieval | Partial; evidence-backed mappings and retrieval connection pending |
| B6 ranking | Existing DQR/D6 order, D5 `activity_suitability`, explicit component-preference tie-break, D7 explanation | Added exact activity-match as a deterministic tie-break after existing compatibility/price/component and explicit-preference handling. D7 names it only on the selected candidate where it changed selection | Exercised in internal Complete Looks path and explanation tests; no score weights added | Partial; maintenance/contextual tie-breaks pending supported positive findings |
| B7 clarification | Existing signed owner-bound K13 continuation and ephemeral `OccasionPracticalInteraction` | Added missing-occasion and missing-budget questions, temporary answer validation/re-evaluation, answer provenance, and additive D1 request-context projection | K13 route connected. Home, Discover, Stylist and Complete Looks do not yet consume this projection in their recommendation calls | Partial; shared route propagation pending |

## Actual scenario evidence

### B4

- Missing product measurements remain `needs_information`; a size label alone is not treated as fit evidence (`test_size_label_alone_does_not_establish_physical_fit`).
- The new adapter contract accepts measurements from existing item `attributes`, retaining manufacturer source, verification state, date and variant. Invalid verification states are rejected.
- Controlled compatible/incompatible comparisons using an approved ease range were not implemented. Customer-reported and manufacturer values are represented distinctly, but the evaluator does not compare them into fit outcomes.
- Footwear width/fit remains unknown when its applicable measurement is absent. No shoe size is inferred from unrelated body measurements.
- No isolated PostgreSQL instance was used; no migration is required for this JSONB envelope. The product/wardrobe write workflows do not yet expose a governed measurement editor, so persistence/update provenance is still incomplete.

### B5

- Existing Complete Looks output can return a one-slot alternative while retaining all other component IDs and re-evaluating budget and outfit compatibility (`test_retrieval_budget_and_reevaluated_slot_alternatives`). A caller-specified excluded replacement ID is filtered from that result.
- Explicit verified mappings parse; prose-only, draft or ineligible mappings are ignored (`test_only_explicitly_verified_evidence_backed_substitution_mappings_are_executable`).
- Existing candidate construction and hard-exclusion filtering remain active. The affected tests cover budget, exclusions, incomplete required slots and activity holds.
- No K11 mapping has the newly required review/evidence fields. Therefore unavailable footwear replacement driven by a K11 mapping, formal dress-code mapping, or formula-derived no-alternative result was not claimed as implemented.

### B6

- For matched outfit candidates with equal existing compatibility, price and component count, an exact candidate activity tag now selects the walking-tagged candidate. D7 reports the activity tie-break reason (`test_supported_activity_breaks_existing_outfit_tie_and_is_explained`).
- With explicit activity incompatibility, an unsuitable footwear component is held before assembly; existing test confirms a supported candidate remains (`test_explicit_activity_conflict_removes_component_before_assembly`).
- Existing explicit preferences precede this new activity tie-break. Hard exclusions, supported incompatibility holds and strict budget remain earlier gates.
- Unknown activity is not a positive signal. Maintenance data has no positive verified status in the current evaluator, so no maintenance tie-break was added. Trend evidence remains evaluation-only unless existing eligibility permits it.

### B7

- Missing occasion asks `specify_occasion`; answering `office` re-evaluates K13 and projects the temporary occasion and answer provenance to D1 context.
- Missing budget asks for a supported amount/currency or wardrobe-only. `5000 INR` projects an ephemeral budget; invalid currency is rejected. The existing signed continuation binds owner, initial request, answer digest and expiry.
- The K13 request is not persisted to the profile. Permanent exclusions remain in the customer context and are not overwritten by clarification.
- The additive response field is backward-compatible. There is no downstream Home/Discover/Stylist/D6 consumer of the projected context yet, so end-to-end recommendation reranking across those routes is not complete.

## Verification

One combined affected suite ran:

`python -m pytest -q tests/test_garment_guidance_api.py tests/test_garment_intelligence.py tests/test_k11_outfit_access.py tests/test_k11_outfit_guidance.py tests/test_recommendation_intelligence.py tests/test_explanation_intelligence.py tests/test_shared_decision_quality.py tests/test_k13_occasion_practical_intelligence.py tests/test_k13_occasion_guidance_api.py`

Result: **168 passed, 1 failed** in 556.98 seconds. The sole failure is the known B11 published corpus digest assertion: expected `ebc7d76e9810cf9ba137ed3db65872e7db2afa4aac8ea6802baeca6a6ab06bc9`; observed `5cf27f67199357dcab759a2adb50fe59ddaa3b55b36a7c2521c9f5dc906e5c07`. The expected digest was not modified. Pytest emitted cache-path access warnings; the run itself completed.

A targeted K13 continuation test initially reflected the replaced budget question ID. Its input was updated to the approved temporary budget contract and the individual test passed. No other new failure was observed.

Flutter was not run because FC-03 changed no client UI/API caller. PostgreSQL migrations were not run. No broad FC-02, knowledge or corpus audit was repeated.

## Changed files

- `backend/app/application/garment_intelligence.py`
- `backend/app/application/garment_guidance.py`
- `backend/app/data/ffo/outfit_access.py`
- `backend/app/application/recommendation_intelligence.py`
- `backend/app/application/explanation_intelligence.py`
- `backend/app/application/occasion_practical_intelligence.py`
- `backend/app/api/routers/occasion_guidance.py`
- `backend/tests/test_garment_guidance_api.py`
- `backend/tests/test_k11_outfit_access.py`
- `backend/tests/test_recommendation_intelligence.py`
- `backend/tests/test_k13_occasion_practical_intelligence.py`
- `backend/tests/test_k13_occasion_guidance_api.py`
- `DECISIONS.md`, `CURRENT_STATE.md`, `R9F_FINAL_BLOCKER_REGISTER.md`

No knowledge corpus or archive files changed. Unrelated provider and validation asset edits remain preserved.

## Smallest remaining FC-04 scope

Do not re-implement these evaluators. Connect the K13 continuation-bound request context to existing shared D6 recommendation orchestration for one supported route, preserving owner/session binding, permanent exclusions and no-profile-write semantics. Keep fit non-rankable; keep substitution formulas dormant until a reviewed mapping exists; do not add maintenance or trend ranking without eligible evidence.

