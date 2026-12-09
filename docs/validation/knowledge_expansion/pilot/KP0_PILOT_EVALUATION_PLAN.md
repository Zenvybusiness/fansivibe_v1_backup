# KP0 Pilot Evaluation Plan (baseline before collection)

Measurement ladder per entry — never collapse the levels:
**collected → transformed → schema-valid → isolated-loadable → evaluator-consumed →
finding-changed → customer-eligible** (last level impossible in pilot: gates dormant).

| Batch | Existing availability | Evaluator today | Field that could change a finding | Consumed today? | Isolated check after collection |
|---|---|---|---|---|---|
| B1 dark-denim-jeans | term published, thin payload (category/subcategory) | K10 garment evaluator (internal fixtures) | fit/silhouette/length payload values | partially (fixture-level) | staged doc loads via load_documents(candidate dir); garment_access resolves concept; finding diff vs baseline fixture |
| B2 jacket | draft term | K10 internal | construction_notes | explanation-level | same isolated load; no finding claim until evaluator reads construction_notes (verify in KE4.2-style check) |
| B3 hair-buzz | draft term + profile | K7 internal profiles (paused adapter) | texture/volume/length payload props | profile-driven, adapter paused | isolated load + hairstyle profile resolution; runtime effect **blocked-adapter** stated plainly |
| B4 beige | published color term | K9 color evaluator internal | semantic_family (already present) + undertone rules | yes (internal) | relation resolution unchanged unless new rules added — measure evidence quality, not score |
| B5 palette | rule payload palettes{} ×6 | K9 palette assessment logic | new palettes{} entry | payload-consumed by K9 access path | palette request resolves to new entry in isolated snapshot |
| B6 formula | templates rule formulas[] | outfit_access.reusable_outfit_formulas() | new formulas[] entry | yes (accessor exists) | reusable_outfit_formulas(candidate index) contains new formula_id |
| B7 daily-work | draft occasion term | K13 occasion evaluator internal | dress/practical payload | partial | occasion resolution + practical findings diff in isolated context |
| B8 chelsea-boots | published footwear term | K11 outfit composition | sole_type/formality/comfort | formality consumed; sole/comfort not yet | footwear resolution in outfit context; sole_type shown consumable only if evaluator reads it (verify, don't assume) |

Method: for each batch, capture baseline evaluator outputs on synthetic inputs
BEFORE collection, re-run after staging+isolated-load, diff findings. Success =
transformed+validated+isolated-consumed; decision-change is reported only if
the diff actually moves. Customer eligibility remains disabled throughout —
pilot success never implies release readiness.
