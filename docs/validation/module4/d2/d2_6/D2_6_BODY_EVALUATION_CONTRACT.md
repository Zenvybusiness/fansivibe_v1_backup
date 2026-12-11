# D2.6 — Body Evaluation Contract

## 1. Eleven Non-Scored Evaluation Dimensions

1. `body_type_and_shape_information` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
2. `measurement_information` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
3. `derived_proportion_information` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
4. `torso_leg_appearance` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
5. `shoulder_appearance` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
6. `posture_appearance_and_non_medical_boundary` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION` / `POLICY_BLOCKED`)
7. `physical_garment_fit_feasibility` (`POLICY_BLOCKED` / `UNKNOWN` / `CONFLICTING_INFORMATION` / synthetic `SUPPORTED_FEASIBLE` or `SUPPORTED_CONSTRAINT`)
8. `silhouette_relationship_evaluation` (`POLICY_BLOCKED` / synthetic `SUPPORTED_COMPATIBLE`)
9. `explicit_fit_preference_alignment` (`SUPPORTED_COMPATIBLE` / `POLICY_BLOCKED` / `NOT_EVALUATED`)
10. `evidence_and_uncertainty` (`INFORMATION_AVAILABLE` / `UNKNOWN` / `CONFLICTING_INFORMATION`)
11. `policy_restrictions` (`POLICY_BLOCKED` / synthetic `SUPPORTED_CONSTRAINT`)

No aggregate body suitability score, attractiveness ranking, or production score/ranking/explanation mutation exists.
