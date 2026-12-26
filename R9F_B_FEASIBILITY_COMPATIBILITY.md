# R9F-B — Individual Feasibility, Compatibility and Structured Substitution

## Implemented

The existing D6 `_assess` boundary now carries supported hard findings into candidate eligibility. It removes a component when D3 physical feasibility or D4/D5 contextual activity/lifestyle evaluation reports `supported_constraint`, `supported_incompatible`, or conflicting information. It also applies those statuses from existing D3 outfit component, physical, and practical findings. Unknown or policy-blocked physical fit is not converted into incompatibility or a positive suitability claim. Existing exclusion holds and preference tie-break ordering are unchanged.

This closes a concrete handoff defect: an explicit activity conflict could previously remain in the component pool because D6 did not consume `activity_suitability`. The new walking scenario shows the unsupported shoe held before composition and a candidate with supportive functional data selected. Product category alone never establishes support or comfort.

## Six scenarios

| Scenario | Actual behavior | Result / limitation |
|---|---|---|
| 1. Compatible versus incompatible garment measurements | Candidate garment measurement and ease fields reach D3, but the shared D6 session does not provide a candidate-specific body-fit evaluation that compares those values. | Blocked. The result remains `unknown` or policy-blocked under POL-14; no measurement-based ranking claim is made. |
| 2. Missing measurements/specifications | Existing D3 physical fit remains unknown/policy-blocked when personal or candidate dimensions/ease are absent. D6 does not treat those states as positive evidence. | Partial. Unknown is preserved; this path has no dedicated required-measurement clarification question contract. |
| 3. Hairstyle length/texture/density/maintenance | These attributes belong to the separate D2.3/R4B hairstyle path; D6 outfit slot generation has no hairstyle candidate role. | Blocked for D6. No hair suitability is inferred or added to outfit rank. |
| 4. Footwear conflicting with walking | With top, bottom and footwear required, a shoe carrying `functional_characteristics.footwear_support="unsupportive"` was held as `activity_suitability=supported_constraint`; a shoe carrying verified supportive data was selected. | Improved. The specific hard conflict now changes the generated candidate set. Unknown support remains unknown. |
| 5. Outfit formula substitution | Existing formula payload uses role requirements/alternatives and `permitted_substitutions` text, but the latter contains descriptive strings rather than executable component/category mappings. | Blocked. No automatic replacement was generated. R9F-A’s explicit one-piece slot can compose a dress, but that is caller-selected composition, not formula substitution. |
| 6. Preference versus hard exclusion | Existing R9F-A generated-candidate test retained an explicit outerwear exclusion: jacket `…0055` was held before assembly. Preferences can only break ties among rankable candidates. | Preserved. A preference cannot restore an excluded component. |

## Structured substitution blocker

`app.data.ffo.outfit_access.OutfitRoleRequirement` exposes role, required/min/max, alternative role names and conditions. `FlexibleOutfitFormula.permitted_substitutions` is only `dict[str, tuple[str, ...]]` of prose options. It does not define source component, replacement category/identity, required destination role, typed conditions, or evidence provenance at the individual mapping level. The existing K11 evaluator also fails closed when the formula rule is ineligible. Executable substitution needs a governed structured mapping and evidence/eligibility review; adding guessed mappings in this task would bypass those boundaries.

## Counts and verification

- Counts unchanged: 489 authoritative, 617 active development overlay, 1,011 merged active, 34 archives. No new knowledge was collected or imported.
- Combined affected suite, including R9F-A generation, activity/physical conflict integration, explanations and the earlier empty-input regression: **20 passed**. One non-fatal pytest cache permission warning.
- Archive verification: **34/34 passed**. The combined corpus scenario test rechecked customer boundary; customer eligibility remains unchanged.
- No production activation, storage change, commit, or push.

## Remaining blockers

- Candidate-specific garment/body measurement comparison and fit/ease semantics are not connected through the D6 session contract; POL-14 remains closed.
- Footwear positive fit/comfort cannot be established from support labels alone; explicit contradictions are actionable, while missing details stay unknown.
- Hairstyle and beard candidate feasibility do not participate in D6 outfit generation.
- K11 substitution mappings need a governed typed representation with claim-level provenance and eligible evidence before automated composition can consume them.
- D6 exposes unknown evaluator findings through its assessments/explanations but does not return a structured request for missing fit or product specifications.

## Files changed for R9F-B

- `backend/app/application/recommendation_intelligence.py`
- `backend/tests/test_recommendation_intelligence.py`
- `CURRENT_STATE.md`
- `R9F_B_FEASIBILITY_COMPATIBILITY.md`
