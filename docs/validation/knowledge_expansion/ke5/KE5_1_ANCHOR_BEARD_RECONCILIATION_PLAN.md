# KE5.1 — Anchor-Beard Reconciliation Plan

Status: **plan only. Nothing approved, staged, applied or modified.** No
competing proposal is created. All authoritative documents and staged batches
remain untouched.

## 1. Facts recovered

| Item | Value |
|---|---|
| Target authoritative record | `term-grooming-anchor-beard`, term, grooming, draft, version 1 |
| Existing staged proposal | batch `ca001a24e54c78b3` (KP2 batch 03), record `KP3-D4`, operation `update` |
| Batch digest binding | manifest `e6319031…1e30`, full corpus `6836d8e7…9b98`, base verified when staged |
| Staged content | `construction_notes` + profile regions (pointed chin, thin jaw strip, disconnected moustache, cheeks/sideburns shaved); outline `pointed` |
| Attached provisional claim | `draft-b3-c6` (`construction`, support `limited`, EV-9046/EV-9047) |
| Held claim | `B3-C7` — "anchor beard is the best style for round faces" — `unknown`, **unsupported as universal**, do not adopt |
| KP5 overlap outcome | `PILOT-01` held: "overlaps Batch 03 staged proposal for same document → controlled reconciliation required; no conflicting replacement created" |
| Related staged overlap | KP5 Group B batch `4a47eb0c50985288` already stages `term-hair-caesar` and `term-grooming-balbo-beard`; their face-linked work must use the same pattern (KE5-A11 deferred) |

There is **no conflict in the authoritative corpus**: the proposal is staged
only, and the authoritative anchor document remains draft v1. The conflict is
between *proposals*, so it is solved at collection/staging level, never by
editing the corpus or the old staging folder.

## 2. Reconciliation principles

1. **No replacement, no deletion.** Batch `ca001a24e54c78b3` is immutable.
2. **One proposal per target document per batch.** A KE5.2 batch may contain
   exactly one anchor update.
3. **Preserve staged construction content byte-for-byte** in the merged
   proposal (payload values, construction notes, terminology uncertainty).
4. **Carry the construction claim forward.** Re-declare `draft-b3-c6` content
   with its evidence (EV-9046/EV-9047) in the merged proposal; claim IDs may be
   reassigned by the importer, content must not change.
5. **Add only descriptive face-relationship claims.** Allowed: visible jaw
   strip extent, cheek/sideburn clearance, moustache connection variant, neck
   boundary. Claim classes: `observable_characteristic`,
   `conditional_compatibility`.
6. **Keep held claims held.** `B3-C7` stays out of the corpus; no round-face
   suitability, no attractiveness, no shape correction.
7. **No new payload path.** There is no face/jawline field on the grooming
   schema (RG-06); face content stays in claims and optional supported profile
   text. No schema change is made in KE5.2.
8. **Base binding is recomputed, never assumed.** If any other founder applies
   staging or changes the corpus, the new batch must rebind to the then-current
   full digest and must not stage against stale version 1.
9. **Eligibility is unchanged.** Draft stays draft; no review, publication,
   release authorization or TrustAnchor artifact is created.
10. **Dry-run first.** Contract errors 0, one proposal for anchor, snapshot
    isolation, diff vs the old staged payload reviewed before any staging.

## 3. Merge design (KE5.2, after approvals)

- **Row**: `03_Beard_Grooming`, operation `update`, target
  `term-grooming-anchor-beard`.
- **Payload**: identical to the staged batch-03 payload; no field removed.
  Face-relationship content is carried by claims (and only supported profile
  text if a field genuinely fits; `construction_notes` must not become
  suitability copy).
- **Claims CSV**: re-declare the construction claim (EV-9046/EV-9047) and add
  new face-relationship claims with per-claim evidence, conditions,
  limitations and uncertainty.
- **Same-batch rule**: claims only attach to targets present in the same batch
  (`excel_import.apply_claims_csv`); the anchor row is that target.
- **Claim wording**: describe what is visible and when ("when the jaw strip
  ends at the visible jaw boundary…"), never that a face is improved.
- **Sidecar**: mark `reconciles: ca001a24e54c78b3#KP3-D4`; review status stays
  `not-reviewed`.
- **Acceptance gates**: base digest match; 0 contract errors; 1 anchor
  proposal; no payload loss vs staged record; disposition matrix shows
  attached/hold exactly as intended; 489 docs unchanged outside staging; no
  duplicate claims; no cross-batch target overlap.
- **Adoption**: none in KE5.1/KE5.2 collection. Promotion needs founder
  approval plus the normal review/governance path; staged proposals remain
  customer-ineligible.

## 4. Related overlap: Caesar and Balbo (KP5 Group B)

`term-hair-caesar` and `term-grooming-balbo-beard` already have staged
proposals in `4a47eb0c50985288` with claims `draft-b-c1`, `draft-b-c3`,
`draft-b-c4` and held suitability claims `B-C2`, `B-C5`. Therefore:

- Do **not** add caesar/balbo rows to the KE5.2 first batch (assignment
  `KE5-A11` is deferred).
- Reconcile them in the next wave with the same merged-proposal pattern, after
  the anchor pattern is accepted.
- Caesar fringe/hairline content stays claim-level (no payload field); Balbo
  jawline content is claim-level only.

## 5. Ownership and approvals

| Step | Owner | Gate |
|---|---|---|
| Accept linked-completion route (KP4 R1 / AD-1) | Founders A + B (architecture) | one yes/no |
| Accept this reconciliation pattern | Founder A (anchor owner) + KE4 reconciliation | approval record |
| Research/claim collection | Module 3 curator (KE5.2) | evidence requirements |
| Dry-run + staging | Module 3 | contract/digest checks |
| Review/publication | Governance | reviewer register absent → stays draft |

## 6. Risks

- Stale binding if the corpus changes before staging → rebind and re-verifiy.
- Duplicate anchor proposals if another worker stages concurrently → single
  owner, dry-run, cross-batch target check.
- Suitability text leaking into claims → evidence/review checklist rejects it.
- Claims attached only when the anchor row is in the same batch → never split
  the claims file from the proposal.
- No reviewer exists → collection can proceed as draft; publication cannot.
