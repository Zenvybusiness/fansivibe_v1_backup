# KP0 Remaining Decisions (approval required — nothing auto-decided)

## D1 · PILOT-08 longer hairstyle identity (TO-CREATE)

- **Proposed**: one representative longer hairstyle identity (name TBD by founder/researcher).
- **Existing equivalents**: 22 hair terms are short/crop-dominated
  (`catalog_batch` short-crops-v81 etc.); no longer-style canonical found.
- **Schema needs**: style + profile{family, construction_class, construction,
  variation_axes, claim_references} (closed profile) — workbook fields cover
  construction/lengths/texture/volume; zones/fringe/growth remain RG-06 holds.
- **Evidence needed**: barbering-education source for construction/feasibility;
  practitioner review for physical_requirement claims.
- **Decision needed**: approve identity + name; assign canonical ID only at
  governance step. Importer behavior until then: hold.

## D2 · PILOT-16 color variant identity (TO-CREATE)

- **Proposed**: one missing color variant (name TBD).
- **Existing equivalents**: 18 color terms; aliases checked at import
  (`index.aliases`) — candidate name must not collide.
- **Schema needs**: color schema requires only `name` (+semantic_family et al.
  optional) — create path schema-complete once identity approved.
- **Evidence needed**: color-theory/descriptive source; undertone claims only if professionally sourced.
- **Decision needed**: approve identity + name. Importer behavior until then: hold.

## D3 · AD-1 face representation (PILOT-01/02/03)

Options: (a) linked completions only (recommended; entries collectible now as
completions on grooming-anchor-beard / hair-caesar / grooming-balbo-beard
records — rule inputs + profile text), (b) new face-characteristic entity type
(schema extension proposal required). Personal observations stay Module 2 either way.

## D4 · RG-06 field extensions (batch decision)

Itemized narrow proposals: garment waist_rise + volume + collar split;
hair zones/fringe/growth_direction; heel split from sole_type; practical_care;
styling effort/products/barber_instructions; aesthetic characteristic_* props.
Approve per-field or accept holds. No schema change made in KP0.

## D5 · Palette + formula naming approval

Pilot B5/B6 need founder-approved palette name and formula_id before dry-run can
pass the identity gate (synthetic placeholders only for rehearsal).

## D6 · Garment subcategory collection gap

KE2 garment sheet lacks subcategory (schema-required for creates). Approve:
add field via KE2 amendment (versioned) or accept garment creates holding.
Updates unaffected.

## D7 · VisualManifest conversion design

KE2 visual rows → VisualManifest model needs fields the sheet lacks
(license evidence, accessed dates, attribution…). Approve conversion design
or keep visuals sidecar-only through pilot.

## D8 · Reviewer register

No qualified reviewer is currently identified. Name reviewers (barber, color,
garment, footwear, stylist, occasion/culture) or pilot reviews remain
`awaiting-review` — collection may proceed, ingestion-to-corpus may not.
