# D2.1 Remaining Appearance Policies and Limitations

## 1. Unresolved Appearance & Policy Dependencies

- **APP-01..APP-04 (Face Geometry & Harmony):** G1 facial descriptors (`forehead_height_category`, `jawline_shape`, `chin_shape`, `cheekbone_prominence`, `hairline_boundary_shape`) are resolved at the D2.1 boundary but not evaluated. Deferred to D2.2.
- **APP-05..APP-07 (Hair & Beard Attributes):** `hair.*` and `beard.*` attributes are resolved in `DecisionContext` and evaluated only under isolated `SyntheticConstraintSpec` test fixtures; real FFO evaluation is blocked on draft knowledge and dormant K8.
- **APP-08 (Skin Appearance):** Non-medical appearance boundaries remain open; skin evaluation is deferred to D2.5.
- **POL-13 / POL-14 (Body Appearance):** Body proportion/silhouette evaluation is deferred to D2.6.
- **POL-15 (Structured Goals):** Preserved in `DecisionContext` only; not consumed in D2.1.
- **POL-18 (Maintenance & Practicality):** Maintenance enforcement is inactive (`POLICY_BLOCKED` in real mode).

## 2. Knowledge & Gate Blockers

- All 7 K8–K14 production guidance gates remain dormant (`None`).
- K7 `hairstyle_pilot.py` remains internal-only (`DEC-035`); no `hair_access` module exists.
- All FFO `hair-*` and `grooming-*` documents remain `draft` (`customer_eligible=False`).
- KE5 has 0 canonical face entities.
- No production `TrustAnchor` or receipt bundle is configured.
