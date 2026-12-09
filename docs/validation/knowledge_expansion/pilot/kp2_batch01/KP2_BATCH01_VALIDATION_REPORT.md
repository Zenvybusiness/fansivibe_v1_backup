# KP2.1 Batch 01 Validation Report

Status: **Validated and staged (isolated). No corpus modification, no publication,
no professional review.** Staged batch `932a938a4d95f755` under `staging/`
(this directory) with per-record JSON, sidecar and report. Original KP1.1
workbook preserved; corrected workbook `KP2_BATCH01_KNOWLEDGE_COLLECTION_V2.xlsx`
created separately.

## 1. Research quality verification (Task A) → 3 corrections

| Record | Issue found | Corrected statement |
|---|---|---|
| B1 | Rivets/five-pocket describe *traditional* jeans, not every dark-denim variant | "traditional jeans construction; variants vary" — override statement B1-C1 qualified |
| B2 | Length boundary is subtype-dependent | "Typically waist-to-hip … (varies by subtype)" |
| B3 | Guard chart is manufacturer-specific and source not fully verifiable | length UNKNOWN in payload; B3-C1 held (source quality) |
| B4 | Warm-neutral is shade-dependent | "at the standard shade (variants range warm to cool)" |
| B7 | No fabricated change: existing payload only corroborated | payload unchanged (verified diff: no payload change) |
| B8 | Heel is common, not universal | "(variants exist)" qualifiers |

## 2. Source verification (Task B)

Full-fetch re-attempts in KP2.1: Wahl → **HTTP 403**; SATRA → **member-gated login**
page only. Both recorded; inspection level preserved (search-indexed); no promotion
to verified. B3-C1 (essential, length range) and B8-C3 (historical) held as a result.
EV-9001/9002/9007 remain full-fetched (KP1.1); the remaining 5 stay search-inspected
and are labeled. See `KP2_BATCH01_SOURCE_VERIFICATION.csv`.

## 3. Claim representation (Task C) → all 15 accounted

The existing claim contract accepts draft claims on terms (probed: `validate_document`
returns [] for a draft claim with evidence). Implemented `--claims-csv` (importer
capability within the existing contract; no new claim schema): deterministic
provisional IDs `draft-<ref>`, explicit target doc, evidence resolved through the
batch registry, held rows never attached. Results: **12 attached** as isolated
draft claims; **3 held** (B3-C1 source quality, B3-C3 unsupported, B8-C3 member-gated
history). Full matrix: `KP2_BATCH01_CLAIM_RESOLUTION_MATRIX.csv`. No claim ID was
presented as authoritative; no evidence attached to unrelated existing claims.

## 4. Field validation (Task D) → 21 rows

`KP2_BATCH01_FIELD_VALIDATION_MATRIX.csv`: newly collected supported values
(B1 construction, B2 construction/sleeve/neckline/length, B3 volume, B8 sole/comfort),
existing preserved (B1 category/fit/material, B4 family, B7 payload, B8
formality/material), explicit UNKNOWN (B3 texture/length), collection-only
(B4 undertone link, B3 density/target/hairline sidecar), unsupported RG-06
(formality ×2, heel split note). No UNKNOWN was written into payload (defect fixed:
one test added; suite 48 passed).

## 5. Review requirements (Task E)

All 12 attached claims remain **awaiting professional review** (garment ×5,
licensed barber ×3, color ×2, occasion ×2, footwear ×2). No reviewer is claimed
available. Structural staging ≠ professional accuracy; staged drafts are
non-customer-eligible.

## 6. Base-content binding (Task F)

KP0 manifest (`e6319031…`) used unchanged: all six targets v1 and digest-matched;
no drift; no blind overwrite.

## 7. Dry-run change plan (Task G)

`KP2_BATCH01_CHANGE_PLAN.json`: {update: 6, noop: 10}. Honest classification:
**substantive payload changes** B1, B2, B3(volume), B8; **claim-only additions**
B4, B7 (payload unchanged); no record was an administrative-only improvement.
All proposals `status=draft` (published targets B1/B4/B8 demoted).

## 8. Staging (Task H)

Batch `932a938a4d95f755` staged atomically; blocking outcomes: none; 10 evidence
rows went to sidecar/noop by design; batch id binds workbook + mapping + base
digests + binding.

## 9. Isolated structural loading (Task I)

Snapshot = corpus + 6 staged docs: `validate_snapshot` errors **{}**; per-document
`validate_document` clean for all 6; canonical resolution `dark-denim-jeans` →
`exact`. Staged records remain outside authoritative loading paths (corpus
digests re-verified unchanged after staging).
