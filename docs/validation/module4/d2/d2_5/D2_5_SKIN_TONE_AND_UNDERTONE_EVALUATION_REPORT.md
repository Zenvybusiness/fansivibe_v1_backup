# D2.5 — Skin Tone and Undertone Evaluation Report

## 1. Skin Tone Representation & Normalization

- **Supported Vocabulary:** `_STYLE_SCALARS["skin_tone"].choices` defines 12 normalized codes: `w00`–`w05` and `c00`–`c05`.
- **Legacy & Unknown Handling:**
  - `ContextBuilder.build` validates against `_STYLE_SCALARS["skin_tone"]` and drops unsupported strings (e.g., `"medium"`) to `None` (`unknown`).
  - `build_skin_appearance_input` additionally inspects any direct `SkinProfileSnapshot.skin_tone` value and marks unrecognized non-empty strings as `status="unsupported_legacy"`, `is_unsupported_legacy=True`, `normalized_value=None`, preserving `raw_value` without fabricating normalization.
- **Non-Inference Guarantees:**
  - `w00`–`w05` and `c00`–`c05` prefixes do **not** establish physiological undertone (`skin_undertone` remains `UNKNOWN` when unset).
  - No ethnicity, race, ancestry, health, medical skin type, attractiveness judgment, or skin-tone hierarchy/ranking is inferred or produced.

## 2. Skin Undertone Evaluation Boundary

- **Supported Vocabulary:** `CHOICES["skinUndertone"]` = `("warm", "cool", "neutral")` (G3 manual self-report only).
- **Source & Confirmation:**
  - `SkinBodyObservations` explicitly forbids independent undertone estimation (`"Do not estimate independent undertone, health, identity, attractiveness..."`).
  - When `skin_undertone` is present with `confirmed_by_user=False`, `SkinFieldState` records `unconfirmed_undertone_observation` in `limitations` and never treats it as confirmed.
  - Conflicting observations set `status="conflicting"` (`CONFLICTING_INFORMATION`).
  - No vein-color, jewelry, photograph, lighting, or seasonal color classification heuristics exist or are permitted.
