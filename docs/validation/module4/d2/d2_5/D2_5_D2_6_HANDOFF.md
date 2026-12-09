# D2.5 → D2.6 (Body Appearance Intelligence) and D2.7 / D3 Handoff

## 1. D2.6 — Body Appearance Intelligence Scope & Readiness

- **Available Personal Fields in `BodyProfileSnapshot` (`DecisionContext`):**
  - `body_type` (`slim`, `average`, `curvy`, `plus`) and `body_shape` (`rectangle`, `triangle`, `inverted_triangle`, `hourglass`, `oval`).
  - 11 finite positive cm measurements: `height_cm`, `shoulder_width_cm`, `chest_circumference_cm`, `waist_circumference_cm`, `hip_circumference_cm`, `neck_circumference_cm`, `upper_arm_circumference_cm`, `thigh_circumference_cm`, `inseam_cm`, `arm_length_cm`, `torso_length_cm`.
  - Derived/manual descriptors: `torso_leg_proportion`, `shoulder_slope`, `usual_posture_appearance`, and `body_proportions` (`compute_body_proportions`: `waistToHipCircumference`, `chestToWaistCircumference`, `shoulderWidthToHeight`).
- **Policy Blockers for D2.6:**
  - `POL-13` (body proportion & posture evaluation) and `POL-14` (size conversion & fit scoring) remain **open/blocked**.
  - `KE9A` (Garment construction/fit/silhouette rules) is scheduled after `KE5–KE8`.
- **Recommended Next Scope:** Implement D2.6 pure-domain `BodyAppearanceInputBoundary` (preserving all 16 fields + `body_proportions` + evidence/conflict/staleness) and `POL-13`/`POL-14` fail-closed guards without size conversion, fit scoring, or attractiveness claims.

## 2. D2.7 — Combined Appearance Harmony Boundary

- D2.2 (`FacialRelationshipEvaluation`), D2.3 (`HairstyleCandidateEvaluation`), D2.4 (`GroomingCandidateEvaluation`), D2.5 (`SkinCandidateEvaluation`), and future D2.6 will compose in D2.7 while preserving independent per-domain evidence/uncertainty and without creating an aggregate attractiveness score.

## 3. D3 — Color and Fashion Intelligence Dependencies

- Full color compatibility, palette relationships, contrast, garment color coordination, hair/skin color relationships, and occasion-specific color considerations belong to **D3** and remain blocked on `KE8`, `APP-08`, `POL-19`, K9 gate activation, and production `TrustAnchor`.
