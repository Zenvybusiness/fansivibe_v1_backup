# D2.6 — Derived Proportion Verification Report

## 1. Reused Formula & Provenance (`manual_cm_ratio_v1`)

`compute_body_proportions` in `backend/app/domain/skin_body_profile.py` computes three descriptive ratios:
1. `waistToHipCircumference`: `waist_circumference_cm / hip_circumference_cm`
2. `chestToWaistCircumference`: `chest_circumference_cm / waist_circumference_cm`
3. `shoulderWidthToHeight`: `shoulder_width_cm / height_cm`

## 2. Deterministic Verification

Verified in `backend/tests/test_body_evaluation.py`:
- Missing numerator or denominator produces `status="missing_input"` and `value=None` (no fabricated ratios).
- Zero or negative denominator produces `status="invalid_denominator"` and `value=None`.
- Explicit measurement corrections update derived ratios in the new context while prior immutable `ContextBuildResult` instances remain unchanged.
- Cleared/removed measurements clear derived ratios without retaining stale values.
- Conflicting input measurements propagate `status="conflicting_input"` and `has_conflict=True`.
- Derived values are never treated as independently observed measurements or ideal proportion targets.
