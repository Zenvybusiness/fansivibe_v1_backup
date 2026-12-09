# KE2 Collection Guide — Using Fansivibe_Knowledge_Master.xlsx

For founders and AI-assisted researchers. **This workbook collects candidate
knowledge; it does not publish anything.** Nothing becomes FFO knowledge until
KE4 ingestion + governance (review/publication) act on it.

## Start here

1. Open `README` sheet first. Work in `VOCAB`-constrained dropdowns; do not
   invent enum values — if a needed value is missing, note it in
   `notes_unresolved` for KE3/KE2 revision.
2. One row = one record. Headers are frozen; filters are on.

## Create vs update

- **Update**: `operation=update`, fill `existing_canonical_id` (exact FFO ID)
  and `existing_version`. Never edit an existing ID to mean a new concept.
- **Create**: `operation=create`, fill `proposed_new_identity` with a working
  label. Do **not** invent a canonical_id — KE4/governance assigns it.
- `collection_record_id` (KE2-COLL-####) is your workbook-local key for
  cross-references (`related_records`, `visual_ref_ids`, `evidence_refs`).

## Filling fields well

- **UNKNOWN** beats a guess. Blank means not-applicable/optional only.
  A required field left blank fails validation at submission.
- Every factual row needs `evidence_refs` (EV-#### from `15_Evidence`).
  Add the source **once** in `15_Evidence`; link many claims to it.
- Rules (`13_Rules`): fill all three `when_*` fields + `effect_finding`.
  Missing required inputs must produce needs-information behavior later —
  never invent inputs.
- Relationships (`14_Relationships`): subject/object must be canonical IDs,
  or `EXTERNAL:<label>` for undecided identities (e.g. modernism) — flagged
  for decision, never silently dropped.
- Visuals (`16_Visuals`): metadata only in KE2. Permissions start at
  `unknown`; `unknown` is **not** authorization for any use.
- Statuses (`collection_status` etc.) describe your workflow only. Setting
  `review_status=reviewed` in Excel does **not** publish or approve anything.

## Examples

`EXAMPLES` sheet rows are structural illustrations (marked EXAMPLE), not
collected knowledge. Copy their shape, not their content.

## Where things go next

KE3 sets source/review procedures (who reviews, essential-claim order).
KE4 ingests validated rows into FFO with deterministic transforms
(mapping register: `KE2_ffo_field_mapping.csv`). Representation gaps
(RG-01…12) need architecture decisions before their rows can ingest —
check `KE2_representation_gap_register.csv` before collecting in
face/palette/formula/scenario areas beyond linked completions.

## Common mistakes to avoid

- Inventing canonical IDs or new enum values.
- Treating a hairstyle *family* and its *variants* as separate countable
  entities without `variant_of`.
- Counting generated/saved looks as outfit formulas.
- Copying fixture/synthetic product data as production knowledge.
- Claiming suitability (skin tone, optical fit, physical size) without
  evidence — leave `UNKNOWN`.
