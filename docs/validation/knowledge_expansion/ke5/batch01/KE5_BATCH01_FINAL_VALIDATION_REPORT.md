# KE5.2 Batch 01 Final Validation Report

Status: **draft proposals staged in isolation; no publication, review, customer eligibility, or decision improvement claimed.**

## 1. Inputs and binding

| Item | Value |
|---|---|
| Batch ID | `8d4e8a5473d097de` |
| Original workbook | `KE5_BATCH01_KNOWLEDGE_COLLECTION.xlsx` |
| Original workbook SHA-256 | `7677913b8e9ebbf6a2f48876f74d8d903d0f0349ded8bba217b8f19ca49c62c7` (unchanged) |
| Supported subset workbook | `KE5_BATCH01_SUPPORTED_SUBSET_V1.xlsx` |
| Subset workbook SHA-256 | `8d4e8a5473d097de8bd8f20abc79be2f50983d7d02dd3793377b04ed5cb24c78` |
| Claims input | `KE5_BATCH01_CLAIMS_INPUT_SUPPORTED_SUBSET_V1.csv` |
| Claims input SHA-256 | `76117f2c0e2933477284efc76679877c02b0bee614d277481b0a7fe5734e5f52` |
| Base manifest | `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30` |
| Authoritative corpus full digest | `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98` |
| Published digest | `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083` |
| Staging path | `staging/8d4e8a5473d097de/` |
| Staging tree SHA-256 | `49888bb4f5fe254af3e3ad879874b6a30a8389c05cb5e95ad6c327e93364f21b` |

## 2. Validation result

- Original workbook: valid XLSX, 20 sheets, no macros, external links, formulas, XML parse errors, or replacement characters. 11 rule rows, 1 anchor row, 14 evidence rows; every evidence ID resolves.
- Supported subset: 11 rule rows, 14 evidence rows, `03_Beard_Grooming` header only (anchor excluded), no unsupported fields populated.
- Base binding verified against the current 489-document corpus; no drift.
- Dry run: exit 0; `{'update': 11, 'noop': 14}`; contract errors `[]`; snapshot errors `{}`; 11/11 claims attached; 0 holds, conflicts, or rejects.
- Staging: `staged`, batch `8d4e8a5473d097de`; 11 unique rule records, all `draft` version 1; 11 new provisional claims; 14 evidence sidecar rows; 25 sidecar rows total (`13_Rules` 11 + `15_Evidence` 14).
- Idempotency: exact rerun returned `status: existing`, previous summary `{'update': 11, 'noop': 14}`, and left the staging report and tree unchanged.
- Authoritative corpus remains 489 documents / 66 published / 9 reviewed / 414 draft / 431 claims; no authoritative write.
- Existing staged batches, including anchor batch `ca001a24e54c78b3`, remain untouched.

## 3. Staged scope

| Group | Rules staged | New claims |
|---|---|---:|
| Hair / fringe / part | `rule-hair-part-placement`, `rule-hair-crown-side-volume`, `rule-hair-face-framing-layer-endpoint`, `rule-hair-fringe-brow-coverage` | 4 |
| Grooming | `rule-general-grooming-brows`, `rule-beard-edge-boundaries`, `rule-beard-volume-placement` | 3 |
| Eyewear | `rule-eyewear-rim-geometry`, `rule-eyewear-rim-prominence`, `rule-eyewear-visible-bridge-lines`, `rule-eyewear-dispensing-fit` | 4 |
| **Total** | **11** | **11** |

All 11 staged rules have an actual `effect` change; 3 also have a `when` change (`rule-general-grooming-brows`, `rule-hair-fringe-brow-coverage`, `rule-hair-part-placement`). There are no claim-only rule updates in this batch.

## 4. Claim and evidence quality

- New claims: 11; **9 supported**, **2 limited**.
- Limited claims: `draft-b1-brow-visibility-context` and `draft-b1-dispensing-fit-checks`.
- Evidence: 22 references, all external, all with locators; 11 unique source URLs.
- `EV-9102`, `EV-9103`, and `EV-9107` remain context-only; no essential staged claim depends on them.
- The two limited claims retain their existing evidence-register basis. The temporary source PDFs were cleaned, so no source re-fetch was performed in this pass; claims were not promoted.
- Review pairing check: **0/11** staged claims currently have both `statement == payload.effect` and `conditions == payload.when`, which `corpus.qualitative_rule_reviewed` requires. This does not block draft staging, but it is a prerequisite for any future review and must be reconciled then.

## 5. Anchor reconciliation outcome

- Anchor `term-grooming-anchor-beard` is **not staged** in this batch.
- K5-D3 approval is absent; creating a separate anchor proposal would violate the approved boundary.
- Old proposal in `pilot/kp2_batch03/staging/ca001a24e54c78b3` is preserved byte-for-byte (SHA-256 `d8c9a78a374e2e63d970b75d56270a5addb70bce646a5ef4f70458236731f4e9`).
- Staged anchor profile equals the authoritative profile exactly; old staged proposal is the only active anchor proposal. Do not load competing anchor versions in one snapshot.
- `B3-C7` remains held per `KP2_BATCH03_CLAIM_RESOLUTION_MATRIX.csv`; no suitability content was added.

## 6. Lifecycle and consumption outcome

See `KE5_BATCH01_CONSUMPTION_VERIFICATION.md` and `KE5_BATCH01_LIFECYCLE_AND_CONSUMPTION_RESULTS.json`.

- View A: authoritative 489 / 66 published / 9 reviewed / 414 draft / 431 claims; digest unchanged.
- View B: in-memory replacement with 11 staged drafts; 489 documents, no duplicates, all valid, 66 published / 9 reviewed / 414 draft / 442 claims; no lifecycle demotions because all targets were already draft.
- View C: customer-canonical projection identical between A and B; all 11 staged rules are non-customer-eligible and non-rankable.
- Retrieval: all 11 rules are retrievable through `corpus.evidence_content`; production reasoning remains published-only and therefore excludes drafts.
- Consumption: **R1 = 0, R2 = 0, R3 = 0, R4 = 11, R5 = 0**. No evaluator code references these rule IDs; no decision output or finding change is claimed.

## 7. Deliverables

- `KE5_BATCH01_FINAL_VALIDATION_REPORT.md` (this file)
- `KE5_BATCH01_STAGING_REGISTER.csv` (11 staged records with digests and classifications)
- `KE5_BATCH01_CONSUMPTION_VERIFICATION.md`
- `KE5_BATCH01_MODULE4_HANDOFF.md`
- `KE5_BATCH01_LIFECYCLE_AND_CONSUMPTION_RESULTS.json`
- `KE5_UPDATED_COLLECTION_PROGRESS.csv`
- `KE5_NEXT_BATCH_ASSIGNMENTS.md`

## 8. Final disposition

Batch 01 draft staging is valid and isolated. It is ready for review planning and Module 4 coordination, not for publication or customer use.

Remaining blockers: K5-D1 formal approval record, K5-D3 anchor reconciliation, professional reviewer capacity (K5-D7), visual rights (K5-D8), suitability ownership (K5-D9), skin boundary (K5-D10), and identity governance (K5-D12). No next research batch was executed.
