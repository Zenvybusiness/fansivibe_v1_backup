# R9E-2A — Practical Garment Knowledge and Decision Intelligence

## Scope and result

One governed development batch added eight limited claims to four existing KE9A rule identities. No garment identities or schemas were created, and no production evaluator, shared recommendation ranking, or customer eligibility behavior was activated. Existing T-shirt, Oxford shirt, chinos and blazer identities were used as scenario inputs; existing overlay term history was preserved.

## Records and claims

| Canonical record | Claims | Bounded knowledge added |
|---|---|---|
| `rule-construction-and-anatomy` | `draft-r9e2a-01`, `draft-r9e2a-02` | Outdoor layer roles depend on activity and weather; a static appearance does not establish movement comfort, and actual garment movement checks are needed when requested. |
| `rule-evidence-confidence-and-limitations` | `draft-r9e2a-03`, `draft-r9e2a-04` | Follow the actual garment’s care label; distinguish body measures, garment measures and size labels, and keep fit unknown when comparable measurements/ease are missing. |
| `rule-garment-identity-and-taxonomy` | `draft-r9e2a-05`, `draft-r9e2a-08` | A category does not establish product specifications; specifically, a T-shirt/chinos label does not prove the item’s fabric performance or finished measurements. |
| `rule-visual-effects-and-appearance` | `draft-r9e2a-06`, `draft-r9e2a-07` | Fabric structure, weight, drape and stretch jointly affect silhouette/movement; jersey, rib and interlock are not interchangeable performance guarantees. |

All claims are `limited`, with input conditions, uncertainty and limitations attached. The claims distinguish category knowledge from product-specific measurements, fabric properties and care instructions.

### Sources accessed

| Source and publisher | Supporting locator | Scope limit |
|---|---|---|
| [Pattern Alteration 1, Guide C-228](https://pubs.nmsu.edu/_c/C228/index.html), New Mexico State University Cooperative Extension | Fit/ease and alteration, lines 21–35 and 65–75 | Ease depends on design, fabric and preference; compare measurements and fit. Examples are pattern-construction guidance, not universal body prescriptions. |
| [Fabric Science for Designers: Drape, Hand, and Stretch Explained](https://www.rmcad.edu/blog/fabric-science-for-designers-drape-hand-and-stretch-explained/), Rocky Mountain College of Art + Design | Weaves/knits, weight and drape, lines 532–583; stretch/recovery, lines 594–609 | Educational design guidance; it does not establish performance for a particular retail item without specifications or inspection. |
| [Layering Basics](https://www.rei.com/learn/expert-advice/layering-basics.html), REI Expert Advice | Layer roles and activity/weather caveat, lines 30–42; warm-weather material guidance, lines 65–70; insulating/shell behavior, lines 74–105 | Outdoor examples only; not a universal office outfit formula or individual comfort guarantee. |
| [Care Labeling of Textile Wearing Apparel & Certain Piece Goods](https://www.ftc.gov/legal-library/browse/rules/care-labeling-textile-wearing-apparel-certain-piece-goods-text), U.S. Federal Trade Commission | 16 CFR 423.2–423.6, lines 27–45 | Supports product-specific regular care instructions; it does not determine an unlabeled item’s care needs. |

## Matched scenario results

The test reused one corpus snapshot and compared authoritative-only, pre-batch development, and post-batch development evaluations. The new claim IDs appeared in the existing K10.1 dimension `claim_refs`. Candidate statuses stayed the same from pre-batch development to post-batch development; no new D6 ranking behavior is claimed. The K10.1 inspection path remains internal and returns `customer_eligible: false`.

| Scenario | Actual customer and item inputs | Authoritative baseline | Pre-batch → post-batch development | New claims traced and practical result |
|---|---|---|---|---|
| Smart-casual office | Office occasion, smart-casual dress requirement; Oxford shirt and chinos; no item measurements or confirmed construction | `supported_with_conditions`; identity resolves, but fit/construction and several item properties are unknown | Same status; no change from this batch | `-01/-02`, `-03/-04`, `-05/-08`, `-06/-07` appear in the construction, evidence, identity and visual-effect dimensions. No garment-specific coordination or fit conclusion was added. |
| Hot-weather breathable request | T-shirt category and “cotton” supplied; comfort goal says hot weather; stretch, breathability, weight and ventilation are absent | `supported_with_conditions`; item-specific material and comfort remain uncertain | Same status; no change from this batch | New identity/visual/evidence claims are traced. The evaluator does not infer breathability or recommend a verified cool-wearing item from cotton/category alone. |
| Unrestricted movement | Chinos category; customer reports walking and wants unrestricted movement; no stretch or garment measurements | `needs_information` | `supported_with_conditions` before and after this batch | The status change from authoritative-only already existed before R9E-2A due to earlier active development knowledge. This batch adds evidence refs but no new movement feasibility result; stretch and fit remain unknown. |
| Layered outfit with bulk uncertainty | T-shirt plus blazer; request says “layer without binding”; garment construction and layer measurements absent | `supported_with_conditions`; construction unknown | Same status; no change from this batch | `-01/-02` and related identity/visual claims are traced. The evaluator does not assert that this particular stack fits or moves comfortably. |
| Personalized fit, measurements missing | Oxford shirt, requested regular fit, physical-fit request; no body or finished-garment measurements | `needs_information` | Same status; no change from this batch | `-03/-04` evidence claims are traced. Both body and garment measurements remain missing; the evaluator asks for evidence rather than inferring fit from the size/category label. |

Claim references are an actual output of the existing knowledge gate and dimension evaluators. For this batch they improve the evidence lineage available to explanations; they do not alter candidate scores, compatibility status or ranking. The shared D6 ranking path was not extended for garments in this task.

## Representation and governance boundary

The fixture workflow accepted updates to four rules whose existing entity kinds are `garment` or `garment_construction`. It rejected direct updates to the `fit`, `material` and `textile` rule entity kinds as outside its current fixture scope. No governance path was bypassed. Their practical topics are represented through the four accepted shared rules; direct enrichment of those narrower rule records remains blocked pending a supported scope.

## Counts and verification

- Before: 489 authoritative documents, 611 active draft overlay records, 1,011 merged active documents, 31 archives.
- After: 489 authoritative documents, 615 active draft overlay records, 1,011 merged active documents, 32 verified archives.
- Batch: `1fa8d5201ee393c1f83d38c75cd812c8efb97d96fc0ee0f75193103657423be5`; four rule updates and eight claims, staged with no governance or record errors.
- Archive integrity: `archive-verify` returned `ok: true`, 32 archives. Corpus `verify` returned 489 base, 615 overlay and 1,011 merged/indexed documents; overlay status remains draft and customer boundary unchanged.
- Focused five-scenario test: **1 passed**. Final affected suite (`test_r9e2a_garment_intelligence.py`, `test_garment_intelligence.py`, `test_garment_guidance_api.py`, `test_garment_evaluation.py`, `test_fashion_evaluation.py`): **70 passed, 1 failed** in 36.15s. The sole failure is the already documented stale published-corpus digest assertion in `test_fashion_evaluation.py::test_corpus_integrity` (expected `ebc7d76e…`, actual `5cf27f67…`); it asserts the unchanged 489-document authoritative corpus and was not modified here.
- The previously documented stale authoritative-digest assertion was not affected or run.

## Readiness

Construction, category-versus-item, and fit-evidence guidance is suitable for controlled development evaluation with explicit uncertainty. Personalized physical fit, garment-specific comfort, and hot-weather performance remain conditional on actual product properties and user/garment measurements. No footwear, accessory or appearance work was performed.
