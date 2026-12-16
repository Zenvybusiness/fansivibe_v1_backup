# D2.6 — Fit Preference and Policy Enforcement Report

## 1. Explicit Fit Preferences & Goals

- `preferred_fits` alignment (`explicit_fit_preference_alignment`) is evaluated strictly as preference alignment (`SUPPORTED_COMPATIBLE` when candidate `fit_classification` matches `preferred_fits`) and never as proof of physical fit feasibility.
- `clothing_sizes` are preserved as contextual labels only; no cross-brand or international size conversion is performed.
- `structured_goals` / `desired_changes` fail closed under `POL-15`; `appearance_boundaries` fails closed under `POL-19`.

## 2. POL-13 and POL-14 Enforcement

- **`POL-13` (Body proportion & posture evaluation):** Blocked in real mode (`POLICY_BLOCKED`, `policy_blockers=("POL-13",)`). Requires calibrated body measurement evidence, `KE9A` rules, K4 review, and founder policy approval.
- **`POL-14` (Size conversion & physical fit scoring):** Blocked in real mode (`POLICY_BLOCKED`, `policy_blockers=("POL-14",)`). Requires garment measurement charts, stated ease allowances, `KE9A` schemas, K4 review, and founder policy approval.
