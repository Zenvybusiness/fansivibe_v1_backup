# D1.3 — Remaining Limitations and Module 3 Dependencies

## Module 3 Dependencies (Owned by Module 3)
- **Face (KE5):** 0 dedicated canonical entities; linked appearance principles only (`ke5_face_has_zero_dedicated_canonical_entities`).
- **Hair & Grooming (KE6/KE7):** Construction/feasibility payloads exist on FFO profiles but are not yet consumed by `analysis_rules` / `grooming_rules` (M4-1, M4-2). Anchor-beard reconciliation remains pending.
- **Colors & Palettes (KE8):** Structured palette member lists are not in the corpus (`palette_structured_member_lists_not_in_corpus`).
- **Garments & Footwear (KE9A/KE9B):** Physical fit/measurement evidence prerequisites incomplete (`rule-size-physical-fit-evidence`); footwear payload ignored by K11 subtype rules (M4-3).
- **Accessories (KE9C):** `accessory.schema.json` lacks structured construction fields (M4-8 / RG-06).
- **Outfits (KE10):** Formula vs decision principle split (M4-7).
- **Aesthetics (KE11):** Visual aesthetic characteristics are draft-only; `modernism` and `hip-hop` remain unresolved external endpoints.
- **Trends (KE13):** 0 canonical trend entities; 6 draft rules only; `DEMAND_SIGNAL_AVAILABLE=False`.
- **Governance:** 0/431 authoritative claims professionally reviewed; no production `TrustAnchor` or approval bundle; all 7 K8–K14 production gates remain `None`.

## Module 4 Boundaries Preserved
- No scoring, ranking, filtering, or explanation changes implemented in D1.3.
- No customer-facing consumer migration performed in D1.3.
