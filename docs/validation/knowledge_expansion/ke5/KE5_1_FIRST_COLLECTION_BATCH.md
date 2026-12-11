# KE5.2 — First Collection Batch Plan

Status: **prepared only. No research, evidence inspection, staging or corpus
change was performed in KE5.1.** Batch ID is assigned by the importer from the
workbook hash at staging time; no ID is predeclared here.

## Composition (7 assignments)

| # | Assignment | Subjects | Target(s) | Change | Class | Proposal |
|---|---|---|---|---|---|---|
| 1 | KE5-A03 | S04, S07 | `rule-hair-fringe-brow-coverage`, `rule-general-grooming-brows` | when/effect refinement + descriptive claims | linked completion (rule) | update ×2 |
| 2 | KE5-A04 | S05, S11 | `term-grooming-anchor-beard` (reconciled), `rule-beard-edge-boundaries` | merged anchor proposal from batch-03 payload + claims; jaw/neck boundary claims | linked completion (term + rule) | update ×2 |
| 3 | KE5-A05 | S05, S06 | `rule-beard-volume-placement` | cheek/volume visible-zone claims + collection-only notes | linked completion + collection | update ×1 |
| 4 | KE5-A09 | S10 | `rule-hair-part-placement`, `rule-hair-crown-side-volume`, `rule-hair-face-framing-layer-endpoint` | hairline/fringe/growth visibility refinements + claims | linked completion (rule) | update ×3 |
| 5 | KE5-A12 | S12, S07 | `rule-eyewear-rim-geometry`, `rule-eyewear-rim-prominence`, `rule-eyewear-visible-bridge-lines`, `rule-eyewear-dispensing-fit` | rim/bridge/lens visibility refinements + claims | linked completion (rule) | update ×4 |
| 6 | KE5-A01 | S01 | none | face-shape descriptive vocabulary | collection-only | none |
| 7 | KE5-A06 | S07 | none | landmark visibility vocabulary | collection-only | none |

Proposal count: **12 document updates** (2 + 2 + 1 + 3 + 4), one target each,
no target repeated in the batch. Three assignments write collection-only
sidecar rows only.

## Claim plan (to be researched, not asserted)

Allowed claim classes: `observable_characteristic`, `conditional_compatibility`
(plus existing `construction` carry-forward for anchor). Every claim needs its
own evidence, conditions, limitations and uncertainty. No suitability,
attractiveness, shape-correction, medical, health, ethnicity, weight or
personality content.

| Area | Example claim intent | Disposition rule |
|---|---|---|
| Forehead/brow | fringe/brow coverage after dry fall; directional change | attach if professional source supports observation |
| Anchor | jaw-strip endpoint, cheek/sideburn clearance, moustache connection variant | attach descriptive; hold suitability |
| Beard boundary | visible jaw/cheek edge and neck transition | attach descriptive |
| Cheek coverage | which visible cheek area is covered/clear | attach; no bone inference |
| Hairline/fringe/growth | part placement, crown volume, layer endpoint effects | attach; no fringe/growth payload |
| Eyewear | rim contour, rim prominence, visible bridge, fit/position observations | attach descriptive; no prescription/vision claims |
| Face shape vocabulary | observable descriptors for the 6 canonical shapes | collection-only; no ranking |
| Landmarks | eye/nose/mouth/bridge visibility conditions | collection-only |

## Prerequisites and gates

1. Approval of the linked-completion route (KP4 R1 / AD-1) and the anchor
   reconciliation pattern (see `KE5_1_ANCHOR_BEARD_RECONCILIATION_PLAN.md`).
2. Confirm the corpus full digest at staging time is
   `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`
   (or rebind if changed).
3. Confirm no target in this batch already has a staged proposal (anchor is the
   only reconciled overlap; caesar/balbo are deferred).
4. Confirm claims are supplied in the same batch as their target proposal
   (importer attaches only to same-batch targets).
5. Dry-run: 0 contract errors; expected update count; 489 documents; no
   duplicate targets; snapshot valid; anchor payload diff equals the accepted
   merge.
6. Human review checklist passes; review remains `not-reviewed`; customer
   eligibility stays disabled.

## Explicit non-goals

- No new identities, no schema changes, no rule/evaluator/importer changes.
- No suitability or Module 4 compatibility claims.
- No consumption of staged proposals as production knowledge.
- No visual collection (deferred to the visual program per DEC-035).
- No reviews, receipts, release authorizations or TrustAnchor artifacts.
- No amendment of existing staging folders or authoritative documents.

## Deferred from this batch

- `KE5-A11` caesar/balbo face completions (KP5 Group B overlap).
- `KE5-A02/A07` proportions/symmetry (collection-only later; protocol first).
- `KE5-A08` skin appearance (collection-only; medical boundary review first).
- `KE5-A10` layered frame-choice refinement (later).
- `KE5-A13` jaw-neck transition (avoid overlap with anchor/edge work).
- `KE5-A14/A15/A16` suitability, visuals and identities (owned elsewhere).

## Acceptance for KE5.2

The batch may proceed to staging only when the route/reconciliation approvals
exist, the dry-run gates pass, and every attached claim has inspected evidence
with conditions and limitations. Staging is not publication.
