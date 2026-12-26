# R9E-1B-B — Practical Hairstyle Knowledge and Decision Intelligence

## Result

One development-only batch updated 10 existing KE6 rule records and added 10 source-scoped claims. No hairstyle identities or schemas were added. Existing authoritative records and claims were preserved. The new claims remain draft-only and cannot be used in customer evaluation.

| Corpus measure | Before | After |
|---|---:|---:|
| Authoritative base | 489 | 489 |
| Active development overlay | 595 | 605 |
| Merged active documents / index | 1,011 | 1,011 |
| Verified archives | 28 | 29 |

Batch: `6eaa779fad34f4e35c470a43163f629472a7e2c35d4519876617fc4bc6eec520`. The 10 updates reuse existing rule identities. Existing claims and non-content fields were retained; every added claim has resolved external evidence. The batch contains no new canonical hairstyle identities.

## Updated records

| Canonical record ID | Added bounded guidance |
|---|---|
| `rule-hairstyle-short-buzz-crew-construction` | Separates an all-over clipper example from a crew example with retained top length; asks which variant is intended. |
| `rule-hairstyle-short-crown-whorl-assessment` | Presents close cutting and retaining enough length to weigh down a crown tuft as consultation alternatives. |
| `rule-hairstyle-lifted-style-dry-hold-check` | Requires confirming usable front/top reach and a dry styling trial; states no universal minimum length. |
| `rule-hairstyle-feasibility-daily-direction-reset-and-lift` | Describes straight and curly pompadour finishing examples and asks whether the routine is acceptable; promises no duration. |
| `rule-hairstyle-classic-natural-side-part-profile` | Advises checking natural fall/cowlick direction; notes that styling against it may need extra technique and hold. |
| `rule-hairstyle-slick-back-front-to-crown-length` | Qualifies Wahl's six-inch example to that method rather than all slick-backs. |
| `rule-hairstyle-natural-rounded-afro-perimeter-choice` | Adds AAD curly/coily detangling precautions and rejects inferring strand thickness or density from an Afro label. |
| `rule-hairstyle-braid-individual-parting-grid` | Adds AAD tension and pain precautions for braids/cornrows without a suitability or duration claim. |
| `rule-hairstyle-french-crop-caesar-differentiation` | Treats clay as an optional French-crop finishing example; does not equate crop with zero effort or a required fade. |
| `rule-hairstyle-lifted-quiff-construction` | Describes a damp molding-cream and dry-definition technique without asserting fixed length, density or hold. |

New claims are `draft-r9e1bb-01` through `draft-r9e1bb-10`. Exact claim text, source locators and update mapping are in [evidence_inventory.json](docs/validation/knowledge_expansion/ke6/r9e1bb/evidence_inventory.json); the workbook and claim export are alongside it.

## Evidence reviewed

- [All Over Clipper Haircut](https://www.greatclips.com/lookbook/clipper-haircut), Great Clips — all-over clipper construction example.
- [Crew Haircut](https://www.greatclips.com/lookbook/crew-haircut), Great Clips — retained top and clippered sides/back examples; styling examples vary by texture.
- [Pompadour Haircut](https://www.greatclips.com/lookbook/pompadour-haircut), Great Clips — volume and backward sweep construction and differing straight/curly styling examples.
- [Use Your Cowlick to Determine Your Part](https://www.fellowbarber.com/blogs/read/use-your-cowlick-to-determine-your-part), Fellow Barber / senior barber Soren — professional placement and cowlick options, treated as practitioner guidance.
- [How to Do a Slick Back Haircut](https://wahlusa.com/how-to/haircutting/mens-haircuts/slick-back), Wahl USA — one method's front length and section construction; its six-inch example is explicitly not universal.
- [Tips for Styling 3 Popular Textured Men's Styles](https://www.americansalon.com/trends/tips-styling-3-popular-textured-mens-styles), American Salon — French-crop clay and quiff styling examples, not universal requirements.
- [6 curly hair care tips from dermatologists](https://www.aad.org/public/everyday-care/hair-scalp-care/hair/curly-hair-care), American Academy of Dermatology — sectioned wet detangling and dry-brushing caution for curly/coily care.
- [Hairstyles that pull can lead to hair loss](https://www.aad.org/public/diseases/hair-loss/causes/hairstyles), American Academy of Dermatology — traction and painful tight-style precautions.

The accessed material supports examples and precautions, not guaranteed maintenance intervals, universal minimum lengths, styling-time estimates, or face-based suitability. Evidence sidecar lists the exact supporting sections.

## Decision connection

`backend/scripts/dev_knowledge.py` now resolves the exact draft rule and claim for explicitly preferred pompadour, side-part, and textured-quiff candidates in isolated development evaluation. It requires resolved external locators and supported/limited claim status. It carries reported hair/request fields and missing fields into a conditional explanation. Every new practical contribution has `weight: 0.0`; it cannot change scores or ranking. This makes it clarification and evidence-aware guidance, not a suitability decision. The builder fails closed in production and staging. Existing R4B scoring remains intact.

## Four matched scenarios

The fixture used the same context and candidate set for authoritative, pre-batch development, and post-batch development. This isolates the new batch from existing development scoring. The complete trace is [scenario_results.json](docs/validation/knowledge_expansion/ke6/r9e1bb/scenario_results.json).

| Scenario | Actual inputs / knowledge consumed after batch | Outcome |
|---|---|---|
| Office, low-maintenance preference | Medium length; pompadour preferred; office; 3-minute request. Consumed `draft-r9e1bb-04` (tools/routine) and `draft-r9e1bb-03` (front/top reach); medium category reported, exact cm missing. | Conditional routine and length clarification added. Post-batch ranking equals pre-batch development: Pompadour 0.98, Quiff 0.94, Side Part 0.90, Undercut 0.83. Existing development had already changed the authoritative ordering; this batch did not. |
| Short hair, longer styled request | 2 cm and `short`; pompadour preferred. Consumed `draft-r9e1bb-03`; reported length fields. | Explains that usable front/top reach and dry trial need confirmation. No hard rejection or new score. Ranking unchanged by this batch. |
| Known growth direction | Forward growth and cowlick present; side part preferred. Consumed `draft-r9e1bb-05`; both fields reported. | Adds conditional part-placement guidance; does not claim the preferred part is infeasible. Ranking unchanged by this batch. |
| Missing texture/density/length | No hair observations; textured quiff preferred. Consumed `draft-r9e1bb-10`; all three fields are explicitly listed as missing. | Appropriate clarification is added; no attributes are invented and no score changes. |

In all four cases the new claim is traced as consumed by the isolated R4B evaluator and appears in its candidate explanation. Baseline has no new practical contribution. Existing development knowledge can affect ranking independently; the new batch's measured rank and score delta is zero for all four scenarios.

## Verification and limitations

- Targeted new tests: **4 passed**. Final focused suite (`test_r9e1bb_hairstyle_intelligence.py` + `test_r4b_hairstyle_pilot.py`): **7 passed** in 227.48s. One non-fatal pytest cache permission warning.
- Archive verification: **29/29**. The 27 earlier registry entries were unchanged; new batch is a separate archive.
- Exact active document IDs and customer canonical identities remained unchanged; customer boundary check passed. All overlay records remain draft-only.
- The current R4B path exposes conditional explanation/clarification but this batch does not add candidate-specific feasibility scoring. Full texture, curl pattern, density, construction, product/tool, and maintenance evaluation across every listed cut remains incomplete. No universal suitability or maintenance claim was enabled.

