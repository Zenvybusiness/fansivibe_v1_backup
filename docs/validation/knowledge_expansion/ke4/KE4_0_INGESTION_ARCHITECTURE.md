# KE4.0 — Ingestion Architecture and Existing Infrastructure Reconciliation

Status: **Architecture investigation complete. No importer implemented, no
schemas or corpus records modified.** Companions: `KE4_0_REPRESENTATION_DECISIONS.md`,
`KE4_0_IMPORT_CONTRACT.md`, `KE4_0_IMPLEMENTATION_AND_TEST_PLAN.md`, 3 CSV registers.

## 1. Existing infrastructure inventory (Task A) [inspected]

| Capability | Actual path | Reuse for KE4 |
|---|---|---|
| Corpus load + validation | `backend/app/data/ffo/corpus.py` (`load_documents`, `validate_document`, `build_index`, `_validate_profile_references`) | **Reuse as-is** — importer validates staged JSON through the same path |
| Schema validation | `backend/app/data/ffo/validation.py` (`corpus_schema_errors`, trend validators) + 28 schemas | **Reuse** — no second validator |
| Canonical resolution | `corpus.py: resolve_concept, concept_relationship, customer_canonical_index, lookup_historical_term` | **Reuse** for identity resolution/collision checks |
| Digest/versioning | `corpus.py: content_digest, corpus_versions`; `qualitative_rule_digest` | **Reuse** for optimistic-concurrency + change preview |
| Eligibility/lifecycle | `corpus.py: is_published, is_customer_evidence, is_rankable, has_numeric_confidence, stale_claim_review_ids`; `eligibility.py` (fixture simulation only — explicitly **not** production authority) | Reuse read paths; importer never writes eligibility |
| Evidence content | `corpus.py: evidence_content` | Reuse for evidence-entry shaping |
| Approval receipts | `backend/app/data/ffo/approval_receipts.py` + `application/knowledge_gates.py` (K15.3) | Governance-side only; importer produces **no** receipts |
| Visual manifest | `visual_references.py` (VisualManifest/PhotoSource/Provenance models), `visual_assets.py` (import/optimize), `visual_inspect.py` (CLI) | **Reuse** — VIS rows transform into manifest entries |
| Domain access (subject coverage, claim/evidence refs) | `*_access.py` ×8 (`reusable_outfit_formulas`, `resolve_*_concept`, `claim_refs`…) | Reuse for post-import compatibility checks |
| Tests/fixtures pattern | `tests/test_ffo_corpus.py`, `test_corpus_digest.py`, `test_ffo_catalog_validation.py`, `test_ffo_eligible_fixture.py`, … | KE4.2 tests follow these patterns |

**Absent (confirmed by inventory):** no knowledge importer, no JSON authoring
utility, no staging area, no alias-reconciliation tool, no publication CLI.
`backend/scripts/` contains only a fixture server + 2 verify scripts.
KE4 therefore adds **one** offline CLI (below) that delegates all validation,
resolution and digest logic to the modules above.

## 2. Workbook contract verification (Task B) [executed]

All 17 domain sheets in `Fansivibe_Knowledge_Master.xlsx` **MATCH** the KE2
field dictionary exactly (shared 19 + domain fields = headers; 23–34 cols/sheet);
VOCAB carries 16 lists; every domain sheet has ≥6 data validations;
README/EXAMPLES are supporting sheets. Multi-valued fields are `;`-separated
in single cells (aliases, evidence_refs, related_records, member lists) —
KE4 parser must define splitting/escaping (Import Contract §3). Complex
structures (rule when/effect, formula roles, palette members) are flat rows
in KE2 by design; KE4 transforms them into nested payload objects — **no
child sheets needed** because payload entry shapes already exist in corpus
(`formulas[]`, `palettes{}`, `when{}`). Workbook must not be modified in KE4.0;
any header drift is a hard ingestion error (contract check, §4 step 2).

## 3. Revised mapping assessment (Task C)

144 fields reclassified against actual schemas (`KE4_0_field_mapping_resolution.csv`):
**43 Direct import · 15 Linked-record · 49 Deterministic transformation ·
22 Collection-only · 12 Insufficient · 3 Architecture-approval** (class 7
"explicitly deferred" unused — every field earned a nearer disposition;
deferred *runtime* integration is tracked in RG rows). Headline upgrades from
KE2: garment neckline/sleeve/length/fit/silhouette/material/pattern, footwear
sole_type/comfort/formality/material, hair texture/volume/length/styling,
color semantic_family are schema-direct; visuals map to the existing
VisualManifest model; palettes/formulas map to existing rule-payload entries.
Remaining insufficient (12): waist_rise, garment volume, hair top/side/back zones,
fringe, growth_direction, styling_effort/products/barber_instructions,
practical_care, aesthetic characteristic_* (3). Unsupported data is **held
and reported**, never forced into description fields, never discarded silently.

## 4. Proposed ingestion architecture (Task M) — smallest safe design

```
XLSX (untrusted)
  → [1] ZIP/XML reader (stdlib; §6)  → rows per sheet
  → [2] Contract verification (sheet names, headers == dictionary, VOCAB ranges)
  → [3] Record extraction (collection_record_id keyed; duplicate-ID reject)
  → [4] Normalization (trim, UNKNOWN/blank semantics, ;-list splitting, type coercion)
  → [5] Identity resolution (corpus.resolve_concept + canonical index; collisions reject)
  → [6] Linked-record resolution (evidence EV-, relationship endpoints, component refs)
  → [7] Deterministic transforms (mapping classes 1–3 → FFO JSON docs / payload entries / manifest entries)
  → [8] Schema validation (validation.corpus_schema_errors over staged set + corpus)
  → [9] Cross-record validation (relationship targets, claim evidence presence, alias collisions)
  → [10] Evidence validation (locators resolve or flagged unverified; no fetching in importer)
  → [11] Create/update planning (version guard, digest compare, published-record rule §5)
  → [12] DRY-RUN report (default; authoritative corpus untouched)
  → [13] Explicit --stage mode → staging dir (outside corpus) with per-record JSON + report
  (governance acts later; KE4 never publishes)
```

One offline CLI module (proposed `backend/app/data/ffo/ingestion/` or
`backend/scripts/knowledge_ingest.py` — KE4.1 decision), no API, no uploads.

## 5. Create/update & staging principles (Tasks O–P summary; contract in companion doc)

Create = draft-only staged proposal; canonical ID assigned by governance-side
step, never from workbook text. Update = proposal against
`existing_canonical_id + existing_version + source digest`; **published/
reviewed records are never modified in place** — updates stage as new draft
versions referencing the old digest. Dry-run is the default and is
structurally incapable of writing to the corpus (staging dir is the only
write target, and only under explicit `--stage`). Partial-batch failure =
whole batch held (atomic staging per batch directory).

## 6. Workbook reader strategy (Task N)

No new dependency proposed. Reader = stdlib `zipfile` + XML over the XLSX
package, handling: sharedStrings **and** inlineStr (KE2 template uses
inlineStr; Excel-saved copies will use sharedStrings — both required),
`<v>` values, `<is>` inline text, blank/missing cells, numeric/date serials
(dates only in review_date → ISO conversion), style-less typing (all KE2
fields are text/enum/list — no numeric semantics to recover), **formula
cells rejected** (presence of `<f>` = hard error; cached values must not be
trusted), external links/macros = reject package parts beyond the expected
set. CSV export path retained as debugging fallback only. A future
openpyxl adoption would be a separate justified dependency proposal — not
needed for the KE2 field types.

## 7. Safety/failure design (Tasks Q–R summary)

Workbook = untrusted input: bounded parts/size/row counts (documented
rationale in Import Contract), path-traversal-proof staging (workbook never
supplies output paths), duplicate headers/IDs = batch reject, dangling
refs = record hold with reason, authority-claiming status values stripped
+ warned (AD-7). Every record yields a structured result row
(batch id, workbook digest, sheet/row, operation, validation/mapping
outcome, warnings/errors, staging outcome) in JSON + human-readable report.
Unsupported ≠ imported; structurally valid ≠ approved.

## 8. Pilot reassessment headline (Task S)

26 update-path entries supported; palette (1) and formulas (5) now
transform-supported via existing payload precedents; face ×3 blocked for
entity ingestion (linked completions only); 2 TO-CREATE pending identity
decisions. Full matrix: `KE4_0_pilot_readiness_matrix.csv`. Nothing collected.
