# R9F-A — Actual Candidate Generation and Outfit Construction

## Implementation

Reused the existing D6 path: owner-scoped wardrobe loading, `RetrieveProductCandidates` per slot, component-level `_assess` holds, `assemble_look_combinations`, outfit re-evaluation, and the existing preference tie-break. Candidate looks are assembled from actual per-slot wardrobe/catalog pools; no complete outfit was manually supplied.

The narrow change adds `missing_required_slots` to `OutfitRecommendations`. When a nonempty candidate input cannot fill a required slot, the result now identifies that slot and reports `requirements_unresolved`. A truly empty input keeps the existing `no_candidates` status. Excluded or otherwise held components are removed from generation before assembly.

## Scenarios

| Case | Generated result | Constraints and completeness |
|---|---|---|
| A. Office wardrobe | Complete generated look: wardrobe `00000000-0000-0000-0000-000000000051` navy shirt, `…0053` beige chinos, `…0054` brown loafers. | Office context; all required top/bottom slots filled, optional footwear included. |
| B. Different explicit preferences | With the same pool, navy preference selected shirt `…0051`; white preference selected shirt `…0052`. | Existing D6 component preference tie-break used; no new weights. |
| C. Alternate required component | Product `…0056` dress generated in an explicitly requested `one_piece` slot. | Partial: this verifies existing one-piece slot composition. It does **not** establish automatic substitution from a formula. |
| D. Exclusion | Leather jacket `…0055` received a `supported_incompatible` hold for the explicit `outerwear` category exclusion and did not enter any generated look. | Exclusion applied before assembly; unrelated categories remain available. |
| E. No complete outfit | Top candidate only produced no ranked look and returned `missing_required_slots=("bottom",)`. | No owned items or product specifications were invented. |

## Formula and substitution boundary

The existing K11 formula and substitution data cannot safely drive automatic category substitution here. The current `permitted_substitutions` values are descriptive strings, not executable role/category mappings. Formula evaluation also remains evidence-gated; draft knowledge is not promoted to rankable authority. A supported explicit slot request works, as case C shows, while automatic formula selection and substitution remain blocked.

Occasion and aesthetic continue to feed the existing composition and D3 evaluation. Explicit preference and exclusion handling remain in the existing evaluators. No compatibility score or ranking weights changed. Existing product retrieval is bounded by `candidates_per_slot`; the task did not broaden catalog pagination.

## Verification

- New candidate-generation test passed.
- Affected suite (`test_recommendation_intelligence.py`, `test_explanation_intelligence.py`, `test_r9e3_combined_outfit_intelligence.py`) initially reported 17 passed and one failure in the changed empty-pool status behavior. Corrected status precedence; the exact failed test and new generation test then passed: **2 passed**.
- The full combined suite was not rerun after that narrow correction. Pytest emitted a non-fatal cache permission warning.
- `python backend/scripts/dev_knowledge.py archive-verify`: **34/34 archives verified**.
- Counts unchanged: 489 authoritative, 617 active draft overlay, 1,011 merged active, 34 verified archives. Customer eligibility unchanged. No production activation, commit, or push.

## Files changed for R9F-A

- `backend/app/application/recommendation_intelligence.py`
- `backend/tests/test_recommendation_intelligence.py`
- `CURRENT_STATE.md`
- `R9F_A_CANDIDATE_GENERATION.md`
