# KP6 Shared Quality and Release Roadmap

Continuous quality activities, not an end-boss. Owner column: A = Module 3,
B = Module 4, J = joint approval, G = governance/qualified reviewers,
P = separately authorized production governance.

| Activity | Scope | Owner | When |
|---|---|---|---|
| KE14 Relationship consistency | endpoints, cycles, aliases, cross-domain links | A | every batch |
| KE15 Evidence & professional accuracy | full-source inspection, reviewer sign-off, content binding | A + G | from Cycle 1; reviewer register is prerequisite |
| KE16 Visual accuracy & permissions | manifest conversion, identity accuracy, 4 permission axes | A (+ Track C) | from Cycle 2 |
| KE17 Controlled publication & eligibility | receipt usage decisions, lifecycle, release separation | G + P | after real reviews exist |
| KE18 Combined decision improvement | baseline-vs-candidate finding diffs with strict R classes | J | each cycle |
| Module 5 Overall quality | whole-app quality assessment | J | Cycles 4–5 |

Rules:
- Structural validity ≠ professional accuracy ≠ publication ≠ release (boundary is permanent).
- A batch passing acceptance is ready for *ingestion review*, never for customer release.
- Production guidance activation, trust anchors and receipt bundles require separate
  production authorization (none configured; all gates remain None).
- Quality work runs per-cycle: evidence and visual gates accompany collection; combined
  verification accompanies each Module 4 integration.
