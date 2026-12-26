# R9Q-B — Actual Fashion Knowledge Accuracy Verification

**Scope:** targeted source-to-claim review of the records in `R9Q_inventory.json`; no records changed. **Sample:** 30 claims: three claims from each of ten populated domains. Face had no claims or records in the index, so no face sample could be selected. Results below apply only to this sample.

## Result summary

The audit verified directly observable construction and terminology better than individualized recommendations. Most failures are weak scope/evidence matches, not facts proven false. Some citations point to a general source that does not establish the exact fashion claim; some records cite one source for multi-part rules. A local FFO reference only leads to another record, not independent proof.

No personal color analysis, footwear comfort, generalized face suitability, whole-outfit compatibility, aesthetic identity, occasion norm, or current trend result was independently validated by the sampled sources. In the 30-claim sample, 6 claims were directly supported and 9 partly supported by accessible external content; 2 color-pair claims were reasonable but inferred despite general color-theory citations; 1 sampled hair source was inaccessible; and 12 outfit/aesthetic/occasion/trend claims traced only to internal references. One of those 12 was unsupported as a broad cultural claim. No accuracy rate is calculated.

## Claim-level verification

### Face — no sample available

The index has zero face-domain records or claims. Face-shape language in hair/beard records is not a face knowledge corpus. **Correction:** no face recommendation should be described as evidence-backed from this corpus; first establish scoped records and independent sources before testing suitability claims.

### Hairstyles

| Record / claim | Source passage checked | Result | Customer impact and correction |
|---|---|---|---|
| `rule-hair-crown-side-volume` / `hair-crown-side-volume`: crown lift gives vertical emphasis; side fullness gives lateral emphasis. | BharatSkills Basic Cosmetology, printed p. 29 is cited, but the PDF URL was inaccessible to the research tool. | **Source inaccessible** | This can steer face-shape recommendations. Keep the record’s own limit (“silhouette,” not anatomical prescription); recheck the page before relying on it. |
| `rule-hair-face-framing-layer-endpoint` / `hair-face-framing-layer-endpoint`: section length changes visible endpoint; assess after release. | Sam Villa’s tutorial directs sections to the cheekbone and temple and describes dry cutting (lines 201–235). It does not say to assess the released endpoint. [Sam Villa source](https://www.samvilla.com/blogs/hair-tutorials/create-face-framing-layers-with-razor) | **Partially supported** | Construction principle is plausible; “after release” is added procedure. Mark it as a practical check or find a source that explicitly supports it. |
| `rule-hairstyle-braid-extension-care-and-takedown` / same claim ID: discuss install/takedown, compare lighter or no-extension options, keep cleansing possible, change painful styles. | AAD says tight braids/extensions can cause traction alopecia, recommends shorter/looser styles, prompt removal for pain/irritation, and gives other precautions (lines 181–199, 213–250). [AAD source](https://www.aad.org/public/diseases/hair-loss/causes/hairstyles) | **Partially supported** | Strong safety direction, but cleansing and “consult a braider” are not established by the cited passage. Preserve the pain/traction warning; separate extra advice or cite it. |

### Beard and grooming

| Record / claim | Source passage checked | Result | Customer impact and correction |
|---|---|---|---|
| `rule-beard-edge-boundaries` / `beard-edge-boundaries`: defined cheek/jaw lines sharpen the perimeter; natural/tapered edges soften it. | Wahl recommends a defined neckline, slight curve or angular corners, and a clean cheek line (lines 70–96). It does not support the natural-edge/tapered-transition comparison in this record. [Wahl lining guide](https://wahlusa.com/how-to/beard-mustache-trimming/trimming-101/lining-your-beard) | **Partially supported** | Supported construction changes are clear; soften “can make” as a visual tendency and separately source the tapered transition. |
| `rule-beard-moustache-lip-edge` / `beard-moustache-lip-edge`: trim hairs above the lip edge to reveal more lip boundary without changing chin volume. | Wahl says to trim hairs hanging over the lip along the lip line (page lines 174–192; [Wahl maintenance guide](https://wahlusa.com/expert-advice/beard-and-hair-care/staying-shape-maintaining-your-beard)). | **Directly supported** | Low-risk grooming description. Keep it scoped to visible lip coverage; it is not a beard-growth or facial suitability claim. |
| `rule-beard-volume-placement` / `beard-volume-placement`: more chin length with closer sides extends the outline downward; more side bulk shifts it toward cheeks/jaw. | Beardbrand’s round-face section advises shorter sides and longer bottom (lines 127–131). It does not establish the inverse case or a universal face-shape rule. [Beardbrand source](https://www.beardbrand.com/blogs/urbanbeardsman/shape-beard) | **Partially supported** | This is editorial styling advice, not growth evidence or a validated suitability rule. Keep it as an optional tendency with user choice; do not predict growth/density. |

### Colors

| Record / claim | Source passage checked | Result | Customer impact and correction |
|---|---|---|---|
| `rel-color-black-contrasts-with-cream` / `draft-ke8-u1-palette-high-contrast-black-cream`: black and cream make strong light-dark contrast. | NN/G explains color-wheel harmony categories and complementary/analogous contrast (lines 72–80); it does not discuss black/cream clothing. [NN/G source](https://www.nngroup.com/articles/color-enhance-design/) | **Reasonable but inferred** | Fine as a visual pairing heuristic, not source-proven personal flattery. Tag as inferred and allow preferences to override. |
| `rel-color-burgundy-pairs-with-blush` / `draft-ke8-u1-palette-analogous-burgundy-blush`: burgundy and blush are neighboring warm red-pink hues with low contrast. | NN/G describes analogous colors as adjacent on a color wheel and low contrast; it gives no burgundy/blush color coordinates. Same source as above. | **Reasonable but inferred** | Named-color relationship depends on which shades are meant. Add explicit color values or narrow to “may read as neighboring” and avoid personalized suitability. |
| `term-color-chocolate-brown` / `draft-ke8-u1-color-chocolate-brown`: Chocolate Brown is a Pantone fashion textile color name in the brown family. | The cited 2025 textile list includes Pantone 19-0912 Chocolate Brown (p. 4, lines 226–230). [Pantone textile list](https://www.torso.de/media/products/2025_Pantone%20Textil%20Farbliste.pdf) | **Directly supported** | Supports the named color term only; it does not validate skin undertone mapping or “best colors.” |

### Garments

| Record / claim | Source passage checked | Result | Customer impact and correction |
|---|---|---|---|
| `term-fitted-top` / `draft-ke9a-u1-fitted-top`: close fit depends on stretch/recovery and measurements; low-stretch fabric cannot be cut as tightly as high-stretch knit. | Blackwell sample chapter says fabric weight, thickness, shear, drape and stretch should inform pattern/block choice; close-fitting garments need action stretch and recovery considerations (pp. 20–27; lines 180–203, 430–482). [Textile source](https://www.blackwellpublishing.com/content/bpl_images/content_store/sample_chapter/9781405136204/9781405136204_4_002.pdf) | **Partially supported** | Fabric stretch/recovery is supported. The source does not establish this record’s precise body-measurement rule or prescribe fit. Preserve as design guidance; require item measurements for customer fit. |
| `term-garment-chinos` / `draft-ke9a-u3-chinos`: waist/inseam alone are insufficient; seat, thigh and rise interact; too-low rise pulls and too-high rise bunches. | GQ’s tailor interview states those exact effects and notes taste/build matter (lines 78–88). [GQ tailoring source](https://www.gq.com/story/tailoring-101-trousers) | **Directly supported** | Good practical fit guidance, but the source concerns trousers generally and an expert interview. Do not infer an individual’s fit without measurements/try-on feedback. |
| `term-coat` / `draft-ke9a-u1-coat`: heavy cloth carries more weight, creates folds/swing, and affects comfort. | The Blackwell chapter classifies weight and visual drape and discusses fabric’s effect on garment visual form; the cited sample does not substantiate a general comfort outcome. | **Partially supported** | Keep weight/drape as construction attributes; remove or separately source comfort prediction. Material weight alone does not establish comfort. |

### Footwear

| Record / claim | Source passage checked | Result | Customer impact and correction |
|---|---|---|---|
| `rel-ke9b-u1-flipflop-is-a-sandal` / `draft-ke9b-u1-flipflop-is-a-sandal`: Y-shaped toe thong and flat sole; sandal classification. | Wikipedia’s design section describes a thin sole and Y-shaped straps (lines 205–207). It separately notes rubbing/blisters and recommends more support for some foot issues (lines 216–221). [Flip-flop source](https://en.wikipedia.org/wiki/Flip-flops) | **Directly supported** for construction/classification | Taxonomy is supported; comfort is not. The cited page itself records friction and support limitations. Never recommend flip-flops as comfortable from the category alone. |
| `rel-ke9b-u1-huarache-is-a-sandal` / `draft-ke9b-u1-huarache-is-a-sandal`: Mexican sandal of pre-Columbian origin. | Wikipedia lead states this, and simultaneously carries a notice that the article needs additional citations (lines 112–119). [Huarache source](https://en.wikipedia.org/wiki/Huarache_(shoe)) | **Partially supported** | The cited page matches the wording but flags verification weakness. For cultural/history claims use stronger specialist or primary sources before presenting as settled. |
| `rel-ke9b-u1-kolhapuri-is-a-sandal` / `draft-ke9b-u1-kolhapuri-is-a-sandal`: handcrafted braided-leather slip-on sandal. | Wikipedia lead describes handcrafted braided leather slip-on sandals, with T-strap/toe-loop details (lines 116–123). [Kolhapuri source](https://en.wikipedia.org/wiki/Kolhapuri_chappal) | **Directly supported** for the cited construction | Good category description; it does not establish fit, break-in, comfort or suitability for walking. Keep those as unknown absent product/foot-specific evidence. |

### Accessories

| Record / claim | Source passage checked | Result | Customer impact and correction |
|---|---|---|---|
| `rule-eyewear-dispensing-fit` / `eyewear-dispensing-fit`: frame selection requires bridge, side pressure/length, cheek clearance, eye position and prescription accommodation checks. | ABDO’s frame-fitting guidance covers prescription, eye position, bridge fit, cheek clearance, side pressure/length and comfort (lines 17–30). [ABDO source](https://www.abdo.org.uk/news/optical-assistant-corner-part-6/) | **Directly supported** | Useful and specific. Clarify that actual fit requires an optician/frame try-on; a front-facing image cannot verify pressure or prescription accommodation. |
| `rule-ke9c-u1-headwear-crown-brim` / `draft-ke9c-u1-rule-ke9c-u1-headwear-crown-brim`: one rule gives geometry for eight hat types. | Cited baseball-cap page supports only the baseball cap’s rounded crown and stiff bill (lines 153–157). [Baseball cap source](https://en.wikipedia.org/wiki/Baseball_cap) | **Partially supported** | One source does not establish the other seven item descriptions. Split the rule into one claim per accessory and attach evidence for each before retrieval can explain the whole rule. |
| `rel-ke9c-u1-backpack-contrasts-messenger` / `draft-ke9c-u1-backpack-contrasts-messenger`: backpacks use two shoulder straps; messenger bags use one cross-chest strap. | Backpack source supports a backpack carried on the back with two shoulder straps (lines 179–182). It does not support the messenger-bag half. [Backpack source](https://en.wikipedia.org/wiki/Backpack) | **Partially supported** | Correct backpack distinction, incomplete comparison. Add an independent messenger-bag source; avoid using the relation as fully evidenced until both sides are supported. |

### Outfits — internal references only

No external citation was attached to the selected claims. Their links lead to internal rules, which are marked inferred and do not provide independent evidence.

| Record / claim | Internal trail | Result | Customer impact and correction |
|---|---|---|---|
| `rel-ke10-u1-athleisure-contrasts-casual`: athleisure uses technical knits and athletic sneakers vs denim/tee casual. | `rule-k11-outfit-templates` | **Reasonable but inferred** | These are examples, not exhaustive definitions. Do not exclude athleisure looks lacking sneakers or technical knits. |
| `rel-ke10-u1-casual-to-smart-casual`: blazer/polished shoes upgrade Oxford/chinos to smart casual. | `rule-k11-outfit-templates` | **Reasonable but inferred** | Occasion and local dress norms vary. Present as an option, not a guaranteed formality conversion. |
| `rel-ke10-u1-office-contrasts-formal`: business suit/tie vs satin-lapel dinner jacket/bow tie for black tie. | `rule-k11-outfit-templates` | **Partially supported / incomplete** | Distinguishing business suit from black tie is useful, but the record does not cite a dress-code authority and can overstate the outfit components as requirements. Ask for the invitation’s dress code and region. |

### Aesthetics — internal references only

| Record / claim | Internal trail | Result | Customer impact and correction |
|---|---|---|---|
| `rel-ke11-u1-heritage-contemporary`: heritage tailoring’s structured traditions are softened by contemporary tailoring. | Six K12 aesthetic rules | **Reasonable but inferred** | Broad contrast is too tidy to serve as a universal classification. Use user-selected tags and concrete garment attributes. |
| `rel-ke11-u1-indian-vs-western-tailoring`: Indian traditional garment forms/ceremonial conventions contrast with contemporary Western tailoring, with fusion contexts. | Same six K12 aesthetic rules; all internal | **Unsupported as a general cultural claim** | High risk of flattening diverse traditions into two categories. Remove universal contrast language; scope by garment, region, community, occasion and user-provided context, with knowledgeable review. |
| `rel-ke11-u1-smart-casual-tailoring`: smart casual and contemporary tailoring overlap but differ in formality ceiling. | Same six K12 aesthetic rules; all internal | **Reasonable but inferred** | Labels are context-dependent and overlap. Use descriptive item/formality features instead of treating these as stable mutually exclusive styles. |

### Occasions — internal references only

| Record / claim | Internal trail | Result | Customer impact and correction |
|---|---|---|---|
| `rel-ke12-u1-interview-specificity`: business interview profile adds role-specific formality and employer-code checks. | K13 occasion rules, K11 practicality/outfit rules, color context rule | **Reasonable but inferred** | Good prompt for asking about employer/role; do not assume a universal interview dress code. Make explicit requirements user-confirmable. |
| `rel-ke12-u1-rainy-commute`: rainy commute adds water-resistant outerwear and footwear requirements. | Same local chain | **Reasonable but inferred** | Practical, but weather and activity conditions vary. This is not a waterproofing or slip-safety guarantee; ask about conditions and item specs. |
| `rel-ke12-u1-wedding-black-tie`: formal-invitation black-tie wedding profile specializes wedding occasion. | Same local chain | **Reasonable but inferred** | Use the invitation’s actual dress code; wedding alone does not imply black tie. Keep user-confirmed code as the controlling input. |

### Trends — internal references only

| Record / claim | Internal trail | Result | Customer impact and correction |
|---|---|---|---|
| `rule-k14-trend-evidence-eligibility` / `two-eligibility-questions-are-separate`: customer trend claim needs eligible static knowledge plus current authorized observations. | `rule-k11-evidence-confidence` | **Reasonable but inferred** as a governance rule | Correctly prevents static terms from being called “trending now,” but there is no actual dynamic observation source/result in this sample. Do not emit current trend rankings. |
| `rule-k14-trend-fundamentals` / `trend-is-assessment-over-observations`: trend is time/scope-bound assessment, not a concept label. | `rule-k11-occasion-lifestyle-practical` | **Reasonable but inferred** | Sound conceptual guardrail, not evidence of a trend. Require dated observations with source, population and time window. |
| `rule-k14-trend-fundamentals` / `popularity-growth-momentum-distinct`: popularity, growth, momentum and persistence are distinct. | `rule-k11-evidence-confidence` | **Reasonable but inferred** | Useful distinctions, but no quantities/observations are provided. Do not produce metrics from these definitions. |

## Structured representation findings

- **Hair:** the crown/side rule’s `when` asks for same viewpoint, dry styles and controlled framing, and its effect talks about silhouette emphasis. That is a useful guard against broad face-shape prescriptions. Its external evidence is inaccessible in this check; keep the limitation visible.
- **Beard:** the edge rule separates cheek and neckline, matching the cited trimming source. The face-shape placement rule is more consequential than the underlying source: one editorial example does not validate a universal recommendation or beard growth result.
- **Color:** named color terms are better supported than pairing semantics. The palette references are general design sources, not apparel/user appearance studies; a color wheel cannot establish “best on this person.”
- **Garment fit:** fabric stretch, recovery, weight and drape are legitimate design attributes in the cited textile source. They are not enough to predict a wearer’s fit or comfort. GQ supports rise/seat/thigh interaction, while individualized measurements and try-on remain necessary.
- **Footwear:** structured taxonomy describes construction; it does not encode foot shape, support, friction, task or product-specific cushioning. The flip-flop source itself notes blister/support risks.
- **Accessories:** the eyewear fit rule aligns well with ABDO, but image-only evaluation cannot observe pressure/bridge contact. Composite accessory rules need separate references for each component.
- **Outfits/aesthetics/occasions/trends:** the local rules often contain caveats and conditionality, which is structurally helpful. Their internal citations ultimately lead to inferred synthesis rather than independent support. The trend rules are process guardrails only; there are no current observations.

## Priority corrections for recommendation safety

1. **Do not expose face-shape suitability or beard-growth predictions as verified.** There is no face corpus; beard shape guidance is one editorial source and does not predict an individual’s density/growth.
2. **Keep fit and comfort separate.** Retain measurable fabric/garment attributes; require measurements, product details or try-on feedback for body fit. Never infer footwear comfort from category/style.
3. **Use explicit, user-confirmed colors and occasions.** Palette pairs are inferred visual heuristics, not personal color results. Invitation/employer/location constraints should override broad defaults.
4. **Decompose composite claims.** The headwear rule and multi-item relations need per-item evidence. Current evidence for one item does not support all clauses.
5. **Review cultural and aesthetic rules with scoped expertise.** The Indian-versus-Western tailoring claim is the highest-priority content issue in this sample; replace broad binaries with specific, contextual descriptors.
6. **Keep current trend recommendations disabled absent observations.** Existing rules specify what evidence should be required, but no external/current trend observation was found in the inspected records.
7. **Repair inaccessible/mismatched citations.** The BharatSkills hair PDF and cited MMU fashion-design PDF were inaccessible in this research pass; Sam Villa’s face-framing page supports the cutting technique but not the “released endpoint” clause. Record source access and exact claim coverage separately.

## Verification limits

Sources actually accessed included Sam Villa, AAD, Wahl, Beardbrand, NN/G, Smashing Magazine, the linked Pantone textile list PDF, Blackwell’s textile sample chapter, GQ, ABDO, and the cited Wikipedia entries for footwear/accessory construction. BharatSkills, Zenottic and the cited MMU PDF were inaccessible through the available research tool. The audit reviewed cited pages at claim/passsage level, traced selected local references, and did not fetch every source in the full inventory. A source that opened is not automatically authoritative; source quality was considered separately from whether its content matched. No runtime recommendations, user outcomes, broad corpus evaluation, or accuracy percentage was measured.
