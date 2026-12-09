# D1.4A — D2 Knowledge and Decision Dependencies

| Area | Current Operational / FFO State | Limitation / Classification | Required for Future D2 |
|---|---|---|---|
| KE5 Face Representation | 0 canonical FFO face entities (`face` domain) | Representation missing in FFO (Module 3) | Canonical face-shape entities or linked face-rule contracts |
| KE6 Hairstyle Identities & Families | `textured_quiff` / `classic_pompadour` only `related`; `side_part` / `brushed_up_undercut` unmapped | Operational catalog ≠ FFO canonicals | Explicit identity mapping or catalog alignment (Module 3) |
| Hair Construction, Texture, Volume, Length | `HairProfileSnapshot` resolved in `DecisionContext`, FFO `hair-*` profiles draft-only | Draft-only + unused by `analysis_rules.recommend_hairstyle` | D2 suitability/feasibility rules + reviewed/published FFO hair profiles |
| Maintenance & Feasibility | Catalog has descriptive `maintenance` text only; FFO construction notes not executable | Evidence insufficient / evaluator not consuming | Structured maintenance/feasibility predicates (D2 + Module 3) |
| Facial Harmony Principles | Hardcoded `_BOOSTS` in `analysis_rules.py` | Code constants; FFO principles draft/unconsumed | Approved qualitative rules with verified K4/usage/release receipts |
| Visual References | `LocalVisualReferences` internal-only (`hairstyle_pilot_inspect.py`) | Internal inspection only | Customer-eligible visual reference authorization |
