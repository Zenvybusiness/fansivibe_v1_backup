# D2.7 — Skin, Body, and Fashion Relationship Boundary

## 1. Skin and Color Relationship Boundary (`skin_color`)

- Reuses D2.5 (`evaluate_skin_appearance_intelligence`).
- Preserves `skin_tone` (`w00..w05`/`c00..c05`), `skin_undertone`, `skin_surface_appearance`, `skin_visible_texture`, and `skin_tone_evenness` as `information_available` (never promoted to `supported_feasible`), plus `explicit_preference_alignment` (`preferred_colors`/`disliked_colors`) and `APP-08` structural non-medical scope.
- Never infers undertone from `skin_tone` prefixes, never invents seasonal color classifications or lookup tables, and never diagnoses or recommends skin treatment (`APP-08`, `POL-15`, `POL-19`).

## 2. Body and Garment Relationship Boundary (`body_garment`)

- Reuses D2.6 (`evaluate_body_appearance_intelligence`).
- Preserves `body_type`, `body_shape`, 11 positive-cm measurements, `manual_cm_ratio_v1` derived proportions (`derived_proportion_provenance`), `torso_leg_proportion`, `shoulder_slope`, and `usual_posture_appearance` with structural non-medical posture guard (`ALLOWED_BODY_EVALUATION_SCOPES`).
- Never establishes physical garment fit from `body_shape` or size labels alone, never invents garment ease allowances or size conversions, and preserves `POL-13`, `POL-14`, `POL-15`, and `POL-19`.

## 3. Complete Appearance Coherence Boundary

- Cross-domain pairs without supported knowledge (e.g., body-to-hairstyle, skin-to-beard, body-to-face) are not artificially linked and remain `not_evaluated` unless explicitly queried and supported.
