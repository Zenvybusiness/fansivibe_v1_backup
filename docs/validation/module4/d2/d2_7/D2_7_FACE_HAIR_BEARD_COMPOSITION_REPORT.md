# D2.7 — Face, Hairstyle, and Beard/Grooming Composition Report

## 1. Face–Hairstyle Composition (`face_hairstyle`)

- Reuses D2.2 (`evaluate_facial_relationships_pilot`) and D2.3 (`evaluate_hairstyle_intelligence`).
- Preserves `operational_face_shape_compatibility` separately from `detailed_facial_relationship`.
- Verifies candidate-specific binding (`ev.candidate_id == ce.candidate_id`) and preserves `hair_texture`, `hair_density`, `hair_length_category`/`hair_length_cm`, `hairline_boundary_shape`, `hair_growth_direction`, `cowlick_present`, transformation, and `APP-01..05` / `APP-07` restrictions.
- Avoids duplicate facial evaluation when a verified, context-bound `precomputed_face_result` already covers the requested `facial_queries` (`individual_evaluation_refs["face"] == "reused"`).

## 2. Face–Beard and General Grooming Composition (`face_beard`, `face_general_grooming`)

- Reuses D2.2 and D2.4 (`evaluate_grooming_intelligence`).
- Preserves `beard_present` tri-state (`True` / `False` / `None`), 7-field atomic clear, density, coverage/connectedness, length, growth-related feasibility, transformation, and `APP-03..08` restrictions.
- Enforces `journey == "beard"` vs `journey == "grooming"` separation: `requested_beard_style` is stripped (`""`) when `grooming_journey == "grooming"`, `current_beard_state` and beard dimensions stay `not_evaluated`, and beard absence is never treated as biological inability to grow facial hair.

## 3. Hair–Beard Harmony Boundary (`hair_beard_harmony`)

- Corpus inspection confirmed `rule-general-grooming-combined-appearance` is `draft` (`provenance.confidence: null`) with qualitative-only text and no executable balancing formula.
- In real mode, `hair_beard_harmony` returns `ineligible_knowledge` (when the draft rule is queried) or `unsupported_knowledge` (when no rule/relationship exists), or `not_evaluated` when either hairstyle or beard candidate is unrequested.
- Isolated `SyntheticHairBeardRelationshipSpec` is supported strictly for composition testing (`is_synthetic=True`, `customer_eligible=False`).
