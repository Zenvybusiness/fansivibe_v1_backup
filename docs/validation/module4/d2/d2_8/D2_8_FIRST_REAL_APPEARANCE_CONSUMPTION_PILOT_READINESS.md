# D2.8 — First Real Appearance Knowledge-Consumption Pilot Readiness

## 1. Pilot Target (Preserved from D2.C1)

- **Personal Field:** `appearance.face.forehead_height_category` (manual G1 descriptor)
- **Candidate:** `term-hair-blunt-fringe-crop` (staged in Batch 03 `ca001a24e54c78b3`, draft in corpus)
- **Relationship Rule:** `rule-hair-fringe-brow-coverage` (rev 1, draft in corpus, `provenance.confidence: null`)

## 2. Actual Readiness Assessment

**Verdict:** **BLOCKED for Real Authoritative Evaluation** (currently **Ready only for isolated receipt-backed testing** with synthetic `TrustAnchor(test_only=True)`).

| Requirement | Current State | Status |
|---|---|---|
| Personal Observation | `forehead_height_category` resolved in `DecisionContext` | Ready (manual G1) |
| Candidate Identity | `term-hair-blunt-fringe-crop` in draft / Batch 03 | Blocked (draft, non-exact mapping) |
| Rule Representation | `rule-hair-fringe-brow-coverage` rev 1 in corpus | Blocked (`draft`, `confidence: null`) |
| Claim Evidence | `evidence_refs: []` (0 refs) | Blocked (needs full-source inspection) |
| Professional Review | 0 K4 reviewers | Blocked |
| Policies (`APP-01`, `APP-04`, `KP4 R1`) | All unresolved / pending founder approval | Blocked |
| Usage Authorization | No production `TrustAnchor`; `K7` internal-only | Blocked |
| Evaluator Mapping | `face_evaluation.py` + `hairstyle_evaluation.py` | Ready for isolated test_only receipt; real mode blocked |

## 3. Smallest Future Transition Package (Separate from D2 Closure)

1. Complete full-source bibliographic inspection for `rule-hair-fringe-brow-coverage` and populate `evidence_refs`.
2. Record K4 professional review and publish `term-hair-blunt-fringe-crop` + `rule-hair-fringe-brow-coverage`.
3. Approve `APP-01`, `APP-04`, and `KP4 R1` (linked-completion route).
4. Issue non-test-only signed receipt bundle under production `TrustAnchor` and run identical-input baseline vs candidate verification.
