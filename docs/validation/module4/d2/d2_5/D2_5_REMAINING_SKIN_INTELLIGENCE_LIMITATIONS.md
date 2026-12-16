# D2.5 — Remaining Skin Intelligence Limitations

## 1. Policy Blockers

- **`APP-08` (Open/Blocked):** Non-medical skin & general grooming evaluation scope and safety sign-off remain unapproved; real-mode skin evaluation and medical/diagnostic/treatment queries fail closed (`POLICY_BLOCKED`).
- **`POL-15` (Open/Blocked):** `structured_goals` (`desiredChanges`, `preserveCharacteristics`) precedence remains unapproved.
- **`POL-19` (Open/Blocked):** `appearance_boundaries` enforcement remains unapproved.

## 2. Module 3 (KE8) & Knowledge Eligibility Blockers

- All 14 `rule-color-*` / `rule-k11-outfit-color-*` rules and 17 `rel-color-*` relationships in `backend/app/data/ffo/knowledge/documents/` are `draft` with `provenance.confidence: null` and `0` K4 reviews (`DEC-032`, `DEC-033`).
- No skin-to-color or undertone-to-palette compatibility claim contracts exist yet (`KE8` follows `KE5–KE7`).
- K9 production gate remains `None` and no production `TrustAnchor` / receipt bundle is configured (`DEC-034`, `DEC-036`).

## 3. Module 2 Personal Information & Evidence Limitations

- `skin_tone` (`w00..w05`, `c00..c05`) prefixes do not establish physiological undertone; `skin_undertone` (`warm`, `cool`, `neutral`) is manual-only and often unconfirmed/missing.
- No calibrated color-space (RGB/Lab) or lighting-compensated skin capture exists; uncalibrated image observations cannot establish undertone or exact color match.
