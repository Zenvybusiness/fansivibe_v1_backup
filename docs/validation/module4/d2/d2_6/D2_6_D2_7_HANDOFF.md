# D2.6 → D2.7 Combined Appearance Harmony Handoff

## 1. Reusable D2.2–D2.6 Outputs for D2.7

- **D2.2 Face (`face_evaluation.py`):** `FacialEvaluationPilotResult` / `FacialRelationshipEvaluation` (G1 facial descriptors + `facial_profile_subjects`; `APP-01..04` blocked).
- **D2.3 Hairstyle (`hairstyle_evaluation.py`):** `HairstyleIntelligenceResult` / `HairstyleCandidateEvaluation` (10 dimensions; `APP-01..05/07`, `POL-15/18/19`, draft `KE6` blocked).
- **D2.4 Beard & Grooming (`grooming_evaluation.py`):** `GroomingIntelligenceResult` / `GroomingCandidateEvaluation` (12 dimensions; `APP-03..08`, `POL-15/18/19`, draft `KE7` blocked).
- **D2.5 Skin (`skin_evaluation.py`):** `SkinAppearanceResult` / `SkinCandidateEvaluation` (9 dimensions, `INFORMATION_AVAILABLE` semantics; `APP-08`, `POL-15/19`, draft K9/`KE8` blocked).
- **D2.6 Body (`body_evaluation.py`):** `BodyAppearanceResult` / `BodyCandidateEvaluation` (11 dimensions, `INFORMATION_AVAILABLE` semantics, `manual_cm_ratio_v1` provenance, structural non-medical posture guard; `POL-13/14/15/19`, draft K10/`KE9A` blocked).

## 2. D2.7 Composition Guardrails

D2.7 Combined Appearance Harmony must compose D2.2–D2.6 results without:
- Inventing cross-domain harmony rules or arbitrary weights.
- Treating `UNKNOWN` / missing information as incompatibility.
- Allowing one `INFORMATION_AVAILABLE` or positive dimension to erase another dimension's `CONFLICTING_INFORMATION`, `POLICY_BLOCKED`, or `INELIGIBLE_KNOWLEDGE` state.
- Widening `customer_eligible` / `usage_eligible` / `explanation_eligible` across mixed items.
- Introducing an aggregate attractiveness or overall suitability score.
