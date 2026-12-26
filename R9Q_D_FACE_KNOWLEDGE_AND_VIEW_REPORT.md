# R9Q-D — Face Knowledge and View Quality Closure

## Result

The active resolver-backed readable view and SQLite index now use the verified resolver inventory as their expected set. Build passed with **1,002 documents, 1,002 readable JSON files, 1,002 SQLite documents, and 1,002 FTS documents**. Readable and database document bodies matched the active resolver exactly. Held/superseded documents are absent because the view is built from active resolver output; batch metadata now references active batches only.

The face evidence review found useful, bounded knowledge, but **no new FFO face records were ingested**. The exact record-type and governance blocker is in [Face ingestion blocker](#face-ingestion-blocker). The reviewed material below is a candidate collection register, not a corpus record inventory. No face record IDs, claims, relationships, or rules were created or retrieved.

## KE5 state and supported record path

- Existing User Model canonical values are `oval`, `round`, `square`, `heart`, `diamond`, and `rectangular` (with `rectangle` normalized to `rectangular`). These are profile values, not FFO term IDs. No matching canonical face terms exist in the active FFO corpus.
- KE5 A01 already has six face-shape descriptors in a collection-only register. KE5 A02 (proportions) and A07 (symmetry) remain collection-only absent an approved named measurement protocol. Forehead/landmark notes are also collection-only unless represented as claims on an approved linked target.
- The knowledge-document schema allows general rule/term types but has no face schema or face retrieval contract. The workbook importer explicitly rejects `01_Face` with `RG-01/AD-1: face characteristics have no FFO entity representation; linked completion only`.
- The recorded K5-D1 route permits descriptive linked completion on existing KE6/KE7 records and rule conditions. K5-D5 keeps standalone face retrieval closed. K5-D14's specific follow-on authorization is limited to A10; this request does not authorize minting standalone face identities or rule records. A face record cannot be made valid by assigning `entity_kind=hair` or `grooming` to face-only content.
- No face record was added by a raw GG/ archive path. That would evade the importer and the stated architecture decision. No existing style, hair, or grooming identity was relabeled as a face identity.

## Verified evidence and candidate collection register

These are 21 candidate knowledge units for a future approved representation. The facts and limits were checked against the cited source content; **none are stored as FFO claims**.

| # | Candidate unit | Evidence class and verified content | Limit / disposition |
|---:|---|---|---|
| 1 | Oval label | University of Kentucky Extension lists “oval” as a stylist face-shape category and describes a longer-than-wide outline. | Professional vocabulary only; no universal 1.5 ratio retained. |
| 2 | Round label | The Extension describes a roughly equal width/length outline and fuller cheeks. | Approximate visual category, not a measured threshold. |
| 3 | Rectangular/long label | The Extension describes a longer outline with relatively straight sides and a squared jaw/chin. | Source uses “rectangular”; other curricula split “long” and “rectangle.” Do not force label equivalence. |
| 4 | Square label | The Extension describes a square jaw/hairline and fuller sides. | Stylist descriptor only. |
| 5 | Heart label | The Extension describes an upper/temple-wide outline narrowing toward the chin. | Style taxonomy, not a biological class. |
| 6 | Diamond label | The Extension describes cheekbone width with narrower forehead, chin and jaw. | Style taxonomy; no claim about bone projection or anatomy from a photo. |
| 7 | Pear label | The Extension describes a narrower forehead and wider jaw with a rounded chin. | Not one of the six current User Model values; do not mint or map a new identity without approval. |
| 8 | Category-set variation | Kentucky Extension uses seven labels including pear; the South African barbering curriculum uses varying lists across its face-shape sections. | Evidence that these are practical taxonomies with differing partitions, not a single canonical classification. |
| 9 | Relative length and width | Styling references compare visible overall length and width. | Useful descriptive language only; no universal ratio or “ideal” proportion is established. |
| 10 | Forehead width | Styling references describe a forehead as narrower or wider relative to the cheek/jaw outline. | Frontal view only; hairline, hair coverage, angle and lens can obscure the boundary. |
| 11 | Cheek width | The Extension describes cheekbones as the widest visible area in its diamond example. | Do not infer cheekbone prominence or skeletal structure from an occluded/angled image. |
| 12 | Jaw width/outline | The Extension distinguishes a wider lower jaw and squared versus rounded visible jaw outlines in its categories. | A visual contour descriptor, not bite, bone, health, or gender inference. |
| 13 | Chin contour | The Extension's examples include rounded, small/pointed, and squared chin descriptions. | Visible contour only; no ideal chin shape. |
| 14 | Facial asymmetry exists | Ercan et al. report asymmetric landmark distances in a study of 321 young healthy subjects using 2D images and a defined landmark method. | The study sample and method do not set a per-person normality threshold or an appearance score. |
| 15 | Asymmetry is not a defect label | The study's measured asymmetry is descriptive variation in its sample. | Never use symmetry as attractiveness, suitability, or correction target. |
| 16 | Landmark protocol matters | The asymmetry study uses specified anatomical landmarks and distance analysis. | It does not validate casual visual measurements or an app's face-shape classifier. |
| 17 | 2D and 3D measurements differ | Anas et al. compared images and 3D scans of 150 northern Nigerian participants; the reported overall ICC was 0.26 and authors said methods were not interchangeable. | Result is method- and sample-specific; do not apply its numerical differences to styling or individuals. |
| 18 | Measurement standards are not unified | A 2024 systematic review of lower-face/lip anthropometry in Caucasian adult populations states measurement/reporting systems are not sufficiently unified and results from different methods are not interchangeable. | Lower third/lip scope and population are narrow; not a universal full-face reference. |
| 19 | Hairstyle volume relationship | The South African barbering teacher guide offers height/width placement examples for round/long face categories. | Professional styling heuristic, not validated compatibility or a recommendation for a person. |
| 20 | Hairstyle consultation factors | The barbering guide also names hair-growth patterns, lifestyle and client consultation; Kentucky Extension names personal characteristics/lifestyle. | Contextual professional practice; no hairstyle is prescribed by face label alone. |
| 21 | Beard outline example | Existing R9Q-C Beardbrand source gives one round-face example (shorter sides, more chin length). | Commercial editorial heuristic already retained as limited in `rule-beard-volume-placement`; no growth, density, or universal suitability claim. |

### Sources actually accessed

- [University of Kentucky Extension, “Face Shapes”](https://publications.mgcafe.uky.edu/sites/publications.ca.uky.edu/files/fcs2847.pdf), pp. 2–3; page text around lines 32–51, 64–84. It supplies salon vocabulary and visual examples, while also making broad style prescriptions that were **not** adopted as facts.
- [South African Department of Education, Hairdressing Technology Teacher Guide, Year 3 Barbering](https://www.education.gov.za/Portals/0/Documents/Manuals/Occupational%20Subjects/Year%203/Hairdressing%20Teacher%20Guide%20BARBERING%20Y3.pdf), consultation/face-shape section around pp. 19–23 (tool lines 533–562 and 1609–1617). Used only for occupational styling heuristics and the importance of consultation/growth patterns.
- [Ercan et al., “Facial asymmetry in young healthy subjects evaluated by statistical shape analysis,” Journal of Anatomy (2008)](https://pubmed.ncbi.nlm.nih.gov/19094182/), abstract. Landmark method and sample size were inspected.
- [Anas et al., “A comparison between 2D and 3D methods of quantifying facial morphology,” Heliyon (2019)](https://pubmed.ncbi.nlm.nih.gov/31338446/), abstract; also indexed full-text excerpts from [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6579906/). Method comparison and stated non-interchangeability were inspected.
- [Winiarska et al., lower-face/lip anthropometry systematic review and meta-analysis (2024)](https://pubmed.ncbi.nlm.nih.gov/38467850/), abstract. Population and lower-face scope were retained as limitations.
- [Beardbrand, “A Breakdown of Styles for Face Shapes”](https://www.beardbrand.com/blogs/urbanbeardsman/shape-beard), the same commercial source already inspected in R9Q-B and retained only for its one example.

No exact ratio, face ranking, ideal face, general “best hairstyle,” or universal beard/face compatibility claim was collected for ingestion. The professional sources contain opinions and simplified diagrams; those statements remain styling heuristics. The technical studies describe their measured samples and do not validate fashion suitability.

## Final evaluator boundaries

The current resolver index confirms these unresolved records remain draft and cannot pass customer-evidence/rankability gates:

| Concern | Current record and state | Boundary |
|---|---|---|
| Personal-color suitability | `rule-color-personal-harmony`: draft, three `limited` claims, no numeric confidence; `is_customer_evidence=false`, `is_rankable=false`. | Preference and general palette heuristics cannot be presented as a verified flattering-color result. |
| Footwear comfort | `rule-comfort-movement-and-practicality` has limited/general comfort guidance; flip-flop is a draft construction relation, not comfort evidence. | Category/style alone does not establish cushioning, fit, support, or comfort. No customer-evidence eligibility. |
| Beard suitability | `rule-beard-volume-placement`: draft, claim `limited`, no numeric confidence; `is_customer_evidence=false`, `is_rankable=false`. | The Beardbrand example is not a beard-growth or personal-suitability fact. |
| Live trends | K14 records are draft methodology rules with limited claims; no current observation record was found. `is_customer_evidence=false`, `is_rankable=false`. | Do not emit a “trending now” result or current trend metric from static guidance. |

All 586 active overlay records are draft; the customer projection remains unchanged. These development records remain non-customer evidence even in a development resolver. A caller deliberately bypassing the lifecycle/rankability checks would be outside the controlled evaluator contract.

## View and archive verification

- `dev_knowledge_view.py build`: passed; **1,002** active resolver documents, **1,002** view files, **1,002** SQLite document rows, **1,002** FTS document IDs; exact equality for complete document bodies and IDs; customer boundary unchanged.
- `stats`: 1,002 documents, 23 domains, 502 terms, 308 rules, 181 relationships, 11 aliases, 749 unique evidence references and 2,079 claim-evidence links.
- `search`: held backpack relation returned 0 rows; a phrase search for the held Indian-versus-Western record did not return that record (it returned one unrelated dress-code rule due token overlap); direct inspection of the two held IDs is absent. Superseded records are not in the FTS inventory.
- `inspect`: active beard rule returned its narrowed draft claim and evidence ID; `inspect --domain face` returned 0 documents, as expected under AD-1.
- `archive-verify`: **24/24** archives passed; `dev_knowledge.py verify`: **586 overlay / 1,002 merged**, all overlay drafts, customer boundary unchanged.
- Focused tests: the seven-file batch reported **160 passed, 4 skipped, 1 failed** because `test_migration_head_is_current_single_revision` resolves the Alembic folder relative to the backend working directory. Rerunning that exact test from `backend/` passed (**1 passed**). The other 160 tests passed. Pytest also warned that its cache directory is not writable; execution completed.

## Readiness

The view builder, SQLite resolver view, archive history, search exclusion, and existing quality boundaries are ready for R9C. Face terminology and evidence are researched and documented, but face-specific corpus retrieval is **not** ready. To add standalone face records, founders/architecture must first change K5-D5/AD-1 and define a face representation/retrieval path. Proportion and symmetry records additionally require K5-D11's named measurement protocol. Until then, keep the candidate register collection-only and use only already-authorized, scoped linked KE6/KE7 descriptive completion.
