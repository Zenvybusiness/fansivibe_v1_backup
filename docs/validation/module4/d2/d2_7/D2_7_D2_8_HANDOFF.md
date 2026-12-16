# D2.7 → D2.8 Combined Quality Verification Handoff

## 1. D2.8 Distinctions (Must Not Be Conflated)

D2.8 must explicitly distinguish three separate states:
1. **Internal evaluation foundation complete** (D2.1–D2.7 pure-domain contracts, shared context/owner/snapshot consistency, non-scoring outcomes, evidence/conflict preservation, and mixed-authorization isolation verified).
2. **Actual real appearance intelligence operational** (currently **BLOCKED** on Module 2 observations, Module 3 K4-reviewed/published KE5–KE9A knowledge, `APP-01..08`, `POL-13..19`, and `TrustAnchor`).
3. **Customer-facing deployment ready** (currently **BLOCKED**; all 7 K8–K14 gates dormant, K7 internal-only, no router/Flutter wiring).

## 2. D2.8 Verification Scope

- Verify end-to-end D2.1–D2.7 pure-domain AST boundaries, immutability, and trace integrity.
- Verify all 5 individual appearance domains + D2.7 combined composition under real-mode fail-closed, isolated test-only receipt, and isolated synthetic fixture modes.
- Re-verify all 6 existing consumer parity checks, corpus digests (`489` docs: `66` published / `9` reviewed / `414` draft), and dormant production gates (`None`).
- Document environment-dependent verification limitations (`FANSIVIBE_TEST_DATABASE_URL` skipped DB tests).
