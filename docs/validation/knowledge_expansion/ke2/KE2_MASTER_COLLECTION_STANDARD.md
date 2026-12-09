# KE2 — Master Excel Knowledge Collection Standard

Status: **Standard complete. Workbook generated and Excel-verified. No pilot
collection, no ingestion, no schema changes made.** Companion files:
`KE2_field_dictionary.csv` (144 fields), `KE2_ffo_field_mapping.csv`,
`KE2_controlled_vocabularies.csv`, `KE2_representation_gap_register.csv` (RG-01…12),
`KE2_pilot_compatibility_matrix.csv` (37), `KE2_COLLECTION_GUIDE.md`,
`Fansivibe_Knowledge_Master.xlsx`.

## 1. Evidence-count reconciliation (KE1 §4 discrepancy) [verified this session]

Total corpus evidence entries = **1,048 = 610 local + 438 external** (exact).
KE0/KE1's "1,038" was the **rules-only subtotal**: 10 entries sit on
relationship-document claims (rule 1,038 + relationship 10 + term 0 = 1,048).
429/431 claims carry evidence; 2 carry none. All 438 external entries lack
`doc_id` (locator-based). Counts preserved: 222 terms, 194 rules,
62 relationships, 28 schemas, 431 claims, 0 reviewed claims. Corpus untouched.

## 2. Workbook architecture

`Fansivibe_Knowledge_Master.xlsx` — 20 sheets: `README` (instructions),
`VOCAB` (16 dropdown lists), `01_Face` … `11_Trends`, `12_Principles`,
`13_Rules`, `14_Relationships`, `15_Evidence`, `16_Visuals`, `17_Review`,
`EXAMPLES` (structural only, clearly labeled). Every domain sheet: frozen
header row, AutoFilter, VOCAB-driven dropdowns on enum columns, shared
collection fields (19) + domain fields. Verified: all XML parts parse;
MS Excel opens the file (20 sheets, headers/validations intact). Generated
with stdlib ZIP/XML (no openpyxl/xlsxwriter on this PC; nothing installed).

Decisions applied: X1 face = linked concepts, personal data stays Module 2;
X2 climate → KE12 `climate_condition` record class; X3 beard styles vs
grooming activities split (30+10 provisional); X4 colors (60) vs palettes (40)
split; X5 formula = reusable pattern (components + conditions + adaptations),
150 provisional; X6 occasion vs scenario split, 60 scenarios provisional;
X7 visual permissions separated (internal/commercial/publication/training),
unknown ≠ authorized, DEC-035 preserved; X8 modernism/hip-hop: relationship
objects flagged EXTERNAL-pending, nothing deleted/modified.

## 3. Collection fields

Shared (19, `F-S01…` in dictionary): collection_record_id (KE2-local,
never canonical), operation, existing_canonical_id,
proposed_new_identity (canonical ID assigned only by KE4/governance),
record_type, domain, display_name, description, family, variant_of, aliases,
existing_version, evidence_refs, related_records, collection_status,
validation_status, review_status, visual_ref_ids, notes_unresolved.
Domain fields per sheet: dictionary rows `F-<sheet>-NN` (144 total).
264 schema attributes were **deduplicated into shared/linked fields**, not
264 columns; repeated schema paths map to one workbook field each.

## 4. Field-to-FFO mapping results

144 mappings: **42 Directly supported**, 16 Supported through linked records,
19 Requires deterministic transformation (partial payload paths),
**60 Existing representation insufficient**, 7 Collection-only metadata.
Direct paths use observed payload shapes (`payload.when.*`, `payload.effect`,
`payload.construction_notes`, `provenance.*`, `claims[].evidence`).
Full register: `KE2_ffo_field_mapping.csv` (sheet, field, type, schema, JSON
path, target type, transformation, validation, consumer, status).

## 5. Controlled vocabularies & validation

`KE2_controlled_vocabularies.csv` + workbook `VOCAB` sheet (16 lists).
Existing values copied from contracts (DOC_TYPES, STATUSES, SOURCE_TYPES,
observed rel_types); KE2-new values marked; unresolved vocabularies flagged
(effort scale, review outcomes, claim_role, full SOURCE_TYPES enum verbatim
at KE4). Unknown semantics: `UNKNOWN` for genuinely unknown required info;
blank only optional/N-A; permissions default `unknown`. Required-field rules
and ref-existence checks are in the dictionary's validation column.

## 6. Evidence, visual, review structures

- **15_Evidence**: registry EV-#### (title/author/type/publication/locator/
  section/linked claims/relationship/limitations/role). Many claims → one
  source ID. Evidence presence ≠ validity ≠ review ≠ approval ≠ release.
  Excel cells create **no** approvals/receipts.
- **16_Visuals**: VIS-#### with separate internal/commercial/publication/
  training permissions (X7), view/angle, creator, photographic-vs-synthetic,
  review status. Metadata only in KE2 — no images collected.
- **17_Review**: REV-#### workflow (target, claim, reviewer, date, outcome,
  requested lifecycle action). Statuses confer **no** eligibility; publication
  authority stays with existing governance (K15.3 receipts separate).

## 7. Representation gaps (RG register)

12 gaps: RG-01 face entity absent · RG-02 palette entity absent ·
RG-03 outfit-formula record type absent · RG-04 occasion-scenario record type
absent · RG-05 visual metadata path absent · RG-06 domain attribute detail
(construction zones, sole/heel, neckline…) no dedicated payload paths ·
RG-07 beard/activity kind split absent · RG-08 principle doc_type absent ·
RG-09 evidence registry fields absent · RG-10 review metadata absent ·
RG-11 modernism/hip-hop external-vs-create undecided (X8) ·
RG-12 climate mapping (resolved by X2, schema-supported). Each gap:
affected sheets + mapping status in `KE2_representation_gap_register.csv`.
**No production schema was created or changed for any of these.**

## 8. Pilot-37 compatibility

`KE2_pilot_compatibility_matrix.csv`: 26 existing records = Directly supported
(update path); 3 face = RG-01 insufficient (linked completion); 5 outfit
formulas = RG-03 insufficient; 1 palette = RG-02 insufficient; 2 TO-CREATE
identities = architecture decision (canonical assignment deferred to
KE4/governance). All 37 KE1 pilot entries are representable as workbook rows;
11 of them additionally require the RG decisions before FFO ingestion.
Nothing collected or imported.

## 9. Safety

Corpus digests re-verified (published `88bbc3ea…8083`, full `6836d8e7…9b98`);
`git diff --check` clean; backend diff empty; all production gates/factories/
demand/history baselines preserved; K15.4R deferrals untouched. Workbook and
CSVs are collection artifacts, kept outside the authoritative corpus (§13 of
guide: KE4 ingestion is the only path corpus-ward, with governance).

## 10. KE3 handoff

KE3 (source & review strategy) receives: evidence registry design (§6),
review workflow (17_Review + RG-10), vocabulary gaps (effort/review_outcome/
claim_role/SOURCE_TYPES verbatim list), visual rights policy inputs (X7),
and the 2 evidence-less claims + 194-target registry problem from KE1.
KE3 must not treat workbook statuses as approvals.
