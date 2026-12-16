# D2.5 — Surface Appearance, Visible Texture, and Tone Evenness Boundary Report

## 1. Supported Non-Medical Descriptors

- `skin_surface_appearance`: `("matte", "balanced", "shiny", "mixed", "other")`
- `skin_visible_texture`: `("mostly_smooth", "visibly_textured", "mixed", "other")`
- `skin_tone_evenness`: `("mostly_even", "varied", "other")`

## 2. Non-Medical Projection & Prohibitions

- All three fields are projected strictly as neutral, descriptive G3 manual self-reports with preserved `source`, `confirmed_by_user`, `explicit_correction`, `explicit_clear`, `confidence`, `observation_timestamp`, `is_stale`, and `has_conflict`.
- `visibly_textured`, `mixed`, and `varied` are never treated as defects requiring correction.
- D2.5 strictly prohibits diagnosing acne, eczema, rosacea, dermatitis, psoriasis, skin disease, infection, pigmentation disorders, hormonal conditions, dehydration, or any medical condition, and never infers skin sensitivity, allergy risk, or recommends medications, chemical treatments, or skincare procedures.
