# D2.6 — Torso-Leg, Shoulder and Posture Boundary Report

## 1. Categorical Appearance Descriptors

- `torso_leg_proportion`: `relatively_longer_torso`, `balanced`, `relatively_longer_legs`, `other`.
- `shoulder_slope`: `relatively_level`, `moderately_sloped`, `noticeably_sloped`, `other`.
- `usual_posture_appearance`: `mostly_upright`, `shoulders_forward`, `variable`, `other`.

These are descriptive self-reports only. D2.6 does not infer exact shoulder geometry from `shoulder_slope`, does not infer torso/leg lengths from `torso_leg_proportion`, and does not apply universal dressing rules.

## 2. Structural Non-Medical Posture Boundary

`posture_appearance_and_non_medical_boundary` enforces a structural allowlist (`ALLOWED_BODY_EVALUATION_SCOPES`) plus `PROHIBITED_BODY_MEDICAL_TERMS` and `requested_medical_or_treatment`:
- Any scope outside `{"garment_fit_and_silhouette", "body_garment_relationship", "visual_drape_observation", "non_medical_appearance_observation"}` fails closed as `POLICY_BLOCKED` (`non_medical_boundary`), even if prohibited medical keywords are avoided.
- Medical/spinal/musculoskeletal/mobility diagnosis and posture-correction exercise or treatment recommendations are strictly blocked.
