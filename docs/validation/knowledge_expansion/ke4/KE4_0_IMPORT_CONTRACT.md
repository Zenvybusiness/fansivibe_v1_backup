# KE4.0 — Importer Contract (KE4.1 build specification)

Normative for the future importer. KE4.0 implements none of this.

## 1. Inputs & workbook reading

- Input: one `.xlsx` file path (CLI arg). Workbook treated as **untrusted**.
- Reader: stdlib zipfile+XML. Accepted parts only: `[Content_Types].xml`,
  `_rels/.rels`, `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`,
  `xl/worksheets/*.xml`, `xl/sharedStrings.xml` (optional), `xl/styles.xml`
  (ignored). Any other part (macros, external links, embedded objects) = reject.
- Cell handling: inlineStr + sharedStrings + plain `<v>`; **formula cells
  (`<f>`) = hard reject for that sheet** (never evaluate, never trust cache);
  dates only in review_date → ISO-8601 UTC conversion; all other fields text.
- Resource bounds (rationale: offline founder tool, pilot-scale batches;
  bounds are safety rails, adjustable by config, not knowledge limits):
  file ≤ 25 MB, ≤ 64 sheets, ≤ 50,000 data rows total, ≤ 512 cols/sheet,
  zip expansion ratio ≤ 20× (zip-bomb guard), XML parse depth/length caps
  via streaming parser with row budget. Exceeding any bound = batch reject
  with named limit.

## 2. Contract verification (before any row processing)

Sheet set must equal the KE2 dictionary expectation (17 domain + README/VOCAB/
EXAMPLES allowed-extra); header row of each domain sheet must equal
dictionary fields in order; duplicate headers = reject; missing/renamed
sheet = reject batch. VOCAB lists read from the workbook's VOCAB sheet but
validated against `KE2_controlled_vocabularies.csv` (workbook cannot widen
vocabularies silently — divergences warn and use the CSV register).

## 3. Normalization

Trim whitespace; `UNKNOWN` (case-insensitive) → explicit-unknown marker;
blank in required field → record error; `;`-lists split with backslash-escape
for literal `;`; enum fields matched case-insensitively against VOCAB
(near-miss = error with suggestion); refs validated syntactically
(`KE2-COLL-####`, `EV-####`, `VIS-####`, canonical_id pattern).

## 4. Identity & create/update semantics

- **Update**: `existing_canonical_id` must resolve via corpus canonical index
  (`resolve_concept` exact class); `existing_version` must equal corpus
  version else `stale-version` conflict (hard hold). Published/reviewed
  targets: never modified in place — proposal stages as new draft version
  referencing prior content digest (`content_digest` compare; mismatch = hold).
- **Create**: `proposed_new_identity` is a label only. Canonical ID assignment
  happens in the governance-side promotion step (post-KE4), with collision
  check against canonical index + alias table (`baggy jeans`-class conflicts
  reject). Duplicate proposed identities in one batch = reject batch.
- Alias conflicts (proposed alias == existing canonical name/alias) = hold.
- Blind overwrite is impossible: no code path writes corpus files in KE4.1.

## 5. Transformation (by mapping class)

1 **Direct**: field → FFO JSON path verbatim (typed coercion only).
2 **Linked**: resolve refs (EV→evidence entries, endpoints→canonical IDs,
   components→terms); dangling → hold with reason (EXTERNAL-flagged objects
   warn-only per AD-8).
3 **Deterministic transform**: payload-entry builders — palette entries into
   `palettes{}` (AD-2), formula entries into `formulas[]` (AD-3), rules from
   when/effect rows (AD-5), visuals into VisualManifest entries (RG-05),
   evidence entries from registry rows (AD-6).
4 **Collection-only**: retained in staging metadata sidecar; never emitted
   into FFO documents.
5 **Insufficient**: held + reported per field; batch may stage remaining
   fields but record marked `partial — unsupported fields:` (never stuffed
   into description).
6 **Architecture approval**: held entirely pending AD decision.

## 6. Validation pipeline (reuse, never reimplement)

Staged doc set + current corpus → `corpus_schema_errors` (28 schemas) →
`validate_document` cross-checks (unique IDs, alias targets, profile refs,
relationship endpoints vs registry types) → evidence presence per claim
(2-known-unsupported-claims pattern must surface as warnings, not vanish) →
eligibility read-paths untouched (importer sets status=`draft` always;
confidence only from workbook provenance_confidence via transform, null allowed).

## 7. Authority boundary (AD-7, normative)

Workbook values `review_status`, `review_outcome`, `lifecycle_action_requested`,
and any cell claiming reviewed/approved/published/customer-eligible/
release-authorized are **stripped for eligibility purposes**, retained only
as staging annotations, and reported as `authority-claim-ignored` warnings.
Importer output status is always `draft`. No receipts, no trust material,
no lifecycle transitions, no gate changes — by construction, not by flag.

## 8. Dry run & staging

Default mode `dry-run`: full pipeline, zero writes outside the report file;
output = per-record outcomes (create/update/no-op/hold/reject) + field-level
unsupported list + digest preview of proposed corpus. `--stage DIR` writes
`DIR/<batch_id>/` containing per-record proposed JSON, sidecar metadata
(collection fields, registry refs, authority-claim warnings), validation
report, and manifest with input workbook SHA-256. Staging dir must be
outside the corpus tree (path validated; workbook cannot influence it).
Staged = non-customer-eligible by construction (draft + no published twins).

## 9. Result contract (per record, JSON + human report)

`batch_id, workbook_sha256, workbook_version(KE2 register rev), sheet, row,
collection_record_id, operation, canonical_id_or_proposed, outcome
(create|update|noop|hold|reject), mapping_outcome, validation_errors[],
warnings[], unsupported_fields[], conflicts[], evidence_status,
staging_path`. Batch summary counts must reconcile: totals in = outcomes out.

## 10. Failure handling

Malformed zip/XML → batch reject (no partial reads). Missing sheet/header
drift → batch reject pre-rows. Duplicate collection IDs / duplicate headers →
batch reject. Row-level errors → record hold/reject, batch continues to
report stage but **stages nothing** if any reject exists (atomicity:
stage-all-or-nothing per batch). Interrupted (kill) staging writes via temp
dir + atomic rename; partial batch dirs are invalid by manifest absence.
