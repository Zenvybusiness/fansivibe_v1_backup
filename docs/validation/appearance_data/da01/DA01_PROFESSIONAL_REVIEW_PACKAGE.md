# DA-01 professional review package

**Review only.** This packet covers two draft candidate records, 10 rules selected from the ADI-04D queue, and three existing supporting rule documents outside that queue. It contains no approval, receipt, trust configuration, publication or gate change.

## Candidate specifications

- **French Crop** — `hair-french-crop`, `term-hair-french-crop` v1, draft. Compact forward top and defined forward fringe; blunt/soft edge variants. Side transition and back/nape are separate choices. Texture, density and exact length are unspecified.
- **Short Boxed Beard** — `grooming-short-boxed-beard`, `term-grooming-short-boxed-beard` v1, draft. Short close cheek/jaw/chin coverage; squared outline and defined edge/neckline. Exact length, density threshold, taper and moustache connection are not universal facts.

See the two candidate requirement JSONs for fact-by-fact support, conditions, limitations, source links and review status.

## French Crop V2 views

Files are 1024×1024 WebP; original PNGs are 1254×1254. The displayed back and side transitions are one example, not fixed canonical requirements.

![French Crop front](../adi03a_assets/hair-french-crop/v2/front.webp)
![French Crop back](../adi03a_assets/hair-french-crop/v2/back.webp)
![French Crop left](../adi03a_assets/hair-french-crop/v2/left.webp)
![French Crop right](../adi03a_assets/hair-french-crop/v2/right.webp)

## Short Boxed Beard V2 views

Files are 1024×1024 WebP; original PNGs are 1254×1254. The neckline view was retained per the earlier user direction.

![Short Boxed Beard front](../adi03a_assets/grooming-short-boxed-beard/v2/front.webp)
![Short Boxed Beard neckline](../adi03a_assets/grooming-short-boxed-beard/v2/neckline.webp)
![Short Boxed Beard left](../adi03a_assets/grooming-short-boxed-beard/v2/left.webp)
![Short Boxed Beard right](../adi03a_assets/grooming-short-boxed-beard/v2/right.webp)

**Material visual blocker:** the beard V2 front and neckline views show eyes, nose and lips, contrary to the prior faceless-mannequin specification. A reviewer must decide whether they are unsuitable for the planned reference use. No replacement images were generated. Also, the old visual manifest contains a stale statement that individual files are 617×617; local files and manifest file entries are 1024×1024. Have the existing manifest owner correct this inconsistency before relying on it.

## Questions for barber/grooming review

1. Do all four views show one consistent candidate construction, including front, both profiles and back/neckline boundary?
2. Is the French Crop compact and forward-directed, with a defined fringe, and are edge and side/back finish clearly marked as variants?
3. Do texture, curl contraction and cowlick notes stay conditional and avoid automatic exclusions or face-shape claims?
4. Does the beard visibly show the stored cheek/jaw/chin coverage and a squared rather than rounded/pointed outline? Is moustache connection part of the identity or just this render?
5. Are cheek and neckline boundaries technically plausible across angles, and are the exact edge positions correctly left to the customer/barber?
6. Is the face-detail issue unacceptable for the faceless mannequin requirement?
7. Are any source-derived statements about density, measurements, grow-out duration, routine time or personal suitability too strong?
8. Are generated-image disclosure, permission and intended use clear enough for the proposed customer-facing context?

## Focused professional benchmark preparation

These five cases reuse the existing appearance assets and synthetic inputs. They are review inputs only; no expected professional answers or accuracy score are supplied.

| Case | Existing input | Review focus |
|---|---|---|
| 1. Construction identification | French Crop v2 and Short Boxed Beard v2 views above | Identify the depicted construction and whether all views agree; note boundaries that are unclear. |
| 2. Conditional fringe feasibility | `ADI04A_DECISION_SCENARIOS.json`, `H07_forward_growth_cowlick` | Assess what the reported forward direction/cowlick permits or leaves unresolved; explain the relaxed dry-fall and fringe-edge check. |
| 3. Constraints and missing information | `backend/scripts/hairstyle_short_crops_fixture.json` | Separate confirmed curl preference from estimated texture; preserve zero styling time and excluded very-short sides; identify what front reach/fall remains unknown. |
| 4. Regional beard observations and alternatives | `backend/scripts/grooming_pilot_fixture.json` | Check visible regional coverage, protected moustache and chin-focus goal; describe whether an alternative changes cheek or mouth-corner construction. |
| 5. Protected-region substitution | `DA03B_ALTERNATIVE_SCENARIOS_AND_RESULTS.md`, scenario 3 | Assess whether the proposed beard alternative preserves the protected region; record why it passes, is conditional, or is withheld. |

Complete one review record per case:

- Reviewer name, qualification/registration and review date: **pending**
- Observed construction and evidence: **pending reviewer input**
- Missing or unobservable customer/candidate facts: **pending reviewer input**
- Descriptive explanation and any conditional feasibility judgment: **pending reviewer input**
- Explicit constraints preserved and alternative trade-offs explained: **pending reviewer input**
- Limitations, disagreement and recommended claim correction: **pending reviewer input**

These records do not authorize ranking, approval receipts or release. Unknown data must remain unknown; the reviewer supplies all professional judgments.

## Evidence and use rights

The candidate JSONs list the source URLs and what each supports. The Codex image-generation provenance is `synthetic_illustration`; creator is unset; permission is `unknown`; internal use, publication and training are `pending`. Images are illustration only, never professional evidence. Before any use beyond internal review, the existing FFO usage decision must assess the tool/source terms for the exact scope (internal review, customer display, publication and/or training). Do not infer permission from the manifest. Customer-visible use must disclose AI generation. No training permission is presumed.

All included candidate terms and rules remain draft. Several rules contain limited or unknown claims; `is_rankable` currently requires every rule claim to be supported. A narrower claim or revised content needs a new FFO version and fresh review. Combined appearance, footwear pairing and all unrelated K9–K13 rule sets are excluded.
