# KE5.2 Batch 02 - Research and Read-Only Validation Report

Status: **collected and dry-run validated; not staged, not reviewed, not published.**

## A. Scope and assignment mapping

- Selected assignment: **KE5-A10** - hair-face frame-choice descriptors (layered styles).
- Target record: `rule-hairstyle-transformation-shag-and-long-layers-face-frame-choice` (draft v1).
- Allowed change: claim/effect refinement only where source-supported; no new identity, schema, suitability, visual, or Module 4 change.
- Batch size: one update and one provisional claim.
- The eight other remaining items are held or excluded in `KE5_BATCH02_COLLECTION_ONLY_AND_HELD_ITEMS.csv`:
  - A02/A07: K5-D11 protocol not validated.
  - A08: K5-D10 skin boundary unresolved.
  - A11: K5-D4 reconciliation and existing staged Group B conflict.
  - A13: Batch 01 edge-rule integration absent.
  - A15: K5-D8 visual rights absent.
  - A14/A16: excluded by K5-D9/K5-D12.
  - Anchor: K5-D3 remains deferred.
- No Batch 01 work was repeated; no new IDs were minted; no competing proposals were created.

## B. Source inspection

Inspected on 2026-12-10:

1. **Milady Standard Cosmetology, Ch. 16: Haircutting** (PROFESSIONAL; full-text)
   - Stationary guideline, overdirection, elevation, bang area, and curly-hair shrinkage.
2. **Sam Villa - How to cut long layers in the back of the head** (INDUSTRY; full-page)
   - Front stationary guide, over-direction, low elevation for length, higher elevation for shorter layers.
3. **Sam Villa - Double Identity Side Sweeping Fringe** (INDUSTRY; full-page)
   - Triangular fringe section, side-to-side fringe wear, cowlick bend point, grow-out context.
4. **Sam Villa - How to Cut Curly Hair** (INDUSTRY; full-page)
   - Dry shape check, shrinkage, and long-layer behavior.

No images were downloaded, generated, or requested. Appearance-improvement and face-shape suitability language from the sources was not adopted.

## C. Knowledge outcome

The target rule's `payload.effect` was refined to observable length landmarks and supported cut mechanics:

> Layered length can be described at the dry shortest fringe, crown or face-frame, and longest back perimeter. In a cut built from a front stationary guide, lower elevation with over-direction toward the front preserves rear length, while higher elevation shortens the layers and removes more back length. An existing fringe can be swept to either side to vary forehead coverage during grow-out; the bend point limits how short it can sit flat. Curly or wavy hair can shrink after drying, so compare the dry shape before choosing a shorter face-frame endpoint.

The existing `payload.when` conditions and the existing limited claim are preserved. A new provisional claim, `draft-a10-layered-lengths-dry-check`, is attached.

## D. Claims and evidence

- New claims: **1**
- Support: **supported**, with explicit limitations
- Claim type: `observable_characteristic`
- Evidence rows: **4** (`EV-9102`, `EV-9113`, `EV-9114`, `EV-9115`)
- Evidence references all resolve in the batch registry.
- The new claim does not state that any perimeter or face-frame choice is better; it describes visible length and a conditional method.

## E. Natural variation, uncertainty, and boundaries

- Curl pattern, shrinkage, density, growth direction, prior layering, and available length change the dry result.
- A cowlick's bend point limits how short a fringe can sit flat.
- The sources are a professional textbook and commercial education demonstrations; there is no empirical evidence that one perimeter or face-frame choice is universally better.
- No health, medical, diagnosis, ethnicity, skin-sensitivity, age, attractiveness, or suitability claim is made.
- Exact coverage and endpoint remain visual and conditional, not inferred from the style name.

## F. Representation path

- Path: **rule text plus claims only**.
- Existing canonical identity unchanged; no standalone face entity.
- No new payload keys, attributes, proportions, visual refs, or Module 4 fields.
- `payload.when` unchanged; `payload.effect` updated; existing claim retained; one provisional claim added.
- Unsupported populated fields: **none**.
- `review_status` remains `not-reviewed`.

## G. Identity and version interactions

- Canonical ID: `rule-hairstyle-transformation-shag-and-long-layers-face-frame-choice` (unchanged).
- Operation: `update`; proposal status remains draft; version 1 is preserved.
- Batch 01 staged corpus was not modified.
- No staged target for this document was found in prior staging registers; no cross-batch conflict detected.

## H. Read-only validation result

- Importer command: dry-run only, with `KE5_BATCH02_BASE_MANIFEST.json` and `KE5_BATCH02_CLAIMS_INPUT.csv`.
- Batch ID: `c68d68b990ff8583`.
- Workbook SHA-256: `c68d68b990ff8583ec0a5a1885570a4bd2ff859ab5048cf3658b48d77b248566`.
- Summary: `{'update': 1, 'noop': 4}`.
- Contract errors: `[]`.
- Snapshot errors: `{}`.
- Claim outcome: `attached`; draft ID `draft-a10-layered-lengths-dry-check`.
- No staging directory was written; no corpus write occurred.

## I. Cross-batch overlap

- `rule-hairstyle-transformation-shag-and-long-layers-face-frame-choice` has no staged record in Batch 01 or the inspected prior staging registers.
- A10 does not touch the anchor, caesar/balbo Group B, Batch 01 rules, or Batch 01 staging.
- The existing staged Group B batch `4a47eb0c50985288` and anchor batch `ca001a24e54c78b3` were not opened or modified.

## J. Open approvals and limitations

- **K5-D1:** formal linked-completion approval is still absent; this is a draft update proposal only.
- **K5-D7:** no professional review capacity or reviewer register; review remains not performed.
- **K5-D2:** no new payload paths were needed, but future field expansion remains unapproved.
- **K5-D3, K5-D4, K5-D8, K5-D9, K5-D10, K5-D11, K5-D12:** continue to block the held/excluded items.
- Batch 01 review pairing gap remains; this batch does not claim review readiness.

## K. Recommendation

Recommend human review of the single A10 proposal before any staging decision. If accepted, stage only this one record and claim in an isolated batch; do not stage any held item, anchor revision, visual, suitability content, or new identity.
