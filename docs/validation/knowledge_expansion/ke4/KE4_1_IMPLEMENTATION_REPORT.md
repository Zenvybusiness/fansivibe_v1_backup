# KE4.1 — Excel-to-FFO Ingestion Pipeline: Implementation Report

Status: **Implemented and focused-tested. Corpus untouched. KE4.2 not begun.**
Companions: `KE4_1_IMPORTER_USER_GUIDE.md`, `KE4_1_mapping_implementation_matrix.csv`
(144 fields), `KE4_1_pilot_structural_readiness.csv` (37), `KE4_1_REMAINING_BLOCKERS.md`.

## 1. What was built

| File | Role |
|---|---|
| `backend/app/data/ffo/excel_import.py` | Importer core: XLSX reader (stdlib zip/XML), KE2 contract check, normalization, identity resolution, transforms, planning, existing-validator reuse, dry-run report, atomic staging |
| `backend/scripts/knowledge_ingest.py` | Thin CLI wrapper (`--stage`, `--report`, `--json`; exit 0 clean / 2 holds-conflicts / 1 fatal) |
| `backend/tests/test_ffo_excel_import.py` | 26 focused tests, synthetic workbooks only |

No other production files changed. No new dependencies (stdlib only).

## 2. Reader & contract (Tasks A–B)

Allowlisted ZIP parts, expansion-ratio and size/row/col bounds, sharedStrings +
inlineStr + numeric/bool cells, sparse rows via cell refs, formula cells hard-reject,
external relationships reject. Contract check compares all 17 domain-sheet headers
against `KE2_field_dictionary.csv` (any drift = batch reject before row processing).
README/VOCAB/EXAMPLES never extracted as records; blank rows (no
`collection_record_id`) generate no proposals — verified on the real blank workbook.

## 3. Normalization & identity (Tasks C–D)

Blank→absent · `UNKNOWN`→explicit marker (never applied as value) · `N/A`→absent+flag ·
`;`-lists split with escaping · enum validation against KE2 vocabularies (slash-packed
register values tokenized) · version coerced to int. Identity: exact canonical_id/doc_id
resolution against the loaded corpus; duplicate collection IDs reject the record;
duplicate proposed identities and alias collisions conflict; approximate/related
concepts are never promoted to exact (no fuzzy resolution in importer).

## 4. Transforms implemented (Tasks E–G)

- **Terms (02,03,05,06,07,09,10)**: payload patches on deep-copied existing docs —
  garment (category/fit/silhouette/sleeve/length/material/pattern/neckline),
  footwear (subcategory/formality/material/sole_type/comfort), hair/grooming
  (name/style, construction_notes, profile keys for texture/density/volume/lengths,
  variant_of), color (name/semantic_family), occasion (dress/practical payload keys),
  aesthetic (name/variant_of). Unrelated payload fields preserved by deepcopy.
- **Rules/principles (13/12)**: `when{styling_variable,visible_zone,comparison}` +
  `effect` patches; exceptions append-unique into `non_equivalence_invariants`.
- **Relationships (14)**: subject/object/rel_type patches; EXTERNAL-prefixed objects warn.
- **Palettes (04, record_class=palette)**: grouped into `palettes{}` entries on a
  proposed update of `rule-color-palette-vocabulary` (AD-2 precedent); unresolved
  member colors hold the row.
- **Formulas (08)**: grouped into `formulas[]` entries on a proposed update of
  `rule-k11-outfit-templates` (AD-3 precedent); duplicate formula_id conflicts.
- **Evidence/Visuals/Review/Trends sheets (15,16,17,11)**: sidecar-only outcomes
  (registry/manifest-entry dicts retained in staging sidecar; no FFO doc emitted).
  Visual fields are validated structurally; manifest conversion is staged-sidecar
  only in KE4.1 (see Blockers).
- **Face (01)**: every row holds with RG-01 reason (AD-1).

## 5. Create/update planning (Tasks H–I)

Update requires `existing_canonical_id` + matching `existing_version`; missing
version → hold (no silent substitution), stale → conflict. Workbook carries no
content digest, so updates are reported `version-checked; digest-unbound` — never
claimed as digest-verified. Published/reviewed targets: proposal demoted to
`draft` + warning (never in place). Creates: synthetic identities
(`synthetic-`/`test-` prefix) may stage as draft proposals; all other creates hold
with `identity-approval-required` (no canonical IDs minted). Outcomes:
create/update/noop/hold/conflict/reject per record.

## 6. Validation reuse (Task J)

Every proposal passes existing `corpus.validate_document` before staging;
validation failure demotes create/update → hold. Pre-existing corpus conditions
(modernism/hip-hop dangling objects) are untouched and not attributed to batches;
batch-introduced dangling refs hold with reasons.

## 7. Authority boundary (Task H)

`review_status/review_outcome/lifecycle_action_requested` values produce
`authority-claiming workbook value ignored (AD-7)` warnings and never affect
eligibility, status, or confidence. All proposals are `draft`. No receipts,
no trust material, no lifecycle writes — by construction (no code path exists).

## 8. Dry-run & staging (Tasks K–M)

Default dry-run writes nothing. `--stage DIR`: batch dir keyed by workbook
SHA-256 prefix (idempotent re-stage returns `existing`), atomic tmp→rename,
rejects corpus-internal/symlink paths, refuses to stage when any record is
`reject`, writes per-record JSON + `sidecar.json` + `report.json` inside the
batch dir only. Machine-readable JSON via `--json`/`--report`; deterministic
ordering (verified by test).

## 9. Tests (Task O) — actual execution

`python -m pytest backend/tests/test_ffo_excel_import.py -q --basetemp=<temp>`
→ **26 passed** (workbook variants, contract rejects, transforms, palette/formula,
UNKNOWN semantics, synthetic create + identity hold, published demotion, duplicates,
alias collision, stale/missing version, unsupported hold, evidence warning,
authority stripping, face hold, determinism, atomic+idempotent staging, corpus
digests unchanged, reject-blocks-staging, corpus-path staging rejected).
Note: default pytest temp dir is permission-denied on this PC (pre-existing
environment quirk, K15.1); `--basetemp` under the approved temp dir was used.

## 10. Real-workbook run

`python backend/scripts/knowledge_ingest.py docs/validation/knowledge_expansion/ke2/Fansivibe_Knowledge_Master.xlsx`
→ exit 0, `summary: {}` (blank template → zero proposals), base corpus 489 docs;
digests re-verified matching after the run.

## 11. Pilot structural readiness (Task P)

Per-entry matrix in `KE4_1_pilot_structural_readiness.csv`. Honest accounting:
test-executed paths = garment update, palette transform, formula transform,
color synthetic create, face hold. Domains KE6/KE7/KE9B/KE9C/KE11/KE12 pilot
entries are **not** claimed executed. Blocked entries (face ×3) remain blocked.
No pilot content collected or imported.
