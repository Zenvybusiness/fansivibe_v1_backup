# KE4.0 — KE4.1 Implementation Sequence and KE4.2 Verification Plan

No code in KE4.0. KE4.1 builds the importer; KE4.2 verifies. Both require AD
decisions (KE4_0_REPRESENTATION_DECISIONS.md) recorded before the steps that
depend on them.

## KE4.1 implementation sequence (smallest safe order)

1. **Reader** (stdlib zip/XML): sharedStrings + inlineStr, formula rejection,
   resource bounds. Fixture: the KE2 workbook itself + an Excel-resaved copy.
2. **Contract checker**: sheet/header/VOCAB verification vs KE2 registers.
   Fixture: renamed-sheet and drifted-header workbooks (must reject).
3. **Normalization + extraction**: UNKNOWN/list/enum handling, record keying.
4. **Identity resolution**: wrap `corpus.resolve_concept` + canonical index;
   duplicate/alias collision detection. No ID minting.
5. **Transforms class 1–2** (direct + linked): term/rule/relationship JSON
   builders → staged docs validated by `corpus_schema_errors`.
6. **Dry-run reporter**: result schema (§9 of Import Contract), digest preview,
   zero-write guarantee test.
7. **Transforms class 3**: palette/formula payload entries, evidence entries,
   VisualManifest entries (reuse `visual_references` models for validation).
8. **Create/update planning**: version/digest guards, published-record rule
   (draft-proposal-only), conflict taxonomy.
9. **Staging writer**: atomic batch dirs outside corpus, sidecar metadata,
   authority-claim stripping (AD-7).
10. **Pilot dry-run** (no pilot content imported): run the 26 update-path
    pilot *structures* as synthetic fixtures; RG-blocked 11 must hold with
    named blockers. Gate: KE4.2 suite green.

Explicit non-goals for KE4.1: no API, no UI, no dependency additions,
no schema changes, no corpus writes, no trust/publication paths.

## KE4.2 acceptance tests (synthetic fixtures only)

| # | Test | Pass condition |
|---|---|---|
| T1 | Valid KE2 workbook loads | 17 domain sheets, headers match dictionary |
| T2 | Malformed/renamed/extra-part workbook | batch reject, named reason, zero writes |
| T3 | Direct mapping round-trip | staged JSON validates; fields verbatim |
| T4 | Linked mapping | dangling endpoint → hold; EXTERNAL-flagged → warn |
| T5 | Palette transform | entry lands in palettes{} with member refs resolved |
| T6 | Formula transform | entry lands in formulas[]; roles validate vs outfit schema terms |
| T7 | Unknown/N-A semantics | UNKNOWN preserved; blank-required errors; blank-optional passes |
| T8 | Create draft | staged draft only; proposed identity not minted as canonical |
| T9 | Update draft proposal | version+digest match required; unrelated fields preserved |
| T10 | Published-record update | stages as new draft proposal; published doc byte-identical after |
| T11 | Duplicate canonical / alias | hard conflict, batch staged=none |
| T12 | Stale version | hold with expected/actual versions |
| T13 | Evidence linking | EV refs resolve; 2 known unsupported-claim pattern warns |
| T14 | Unsupported field reporting | class-5/6 fields listed, never in description stuffing |
| T15 | Authority rejection | reviewed/published/eligible workbook values → stripped + warning; output status=draft |
| T16 | Idempotent re-import | second dry-run = all no-op |
| T17 | Atomic staging | injected mid-batch failure → no valid batch dir |
| T18 | Dry-run purity | corpus tree hash unchanged after dry-run |
| T19 | Digest stability | production digests unchanged post-stage (staging ≠ corpus) |
| T20 | Isolated load | staged set loads via `load_documents` in test context (staging path variant) |
| T21 | Evaluator compatibility | staged garment/outfit docs resolvable by `*_access` functions |
| T22 | Gate dormancy | all 7 gates still None; no activation flags touched |

Verification reporting maps: T1–T9,T13–T15 → KE14 ingestion quality;
T10–T12,T15 → KE17 governance integrity; T18–T22 → KE18 decision-usefulness
precondition (no customer effect). No PostgreSQL/browser claims in KE4.2.
