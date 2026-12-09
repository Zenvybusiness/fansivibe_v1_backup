# D2.6 — Body Type, Shape and Measurement Report

## 1. Body Type vs Body Shape Separation

- `body_type` (`_STYLE_SCALARS["body_type"]`): `slim`, `average`, `curvy`, `plus`.
- `body_shape` (`SKIN_BODY_CHOICES["bodyShape"]`): `rectangle`, `triangle`, `inverted_triangle`, `hourglass`, `oval`.
- Both are kept strictly separate from each other, from the 11 cm measurements, from derived proportions, from `clothing_sizes`, and from `preferred_fits`.
- Unsupported legacy strings are flagged as `unsupported_legacy` without normalization or hierarchy/attractiveness ranking.

## 2. Eleven Measurement Fields (`BODY_MEASUREMENT_FIELDS`)

All 11 fields from `app.domain.skin_body_profile.MEASUREMENTS` (`arm_length_cm`, `chest_circumference_cm`, `height_cm`, `hip_circumference_cm`, `inseam_cm`, `neck_circumference_cm`, `shoulder_width_cm`, `thigh_circumference_cm`, `torso_length_cm`, `upper_arm_circumference_cm`, `waist_circumference_cm`) are validated via `positive_cm`:
- Must be `int` or `float` (not `bool`), finite, and `> 0` in `cm`.
- Invalid values (`0`, negative, `NaN`, `inf`, `bool`, non-numeric) are never coerced to valid zero or silently clamped; they resolve to `None` (`invalid_measurement`).
- No unit conversion is performed.
