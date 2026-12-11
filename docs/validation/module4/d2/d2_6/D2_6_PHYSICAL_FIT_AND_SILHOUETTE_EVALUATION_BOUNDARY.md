# D2.6 — Physical Fit and Silhouette Evaluation Boundary

## 1. Existing K10 Garment Knowledge

- Queried via `KnowledgeResolver` (`domain="garment"`): `rule-body-to-garment-relationship`, `rule-size-physical-fit-evidence`, `rule-silhouette-and-proportion`.
- All three rules are `status="draft"` with `provenance.confidence=null` (`0` K4 reviews, `customer_eligible=False`).
- Operational catalog/wardrobe records lack matching garment measurement charts and ease allowances.

## 2. Physical Fit vs Fit Preference vs Silhouette

- **Physical Fit (`physical_garment_fit_feasibility`):** Requires matching body measurement, candidate garment measurement, unit, construction, and ease allowance on the same point, plus published/authorized `KE9A`/`K10` knowledge and `POL-14` resolution. Size labels (`S/M/L/XL`, `alpha/us/uk/eu`) and `preferred_fits` never establish physical fit. Fails closed as `POLICY_BLOCKED` (`POL-14`) in real mode.
- **Silhouette (`silhouette_relationship_evaluation`):** Outer line/volume/proportion is distinct from physical tightness/fit. Fails closed as `POLICY_BLOCKED` (`POL-13`) in real mode; full fashion silhouette evaluation belongs to **D3**.
