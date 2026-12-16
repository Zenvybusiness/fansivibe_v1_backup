# D2.5 — Skin Evaluation Contract

## 1. Implemented Dimensions (`SkinCandidateEvaluation`)

1. `skin_tone_information` (`SUPPORTED_FEASIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
2. `undertone_information` (`SUPPORTED_FEASIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
3. `surface_appearance_information` (`SUPPORTED_FEASIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
4. `visible_texture_information` (`SUPPORTED_FEASIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
5. `tone_evenness_information` (`SUPPORTED_FEASIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
6. `non_medical_boundary` (`POLICY_BLOCKED` in real/medical mode; `SUPPORTED_CONSTRAINT` in isolated synthetic fixture)
7. `skin_color_relationship` (`INELIGIBLE_KNOWLEDGE` / `UNSUPPORTED_KNOWLEDGE` / `POLICY_BLOCKED` in real mode; `SUPPORTED_COMPATIBLE` / `SUPPORTED_INCOMPATIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION` in isolated synthetic fixture)
8. `explicit_preference_alignment` (`SUPPORTED_COMPATIBLE` / `SUPPORTED_INCOMPATIBLE` / `POLICY_BLOCKED` [`POL-15`, `POL-19`] / `NOT_EVALUATED`)
9. `evidence_and_uncertainty` (`SUPPORTED_FEASIBLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)

## 2. Outcome & Non-Scoring Guarantees

- No aggregate skin suitability score, attractiveness score, or ranking delta.
- `score_influence = False`, `ranking_influence = False`, `explanation_influence = False`.
