# KP0 — Initial Knowledge Pilot Preparation Report

Status: **Pilot preparation complete. No research executed, no knowledge
collected, corpus untouched.** Companion files in this directory:
`KP0_pilot_37_execution_register.csv`, `KP0_pilot_field_readiness_matrix.csv`,
`KP0_FIRST_BATCH_RESEARCH_ASSIGNMENTS.md`, `KP0_FIRST_BATCH_RESEARCH_PROMPTS.md`,
`KP0_FOUNDER_COLLECTION_GUIDE.md`, `KP0_PILOT_EVALUATION_PLAN.md`,
`KP0_REMAINING_DECISIONS.md`, `KP0_pilot_workbook.xlsx`,
`KP0_base_binding_manifest.json`.

## 1. Baseline preserved

37 pilot entries unchanged (3 face, 5 hair, 3 beard, 5 color/palette,
5 garment, 3 footwear, 3 accessory, 5 outfit formulas, 2 aesthetics,
3 occasions). KE4.2 baseline: 42→now **45 importer tests** (+3 KP0 domain
tests), digests unchanged, 489 docs.

## 2. Task B — remaining synthetic domain verification [executed]

One synthetic dry-run batch per previously-untested domain, values asserted
in staged proposals (new tests, all passing):

- **KE7 Beard**: `grooming-anchor-beard` update — `construction` →
  `payload.construction_notes` asserted; `profile.family=goatee` preserved.
  Density/length remain sidecar-only (closed profile schema, RG-06).
- **KE9C Accessory**: `leather-belt` update — `formality` + `material`
  asserted; `subcategory` preserved.
- **KE11 Aesthetic**: `classic` update — `substyle_of` → `payload.variant_of`
  asserted. Characteristic-* fields remain held (RG-06).

Suite total: **45 passed**. KE7/KE9C/KE11 move Wave 2 → supported-tested paths
(single-row evidence per domain — not whole-domain certification).

## 3. Waves (Task F)

- **Wave 1 (24)**: KE6 hairstyles ×4 existing, KE8 colors ×3 existing + palette
  structure, KE9A ×5, KE9B ×3, KE10 formulas ×5 (identity-naming pending, see §5),
  KE12 ×3 — paths test-executed in KE4.2/KP0.
- **Wave 2 (8)**: KE7 ×3, KE9C ×3, KE11 ×2 — synthetic-verified KP0.
- **Wave 3 (5)**: KE5 face ×3 (RG-01), TO-CREATE hair, TO-CREATE color.

Palette/formula pilot rows currently **hold at import on identity naming**
(`TBD-…` placeholders are non-synthetic) — representation is solved
(payload entries), naming approval is the only gate. Recorded honestly in
the execution register; counts: dry-run of assignment workbook = **26 update, 11 hold**.

## 4. Face entries (Task D)

PILOT-01/02/03 (`grooming-anchor-beard`, `hair-caesar`, `grooming-balbo-beard`
completions): each **can** be collected as linked completion on the existing
KE6/KE7 record (construction/profile/rule inputs) without changing meaning —
that is exactly how the register frames them. What cannot be represented:
standalone face-characteristic entities/principles (RG-01). Collection of the
linked completions is useful and Wave-3-gated only on the *entity* question;
AD-1 decision recorded in `KP0_REMAINING_DECISIONS.md`. Personal observations
stay Module 2; application of appearance to persons stays Module 4.

## 5. Identity decision cards (Task E) — summary

Full cards in `KP0_REMAINING_DECISIONS.md`. PILOT-08 (longer hairstyle,
identity TBD): no existing longer-style canonical found among 22 hair terms
(short/crop-dominated `catalog_batch` values) — new identity needed; schema
needs style+profile{family,construction_class,construction,variation_axes,
claim_references} — workbook hair fields cover most, construction zones
(top/side/back/fringe) remain RG-06 holds. PILOT-16 (color variant TBD):
18 color terms exist; variant must not collide with aliases
(`index.aliases` check at import); color schema requires only `name` →
create path is schema-complete once identity approved. Garment subcategory
gap affects **creates generally**, not these two update-heavy entries.

## 6. Prepared artifacts (Tasks G–J)

- `KP0_pilot_workbook.xlsx`: assignment copy — administrative fields only
  (KP0- IDs, operations, existing IDs/versions for updates, TBD placeholders
  for creates). **Contains zero collected fashion facts and zero evidence.**
  Original blank master untouched.
- `KP0_base_binding_manifest.json`: binding for the current 489-doc snapshot
  (digest `e6319031…`). Not refreshed at import; stale batches hold.
- First batch (8 records) + per-record prompts: companion docs.
- Dry-run evidence: 26 update / 11 hold on the assignment workbook.

## 7. Evaluation baseline (Task M)

Per first-batch entry: existing evaluator consumption (K7 internal profiles,
K8 grooming, K9 color, K10 garment, K11 outfit composition, K13 occasion)
recorded in `KP0_PILOT_EVALUATION_PLAN.md` with the exact field that could
change a finding and the gate that staged≠customer-eligible. No scoring invented.

## 8. Verification

Importer suite 45 passed; digests match baseline after all runs; backend diff =
importer module/CLI/tests only; `git diff --check` clean; corpus untouched.
KP1 (actual collection) not started.
