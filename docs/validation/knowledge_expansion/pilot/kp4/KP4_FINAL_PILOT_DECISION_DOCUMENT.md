# KP4 — Final Pilot Architecture and Identity Decisions (R1–R5)

Status: **Prepared for founder approval. Nothing approved, minted or implemented.**
Corrections to earlier reports recorded here: palette rule has **7** entries
(`neutral_anchor` included; the KE4.0 "6 palettes" note came from a truncated
payload excerpt); templates rule has **8** existing formula IDs.

## R1 · Face and appearance (PILOT-01/02/03)

- **Current problem**: 3 entries are face-relationship completions, but Module 3 has no face-characteristic entity; fields like hairline/fringe/jawline are RG-06 unsupported.
- **Existing architecture**: reusable face principles live inside existing grooming/hair rules; personal observations live in Module 2.
- **Exact affected records**: `term-grooming-anchor-beard` (draft), `term-hair-caesar` (draft), `term-grooming-balbo-beard` (draft).
- **Recommended resolution**: approve the **linked-completion route** — collect face-relationship principles as `when.*` inputs + profile text on these existing records, plus claims; no face entity. Record-specific limits: caesar's fringe/hairline fields have no payload path (RG-06): collect fringe knowledge as claim text only until the schema decision; anchor/balbo jawline relations likewise claim-level.
- **Alternative**: defer all three until a face-characteristic schema extension is approved (slower, no data improvement).
- **Importer implication**: supported as existing-record updates (when/effect text claims); no new mapping.
- **Evidence**: professional appearance/styling sources; face-shape suitability stays Module 4 (D2).
- **Module 4 implication**: D2 consumes UM attributes; guidelines here are descriptive only.
- **Founder approval**: one yes/no for the route (plus per-record limitation acknowledgement).

## R2 · Longer hairstyle identity (PILOT-08)

- **Recommended name**: "Long layered cut". **Canonical ID proposal**: `hair-long-layered`. **Document ID proposal**: `term-hair-long-layered`.
- **Family**: `medium_and_long_layered` (existing enum). **Construction class**: `cut` (existing enum). **Variation axes (existing enum values)**: `internal_layers;perimeter;texture_arrangement`.
- **Duplicate/alias checks** [executed]: no canonical term or alias collides with `hair-long-layered` / "long layered".
- **Existing related concepts**: `hair-graduated-bob`, `hair-textured-crop`, and layered rules (`rule-hairstyle-layered-shag-and-long-perimeter`, `rule-hair-face-framing-layer-endpoint`, `rule-hairstyle-layered-fine-perimeter-and-dense-underlayer`).
- **Claim references**: profile requires ≥1 construction claim reference with `essential=true`; point to an existing layered construction rule claim at collection time (claim IDs verified during research, not invented here).
- **Required research fields**: construction_notes; texture; volume; length (supported payload paths); layered maintenance (sidecar).
- **Evidence**: barbering education for long-layer construction. **Visuals**: front/side/back + layer detail.
- **Importer readiness**: hair term create path works structurally, but real creates are gated: `create held: canonical identity assignment requires governance approval` until founder approval + governance assignment.
- **Approval**: approve name + family/class + governance assignment step.

## R3 · Color variant identity (PILOT-16)

- **Recommended name**: "Taupe". **Canonical ID proposal**: `taupe`. **Document ID proposal**: `term-taupe`.
- **Semantic family requirement**: `neutral` (warm-neutral grayish-brown; family assignment is a proposal, not a validated taxonomy fact).
- **Existing related concepts**: beige, stone, khaki, tan (all canonical).
- **Alias/duplicate checks** [executed]: no existing canonical or alias `taupe`.
- **Color schema support**: `name` required; `semantic_family`, `temperature`, `relationships`, `finish`, `hue` etc. optional → fully representable.
- **Required evidence**: color-terminology source (dictionary/museum/vocabulary). **Unsupported**: exact universal HEX for textile taupe (record only as illustrative digital reference if sourced), personal suitability rules.
- **Importer readiness**: color create works structurally; real identity gated as R2.
- **Approval**: approve name + family.

## R4 · Palette identity (PILOT-15)

- **Recommended palette name**: "Coastal cool". **Payload key proposal**: `coastal_cool` in `rule-color-palette-vocabulary.payload.palettes`.
- **Existing palette identities checked (7)**: monochrome, warm, cool, earth_tones, pastel, high_contrast, neutral_anchor → no duplicate.
- **Purpose**: analogous cool-neutral grouping anchored by navy for everyday/casual contexts that the generic `cool` entry does not name specifically.
- **Required component color references (all existing canonical colors)**: `cream`, `light_blue`, `stone`, `navy` (anchor).
- **Existing representation**: entry fields `label/definition/requires/limitations/claim_id` (no member-list field). Proposal: `requires` lists the member color names explicitly (extension of the textual convention; documented as a mapping gap, not a schema change).
- **Evidence**: color-theory source for analogous cool grouping + navy anchor; do not claim validated outfit combinations.
- **Evaluation limitation**: K9 palette logic consumes the `requires` semantics textually; member-specific assessment is not implemented.
- **Importer mapping**: palette rows group into a proposed update of the rule (AD-2); members validated against canonical colors.
- **Approval**: approve palette name; authoritative rule update remains a staged proposal (never applied directly).

## R5 · Five outfit formula identities (PILOT-28…32)

Naming follows existing convention (kebab-case descriptive, like `everyday-separates`).

| Pilot | Source rule | Recommended name | Payload identity | Purpose | Slots (from `outfit.schema.json` props) | Evidence/support |
|---|---|---|---|---|---|---|
| PILOT-28 | rule-k11-complete-appearance | Complete appearance look | `complete-appearance-look` | full top+bottom coverage with optional footwear/accessory | top(required), bottom(required), footwear(optional), accessory(optional) | rule claims (4 existing) |
| PILOT-29 | rule-k11-evidence-confidence | Evidence-graded outfit | `evidence-graded-outfit` | same slots but condition: only recommend components with supporting evidence | top, bottom, footwear(optional) | rule claims (5) |
| PILOT-30 | rule-k11-feedback-history-learning | Feedback-adaptive look | `feedback-adaptive-look` | slots adapt to recorded feedback; requires history input | top, bottom, outer_layer(optional) | rule claims (4) |
| PILOT-31 | rule-k11-fit-silhouette-proportion | Proportion-balanced outfit | `proportion-balanced-outfit` | balanced fitted/relaxed contrast | top, bottom, footwear(optional) | rule claims (5) |
| PILOT-32 | rule-k11-garment-combination | Core garment combination | `core-garment-combination` | minimal viable pairing | top(required), bottom(required), footwear(optional), accessory(optional) | rule claims (6) |

- **Target document for payload entries**: `rule-k11-outfit-templates` (`formulas[]`; 8 existing IDs: everyday-separates, smart-casual-separates, more-formal-separates, relaxed-casual, full-body-garment-outfit, traditional-multi-piece, layered-outfit, activity-oriented-outfit).
- **Required canonical references**: category-level slots validated against outfit schema slot properties (not specific product IDs).
- **Expected research fields**: formula name/purpose/roles/conditions; supporting claims from each source rule.
- **Contextual limitations**: formulas are composition patterns, never personalized generation; no ownership or physical-fit claims.
- **Visuals**: formula diagram optional; example outfit visual must not be treated as rule proof.
- **Evaluator consumption**: `outfit_access.reusable_outfit_formulas()` retrieves formulas; no customer-facing consumer yet.
- **Module 4 dependency**: D6 candidate generation/ranking uses formulas; personalization stays D4.
- **Approval**: approve the five names; payload update proposals stage only.

## Four existing update paths (no identity decision)

Verified: `term-leather-belt` (published v1), `term-canvas-tote` (published v1; **also** `alias-tote-bag` exists → target the term), `term-classic` (published v1), `term-grunge` (draft v1). Supported mappings: accessory material/formality; aesthetic name/variant. RG-06 limits: accessory construction, aesthetic characteristic_* → collection-only/held. Binding `e6319031…` covers all four (v1).
