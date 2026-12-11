# D2.2 — D2.1 Targeted Verification Report (Task P)

## 1. Absence of Dedicated `hair_access` Module

- **Finding:** Confirmed K7 already provides structured access via `CatalogKnowledgeSource.retrieve_internal_hairstyle_profiles()`, `app.application.hairstyle_pilot`, and `app.data.ffo.corpus` (`resolve_concept`, `build_index`). No separate `hair_access.py` module was created during D2.2.

## 2. Synthetic Maintenance Constraints (`required_daily_minutes` vs `available_daily_minutes`)

- **Finding:** D2.1 `SyntheticConstraintSpec.max_daily_minutes` was ambiguous in name relative to `_evaluate_maintenance` (`daily_mins < max_daily_minutes`).
- **Minimal Fix Applied:** Added `required_daily_minutes: int | None = None` to `SyntheticConstraintSpec` in `backend/app/domain/services/appearance_evaluation.py` (preserving `max_daily_minutes` for backwards compatibility). Verified that `available_daily_minutes=0` without an applicable candidate demand returns `policy_blocked` (never incompatibility), and `available_daily_minutes=0` with `required_daily_minutes=0` returns `supported_feasible`.

## 3. Synthetic Evaluation Classification

- **Verified:** Synthetic evaluations carry `is_synthetic_evaluation=True`, `synthetic_classification="isolated_synthetic_fixture"`, and `trace.classification="synthetic"`, and cannot be confused with real eligible professional evaluations.

## 4. G1 Field Consumption & Module 3 Roadmap Docs

- **Verified:** `consumed_personal_fields` records only the target facial attribute actually evaluated, never all supplied G1 fields.
- **Corrected Locally:** Fixed D2.1/D1.5 references to `KE6 grooming` and `KE7 skin/body` to align with `KE5` (face), `KE6` (hair), `KE7` (beard/grooming), and `KE8` (colors/palettes).
