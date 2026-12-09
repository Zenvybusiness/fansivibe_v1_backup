# D0 — Module 3 Coordination Plan

**Status:** Read-only investigation output. No code changes.
**Purpose:** Shared five-cycle dependencies between Module 3 (Fashion Knowledge) and Module 4 (Combined Decision Intelligence).
**Source:** KP6 Five-Cycle Parallel Execution Roadmap, KP6 Module 4 Decision Engine Handoff, KP5 Combined Module 4 Handoff, CURRENT_STATE Module 3 maturity.

---

## Module 3 maturity (from KP6)

| Area | State |
|---|---|
| A Knowledge infrastructure | Implemented and verified (corpus, 28 schemas, digests) |
| B Canonical vocabulary | Implemented (222 terms); expansion needed |
| C Structured attributes | Partial (schema-depth varies; RG-06 gaps) |
| D Principles and rules | 194 rules; principles live inside rules |
| E Relationships | 62; thin cross-domain graph |
| F Claim-level evidence | 431 claims; 0 reviewed; evidence cycles exist |
| G Research collection workflow | Operational (KE2/KE3 + KP batches) |
| H Automated ingestion | Offline importer implemented and tested; staging isolated |
| I Visual reference architecture | Designed (VisualManifest); dataset absent; rights policy open |
| J Runtime retrieval | Implemented; guidance gates dormant |
| K Decision consumption | Largely absent for new fields (R4 findings) |
| L Professional review | Not started (no reviewer register) |
| M Controlled publication/eligibility | Governance infrastructure exists (K15.3), no production trust |

**Conclusion:** Module 3 is a solid verified foundation + representative pilot. Full knowledge expansion (KE5–KE13) remains ahead. Not production-ready.

---

## Five-cycle coordination

### Cycle 1 — Appearance foundation

| Dimension | Details |
|---|---|
| **Module 3 responsibilities** | KE5 face linked-completion representation (AD-1); KE6 hair batch 1 (brush, blunt fringe, butch + long-layered identity); KE7 beard batch (anchor reconciliation, chevron, chin strap) |
| **Module 4 responsibilities** | D0 architecture/expected quality; D1 information resolution (typed DecisionContext); appearance feasibility inputs and filtering skeleton |
| **Shared contracts** | Face attributes consumed read-only from User Model; hair/beard payload keys agreed with D2 |
| **Minimum required data** | Staged hair/beard construction + reviewed key claims |
| **Knowledge representation dependencies** | Face representation decision (AD-1); hair/beard construction payload keys |
| **Joint architecture decisions** | None (Module 4 D0/D1 independent of Module 3 content) |
| **Test-only integration requirements** | Batch dry run/staging/snapshot (Module 3); evaluator fixtures with staged snapshot (Module 4) |
| **Expected combined outcome** | Consistent appearance-context resolution (no customer activation) |

### Cycle 2 — Appearance expansion

| Dimension | Details |
|---|---|
| **Module 3 responsibilities** | KE5–KE7 variants, construction detail, maintenance, practical instructions, evidence; authorize `hair-long-layered` and face route |
| **Module 4 responsibilities** | D2 appearance intelligence (compatibility, personalization); D4 ranking inputs; adaptation |
| **Shared contracts** | Appearance↔style contracts; reviewer register first real reviews |
| **Minimum required data** | Reviewed hair/beard knowledge with construction and maintenance |
| **Knowledge representation dependencies** | Hair/beard construction payload keys; face linked-completion |
| **Joint architecture decisions** | Appearance↔style boundary; reviewer register prerequisite |
| **Test-only integration requirements** | Appearance finding changes (first R1 candidates) on reviewed knowledge only |
| **Expected combined outcome** | First R1 candidates (demonstrated field consumption changes findings) |

### Cycle 3 — Fashion foundation

| Dimension | Details |
|---|---|
| **Module 3 responsibilities** | KE8 colors/palettes (taupe, coastal_cool, member-list convention); KE9A garments; KE9B footwear; KE9C accessories (incl. construction schema decision) |
| **Module 4 responsibilities** | D3 fashion intelligence (color/garment/item compatibility) |
| **Shared contracts** | Palette and accessory payload conventions; module boundaries for utility vs brand |
| **Minimum required data** | Color/garment/footwear/accessory terms staged |
| **Knowledge representation dependencies** | Palette conventions; accessory construction schema decision (M4-8, RG-06) |
| **Joint architecture decisions** | Module boundaries for utility vs brand; accessory construction representation |
| **Test-only integration requirements** | Staged knowledge (not customer-eligible) |
| **Expected combined outcome** | Color/garment/item compatibility scoring consumes corpus knowledge |

### Cycle 4 — Complete outfit intelligence

| Dimension | Details |
|---|---|
| **Module 3 responsibilities** | KE10 formulas (approve 3 formula IDs; keep 2 principles as rules); KE11 aesthetics; KE12 occasions |
| **Module 4 responsibilities** | D6 outfit generation/filtering/contextual evaluation/ranking/substitution |
| **Shared contracts** | Formula semantics (M4-7); lifecycle-safe proposal channel (M4-6) |
| **Minimum required data** | Formulas + aesthetics + occasions staged and reviewed |
| **Knowledge representation dependencies** | Formula vs decision principle split; occasion terms |
| **Joint architecture decisions** | Formula semantics (M4-7) |
| **Test-only integration requirements** | Lifecycle-safe proposal channel (M4-6) |
| **Expected combined outcome** | Outfit generation consumes formulas, aesthetics, occasions |

### Cycle 5 — Advanced integration

| Dimension | Details |
|---|---|
| **Module 3 responsibilities** | KE13 trends (authorized providers only); expanded evidence/relationships/visuals |
| **Module 4 responsibilities** | D7 grounded explanations; D8 shared decision quality; feedback loops |
| **Shared contracts** | KE14–KE18 quality gates; release governance remains separate |
| **Minimum required data** | Reviewed knowledge with evidence traces |
| **Knowledge representation dependencies** | Claim evidence; visual references; trend terminology |
| **Joint architecture decisions** | None (Module 4 D7/D8 independent of new Module 3 content) |
| **Test-only integration requirements** | Baseline-vs-candidate finding diffs with strict R classes (KE18) |
| **Expected combined outcome** | Grounded explanations; shared decision quality; feedback integration |

---

## Coordination rules

1. **Do not wait for all 715 proposed knowledge coverage units.** Module 4 develops using existing verified knowledge and appropriately isolated fixtures where permitted.
2. **Do not consume unapproved staged proposals as production knowledge.** Customer eligibility disabled throughout.
3. **Shared files require joint approval:** schemas, `corpus.py`, `*_access.py`, evaluator contracts.
4. **Work-area ownership:** Module 3 owns `docs/validation/knowledge_expansion/**`, corpus/data modules, importer; Module 4 owns Module 4 application/domain decision code.
5. **Integration:** regular reviewed merges (per five cycles), never destructive operations; no force-push/rebase of shared branches.

---

## Paused work affecting coordination

| Item | Status | Resume condition |
|---|---|---|
| K7 visual dataset + customer integration | Paused (DEC-035) | Visual program authorization; dataset collection |
| Production approval & trust governance | Not configured | CODEOWNERS, reviewer register, CI provenance, trust root approval |
| Appearance Intelligence live verification | Outstanding | Representative imagery + quality-verification run |
| User Model policies POL-01–06/09/15/17–20 | Deferred | Explicit policy decisions; `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED` stays False |
| Trend providers / direct demand | Deferred (not superseded) | Authorized provider integration; `DEMAND_SIGNAL_AVAILABLE=False` until then |
| Representation/identity blockers | Open | AD decisions (KP4) + governance ID assignment |
| Professional reviewer availability | Absent | Qualified reviewer register |
| Visual rights and VisualManifest conversion | Open | Rights policy + conversion design |
