# D2.C1 — Founder Coordination and Exchange Plan

**Purpose:** Align parallel development between Module 3 (Founder A, `knowledge-expansion`) and Module 4 (Founder B, `module4-decision-engine`) across the agreed roadmap (`KE5–KE13`) without requiring an immediate branch merge.

---

## 1. Module & Joint Responsibilities

| Owner | Scope | Immediate Actions |
|---|---|---|
| **Module 2 (User Model)** | Personal observations & evidence gaps | Preserve existing `DecisionContext` contracts; do **not** fabricate biological growth or infer regional lengths; prepare regional hair/beard observation contract only if jointly approved. |
| **Module 3 (Founder A)** | `KE5` Face, `KE6` Hairstyles, `KE7` Beard/Grooming, then `KE8–KE13` | 1. Obtain KP4 R1 (linked-completion) approval & reconcile PILOT-01 `term-grooming-anchor-beard` overlap.<br>2. Obtain governance ID for `hair-long-layered`.<br>3. Complete full-source inspection & `evidence_refs` on pilot claims (starting with `rule-hair-fringe-brow-coverage` & `term-hair-blunt-fringe-crop`).<br>4. Establish qualified reviewer register & record K4 reviews.<br>5. Provide exact operational-to-canonical mappings where valid (`_RELATED_*` -> exact where justified). |
| **Module 4 (Founder B)** | `D2` Appearance Intelligence (`D2.5–D2.7`), `D3–D8` | 1. Proceed with **D2.5 (Skin, Internal/Test-Only)** and **D2.6 (Body, Internal/Test-Only)** with fail-closed `APP-08` / `POL-13` / `POL-14` boundaries.<br>2. Add small D2-local test/doc fix: explicit mixed-eligibility FFO test in `test_grooming_evaluation.py` and reconcile `saved_look_ids` in `D2_4_ACTUAL_INFORMATION_AND_KNOWLEDGE_CONSUMPTION_MATRIX.csv`.<br>3. Keep `K8–K14` gates `None` and synthetic fixtures isolated until Module 3 + governance gates clear. |
| **Joint Governance (Founders A + B)** | Shared schemas, policies, review workflow, trust/release | 1. Decide KP4 R1 (`face` linked-completion).<br>2. Decide `APP-01..08`, `POL-13..15`, `POL-18`, `POL-19` scope.<br>3. Decide narrow schema extensions (hair texture applicability, hair/beard density applicability, structured maintenance effort band — **no** mandatory cm or arbitrary minutes).<br>4. Stand up reviewer register & production `TrustAnchor` / receipt bundle governance (KE15/KE17). |

---

## 2. Required Exchange Artifacts Between Founders

1. **From Founder A (`knowledge-expansion`) to Founder B (`module4-decision-engine`):**
   - Signed/committed **KP4 R1–R5 decision record** (specifically R1 face linked-completion and R2 `hair-long-layered` identity).
   - **Reviewed Snapshot Export** (read-only JSON/manifest + `content_digest`) for the first reviewed `KE5/KE6/KE7` pilot rules (`rule-hair-fringe-brow-coverage`, `term-hair-blunt-fringe-crop`, `term-grooming-chin-strap-beard`).
   - **Operational-to-Canonical Mapping Table** distinguishing `exact_construction_equivalent` from `related` and `unmapped`.
   - **K4 Review & Source-Inspection Ledger** confirming full-source inspection (not excerpt-only) and reviewer qualification refs.
2. **From Founder B (`module4-decision-engine`) to Founder A (`knowledge-expansion`):**
   - This **D2.C1 Coordination Checkpoint** (`docs/validation/module4/d2/d2_c1/*`), documenting exact evaluator inputs, missing Module 2 fields, and minimal schema asks.
   - **KE18 Baseline-vs-Candidate Diff Spec** for the first bounded pilot (`term-hair-blunt-fringe-crop` + `rule-hair-fringe-brow-coverage`).

---

## 3. Preserved Roadmap Order (`KE5–KE13`)
`KE5` (Face) → `KE6` (Hairstyles) → `KE7` (Beard & grooming) → `KE8` (Colors & palettes) → `KE9A` (Garments) → `KE9B` (Footwear) → `KE9C` (Accessories) → `KE10` (Outfit formulas) → `KE11` (Aesthetics) → `KE12` (Occasions & lifestyle) → `KE13` (Continuing expansion).
