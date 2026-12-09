# D1.4B — D2 Knowledge and Decision Dependencies

## 1. Current Operational vs FFO Representation

| Area | Operational Representation | FFO Corpus Representation | D1.4B Status | D2 / Module 3 Requirement |
|---|---|---|---|---|
| Beard-style identity | 4 catalog IDs (`structured_goatee`, `classic_stubble`, `full_beard`, `goatee_with_mustache`) | Canonical `grooming-*` terms (`draft`, `related` non-exact mappings) | Retrieved, unconsumed | Module 3 canonical reconciliation & review/publish; D2 identity consumption |
| Beard construction & regions | Textual `description` / `stylingTips` only | `construction`, `variation_axes`, `rule-grooming-beard-construction` (`draft`, 11 claims) | Retrieved, unconsumed | D2 construction-feasibility & connected/disconnected region evaluation |
| Growth, coverage & density | `BEARD_DETAILS` in `DecisionContext` (`beard_density`, `beard_coverage_pattern`, `beard_growth_direction`, `beard_length_cm`/`category`) | `rule-grooming-growth-requirements`, `rule-grooming-growth-uncertainty` (`draft`) | Represented in `DecisionContext`, unconsumed | D2 achievable beard construction vs current `beard_present` state |
| Current vs desired appearance | `beard_present` (`True`/`False`/`None`) + `requested_beard_style` | `rule-grooming-transformations` (`draft`) | Preserved; `False` does not block future styles | D2 regrowth/transformation feasibility without shaming |
| Maintenance & practicality | `maintenance` display string | `rule-grooming-maintenance-practicality`, `rule-grooming-maintenance-routine` (`draft`) | Unconsumed | D2 maintenance-budget matching |
| Face-beard & hair-beard harmony | `_GROOMING_BOOSTS` constants by `faceShape` | `rule-grooming-facial-visual-effects`, `rule-hair-beard-sideburn-transition` (`draft`), KE5 face (0 entities) | Legacy face boosts only | Module 3 KE5 face entities + KE7 review; D2 combined harmony |
| Visual references & evidence | None in `grooming_rules` | `VisualManifest` / claim `evidence` | Unconsumed | Qualified professional review (K4/K5) + visual reference attachment |
