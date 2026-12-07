# K7.V2B — Textured quiff reference specification

**Research and specification only · 2026-12-04.** Scope is exactly `hair-textured-quiff` and one prospective set of four views. The reference specification is ready for review. No new pilot image, model release, commercial license, qualified sign-off or visual measurement exists.

## Existing profile and canonical identity

[The canonical term](../../../backend/app/data/ffo/knowledge/documents/term-hair-textured-quiff.json) is revision 1, draft, with unknown numerical provenance confidence. Its family is `lifted` and construction class is `cut_and_finish`. It describes upward front direction, front volume and separated top, with side connection explicitly unset. Its variation axes are volume, transition, finish and regional length. The existing adapter resolves it internally and projects six pins. [Knowledge architecture](../KNOWLEDGE_ARCHITECTURE.md#module-3-k77b3--internal-hairstyle-profile-adapter) · [K7.8B candidate 16](K7_8B_HAIRSTYLE_CATALOG_RESEARCH.md#3-lifted-hairstyles) · [K7.V1 visual investigation](K7_V1_SHARED_VISUAL_DATASET_INVESTIGATION.md)

**Working identity:** the front rises from the hairline and carries the strongest visible lift. The textured variant displays separated groups or ends on the front and top. A natural wave can contribute movement, while cutting and styling can also produce separation. A curl classification alone does not establish this identity. A front-to-crown shortening relationship supports the chosen example, but is not a universal measurement or condition. Confirm by localized front elevation and visible separation, with sides treated as an independent axis.

| Related term or axis | Boundary |
|---|---|
| Classic quiff | Shared front-centered lift. GATSBY allows a loose, finger-set classic with gradual sides. Solod contrasts the textured variant with a smoother, shinier classic. Keep “classic” distinct as a source-specific comparison. |
| Pompadour | Front lift continues into a more continuous backward roll or elevated sweep over the top. Shine alone is an unreliable discriminator. Some quiffs also sweep backward. |
| Brushed-up top | Upright direction is distributed over more of the top. A front-led peak distinguishes this brief. |
| Textured crop | Surface separation can occur in both. A compact top arranged into a forward fringe gives a different direction and coverage. |
| Fade, taper, undercut | Optional transition choices. Blended and disconnected quiff examples exist. The selected instance uses a soft blend and low edge taper. |
| Alternative terminology | “Piecey quiff” or “quiff with a separated top” are useful descriptions when scoped to construction. “Modern quiff” varies by source and can imply disconnection. No new alias or exact equivalence is proposed. |

The operational `textured_quiff` card shares top movement and vertical emphasis. Its face-shape statements, product recipe, fixed maintenance copy and score seed are operational content, not sourced requirements for this specification. Its connection to the canonical term remains **related**. No factual contradiction requires a canonical edit. A future profile variation could encode the selected blend if it receives qualified review, while leaving the canonical default open. [Operational catalog](../../../backend/app/data/catalog.py)

## Professional source register

Written sections and source image/video descriptions were consulted **2026-12-04**. The review compares professional examples. It does not establish general hold, appearance suitability, or a licensed set of images. No source-specific reuse rights or subject release for this pilot were verified.

| Source | Section and specific support | Limits and visual material |
|---|---|---|
| [CADMEN Barber Academy · The Quiff: How to Wear It and What It Requires](https://academy.cadmen.ca/post/mens-quiff-hairstyle-guide) | Opening and pompadour comparison describe forward-local height rising and flowing back, with a softer outline. Styling discussion supports directed air and clay/paste for shape and separation. | Academy's description tends toward backward flow, whereas other source examples allow diagonal travel. Examples and technique descriptions do not establish mandatory tools, a specific dry hold, or a licensed four-view set. |
| [Evgenii Solod / Manhattan Barbershop · Textured Quiff: How to Ask for It, Style It and Keep It](https://www.manhattanbarbershopny.com/post/textured-quiff) | Opening, classic comparison and cut discussion support a front-led, piece-separated dry finish, a tapered-side example, and cut-based texture combined with styling. | Commercial practitioner example. Do not carry its quantity, daily time, suitability or service interval claims into the specification. Page labels a working barber image. No matched set or reuse grant verified. |
| [Deja Vu Barbershop · Textured Quiff: A Scissor Cut That Still Reads Professional](https://dejavubarberss.com/textured-quiff-haircut/) | Side variants and “How to ask” describe keeping the front longer, shortening toward the crown, scissor taper as one option, and tapered neckline. | Scope is the shop's method; other variants and finishing methods apply. Ignore advertised lengths/guards, service prices, hold and visit intervals. Images are described on the article. No matched-view license verified. |
| [GATSBY · 9 Quiff Hairstyles & Essential Styling Guide](https://www.gatsbyglobal.com/en/technique/essential-guide-quiff-hairstyles-men-variations-styling/) | Quiff vs Pompadour, Classic Quiff, Disconnected Quiff and styling steps support localized lift, optional diagonal or backward direction, variable joins and separation by fingers/products. | Brand advice. Its classic label can describe a flexible, lightly set finish. The page contains multiple labelled style illustrations; they are different examples, not a verified matched set. |
| [Joth Davies / Wahl UK · How To: Pompadour](https://www.wahl.co.uk/content-hub/product-guides/how-to-pompadour/) | Crown-to-front guide and styling steps provide a comparator for a more continuous backward shape, including a connected variant. | One professional demonstration. Comparison supports shape distinctions, not a universal definition based on finish. Tutorial visuals have no verified pilot grant. |
| [CADMEN Barber Academy · The French Crop](https://academy.cadmen.ca/post/barbershop-french-crop-cut) | Defining features and adjacent style comparison support the forward top and fringe distinction. | Educational example, not an absolute naming boundary. No matched illustration license verified. |

The [Andis Textured Quiff and Skin Fade listing](https://andis.com/BarberStylistEducation/VideoDetail?EduItemID=1438) was checked as a possible instructor example. The returned page did not provide enough stable detail to verify the named tutorial's construction. It is a follow-up lead only. No clips or assets were acquired.

## Selected variation and regional construction

**Selection:** moderate front-focused lift, softly swept upward and a little backward, with visible loose separation on a low-sheen dry top. Retain the longest practical section toward the front and reduce toward the crown. Use shorter, connected scissor-blended sides and a soft low taper at the sideburns and nape, with no skin-exposed band. Preserve a soft natural organization without a hard part. Keep crown current growth direction, modest volume and a connected rear silhouette. This combines documented practitioner choices rather than purporting to reproduce a source subject. The moderate lift and blended outline make front elevation, perimeter and crown continuity readable from every viewpoint while constraining independent choices.

| Region | Identity or comparison requirement | Selected instance | Options and unknowns |
|---|---|---|---|
| Front and fringe | Strongest lift near the front; visible separation; compare dry reach and hold | Up and softly back, modestly separated ends; some forehead and readable front boundary; no overhead roll | A diagonal lift or larger/smaller peak can still read as a quiff. Individual hairline, dry reach and hidden root direction require observation. |
| Top | Separation needs to be visible somewhere on the front/top; map volume relative to front | Longest toward front, shorter toward crown; low-sheen, piece-separated, loosely arranged backward; fullness diminishes away from front | Natural movement or styling may produce the texture. Exact lengths, layers and cutting method cannot be inferred from the finish. |
| Left side | Side contrast and join should be documented independently | Shorter than upper shape, continuous scissor blend, soft low sideburn taper, ear outline visible | Fade/undercut allowed in other variants. Ear exposure, sideburn boundary and beard connection vary by wearer. |
| Right side | Check actual side geometry and direction instead of copying left | Same low blended transition design, ear outline visible; no hard part; slight natural strand asymmetry acceptable | The actual split may differ. No expectation of perfect bilateral symmetry. |
| Crown | Distinguish crown lift and natural growth from the front peak | Less lift than front; bends with resting whorl and connects into rear shape | Whorl location and actual spring require practitioner or wearer confirmation. |
| Back and nape | Document connection and perimeter separately from side transition | Shorter rear/nape connected to crown, soft tapered neckline following natural perimeter; no hard block | Taper is a selected variant. Exact length, grades, future growth and hidden section guide remain unknown. |

**Editorial controls:** use naturally dark-brown hair with enough tonal separation under soft light, neutral mid-grey background, neutral pose, and plain nonreflective clothing. A bare neckline and clear sideburn area improve legibility. Neither hair color, skin tone, face shape, gender, beard absence nor clothing defines the style. Avoid flattening darker hair with lighting. No exact centimetres or guards prescribed.

## Physical feasibility and User Model mapping

[Current hair fields](../../../backend/app/domain/current_hair_beard.py) · [Optional hair scalars](../../../backend/app/domain/style_scalars.py) · [Run observation registry](../../../backend/app/domain/hair_beard_observations.py) · [Preference storage](../../../backend/app/application/users.py) · [OwnerContext](../../../backend/app/domain/owner_context.py)

| Input | Existing field or observation | How it would be used |
|---|---|---|
| Current length | `hairLengthCategory`, optional `hairLengthCm`; run may estimate category | Context only. A single representative measurement does not establish front-to-top reach. |
| Usable regional dry reach and hold | Missing typed field; temporary direct observation/question | Core check for this variation. Ask whether the released dry front can lift and settle slightly back, and where it stops. Check the crown independently and distinguish styled reach from its usual resting position. |
| Natural texture and strand thickness | `hairType` describes curl pattern and can be estimated per run. `hairTexture` is a manual fine/medium/coarse thickness descriptor | Conditional input to rebound and hold. Neither establishes feasibility alone. |
| Density and visible coverage | `hairDensity` is optional and may be estimated. `hairCoveragePattern` is manual and broad | Check usable front material and side visibility. Never infer a health cause. |
| Growth direction and cowlick | Manual `hairGrowthDirection`, `cowlickPresent` | Broad context. A local direction and whorl position still need a temporary check if they affect the finish. |
| Current haircut and relevant hairline | `currentHairstyleId` is an operational choice where known; `hairlineBoundaryShape` may be a run estimate | Ask about actual side-to-top join and front outline where they constrain a change. Hairline shape informs visible exposure, not suitability. |
| Styling preferences and goals | `appearanceGoals`, dislikes, restrictions and boundaries; ask about direction, heat, products, ease and finish | Preference and practical constraints, separate from ability to achieve the cut. |
| Styling and maintenance allowances | `dailyStylingMinutes`, `weeklyMaintenanceMinutes`, `maintenancePreference` | Compare willingness and time against the wearer's observed routine. No dataset time estimate. |
| Comfort, tools and concerns | Owner lifestyle comfort/restriction signals where supplied; temporary question for response to heat, product or brushing | Optional until it changes the technique choice. Actual comfort is self-reported. |
| Face shape or editorial color | Existing face observations and optional color where relevant to description | Not a construction prerequisite. Do not gate or claim suitability from either. |

When an image estimate exists, retain its run-scoped uncertainty unless explicitly accepted. Hair type/density may appear in AI context. Detailed hair fields are not deterministic quiff eligibility inputs in the existing operational scorer. No proposed field persistence or mandatory questionnaire. Separate physical requirements, visual outcome, preference and practical effort.

## Visual effects, maintenance and reversible options

Front lift raises the visible upper-front outline under matched pose and camera. Reduced side volume can increase apparent vertical emphasis relative to lateral width. Crown lift is a separate variable, so the K6 crown rule cannot be read as direct front-height evidence. The lifted fringe can expose more forehead or hairline than a forward fringe where the section reaches; diagonal pieces can preserve partial coverage. Separated bundles and lower gloss can make the arrangement easier to read under controlled light, but the result depends on texture, density, contrast and styling. None of these comparisons proves face-shape compatibility or attractiveness.

Check dry fall first. Use fingers to test a modest reversible lift or diagonal arrangement. If acceptable to the wearer, directed air or brush can help set roots. Styling cream, clay or paste can provide shaping, separation or hold, depending on formulation. A more sculpted finish may need additional tools or work; observe rather than assigning a duration. Upkeep has separate jobs: refresh ear/sideburn/nape outline, restore blend or taper if desired, and retain or reshape the working front/top. Decide from actual growth and desired outline. Reversible options include a lower quiff, softer diagonal sweep or natural fall. A crop can retain some textured finish with more forward coverage, but changing construction can remove length. A fuller backward sweep needs additional usable top and crown reach and may be deferred during grow-out.

## All six actual profile claim references

These are exact repository statements and pins. Role, support and lifecycle are reported as stored. A resolved reference verifies document integrity. It does not constitute professional review or approval.

### Q1 · construction

- Pin: `rule-hairstyle-lifted-quiff-construction@1#lifted-quiff-construction`. Essential · **supported** · rule lifecycle **draft**. [Rule record](../../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-quiff-construction.json)
- Actual statement: A quiff concentrates lift at the front. A blended version changes length more gradually into the sides and back. A disconnected version preserves a more abrupt step. Separated ends on top are one possible finish.
- Applicability: Quiff, blended and disconnected sides construction examples. family = Lifted styles · hairstyle = Quiff, blended and disconnected sides · assessment = Check whether the front can be directed upward in its usual dry state and compare the join between top and sides.
- Limitations: Front lift is separate from crown lift. Available front length and growth direction affect how it holds. The retailer illustrates optional drying and product finishes. A skin fade, undercut and matte finish are not required for every quiff. Uncertainty: The finished height and effort depend on the actual hair and routine.
- Evidence: [Classic Quiff, Disconnected (Modern) Quiff and The DIY Quiff Styling Process](https://www.gatsbyglobal.com/en/technique/essential-guide-quiff-hairstyles-men-variations-styling/)
- Pilot relevance: Core of the instance. The specific blend and low sheen remain selected choices.

### Q2 · feasibility

- Pin: `rule-hairstyle-lifted-style-dry-hold-check@1#lifted-style-dry-hold-check`. Optional · **limited** · rule lifecycle **draft**. [Rule record](../../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-style-dry-hold-check.json)
- Actual statement: Compare what the dry hair can hold before selecting a lifted finish. A finger-separated quiff can concentrate lift at the front. A brush-up distributes upward direction through more of the top. A pompadour relies on a raised front continuing into a backward sweep, so usable length and control matter beyond the hairline.
- Applicability: Front-focused quiff, brushed-up top and raised backward pompadour construction and dry assessment. family = Lifted styles · hairstyle = Front-focused quiff, brushed-up top and raised backward pompadour · region = Front roots, top and crown · assessment = Check the dry front independently from the crown. Compare finger-set modest lift, brushed-up top and brush-directed backward sweep.
- Limitations: If the available length cannot support a backward sweep, compare modest front lift or follow the settled natural direction. A finger-set preview avoids heat and shows whether extra styling is needed. Use drying and a brush to shape a more controlled finish only where acceptable. Clay, paste or pomade provide different separation and hold. Density and growth direction limit the result. Uncertainty: No product, technique or length guarantees hold. Lower effort is relative to the desired finish and the person's routine.
- Evidence: [Classic Quiff and The DIY Quiff Styling Process, fingers, drying and hold](https://www.gatsbyglobal.com/en/technique/essential-guide-quiff-hairstyles-men-variations-styling/) · [Pompadour steps 5–6 and 13, fringe-to-crown guide and combed finish](https://www.wahl.co.uk/content-hub/product-guides/how-to-pompadour/) · [Brush Up Quiff and Brush Up Pompadour](https://bookofbarbering.com/brush-up-hairstyle/)
- Pilot relevance: Dry feasibility check for front, top and crown; neither image colour nor face shape substitutes for it.

### Q3 · visual effect

- Pin: `rule-hair-crown-side-volume@1#hair-crown-side-volume`. Optional · **limited** · rule lifecycle **draft**. [Rule record](../../../backend/app/data/ffo/knowledge/documents/rule-hair-crown-side-volume.json)
- Actual statement: With the sides held close, added crown lift can give the hair silhouette more vertical emphasis. Retaining fullness at the sides can give its outline more lateral emphasis.
- Applicability: hair description for top and lateral hair silhouette. comparison = Compare dry styles from the same viewpoint with other framing elements and camera setup held steady.
- Limitations: Crown lift and lift at the front are separate. Hair length, texture and compression affect how much volume is visible. S01 uses restrained top fullness in a broad-forehead example. S07 uses height in a heart-shaped example. These categories and aims have not been shown to be equivalent. The comparison concerns the hair outline and supplies no anatomical measurement or face-shape prescription. Uncertainty: The sources teach styling conventions. The perceptual effect and its magnitude have not been established in matched comparisons.
- Evidence: [Printed p. 29, discussion of hairstyle and facial shape](https://blendedlearning.bharatskills.gov.in/pluginfile.php/30120/mod_resource/content/1/Basic%20Cosmetology%20NSQF%2C%20Week-16.pdf) · [Printed pp. 55–56, face and head shape guidance](https://www.education.gov.za/Portals/0/Documents/Manuals/Occupational%20Subjects/Year%203/Hairdressing%20Teacher%20Guide%20BARBERING%20Y3.pdf?ver=2022-03-18-115710-000#page=55) · [Printed p. 37, finishing styles in the forward graduation unit](https://www.um.edu.mt/media/um/docs/directorates/matsec/syllabi/2025/seac/SyllabusSEAC08HairdressingandBeauty2025v3.pdf#page=38)
- Pilot relevance: Related conditional silhouette comparison only, because selected front lift differs from crown lift.

### Q4 · styling

- Pin: `rule-hairstyle-feasibility-daily-direction-reset-and-lift@1#daily-direction-reset-and-lift`. Optional · **limited** · rule lifecycle **draft**. [Rule record](../../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-daily-direction-reset-and-lift.json)
- Actual statement: Compare a finger reset along natural fall with rewetting and combing or brushing the regions that must change direction. Keep the work local if only the fringe or part needs resetting. A larger raised sweep can require sectioning, directed airflow and hold. If the front is too short to reach, compare local lift or a softer sweep following growth rather than trying to force the full direction.
- Applicability: Internal cross-family draft guidance for Crop, lifted, parted, swept and pixie arrangements. topic = Daily preparation · hairstyle = Crop, lifted, parted, swept and pixie arrangements · assessment = Check original part, front growth direction, crown whorl, side and nape fall, and the dry front or top reach before selecting a refresh technique.
- Limitations: A directional set is temporary. This comparison does not establish which technique lasts longer, how much heat is needed or how long the routine takes. Distinguish a chosen style from growth at the root. Source usage assessment for publication is pending. The cited material supports original internal drafting. Uncertainty: Apply only where the starting observations and wearer constraints are established. Comparative effort and individual outcomes are uncertain.
- Evidence: [How to Blow Dry Bangs with a Cowlick and How to Round Brush Your Hair Away from Your Face](https://www.samvilla.com/blogs/hair-tutorials/blow-drying-techniques) · [Side-Sweeping Fringe and What About Cowlicks](https://www.samvilla.com/blogs/hair-tutorials/double-identity-side-sweeping-fringe-and-chunky-textured-fringe-2-ways-to-cut-bangs) · [Written fringe, face-frame and finish steps](https://www.samvilla.com/blogs/hair-tutorials/rock-haircut-refresh)
- Pilot relevance: Supports local restyling before heat and stronger hold are considered.

### Q5 · transformation

- Pin: `rule-hairstyle-transformation-crop-to-quiff-to-backward-lift@1#crop-to-quiff-to-backward-lift`. Optional · **limited** · rule lifecycle **draft**. [Rule record](../../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-crop-to-quiff-to-backward-lift.json)
- Actual statement: Try a small front lift or a diagonal quiff on the existing cut. It can reveal more forehead without removing fringe. For a fuller backward lift, preserve mid-top continuity and the front while any short region gains usable reach. Keep a localized quiff during that stage if it still meets the volume goal.
- Applicability: Internal draft transformation comparison for Crop and lifted styles. family = Crop and lifted styles · starting = Forward textured crop or front-focused quiff · goal = More exposed forehead and a raised front, optionally flowing backward into a pompadour · assessment = Compare dry fringe reach and hold after release, then check how far the mid-top and crown can carry a backward direction. Observe front growth and density.
- Limitations: A localized quiff changes the silhouette and leaves less backward volume than the pompadour example. Test natural fall with fingers first if heat or product is constrained. No timing or universal minimum length is established. Source usage assessment for release remains pending. Uncertainty: This is a conditional pathway based on documented examples. Wearer preference, timing and individual results require separate assessment.
- Evidence: [Quiff definition and styling](https://academy.cadmen.ca/blogs/b/barber-quiff-hairstyle) · [Classic pompadour, top guide and blow-dry finish](https://www.wahl.co.uk/content-hub/product-guides/how-to-pompadour/) · [Side-Sweeping Fringe and What About Cowlicks](https://www.samvilla.com/blogs/hair-tutorials/double-identity-side-sweeping-fringe-and-chunky-textured-fringe-2-ways-to-cut-bangs)
- Pilot relevance: Links front exposure goal and a shorter/lower lift during growth; not a commitment to the fuller backward alternative.

### Q6 · maintenance

- Pin: `rule-hairstyle-feasibility-outline-transition-and-top-upkeep@1#outline-transition-and-top-upkeep`. Optional · **limited** · rule lifecycle **draft**. [Rule record](../../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-outline-transition-and-top-upkeep.json)
- Actual statement: Ask which aspect has changed before refreshing a short cut. An outline touch-up can restore a boundary. Restoring a faded or tapered transition requires work across a blend, and reshaping the top or fringe is another decision. If recurring edge work is impractical, discuss a softer outline while retaining the preferred top length.
- Applicability: Internal cross-family draft guidance for Short cuts, crops and shorter sides on lifted, swept or pixie styles. topic = Professional upkeep · hairstyle = Short cuts, crops and shorter sides on lifted, swept or pixie styles · assessment = Observe regrowth at the ear outline, sideburns and nape separately from the fade or taper band, crown and retained top or fringe.
- Limitations: A visible transition may soften as the shortest area grows. That inference does not set a date for a visit. A touch-up can change the intended shape if it removes growing-out sections. Source usage assessment for publication is pending. The cited material supports original internal drafting. Uncertainty: Apply only where the starting observations and wearer constraints are established. Comparative effort and individual outcomes are uncertain.
- Evidence: [Printed pp. 10–11, Outlining and Crew Cuts and Short Cuts](https://www.wahlpro.com/amfile/file/download/file/1930/product/3145/) · [Side-Sweeping Fringe and What About Cowlicks](https://www.samvilla.com/blogs/hair-tutorials/double-identity-side-sweeping-fringe-and-chunky-textured-fringe-2-ways-to-cut-bangs)
- Pilot relevance: Separates outline upkeep from changing the top and front lengths in the soft blend variant.

### Additional existing pins for review

- `rule-hair-fringe-brow-coverage@1#hair-fringe-brow-coverage` for comparing brow exposure and partial coverage; keep effects conditional.
- `rule-hair-part-placement@1#hair-part-placement` for describing resting or moved separation. A hard part is absent in the proposed instance.
- `rule-hairstyle-feasibility-product-function-and-restyling@1#product-function-and-restyling` for separation, finish and hold comparisons.
- `rule-hairstyle-feasibility-drying-tools-and-heat-budget@1#drying-tools-and-heat-budget` for heat preferences and lower-heat trials.
- `rule-hairstyle-feasibility-regional-dry-reach-and-section-volume@1#regional-dry-reach-and-section-volume` for released reach and density checks.

Still needed: an authorized professional construction record for the actual capture, direct comparison from the same cut in resting and styled states, tested hold across wearers and routines before making stronger effort claims, and better evidence for which visual differences come from localized front lift versus crown lift. No data is added to the profile now.

## Coordinated four-view specification

Prospective set ID: `tq-soft-blend-01` (a planning identifier). All views show the same dry arrangement and one subject from one real session or a single synthetic series. Use subject-relative left/right. Four views are the experiment; optional process evidence is recorded separately and does not substitute for one of these views.

| View | Brief and expected annotations | Occlusion, confounders and unknowns |
|---|---|---|
| **Front** | Head straight and centered. Record front rise, separated fringe, forehead/brow exposure, visible hairline, top texture and any intended uneven sweep. Label front peak region, exposed boundaries and how direction reads. Q1; Q3 only as a visual comparison. | Rear and much of side join occluded. Lens height and chin tilt can inflate apparent lift. Hairline shape cannot establish current growth, condition or reach. |
| **Left** | True subject-left profile. Show front rise relative to crown, temple, full ear edge, sideburn taper, top-to-side connection and crown direction where visible. Mark the blend zone and outer neckline if visible. Q1, with Q2 and Q6 as conditional context. | Opposite transition occluded. Side light and sideburn shadows can mimic disconnection. Internal technique and true hold unknown. |
| **Right** | True subject-right profile. Show equal construction intent, any soft natural split, crown and front silhouette, ear and temple, join and sideburn. Record actual deviations independently. Q1, with Q2 and Q6 as context. | Hidden far join is occluded. A mirrored left substitutes false details and fails acceptance. Exact regional lengths cannot be read from proportions alone. |
| **Back** | True rear with top and neckline in frame. Record crown fall, retreating upper volume, gradual side joins and the soft low nape taper, neckline and perimeter. Q1 and Q6 as scoped context. | Front/fringe and direct forehead geometry are occluded. Product amount, nape guard and internal cutting guide unknown. |

Across the set, all views use consistent optical scale, camera height, neutral head posture and comparable lighting. Photos cannot verify pre-style dry hold, natural growth in an arranged finish, hidden layering, product formulation, comfort, scalp status, exact lengths, or future upkeep. If qualified verification needs it, add a same-session released/unstyled frontal or lifted top-side section detail with practitioner note.

## Authorized real capture brief

Use one consented adult and one cut/finish in the same session. Agree the soft-blend variation with a qualified barber, record actual regional construction and disclose deviations before photography. Take front at 0°, true left and right near quarter turns, and back at 180°, with the lens level and subject upright. Maintain distance, focal length, lighting/background, white balance and scale. Do not re-comb or reset between views. Use a neutral grey background, diffuse lighting with soft fill and upper crown through base-of-neck framing. Leave sufficient margins so ears, front volume, crown and neckline remain visible at a 4:5 crop. Avoid devices that hide a boundary. No reshaping retouching, edge fill, smoothing that erases texture, artificial hairline or unrecorded flips. Record neutral crop/color/exposure adjustments and preserve originals privately.

Before any acquisition, verify photographer/copyright authority and permission to capture, internally review, optimize, crop, annotate and use agreed derivatives in the commercial application. Obtain a subject release covering the intended recognizable likeness use. Record date, session token, practitioner, photographer, agreed treatment, regions, original/derivative lineage, applicable rights, territory, term, attribution, distribution and withdrawal terms. Verify any different scope for external redistribution. Approval for training or model input use is separate and explicit if ever proposed. Store signed permissions privately, link only access-controlled receipt IDs in metadata. This is a preparation checklist for qualified rights review, with no parties contacted and no costs incurred.

## Reference-guided synthetic illustration brief

**Shared instructions for a later approved experiment:** Create one synthetic adult with no requested resemblance to any real person, using the same facial geometry, ears and front hairline across the set. Dark-brown, moderate-density appearance as an editorial cue only. Render a realistic dry textured quiff with moderate front-local lift, visible irregular separated groups, slightly backward travel, soft low-sheen finish, progressively quieter crown, shorter blended sides, no hard part, ear outlines visible and a soft low tapered nape. Neutral mid-grey background, plain nonreflective clothing, even diffuse lighting, level camera and identical head-to-neck crop scale. Keep designed left and right regions coherent while allowing naturally different strands.

- **Front:** depict front-centered height without a pompadour roll, visible separated fringe and readable forehead boundary.
- **Left:** true subject-left, show moderate peak, temple, ear and soft sideburn, visibly continuous join into crown.
- **Right:** true subject-right, carry the same regional cut and movement, preserve actual side-specific details without mirroring.
- **Back:** show modest crown and connected back, softer low neckline and continuous side-to-nape blend.

Document one generation series, model/tool and version, prompts/settings, allowed source references with recorded permissions, output IDs and all transformations. Optional reproducible settings where the tool supports them. Use only authorized references cleared for the intended model input and output uses. Reject identity drift, viewpoint mistakes, mirrored halves, hard part, abrupt undercut, razor skin band, silhouette drift into crop/pompadour, added crown volume, color changes, artificial hairline, broken ear/sideburn edges or texture destroyed by smoothing. Label each derivative **synthetic illustration**. Successful generation would still require professional construction and independent cross-view review and cannot prove real-world feasibility. No prompts were executed.

## Annotation and accuracy acceptance

Each record includes canonical ID, selected variation and set ID, view, observed orientation, source type (real or synthetic), capture/generation provenance, derivative and master checksum/size/dimensions, applicable claim IDs and revisions, reviewer and rights status. Per region record observed or occluded and then direction, volume, texture, transition, part or perimeter when visible. Use explicit unknown for values requiring practitioner or wearer input. Keep expected fields from the brief separate from actual annotations; all observation fields are currently unpopulated. Q1 illustrates construction. Q2–Q6 provide conditional context and must never be “verified” from stills where the prerequisite is outside the view.

| Review lane | Required checks |
|---|---|
| Automated | Exactly four required views with verified subject-relative labels, unique files/checksums, allowed type and successful decode, dimensions, consistent format, linked master, pinned references, captured provenance, rights status and explicit synthetic flag. Check target 1024 × 1280 WebP and 150 KB average. Flag exceptions for review rather than forcing loss of detail. |
| Agent-assisted | Compare set side by side for visible hairstyle and subject continuity, true orientations, relative framing, pose, light, color, and duplicated/mirrored pixels or synthetic artifacts. Flag clipping, smoothing, artificial edges, texture loss and disagreement between visible annotation and image. At native size and expected UI size, compare derivatives to master for strand separation and soft blend visibility. |
| Qualified barber and rights review | Check exact identity and selected variation, front localization and height, visible regional lengths, crown fall, both side connections and ear details, nape taper and perimeter, absence of hard part, finish and color consistency. Confirm hidden construction notes and distinguish crop or pompadour drift. Verify permissions, appropriate evidence limits, review disposition, and annotation correctness. |

An essential mismatch, unverified permissions, wrong or mirrored view, incompatible subject/capture instance or missing construction region blocks acceptance and requires revision, replacement or recapture. No numerical accuracy percentage. 4:5 and optimized size are subject to quality acceptance, with masters retained separately.

## Internal decision evaluation scenarios

Draft-only thought experiments. Inputs are hypothetical. Existing ranking and operational recommendation behavior remain outside this exercise.

| Scenario | Available information | Relevant pins and missing information | Conditional behavior, explanation, alternative and visual relevance |
|---|---|---|---|
| Requirements established | Dry front lifts and falls slightly back, crown remains quieter, desired sides achievable; wearer accepts tools | Q1/Q2/Q4; actual finish preference still needed if unspecified | Feasible in tested finish. Explain dry reach and local lift. Offer softer reset. Show draft set internally to compare silhouette. |
| Insufficient front reach | Dry front cannot sustain desired raised/backward direction | Q2/Q5; future regional growth unknown | Defer full selected variation. Try smaller local lift if it holds or maintain forward textured fringe. Reference illustrates the target, not achievable result. |
| Unknown regional reach | Broad length and density available, no dry front or crown observation | Q1/Q2; ask for released dry finger-set test | Insufficient information. Ask one focused question about front hold and actual resting position. Reference can clarify the requested peak. |
| Conflicting styling preferences | Wants controlled lift but declines heat and product; finger test falls | Q2/Q4; tolerance for reduced height unknown | Explain conflict and compare natural-fall or lower diagonal lift. Use image for comparison of visual direction only. |
| Limited daily allowance | Time budget stated; basic finger-set test holds briefly | Q4/Q6; real preparation and hold over routine unknown | Trial simple reset within actual routine. Avoid promised minutes; offer lower-volume finish. Photo supports visual target only. |
| Goal aligned with front lift | Wants front emphasis and more visible forehead | Q1/Q3/Q5; dry reach unknown unless observed | Conditional visual match. Check reach independently. Show front and side comparison when licensed internally. |
| Goal conflicts with lift | Wants brow coverage and less vertical outline | Q1/Q3 and existing fringe/brow claim; preferred degree of coverage unknown | Explain front lift/exposure trade-off. Compare diagonal partial coverage or textured crop. Use paired comparison only if available and accurately labelled. |
| Alternative required | Front reaches, but regional growth or current abrupt side join prevents selected soft blend today | Q1/Q2/Q6; planned growth and professional adjustment unknown | Separate feasible top styling from delayed side transition. Preserve side length for grow-out or compare a disconnected quiff, labelled as a different variant. A four-view set conveys the target blend. |

## Readiness and outstanding reviews

Ready as a single-style specification for qualified review and rights approval. Before a real session, confirm a practitioner, subject, capture access, signed display/derivative permissions and non-mirroring review. Before an illustration, authorize the tool and any input references and decide whether synthetic results remain internal. Review source-specific naming and revisit the soft blend only if the practitioner finds a construction defect. No profile, rule, publication gate or operational path has changed. Stop after K7.V2B.
