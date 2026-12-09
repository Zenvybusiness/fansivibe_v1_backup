# KP6 Founder A Handoff — Module 3 Fashion Knowledge Expansion

Standalone handoff for a new conversation. Read this + the referenced files; do not
re-investigate KE0–KP6.

## Where things stand

Technical foundation verified (K1–K15); collection infrastructure KE0–KE4; representative
pilot KP0–KP6: 37/37 assignments accounted, 28 staged drafts, 6 identity-blocked,
2 decision principles, 1 overlap deferred. Corpus 489 docs (`backend/app/data/ffo/knowledge/`),
digests `88bbc3ea…8083` / `6836d8e7…9b98`. All guidance gates dormant.

## Key paths

- Corpus + loader: `backend/app/data/ffo/corpus.py`, `validation.py`, schemas in `backend/app/data/ffo/schemas/`.
- Domain access: `backend/app/data/ffo/*_access.py`; evaluators `backend/app/application/*_intelligence.py`.
- Collection standard: `docs/validation/knowledge_expansion/ke2/` (workbook + dictionary).
- Methodology: `docs/validation/knowledge_expansion/ke3/`.
- Importer: `backend/app/data/ffo/excel_import.py`, CLI `backend/scripts/knowledge_ingest.py`,
  tests `backend/tests/test_ffo_excel_import.py`, isolation `test_kp31_lifecycle_isolation.py`.
- Pilot artifacts: `docs/validation/knowledge_expansion/pilot/` (kp0…kp6).

## Packages and targets (provisional, not mandatory document counts)

KE5 face (coverage-based) · KE6 hair 100 · KE7 beard/grooming 40 · KE8 colors/palettes 100
· KE9A garments 150 · KE9B footwear 40 · KE9C accessories 50 · KE10 formulas 150 ·
KE11 aesthetics 25 · KE12 occasion 60 · KE13 trends continuous. Counts are gross coverage
objectives; reconcile against existing inventory (`ke0/` CSVs) before planning.

## Per-package essentials

For each KE5–KE13: foundation exists in `*_access.py` + evaluator + schema; gaps in
`ke1/KE1_gap_register.csv`; pilot blockers in `kp6/KP6_REMAINING_BLOCKERS_AND_OWNERSHIP.csv`;
attributes in `ke2/KE2_field_dictionary.csv`; evidence rules `ke3/KE3_claim_evidence_requirements.csv`;
review `ke3/KE3_review_workflow.csv`; visuals `ke3/KE3_visual_collection_standard.md`;
importer readiness `ke4/KE4_0_field_mapping_resolution.csv`.

## Batch workflow (verified)

1. Assign 5–10 records from the execution register.
2. Research with `ke3/KE3_AI_RESEARCH_PROMPT_LIBRARY.md`; register sources once (EV IDs).
3. Fill workbook; UNKNOWN over guessing.
4. Dry run: `python backend/scripts/knowledge_ingest.py <wb.xlsx> --base-manifest docs/validation/knowledge_expansion/pilot/KP0_base_binding_manifest.json --claims-csv <claims.csv>`
5. Fix holds; stage with `--stage <dir outside corpus>`; validate isolated snapshot.
6. Professional review (register absent) then governance before anything corpus-ward.

## First execution package after branching

**KE5–KE7 appearance foundation, starting with KE5 face representation (AD-1)**: approve
linked-completion route, reconcile PILOT-01 anchor overlap, then KE6 hair batch
(hair-brush-cut, hair-blunt-fringe-crop, hair-butch-cut as update-path completions plus
long-layered identity decision). Then KE7 beard batch (anchor, chevron, chin strap).
Acceptance: batch passes dry run, stages in isolation, snapshot validates, claims
traceable, no authoritative change.

## Boundaries

Do not mint identities without governance; do not modify evaluators; do not stage inside
the corpus; keep review statuses as workflow only; no production trust/publication.
