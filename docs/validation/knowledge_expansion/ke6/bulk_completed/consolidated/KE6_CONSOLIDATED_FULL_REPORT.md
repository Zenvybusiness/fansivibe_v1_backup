# KE6 Consolidated Bulk Ingestion Package — Final Report

Date: 2026-12-14
Status: isolated operational validation passed; **nothing staged live, no live grant/registry change, no live commit**

## Result

- Built one consolidated package of **39 creates**: 16 hairstyle terms and 23 rules.
- Isolated operational preload of the exact live 7-create package reproduced all parent record digests (including both r3 selection pins), then the consolidated package dry-ran and committed successfully: **39 create, 0 hold, 0 errors**.
- All 39 committed records passed schema validation, base+overlay index construction, profile-reference resolution, local-evidence resolution, and duplicate-identity checks.
- The package is **operationally ingestible**: every batch proposal matched a reserved grant allocation, every claim attached to a proposal, and every evidence reference resolved.
- Live ingestion is **not performed**: a new 39-scope steward grant and one new selection pin are required.

## Exact Authorization Scope

| Item | Count |
|---|---|
| Term creates in `02_Hairstyles` | 16 |
| Rule creates in `13_Rules` | 23 |
| Total create allocations | 39 |
| Updates | 0 |
| Relationship creates | 0 |
| Profile creates | 0 |
| Evidence document creates | 0 |
| Canonicalization / activation | 0 |

Frozen base digest remains `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30` (489 docs).

Term creates: modern-pompadour, brushed-up-undercut, feed-in-braids, flat-twists, french-braid, dutch-braid, tapered-afro, disconnected-slick-back, passion-twists, mohawk, faux-hawk, bro-flow, shag, wolf-cut, shullet, hard-part.

Rule creates: the 23 retained drafts after removing seven duplicates (`tapered-afro-temple-neckline`, `quiff-front-lift-and-tapered-sides`, `shag-internal-layering-movement`, `face-framing-feathered-technique`, `wolf-cut-mens-adaptation`, `bun-anchor-position-variation`, `twisted-bun-temporary-technique`).

## Package Files

| File | Purpose | Bytes | SHA-256 (first 16) |
|---|---|---|---|
| `KE6_CONSOLIDATED_FULL_WORKBOOK.xlsx` | 16 term + 23 rule + 35 evidence rows | 22,577 | `d5bbfb57be2d4ce6` |
| `KE6_CONSOLIDATED_FULL_CLAIMS_INPUT.csv` | 39 claims (9 existing, 7 new terms, 23 rules) | 18,065 | `88a8a67fd59ed09c` |
| `KE6_CONSOLIDATED_FULL_ALLOCATIONS.json` | 39 exact reserved allocations, each with its grant scope | 30,308 | `e4158dde6f7ea75e` |
| `KE6_CONSOLIDATED_FULL_CREATE_SCOPE.csv` | 39 grant scopes | 2,879 | `a07a99bc06fd3717` |
| `KE6_CONSOLIDATED_FULL_EVIDENCE_REGISTER.csv` | 35 evidence rows (34 professional, 1 authoritative/local) | 9,239 | `84f8a2dc17c27f28` |
| `KE6_CONSOLIDATED_FULL_100_RECONCILIATION.csv` | 100 candidates + reconciliation row | 26,679 | `a38f1aef4366928d` |
| `KE6_CONSOLIDATED_FULL_VALIDATION.json` | isolated batch IDs, summaries, pins, negative check | 3,897 | `e2cbf35309767afb` |
| `KE6_CONSOLIDATED_FULL_RECORD_DIGESTS.json` | all 39 record digests + 7 preload digests | 5,060 | `026929107408f260` |
| `KE6_CONSOLIDATED_FULL_SELECTION_PINS.json` | bare list of three live parent pins | 930 | `3fa04759ab262c81` |
| `KE6_CONSOLIDATED_FULL_MANIFEST.json` | artifact sizes and hashes | — | — |

## Validation Evidence

Isolated installation root: `C:\Users\user\AppData\Local\Temp\opencode\ke6_validation` (no repository or live-root mutation).

1. **Preload replay** of `create_package\KE6_CREATE_WORKBOOK.xlsx` + `KE6_CREATE_CLAIMS_INPUT.csv` + `KE6_CREATE_ALLOCATIONS_READY.json`:
   - batch `5e861d5971dcc8c0e6bb96e2dc657117b633b223db770de38d852e9c6e8d89bf`
   - summary `{create: 7, noop: 12}`
   - record digests exactly match both live r3 pins:
     - rounded-afro `0bd39efc897401138f76bd241c4c7087b65d6b2951f871f1785247a9d4f991d6`
     - classic-slick-back `cd17b3c84ce77a2ca5bf7c61a8eae0b4e6879b06366331606ed7497886bad83b`
   - computed classic-side-part digest `340892bfdbc3844da9bfdb0f592a22d3da7081bd3ef1276bbb6c3a53bfafdc81`
2. **Consolidated commit** using registry revision 2, the 39-scope grant, and three selection pins:
   - batch `d3abd0d1f8f658a73f654bb4bbcd888e9abead77ba70121d5856dec3bd5509f3`
   - summary `{create: 39, noop: 35}`
   - staged records: 39; status `draft`, version 1
   - dry-run errors `[]`; commit errors `[]`
   - 39 claims attached; all claims carry evidence
   - all term profiles resolve to rule claims; hard-part local evidence resolves to `rule-hairstyle-classic-natural-side-part-profile`
   - base + 7 preload + 39 consolidated = 535 docs; index built successfully
3. **Negative check** with the classic-side-part pin omitted: the batch aborts (`variant parent revision or family does not match`), so hard-part must be removed if that pin is not approved; omitting the pin does not simply hold hard-part.

The isolated batch ID differs from the future live batch ID by design (different registry revision/selection); record bytes and digests are batch-independent and deterministic.

## 100-Candidate Reconciliation

Baseline inventory: 100 candidates (plus KE6-101 reconciliation row), 21 stored (19 staged updates + 2 authoritative), 79 not stored.

| Stage | Stored | Not stored |
|---|---|---|
| Inventory baseline | 21 | 79 |
| After live 7-create batch | 28 | 72 |
| After this 16-term package (hard-part included) | **44** | **56** |
| Without hard-part (if new pin rejected) | 43 | 57 |

The package also covers these previously held/missing candidates: KE6-018, 021, 022, 023, 029, 035, 038, 042, 066, 068, 075, 079, 080, 081, 087, 089. The seven already-live creates cover KE6-026, 030, 034, 041, 045, 077, 094.

## Held / Not Ingested

- Man-bun term: deduped to existing `hair-classic-bun`; no create (rules retained).
- Curly-fringe, curly-shag and half-up terms: not created; their profile drafts are held.
- 13 relationship/variation records (Batch B 3, C 6, F 4): held because no formal `rel_type`/endpoints are defined for these collections.
- 5 profile drafts (D 2, F 3): held (no creatable term parent).
- 15 evidence `unknown` holds and unresolved source metadata remain.
- Hard-part source `https://www.hair.com/hard-part-haircut.html` remains HTTP 403; its support is limited to the local side-part rule and is marked limited/outstanding.
- Rule representation limitations: workbook rule creates store `when_comparison` and `effect_finding` but not family/hairstyle bindings; pipe-joined limitations become one list element.

## Minimum Steward Actions for Live Ingestion

1. Confirm live 7-create batch `32b8540801c5d2935ceddc16450bded6784c3b14a7935369b46502765eb44b31` and install **three** selection pins: the two existing r3 pins plus classic-side-part (`340892bf...`, canonical `hair-classic-side-part`, version 1).
2. Issue one grant for the exact 39 scopes in `KE6_CONSOLIDATED_FULL_CREATE_SCOPE.csv` with the 39 allocations in `KE6_CONSOLIDATED_FULL_ALLOCATIONS.json`, against the frozen base digest.
3. Run the operator dry-run and commit the workbook/claims package; return the protected plan ID. Do not activate/canonicalize in the same action unless separately authorized.
4. If the classic-side-part pin is rejected, remove `term-hair-hard-part` and its allocation/claim/evidence before ingestion (38 creates; reconciliation becomes 43/100).
5. Keep relationships, profiles, curly/half-up terms and evidence holds collection-only until their prerequisites exist.

## Remaining Limitations

- Sources for Batches C–F were not independently inspected; support stays `limited`.
- New claims use deterministic `draft-cons-*` IDs; profiles reference new rule claims by those provisional IDs, so governance renaming must preserve or remap the references.
- No live grant, registry revision, signing, staging, publishing or activation was performed.
