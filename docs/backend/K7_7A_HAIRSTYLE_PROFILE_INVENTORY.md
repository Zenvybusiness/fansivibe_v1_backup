# K7.7A hairstyle profile examples and rule inventory

These are architecture examples and an authoring inventory. The code blocks are design data for review. The proposed identifiers and revision 1 are illustrative. They do not reserve any corpus IDs or supply production approval. The referenced records already exist as drafts.

## Seven complete design examples

The three reference roles for each profile are construction or identity evidence, guidance, and transition guidance. The exact claim and document revision together identify what is being referenced. Null marks values requiring observation or authoring. No new claim, receipt, visual asset, or catalog mapping is created by these examples.

### Textured quiff

```json
{
  "canonical_id": "hair-textured-quiff",
  "name": "Textured quiff",
  "family": "lifted",
  "construction_class": "cut_and_finish",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "front": "localized lift",
    "top": "separated finish",
    "direction": "up or diagonally back"
  },
  "variation_axes": [
    "front volume",
    "transition",
    "finish"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-lifted-style-dry-hold-check",
        "revision": 1,
        "claim": "lifted-style-dry-hold-check"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [
    {
      "document": "rule-hair-crown-side-volume",
      "revision": 1,
      "claim": "hair-crown-side-volume"
    }
  ],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-daily-direction-reset-and-lift",
      "revision": 1,
      "claim": "daily-direction-reset-and-lift"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-crop-to-quiff-to-backward-lift",
        "revision": 1,
        "claim": "crop-to-quiff-to-backward-lift"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-lifted-quiff-construction",
      "revision": 1,
      "claim": "lifted-quiff-construction"
    }
  ],
  "limitations": [
    "Front lift is the goal. Side construction is unknown until mapped independently."
  ],
  "visual_reference": null,
  "operational_link": {
    "code": "textured_quiff",
    "relation": "related",
    "release_eligible": false
  },
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

### Classic pompadour

```json
{
  "canonical_id": "hair-classic-pompadour",
  "name": "Classic pompadour",
  "family": "lifted",
  "construction_class": "cut_and_finish",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "front": "raised",
    "top": "swept backward",
    "sides": "blended in the cited classic example",
    "nape": "tapered in the cited example"
  },
  "variation_axes": [
    "top reach",
    "side blend",
    "finish"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-lifted-style-dry-hold-check",
        "revision": 1,
        "claim": "lifted-style-dry-hold-check"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [
    {
      "document": "rule-hair-crown-side-volume",
      "revision": 1,
      "claim": "hair-crown-side-volume"
    }
  ],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-daily-direction-reset-and-lift",
      "revision": 1,
      "claim": "daily-direction-reset-and-lift"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-crop-to-quiff-to-backward-lift",
        "revision": 1,
        "claim": "crop-to-quiff-to-backward-lift"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-lifted-pompadour-construction",
      "revision": 1,
      "claim": "lifted-pompadour-construction"
    }
  ],
  "limitations": [
    "The catalog description does not establish the cited blend and neckline."
  ],
  "visual_reference": null,
  "operational_link": {
    "code": "classic_pompadour",
    "relation": "related",
    "release_eligible": false
  },
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

### French crop

```json
{
  "canonical_id": "hair-french-crop",
  "name": "French crop",
  "family": "crop",
  "construction_class": "cut",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "fringe": "forward",
    "direction": "front"
  },
  "variation_axes": [
    "fringe endpoint",
    "perimeter edge",
    "side transition"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-crop-fringe-length-edge-feasibility",
        "revision": 1,
        "claim": "crop-fringe-length-edge-feasibility"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [
    {
      "document": "rule-hair-fringe-brow-coverage",
      "revision": 1,
      "claim": "hair-fringe-brow-coverage"
    }
  ],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-outline-transition-and-top-upkeep",
      "revision": 1,
      "claim": "outline-transition-and-top-upkeep"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-crop-to-quiff-to-backward-lift",
        "revision": 1,
        "claim": "crop-to-quiff-to-backward-lift"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-french-crop-caesar-differentiation",
      "revision": 1,
      "claim": "french-crop-caesar-differentiation"
    }
  ],
  "limitations": [
    "Caesar overlaps in forward direction. Check the edge and texture before naming the variant."
  ],
  "visual_reference": null,
  "operational_link": null,
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

### Graduated bob

```json
{
  "canonical_id": "hair-graduated-bob",
  "name": "Graduated bob",
  "family": "bob_and_lob",
  "construction_class": "cut",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "nape": "internal graduation",
    "perimeter": "blunt line can coexist in the documented example"
  },
  "variation_axes": [
    "perimeter endpoint",
    "nape graduation",
    "part"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-bob-lob-curly-dry-endpoint",
        "revision": 1,
        "claim": "bob-lob-curly-dry-endpoint"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [
    {
      "document": "rule-hair-face-framing-layer-endpoint",
      "revision": 1,
      "claim": "hair-face-framing-layer-endpoint"
    }
  ],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-dry-fringe-perimeter-and-layer-upkeep",
      "revision": 1,
      "claim": "dry-fringe-perimeter-and-layer-upkeep"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-bob-to-lob-and-perimeter-preserving-layers",
        "revision": 1,
        "claim": "bob-to-lob-and-perimeter-preserving-layers"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-bob-graduation-nape-weight",
      "revision": 1,
      "claim": "bob-graduation-nape-weight"
    }
  ],
  "limitations": [
    "The baseline exterior line and internal graduation are independent."
  ],
  "visual_reference": null,
  "operational_link": null,
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

### Cornrows

```json
{
  "canonical_id": "hair-cornrows",
  "name": "Cornrows",
  "family": "braids",
  "construction_class": "temporary_installation",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "section_pattern": "scalp-following rows",
    "anchor": "attached along row path"
  },
  "variation_axes": [
    "row path",
    "feed-in",
    "tail",
    "section spacing"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-braid-cornrow-path-and-tail",
        "revision": 1,
        "claim": "braid-cornrow-path-and-tail"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-installed-style-work-and-wear-cycle",
      "revision": 1,
      "claim": "installed-style-work-and-wear-cycle"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-loose-hair-to-braids-or-removable-twists",
        "revision": 1,
        "claim": "loose-hair-to-braids-or-removable-twists"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-braided-cornrow-feed-in",
      "revision": 1,
      "claim": "braided-cornrow-feed-in"
    }
  ],
  "limitations": [
    "Feed-in is a method. Placement, density, reach, and comfort need separate assessment."
  ],
  "visual_reference": null,
  "operational_link": null,
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

### Two-strand twists

```json
{
  "canonical_id": "hair-two-strand-twists",
  "name": "Two-strand twists",
  "family": "twists_and_locs",
  "construction_class": "temporary_arrangement",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "section_pattern": "individual hanging sections",
    "technique": "two strands wound together"
  },
  "variation_axes": [
    "section size",
    "added hair",
    "released twist-out"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-twists-and-starter-loc-distinction",
        "revision": 1,
        "claim": "twists-and-starter-loc-distinction"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-installed-style-work-and-wear-cycle",
      "revision": 1,
      "claim": "installed-style-work-and-wear-cycle"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-temporary-twist-or-loc-commitment",
        "revision": 1,
        "claim": "temporary-twist-or-loc-commitment"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-twist-row-versus-free-hanging",
      "revision": 1,
      "claim": "twist-row-versus-free-hanging"
    }
  ],
  "limitations": [
    "A starter-loc profile would have a separate identity. A shared starting technique does not establish the same lifecycle."
  ],
  "visual_reference": null,
  "operational_link": null,
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

### Ponytail

```json
{
  "canonical_id": "hair-ponytail",
  "name": "Ponytail",
  "family": "tied_and_arranged",
  "construction_class": "temporary_arrangement",
  "status": "draft",
  "revision": 1,
  "alternative_terms": [],
  "construction": {
    "anchor": "gathered at one position",
    "tail": "free"
  },
  "variation_axes": [
    "anchor height",
    "sleek or loose finish",
    "released sections"
  ],
  "requirements": {
    "guidance": [
      {
        "document": "rule-hairstyle-ponytail-anchor-and-regional-reach",
        "revision": 1,
        "claim": "ponytail-anchor-and-regional-reach"
      }
    ],
    "regional_measurements": null,
    "starting_condition": null,
    "professional_assessment": "conditional"
  },
  "visual_effects": [],
  "styling_and_maintenance": [
    {
      "document": "rule-hairstyle-feasibility-reversible-anchor-and-restyling-plan",
      "revision": 1,
      "claim": "reversible-anchor-and-restyling-plan"
    }
  ],
  "transformations": [
    {
      "guidance": {
        "document": "rule-hairstyle-transformation-partial-up-to-whole-anchor-or-bun",
        "revision": 1,
        "claim": "partial-up-to-whole-anchor-or-bun"
      },
      "target_identity": null,
      "ordered_stages": null
    }
  ],
  "construction_evidence": [
    {
      "document": "rule-hairstyle-arranged-ponytail-and-bun",
      "revision": 1,
      "claim": "arranged-ponytail-and-bun"
    }
  ],
  "limitations": [
    "A partial-up arrangement can clear the face while leaving the short nape free. A bun needs extra tail reach."
  ],
  "visual_reference": null,
  "operational_link": null,
  "review": null,
  "release_authorization": null,
  "provenance_confidence": null
}
```

## All 84 existing draft rules

Conditions below are the record's actual `payload.when` values. The family column uses the named family when present and otherwise the scoped construction or subject of the rule. Reuse the claim by reference and preserve its own applicability, support and limitations. A condition may be descriptive rather than executable.

All rows need qualified revision-bound review, source usage assessment and release authorization before customer exposure. Review the role of each claim in the profile. Limited support can inform authoring and cannot satisfy the pilot's ranked supported-claim gate. Missing profile edges below are proposals for evaluation. Keep generic and cross-domain claims available as reusable knowledge instead of pinning them to arbitrary styles.

| Rule and support | Family or construction | Profile dimension and suitable reuse | Existing conditions | Link to resolve |
|---|---|---|---|---|
| [rule-beard-edge-boundaries](../../backend/app/data/ffo/knowledge/documents/rule-beard-edge-boundaries.json) · supported | grooming | Visual or cross-domain guidance, scoped claim | styling_variable = Cheek line, jaw corner and lower neck transition · visible_zone = Upper cheek edge, jaw-side outline and neckline · comparison = Compare existing growth in front and profile, accounting for each side independently and keeping beard length comparable. | Cross-domain applicability or referral boundary |
| [rule-beard-moustache-lip-edge](../../backend/app/data/ffo/knowledge/documents/rule-beard-moustache-lip-edge.json) · supported | grooming | Visual or cross-domain guidance, scoped claim | styling_variable = Resting moustache edge relative to the upper lip · visible_zone = Centre and sides of the upper lip · visual_goal = Retain more coverage or make more of the lip edge visible · comparison = Compare settled facial hair with the mouth relaxed and leave chin length and sideburn treatment fixed. | Cross-domain applicability or referral boundary |
| [rule-beard-volume-placement](../../backend/app/data/ffo/knowledge/documents/rule-beard-volume-placement.json) · limited | grooming | Visual or cross-domain guidance, scoped claim | styling_variable = Length and bulk at the chin versus cheeks and sides · visible_zone = Lower beard silhouette below the chin and along the sides of the jaw · comparison = Compare front and profile views under similar capture conditions, with enough existing growth and length in the zones being compared. | Cross-domain applicability or referral boundary |
| [rule-eyewear-dispensing-fit](../../backend/app/data/ffo/knowledge/documents/rule-eyewear-dispensing-fit.json) · supported | accessory | Visual or cross-domain guidance, scoped claim | styling_variable = Frame outline versus on-face contact and lens requirements · visible_zone = Bridge, sides near the temples and ears, cheeks and eye position · comparison = For physical or optical fit, assess the actual frame on the wearer and consider the prescription and lens requirements. | Cross-domain applicability or referral boundary |
| [rule-eyewear-rim-geometry](../../backend/app/data/ffo/knowledge/documents/rule-eyewear-rim-geometry.json) · supported | accessory | Visual or cross-domain guidance, scoped claim | styling_variable = Rim contour · visible_zone = Visible frame boundary around the eyes · comparison = Compare visible contours at similar overall frame width, rim thickness, contrast and reflection. | Cross-domain applicability or referral boundary |
| [rule-eyewear-rim-prominence](../../backend/app/data/ffo/knowledge/documents/rule-eyewear-rim-prominence.json) · limited | accessory | Visual or cross-domain guidance, scoped claim | styling_variable = Rim thickness, opacity and contrast · visible_zone = Visible border around the lenses · visual_goal = Make the frame border more or less conspicuous · comparison = Compare frames of similar contour and front width under the same light. Change rim thickness or contrast separately where possible. | Cross-domain applicability or referral boundary |
| [rule-eyewear-visible-bridge-lines](../../backend/app/data/ffo/knowledge/documents/rule-eyewear-visible-bridge-lines.json) · supported | accessory | Visual or cross-domain guidance, scoped claim | styling_variable = Single versus double visible bridge construction · visible_zone = Central frame area between the lenses · visual_goal = Compare one visible bridge line with two · comparison = Compare clear frontal views at a similar frame height, rim contrast and lighting. | Cross-domain applicability or referral boundary |
| [rule-hair-beard-sideburn-transition](../../backend/app/data/ffo/knowledge/documents/rule-hair-beard-sideburn-transition.json) · supported | grooming | Visual or cross-domain guidance, scoped claim | styling_variable = Sideburn length graduation where scalp hair meets the beard · visible_zone = Temple, sideburn and upper cheek · visual_goal = A more gradual visible join between the side hair and beard · comparison = Compare the same side in profile with the dry side hair and upper cheek fully visible. | Cross-domain applicability or referral boundary |
| [rule-hair-crown-side-volume](../../backend/app/data/ffo/knowledge/documents/rule-hair-crown-side-volume.json) · limited | hair | Visual or cross-domain guidance, scoped claim | styling_variable = Crown lift and side fullness · visible_zone = Top and lateral hair silhouette · comparison = Compare dry styles from the same viewpoint with other framing elements and camera setup held steady. | Regional visual predicate and condition match |
| [rule-hair-eyewear-fringe-rim-overlap](../../backend/app/data/ffo/knowledge/documents/rule-hair-eyewear-fringe-rim-overlap.json) · supported | hair | Visual or cross-domain guidance, scoped claim | styling_variable = Dry fringe position relative to the upper rim · visible_zone = Gap or overlap between front hair and the upper lenses and rim · visual_goal = Show more of the upper rim or retain a visible overlap · comparison = Compare the same properly positioned frames on the wearer in front and slight oblique views while changing only dry front-hair position. | Cross-domain applicability or referral boundary |
| [rule-hair-face-framing-layer-endpoint](../../backend/app/data/ffo/knowledge/documents/rule-hair-face-framing-layer-endpoint.json) · supported | hair | Visual or cross-domain guidance, scoped claim | styling_variable = Shortest visible endpoint of a face-framing section · visible_zone = Side of the face from cheek to jaw · visual_goal = Position the visible end of a face-framing section · comparison = Compare released dry hair at a steady head angle with the same part and outer perimeter. | Regional visual predicate and condition match |
| [rule-hair-fringe-brow-coverage](../../backend/app/data/ffo/knowledge/documents/rule-hair-fringe-brow-coverage.json) · supported | hair | Visual or cross-domain guidance, scoped claim | styling_variable = Front hair direction and dry fringe position · visible_zone = Visible forehead and eyebrow area · comparison = Compare the same head position after the hair has dried and settled in its usual direction. | Regional visual predicate and condition match |
| [rule-hair-part-placement](../../backend/app/data/ffo/knowledge/documents/rule-hair-part-placement.json) · supported | hair | Visual or cross-domain guidance, scoped claim | styling_variable = Placement of the part at the front hairline · visible_zone = Visible hair division over the forehead · visual_goal = Place the visible division centrally or off-centre · comparison = Compare a centre and side part on the same settled dry hair with the head held level and crown lift held steady. | Regional visual predicate and condition match |
| [rule-hairstyle-arranged-ponytail-and-bun](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-arranged-ponytail-and-bun.json) · supported | Tied and arranged styles | Construction or variation evidence, cite exact claim | family = Tied and arranged styles · hairstyle = Ponytail base and wrapped bun updo · assessment = Check whether the required dry sections reach the proposed anchor without excessive tension and compare front, side and back. | Profile or variation identity and conditions |
| [rule-hairstyle-bob-angle-versus-side-asymmetry](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-angle-versus-side-asymmetry.json) · supported | Bob and lob styles | Construction or variation evidence, cite exact claim | family = Bob and lob styles · hairstyle = Level, bilateral forward-angle and one-sided bob · region = Front endpoints relative to back and to each other · assessment = Compare both profiles and a level frontal view with the same part and dry finish. | Profile or variation identity and conditions |
| [rule-hairstyle-bob-graduation-nape-weight](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-graduation-nape-weight.json) · supported | Bob and lob styles | Construction or variation evidence, cite exact claim | family = Bob and lob styles · hairstyle = Blunt outside line with nape graduation or body layers · region = Nape, lower back and side connection · assessment = Inspect the dry back profile and check the lower and upper sections independently. | Profile or variation identity and conditions |
| [rule-hairstyle-bob-lob-curly-dry-endpoint](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-lob-curly-dry-endpoint.json) · limited | Bob and lob styles | Conditional construction or handling guidance | family = Bob and lob styles · hairstyle = Curly or textured bob and shoulder-relative lob · region = Front and back perimeter near jaw, neck or shoulder · assessment = Check the dry perimeter in the usual finish and observe any contact with the shoulder in a neutral pose. | Profile or variation identity and conditions |
| [rule-hairstyle-bob-lob-perimeter-variation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-lob-perimeter-variation.json) · supported | Bob and lob styles | Construction or variation evidence, cite exact claim | family = Bob and lob styles · hairstyle = One-length bob and longer bob with interior layers · assessment = Inspect the dry outside edge in front, profile and back. Check interior lengths separately from the perimeter. | Profile or variation identity and conditions |
| [rule-hairstyle-braid-cornrow-path-and-tail](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-cornrow-path-and-tail.json) · supported | Braided styles | Construction or variation evidence, cite exact claim | family = Braided styles · hairstyle = Cornrow direction, feed placement and hanging tail · assessment = Map the proposed path from start to end and check whether each pickup can be made from inside the planned row. | Profile or variation identity and conditions |
| [rule-hairstyle-braid-extension-care-and-takedown](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-extension-care-and-takedown.json) · limited | Braided styles | Conditional construction or handling guidance | family = Braided styles · hairstyle = Extension braid installation and removal planning · assessment = Confirm attachment type, starting hair condition, edge comfort and whether the wearer wants added weight or length. | Profile or variation identity and conditions |
| [rule-hairstyle-braid-french-dutch-crossing](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-french-dutch-crossing.json) · supported | Braided styles | Construction or variation evidence, cite exact claim | family = Braided styles · hairstyle = French and Dutch three-strand scalp-following braids · assessment = Check that sections along the desired path can enter the braid and that the remaining tail can be secured. | Profile or variation identity and conditions |
| [rule-hairstyle-braid-individual-parting-grid](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-individual-parting-grid.json) · supported | Braided styles | Construction or variation evidence, cite exact claim | family = Braided styles · hairstyle = Individual braids and box parting · assessment = Check dry usable length and density in each proposed section, including the temple and nape. | Profile or variation identity and conditions |
| [rule-hairstyle-braid-knotless-first-feed](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-knotless-first-feed.json) · supported | Braided styles | Construction or variation evidence, cite exact claim | family = Braided styles · hairstyle = Knotted and knotless individual extension braids · assessment = Compare root construction at the same part size and confirm the amount of hair available in the planned base. | Profile or variation identity and conditions |
| [rule-hairstyle-braided-cornrow-feed-in](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braided-cornrow-feed-in.json) · supported | Braided styles | Construction or variation evidence, cite exact claim | family = Braided styles · hairstyle = Cornrows, including a feed-in variation · assessment = Inspect row paths and attachment near the scalp. Check section density and edge condition before assessing feasibility. | Profile or variation identity and conditions |
| [rule-hairstyle-brush-cut-upright-top](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-brush-cut-upright-top.json) · supported | Short cuts | Construction or variation evidence, cite exact claim | family = Short cuts · hairstyle = Brush cut with taper or fade · region = Top, sides and back · assessment = Check whether the released short top stands or brushes slightly forward. Observe growth direction at the front and crown. | Profile or variation identity and conditions |
| [rule-hairstyle-brushed-up-undercut-regions](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-brushed-up-undercut-regions.json) · supported | Lifted styles | Construction or variation evidence, cite exact claim | family = Lifted styles · hairstyle = Brushed-up top with a disconnected undercut · region = Front and top direction, ridge, temples, sides and back · assessment = Check that the dry upper section can be directed upward and identify the boundary from both sides and behind. | Profile or variation identity and conditions |
| [rule-hairstyle-bun-wrap-twist-and-loop-anchors](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bun-wrap-twist-and-loop-anchors.json) · supported | Tied and arranged styles | Construction or variation evidence, cite exact claim | family = Tied and arranged styles · hairstyle = Low wrapped twist bun and high paired-loop bun · assessment = Check both reach to each proposed base and usable tail length for the wrap, loop or pin placement. | Profile or variation identity and conditions |
| [rule-hairstyle-classic-natural-side-part-profile](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-classic-natural-side-part-profile.json) · supported | Parted styles | Construction or variation evidence, cite exact claim | family = Parted styles · hairstyle = Classic side-part cut and natural part placement · region = Front division, longer fringe, upper side and shorter back · assessment = Comb the front away from and back toward the face, let it settle, and check where a dry opening repeatedly forms. | Profile or variation identity and conditions |
| [rule-hairstyle-crop-fringe-length-edge-feasibility](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-crop-fringe-length-edge-feasibility.json) · limited | Crop styles | Conditional construction or handling guidance | family = Crop styles · hairstyle = Shorter or longer crop fringe, with blunt or broken edge · region = Front hairline, forehead edge and brow approach · assessment = Observe the fringe along its natural dry direction without tension, including any cowlick or shrinkage. | Profile or variation identity and conditions |
| [rule-hairstyle-crop-textured-top-construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-crop-textured-top-construction.json) · supported | Crop styles | Construction or variation evidence, cite exact claim | family = Crop styles · hairstyle = Textured crop with low-fade variation · assessment = Check top length, dry texture and the front edge separately from the length transition beside the temple. | Profile or variation identity and conditions |
| [rule-hairstyle-fade-placement-and-endpoint](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-fade-placement-and-endpoint.json) · supported | Lifted styles | Construction or variation evidence, cite exact claim | family = Lifted styles · hairstyle = Low, mid and high fade placement versus shortest endpoint · region = Ear, temple, upper ridge, sideburn and nape · assessment = Identify the side landmark and follow the blend around the ear and toward the nape. | Profile or variation identity and conditions |
| [rule-hairstyle-feasibility-daily-direction-reset-and-lift](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-daily-direction-reset-and-lift.json) · limited | Crop, lifted, parted, swept and pixie arrangements | Feasibility, styling or upkeep guidance, shared | topic = Daily preparation · hairstyle = Crop, lifted, parted, swept and pixie arrangements · assessment = Check original part, front growth direction, crown whorl, side and nape fall, and the dry front or top reach before selecting a refresh technique. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-dry-fringe-perimeter-and-layer-upkeep](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-dry-fringe-perimeter-and-layer-upkeep.json) · limited | Crop and pixie fringe, bob and lob, shag and long layers | Feasibility, styling or upkeep guidance, shared | topic = Professional upkeep · hairstyle = Crop and pixie fringe, bob and lob, shag and long layers · assessment = Compare dry endpoints and silhouette to the wearer's intended fringe coverage, bob perimeter or layer movement. Check dry rebound and the original part. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-drying-tools-and-heat-budget](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-drying-tools-and-heat-budget.json) · limited | Natural texture, directed lift and sweep, fringe, bobs and layers | Feasibility, styling or upkeep guidance, shared | topic = Styling and routine care · hairstyle = Natural texture, directed lift and sweep, fringe, bobs and layers · assessment = Compare the intended dry finish, available drying conditions, tools and wearer-reported fragility or processing history. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-humidity-and-activity-finish-check](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-humidity-and-activity-finish-check.json) · limited | Temporary curl or volume sets, fringes, swept looks and gathered arrangements | Feasibility, styling or upkeep guidance, shared | topic = Environmental practicality · hairstyle = Temporary curl or volume sets, fringes, swept looks and gathered arrangements · assessment = Confirm expected moisture, movement, headwear or workplace constraints and the wearer's opportunity to reset the finish. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-installed-style-work-and-wear-cycle](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-installed-style-work-and-wear-cycle.json) · limited | Braids, extension twists, temporary twists and locs | Feasibility, styling or upkeep guidance, shared | topic = Maintenance effort · hairstyle = Braids, extension twists, temporary twists and locs · assessment = Confirm whether the goal is a removable set, an extension service, or an ongoing loc process. Ask who can install, maintain and take down the chosen method. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-outline-transition-and-top-upkeep](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-outline-transition-and-top-upkeep.json) · limited | Short cuts, crops and shorter sides on lifted, swept or pixie styles | Feasibility, styling or upkeep guidance, shared | topic = Professional upkeep · hairstyle = Short cuts, crops and shorter sides on lifted, swept or pixie styles · assessment = Observe regrowth at the ear outline, sideburns and nape separately from the fade or taper band, crown and retained top or fringe. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-product-function-and-restyling](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-product-function-and-restyling.json) · limited | Short, crop, lifted, part, sweep and textured finishes | Feasibility, styling or upkeep guidance, shared | topic = Styling products · hairstyle = Short, crop, lifted, part, sweep and textured finishes · assessment = Identify whether the goal is soft shaping, root body, separated definition, polish, firm setting or final hold. Consider the intended feel, curl pattern, strand thickness and need to rework the finish. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-regional-dry-reach-and-section-volume](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-regional-dry-reach-and-section-volume.json) · limited | Fringe, top, crown, perimeter, braid pickup and gathered sections | Feasibility, styling or upkeep guidance, shared | topic = Feasibility · hairstyle = Fringe, top, crown, perimeter, braid pickup and gathered sections · assessment = Observe the shortest participating section and a representative longest section in the usual dry finish. Compare with gently extended reach where useful, and note regional density, visible perimeter and resting fall. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-reversible-anchor-and-restyling-plan](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-reversible-anchor-and-restyling-plan.json) · limited | Ponytail, bun, pinned updo and loose temporary finish | Feasibility, styling or upkeep guidance, shared | topic = Practice and alternatives · hairstyle = Ponytail, bun, pinned updo and loose temporary finish · assessment = Observe reach and anchor comfort during the intended movement. Confirm whether the wearer can use pins or ties and has time to reset the style. | Applicable axes and measured or reported input |
| [rule-hairstyle-feasibility-texture-aware-cleansing-and-refresh](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-feasibility-texture-aware-cleansing-and-refresh.json) · limited | Loose straight, wavy, curly and coily hair, especially natural texture and longer cuts | Feasibility, styling or upkeep guidance, shared | topic = Routine care · hairstyle = Loose straight, wavy, curly and coily hair, especially natural texture and longer cuts · assessment = Separate a styling refresh from cleansing or removing tangles. Consider actual knots, dry shape and whether an arrangement is installed. | Applicable axes and measured or reported input |
| [rule-hairstyle-french-crop-caesar-differentiation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-french-crop-caesar-differentiation.json) · supported | Crop styles | Construction or variation evidence, cite exact claim | family = Crop styles · hairstyle = French crop, textured crop and Caesar examples · region = Forward top and fringe, temple and side transition · assessment = Compare forehead edge, top surface and lower side lengths independently on released dry hair. | Profile or variation identity and conditions |
| [rule-hairstyle-layered-fine-perimeter-and-dense-underlayer](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-fine-perimeter-and-dense-underlayer.json) · limited | Medium and long layered styles | Conditional construction or handling guidance | family = Medium and long layered styles · hairstyle = Fine-hair face perimeter and dense-back underlayer options · region = Front edge, rear interior and covering outer lengths · assessment = Identify whether the concern is sparse visible ends at the front or concentrated bulk beneath the back surface. | Profile or variation identity and conditions |
| [rule-hairstyle-layered-long-front-guide-overdirection](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-long-front-guide-overdirection.json) · supported | Medium and long layered styles | Construction or variation evidence, cite exact claim | family = Medium and long layered styles · hairstyle = Long layering with a fixed front guide · region = Shortest front guide, middle sections and rear ends · assessment = Find the shortest usable dry front section and document the existing rear perimeter. | Profile or variation identity and conditions |
| [rule-hairstyle-layered-medium-shag-crown-fringe-join](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-medium-shag-crown-fringe-join.json) · supported | Medium and long layered styles | Construction or variation evidence, cite exact claim | family = Medium and long layered styles · hairstyle = Medium soft shag with connected front sides · region = Fringe, face frame, crown and upper sides · assessment = Inspect the shortest dry crown layers, fringe opening and coverage at the temples independently. | Profile or variation identity and conditions |
| [rule-hairstyle-layered-shag-and-long-perimeter](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-shag-and-long-perimeter.json) · supported | Medium and long layered styles | Construction or variation evidence, cite exact claim | family = Medium and long layered styles · hairstyle = Shag and long layered construction with perimeter retention · assessment = Compare crown layering, released ends and outer length separately, with the same styling finish where possible. | Profile or variation identity and conditions |
| [rule-hairstyle-lifted-pompadour-construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-pompadour-construction.json) · supported | Lifted styles | Construction or variation evidence, cite exact claim | family = Lifted styles · hairstyle = Pompadour, connected example · assessment = Compare the dry side silhouette and check that the front and top have length for the backward sweep. | Profile or variation identity and conditions |
| [rule-hairstyle-lifted-quiff-construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-quiff-construction.json) · supported | Lifted styles | Construction or variation evidence, cite exact claim | family = Lifted styles · hairstyle = Quiff, blended and disconnected sides · assessment = Check whether the front can be directed upward in its usual dry state and compare the join between top and sides. | Profile or variation identity and conditions |
| [rule-hairstyle-lifted-style-dry-hold-check](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-style-dry-hold-check.json) · limited | Lifted styles | Conditional construction or handling guidance | family = Lifted styles · hairstyle = Front-focused quiff, brushed-up top and raised backward pompadour · region = Front roots, top and crown · assessment = Check the dry front independently from the crown. Compare finger-set modest lift, brushed-up top and brush-directed backward sweep. | Profile or variation identity and conditions |
| [rule-hairstyle-loc-maintenance-arrangement-and-removal](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-loc-maintenance-arrangement-and-removal.json) · limited | Twists and locs | Conditional construction or handling guidance | family = Twists and locs · hairstyle = Established loc maintenance, temporary styling and removal planning · assessment = Confirm stage, length, loc size, root condition and whether the goal is a temporary finish, root maintenance or ending the loc journey. | Profile or variation identity and conditions |
| [rule-hairstyle-loc-starter-method-and-grid](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-loc-starter-method-and-grid.json) · supported | Twists and locs | Construction or variation evidence, cite exact claim | family = Twists and locs · hairstyle = Starter loc method, part pattern and initial size · assessment = Discuss usable regional length, density, how the hair holds a trial section, condition, size preference and maintenance commitment with a loctician. | Profile or variation identity and conditions |
| [rule-hairstyle-natural-rounded-afro-perimeter-choice](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-rounded-afro-perimeter-choice.json) · supported | Natural texture styles | Construction or variation evidence, cite exact claim | family = Natural texture styles · hairstyle = Rounded Afro with fuller lower perimeter or local taper · region = Outer coily outline, temples, sides and nape · assessment = Compare front, side and back with comparable dry preparation, root lifting and lighting. | Profile or variation identity and conditions |
| [rule-hairstyle-natural-rounded-curly-layer-layout](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-rounded-curly-layer-layout.json) · supported | Natural texture styles | Construction or variation evidence, cite exact claim | family = Natural texture styles · hairstyle = Rounded curly cut with layered body · region = Crown, sides, lower edge and fringe · assessment = Observe the same curls in each region after drying and releasing them from tension. | Profile or variation identity and conditions |
| [rule-hairstyle-natural-sculpted-tapered-afro](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-sculpted-tapered-afro.json) · supported | Natural texture styles | Construction or variation evidence, cite exact claim | family = Natural texture styles · hairstyle = Sculpted tapered Afro · assessment = Compare dry front, profile and back with the edge length and natural volume visible. | Profile or variation identity and conditions |
| [rule-hairstyle-natural-texture-dry-shape](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-texture-dry-shape.json) · supported | Natural texture styles | Construction or variation evidence, cite exact claim | family = Natural texture styles · hairstyle = Wavy, curly and coily hair in natural dry fall · assessment = Compare the same section in its dry resting state and when damp or stretched, avoiding a fixed shrinkage assumption. | Profile or variation identity and conditions |
| [rule-hairstyle-natural-wave-curl-drying-arrangement](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-wave-curl-drying-arrangement.json) · limited | Natural texture styles | Conditional construction or handling guidance | family = Natural texture styles · hairstyle = Wave and curl arrangement with a diffuser · region = Roots, lengths and ends · assessment = Compare the usual dry finish with a supported diffuser finish while keeping the cut and preparation constant. | Profile or variation identity and conditions |
| [rule-hairstyle-parted-curtain-fringe-construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-parted-curtain-fringe-construction.json) · supported | Parted styles | Construction or variation evidence, cite exact claim | family = Parted styles · hairstyle = Curtain fringe with a central opening · assessment = Check the resting lengths by the centre and sides after the front dries. | Profile or variation identity and conditions |
| [rule-hairstyle-parted-reversible-fringe-variation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-parted-reversible-fringe-variation.json) · supported | Parted styles | Construction or variation evidence, cite exact claim | family = Parted styles · hairstyle = Longer reversible fringe, centre opening or one-sided sweep · region = Centre front and temple-side lengths · assessment = Test the same dry fringe in both directions and at the centre before cutting. Keep the underlying top and perimeter unchanged. | Profile or variation identity and conditions |
| [rule-hairstyle-pixie-connected-head-following-profile](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-pixie-connected-head-following-profile.json) · supported | Pixie and short layered styles | Construction or variation evidence, cite exact claim | family = Pixie and short layered styles · hairstyle = Connected head-following pixie · region = Crown, top, behind ears and nape · assessment = Check dry crown growth and inspect the nape and both profiles before deciding which joins to blend. | Profile or variation identity and conditions |
| [rule-hairstyle-pixie-growout-bixie-nape-bulk](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-pixie-growout-bixie-nape-bulk.json) · limited | Pixie and short layered styles | Conditional construction or handling guidance | family = Pixie and short layered styles · hairstyle = Pixie grow-out with a blended bixie option · region = Nape, sides behind the ears and retained top · assessment = Inspect bulk at the growing nape and check the dry lengths required for the next perimeter. | Profile or variation identity and conditions |
| [rule-hairstyle-pixie-long-fringe-sweep-and-ear](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-pixie-long-fringe-sweep-and-ear.json) · limited | Pixie and short layered styles | Conditional construction or handling guidance | family = Pixie and short layered styles · hairstyle = Retained long fringe with a swept pixie finish · region = Front, temples, ears and upper sides · assessment = Check whether the dry front sweeps in the intended direction and whether the other side reaches behind the ear comfortably. | Profile or variation identity and conditions |
| [rule-hairstyle-ponytail-anchor-and-regional-reach](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-ponytail-anchor-and-regional-reach.json) · limited | Tied and arranged styles | Conditional construction or handling guidance | family = Tied and arranged styles · hairstyle = High, mid-height and low ponytail with sleek or loose finish · assessment = Test the front, temples, crown and nape against the intended anchor in the usual dry texture and check wearer comfort. | Profile or variation identity and conditions |
| [rule-hairstyle-short-buzz-crew-construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-buzz-crew-construction.json) · supported | Short cuts | Construction or variation evidence, cite exact claim | family = Short cuts · hairstyle = Uniform buzz cut and graduated crew cut · assessment = Compare the front, side and crown in dry fall and check growth at the crown. | Profile or variation identity and conditions |
| [rule-hairstyle-short-caesar-fringe](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-caesar-fringe.json) · supported | Short cuts | Construction or variation evidence, cite exact claim | family = Short cuts · hairstyle = Caesar cut with straight fringe · assessment = Assess available front length and the settled fringe at the forehead. | Profile or variation identity and conditions |
| [rule-hairstyle-short-crown-whorl-assessment](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-crown-whorl-assessment.json) · limited | Short cuts | Conditional construction or handling guidance | family = Short cuts · hairstyle = Crown whorl and short top transition · region = Crown, upper back and join from sides to top · assessment = Inspect the swirl in released dry hair and compare its direction with the surrounding short sections. | Profile or variation identity and conditions |
| [rule-hairstyle-short-textured-pixie-variation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-textured-pixie-variation.json) · supported | Pixie and short layered styles | Construction or variation evidence, cite exact claim | family = Pixie and short layered styles · hairstyle = Asymmetrical reverse pixie example · assessment = Inspect the short core, nape and face-framing sections from both sides in dry fall. | Profile or variation identity and conditions |
| [rule-hairstyle-slick-back-front-to-crown-length](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-slick-back-front-to-crown-length.json) · supported | Swept styles | Construction or variation evidence, cite exact claim | family = Swept styles · hairstyle = Graduated slick back with a looser finish option · region = Front, mid-top, crown, rear connection and lower perimeter · assessment = Check whether front, mid-top and crown can settle backward in separate sections before choosing a closely held finish. | Profile or variation identity and conditions |
| [rule-hairstyle-swept-back-finish-construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-swept-back-finish-construction.json) · supported | Swept styles | Construction or variation evidence, cite exact claim | family = Swept styles · hairstyle = Slick-back and softer brushed-back finish · assessment = Compare the same dry hair directed back with the sides and top length unchanged. | Profile or variation identity and conditions |
| [rule-hairstyle-swept-connected-versus-disconnected](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-swept-connected-versus-disconnected.json) · supported | Swept styles | Construction or variation evidence, cite exact claim | family = Swept styles · hairstyle = Connected and disconnected backward or side sweep · region = Upper side boundary, behind ear, sideburn and nape · assessment = Compare the same sweep in dry front, profile and back views with the top lifted briefly to expose the side join. | Profile or variation identity and conditions |
| [rule-hairstyle-transformation-bob-to-lob-and-perimeter-preserving-layers](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-bob-to-lob-and-perimeter-preserving-layers.json) · limited | Bob and lob | Transition or goal-preserving alternative, conditional | family = Bob and lob · starting = One-length or graduated bob · goal = A longer dry perimeter, reduced graduation, or more internal movement with outside length retained · assessment = Check front and rear dry endpoints and shoulder contact. Assess which nape and interior sections are already shorter and the density available at the ends. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-crop-to-quiff-to-backward-lift](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-crop-to-quiff-to-backward-lift.json) · limited | Crop and lifted styles | Transition or goal-preserving alternative, conditional | family = Crop and lifted styles · starting = Forward textured crop or front-focused quiff · goal = More exposed forehead and a raised front, optionally flowing backward into a pompadour · assessment = Compare dry fringe reach and hold after release, then check how far the mid-top and crown can carry a backward direction. Observe front growth and density. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-loose-hair-to-braids-or-removable-twists](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-loose-hair-to-braids-or-removable-twists.json) · limited | Braids and twists | Transition or goal-preserving alternative, conditional | family = Braids and twists · starting = Loose hair with or without a prior installed arrangement · goal = Temporary sectioned definition or a scalp-following pattern with less added weight · assessment = Check dry usable section reach, regional density, edges, comfort and prior processing. Confirm any existing attachment before removal or reinstallation. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-natural-outline-volume-before-cutting](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-natural-outline-volume-before-cutting.json) · limited | Natural texture | Transition or goal-preserving alternative, conditional | family = Natural texture · starting = Wavy, curly, or coily hair with a fuller perimeter · goal = Redistributed dry volume, with either a retained round outline or a tapered lower outline · assessment = Compare dry resting silhouette with the usual finish. Observe regional spring, density, hairline and lower-side or nape fullness before deciding where to act. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-part-to-sweep-without-cutting](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-part-to-sweep-without-cutting.json) · limited | Parted and swept styles | Transition or goal-preserving alternative, conditional | family = Parted and swept styles · starting = Natural part or forward fringe with retained upper length · goal = A controlled part, side sweep, or softer backward finish · assessment = Observe the natural split and front growth. Check whether dry hair can reach across the part or sweep back without repeatedly springing forward. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-partial-up-to-whole-anchor-or-bun](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-partial-up-to-whole-anchor-or-bun.json) · limited | Tied and arranged styles | Transition or goal-preserving alternative, conditional | family = Tied and arranged styles · starting = Loose hair, partial-up arrangement, or ponytail · goal = Off-face coverage or a compact bun or updo · assessment = Test the dry shortest front, sides and nape against both low and high anchors. After tying, check remaining usable tail for wrapping and pinning, movement, load and comfort. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-pixie-front-retention-to-bixie-or-bob](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-pixie-front-retention-to-bixie-or-bob.json) · limited | Pixie and short layered styles | Transition or goal-preserving alternative, conditional | family = Pixie and short layered styles · starting = Short pixie with separate front, side, crown and nape lengths · goal = Longer fringe, an intermediate bixie shape, or a bob-like dry perimeter · assessment = Compare dry fringe reach, hair around each ear, and whether crown and side lengths can meet the bob-like line. Check which nape hair contributes to the eventual perimeter. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-shag-and-long-layers-face-frame-choice](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-shag-and-long-layers-face-frame-choice.json) · limited | Medium and long layered styles | Transition or goal-preserving alternative, conditional | family = Medium and long layered styles · starting = Shag or long layered shape with an existing face frame · goal = A retained-perimeter layered silhouette or a shorter face-frame endpoint · assessment = Compare dry shortest fringe, crown and face-frame lengths with the front target and the longest back perimeter. Identify disconnected or shorter internal sections. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-short-top-retention-and-side-reconnection](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-short-top-retention-and-side-reconnection.json) · limited | Short cuts and lifted styles | Transition or goal-preserving alternative, conditional | family = Short cuts and lifted styles · starting = Buzz or crew with an optional fade or disconnected sides · goal = Longer differentiated top or a more connected side profile · assessment = Check dry front and crown reach, side and upper-side length, fade endpoint, whorl, and any step where the top overlaps the sides. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-transformation-temporary-twist-or-loc-commitment](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-temporary-twist-or-loc-commitment.json) · limited | Twists and locs | Transition or goal-preserving alternative, conditional | family = Twists and locs · starting = Loose or temporarily twisted hair, or established locs · goal = Rope-like temporary texture, starter locs, or a new established-loc arrangement · assessment = Ask which change is desired. Confirm observed hold of a trial section, loc stage and roots where applicable, direct comfort, and willingness to maintain the structure. | Reviewed endpoints and transition prerequisites |
| [rule-hairstyle-twist-passion-extension-base](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-twist-passion-extension-base.json) · limited | Twists and locs | Conditional construction or handling guidance | family = Twists and locs · hairstyle = Individual passion twists with water-wave added hair · assessment = Check regional density, grip, current hair condition, and intended wear before planning attachment and takedown. | Profile or variation identity and conditions |
| [rule-hairstyle-twist-row-versus-free-hanging](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-twist-row-versus-free-hanging.json) · supported | Twists and locs | Construction or variation evidence, cite exact claim | family = Twists and locs · hairstyle = Flat twists, hanging two-strand twists and twist-out · assessment = Compare each section's dry fall, pickup reach and hold at the ends. Confirm whether the wearer wants to leave the twists in or release them. | Profile or variation identity and conditions |
| [rule-hairstyle-twists-and-starter-loc-distinction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-twists-and-starter-loc-distinction.json) · supported | Twists and locs | Construction or variation evidence, cite exact claim | family = Twists and locs · hairstyle = Two-strand twist styling and starter loc construction · assessment = Establish whether the aim is a removable arrangement or an ongoing locking process before choosing section size. | Profile or variation identity and conditions |
| [rule-hairstyle-updo-section-pins-and-partial-finish](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-updo-section-pins-and-partial-finish.json) · supported | Tied and arranged styles | Construction or variation evidence, cite exact claim | family = Tied and arranged styles · hairstyle = Pinned section-based, braid or twist-assisted, and partial-up arrangements · assessment = Identify the shortest sections and check which can reach a local pin, braid anchor or section tie without pulling. | Profile or variation identity and conditions |
| [rule-neckline-contrast-below-jaw](../../backend/app/data/ffo/knowledge/documents/rule-neckline-contrast-below-jaw.json) · limited | garment | Visual or cross-domain guidance, scoped claim | styling_variable = Contrast of the collar or neckline trim · visible_zone = Garment boundary below the jaw · visual_goal = Make the lower framing line more visible or quieter · comparison = Compare the same collar or neckline placement and shape in a level front view with hair, facial hair, eyewear and lighting held steady. | Cross-domain applicability or referral boundary |
