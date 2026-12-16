# D2.4 Density, Coverage, Length, and Growth Feasibility Report

## 1. Real-Mode Fail-Closed Behavior

Because all 67 grooming FFO documents (`29` rules, `38` terms) are `draft` with `provenance.confidence: null` and `APP-06`/`APP-07` remain blocked, real-mode evaluations of `density_feasibility`, `coverage_and_connectedness_feasibility`, `length_and_construction_feasibility`, and `growth_related_feasibility` fail closed (`policy_blocked` or `ineligible_knowledge`).

## 2. Isolated Synthetic Mechanic Verification

Under `SyntheticGroomingConstraintSpec`:
- **Density:** Compares ordinal categories (`sparse < medium < dense`) without inventing follicle counts or predicting future density.
- **Coverage & Connectedness:** Distinguishes general `beard_coverage_pattern` from regional/connectedness requirements; when a candidate specifies `required_regions` or `requires_connected_regions=True`, returns `unknown` because User Model lacks a region-by-region beard map.
- **Length & Construction:** Uses `beard_length_cm` directly without converting `beard_length_category` to cm. Insufficient length returns `supported_constraint` (not permanent impossibility); regional length requirements return `unknown`.
- **Growth Direction:** Compares `beard_growth_direction` against `required_growth_direction` without predicting biological growth timelines or recommending medical products.
