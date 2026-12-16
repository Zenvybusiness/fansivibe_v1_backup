# D2.2 Face Knowledge Representation and KE5 Dependencies

## 1. Module 3 Roadmap Reconciliation (Task A)

Verified against `KP6_MODULE3_KNOWLEDGE_EXPANSION_HANDOFF.md` and `D0_MODULE3_COORDINATION_PLAN.md`:
- **KE5:** Face knowledge (linked-completion representation per KP4 R1 / AD-1; 0 standalone face entities currently).
- **KE6:** Hairstyle knowledge (100 target).
- **KE7:** Beard and grooming knowledge (40 target).
- **KE8:** Colors and palettes (100 target).
- Prior D2.1 references to `KE6 grooming` and `KE7 skin/body` were confirmed documentation errors and corrected locally in `D2_1_APPEARANCE_EVALUATION_ARCHITECTURE.md`, `D2_1_KE5_KE7_MODULE3_DEPENDENCY_REGISTER.csv`, `D2_1_KNOWLEDGE_ELIGIBILITY_AND_CONSUMPTION_MATRIX.csv`, and `D1_D2_APPEARANCE_INTELLIGENCE_HANDOFF.md`.

## 2. Standalone Face Entities vs Linked-Completion Route (KP4 R1)

Per `KP4_FINAL_PILOT_DECISION_DOCUMENT.md` §R1, standalone canonical `face-*` entities are **not** required solely because `entity_kind == "face"` count is 0:
- Approved representation direction (pending founder sign-off): **linked-completion route** — reusable face-relationship principles live as `when.*` conditions, `effect` text, and `claims` inside existing KE6 hair rules (e.g. `rule-hair-fringe-brow-coverage`) and KE7 grooming rules (e.g. `rule-grooming-facial-visual-effects`), while personal facial observations live in Module 2.

## 3. Existing FFO Face-Related Rule Status

All face/facial/fringe/eyewear rule documents in the 489-doc corpus (`rule-grooming-facial-visual-effects`, `rule-hair-fringe-brow-coverage`, `rule-hair-crown-side-volume`, `rule-hair-face-framing-layer-endpoint`, `rule-hair-part-placement`, `rule-eyewear-*`) are currently `status: "draft"` with `provenance.confidence: null` (`customer_eligible=False`, `is_rankable=False`).
