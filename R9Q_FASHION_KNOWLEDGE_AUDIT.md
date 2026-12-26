# R9Q — Fashion knowledge, evidence and recommendation readiness

**Audit date:** 2026-12-26 · **Scope:** read-only corpus and evaluator audit · **Outcome:** no corpus changes, release, commit or push.

## Founder summary

There are two materially different corpora in this checkout. The archive-backed resolver’s default source is the 489-document authoritative archive. The generated development index contains 1,004 projected documents: 489 authoritative records plus 581 overlay records (515 creates and 66 updates; updates replace base records in that view). The overlays are all drafts and are not customer eligible. Therefore counts below describe the 1,004-document development index unless marked **base**. Treating the overlay as live customer knowledge would be incorrect.

Only 61/1,004 documents are published; 934 are draft and 9 reviewed. The collection is large enough for controlled inspection, but publication status and evidence quality do not support broad personalization claims. The collection contains many professional and internal/inferred records; the evidence references are mostly locators and URLs, not captured source passages. In this audit I inspected corpus metadata and representative record claims, but did not fetch or read the linked external publications. Their presence is metadata, not verified access or source support.

**Practical read:** controlled offline recommendation experiments can use outfit, garment, footwear and accessory compatibility as explicitly labeled heuristics, with human review. Hairstyle and beard feasibility pilots have evaluator code but should remain internal. Face-shape suitability, personal color analysis, trend freshness, and claims of objectively “flattering” results are not ready for customer claims. No runtime recommendation was executed or verified by this audit.

## Corpus counts

Counts use the indexed projected corpus, classifying terms by `entity_kind` and including document claims and evidence references attached to records in each domain. `evidence` means claim-to-evidence references, not independently verified sources.

| Domain | Terms | Rules | Relationships | Aliases | Claims | Evidence refs | Documents |
|---|---:|---:|---:|---:|---:|---:|---:|
| Face | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Hairstyles | 50 | 114 | 0 | 0 | 167 | 294 | 164 |
| Beard / grooming | 38 | 29 | 0 | 0 | 171 | 386 | 67 |
| Colors | 30 | 13 | 29 | 2 | 66 | 172 | 74 |
| Garments | 188 | 35 | 81 | 4 | 264 | 357 | 308 |
| Footwear | 28 | 14 | 7 | 2 | 49 | 56 | 51 |
| Accessories | 42 | 16 | 12 | 1 | 68 | 78 | 71 |
| Outfits | 30 | 23 | 3 | 0 | 94 | 220 | 56 |
| Aesthetics | 41 | 23 | 3 | 2 | 49 | 213 | 69 |
| Occasions | 55 | 17 | 3 | 0 | 50 | 237 | 75 |
| Trends | 0 | 14 | 0 | 0 | 18 | 29 | 14 |
| Unclassified / cross-domain | 0 | 10 | 45 | 0 | 16 | 44 | 55 |

Overall SQLite totals: 502 terms, 308 rules, 183 relationships, 11 aliases, 1,012 claims and 2,086 claim-evidence links. The index has 749 evidence rows (1,163 local and 923 external links when counted from claims; evidence rows are deduplicated). The apparent mismatch between the 2,086 links and 749 rows is expected because links reuse indexed evidence. Face has no classified records; trend records are rules, not trend terms. Most relationships have no domain assignment and appear in the unclassified row.

## Source inventory and provenance

The machine-readable [source inventory](R9Q_inventory.json) lists every distinct evidence key and all claim records that refer to it. It preserves source titles, publishers, URLs/references, internal document references, source kind, support level, provenance, claim review and publication status as found. The active schema/index does not provide reliable separate title or publisher values for evidence: source titles and publishers are empty, and evidence is generally `{kind, reference, locator}`. Thus the inventory cannot honestly supply missing bibliographic details.

- Evidence links: 923 external references and 1,163 local references across claim links. The external set is represented by URLs and locators; local references are FFO doc IDs. No external source content was fetched in this audit.
- Record provenance types: 829 `INFERRED`, 79 `AUTHORITATIVE`, 57 `PROFESSIONAL`, 39 `INDUSTRY`. These describe the record’s stated provenance category, not a verified evidence grade.
- The 1,012 claims have no populated claim review status in the indexed records. The source schema uses evidence `kind` but no dependable support-level field; consequently this audit does not assign source support levels that are absent from metadata.
- 934/1,004 documents are drafts, 61 published, 9 reviewed. The generated index has 489 authoritative-origin and 515 overlay-origin documents. **All 581 overlay records are draft**, per the registry/readme and overlay verification contract.
- Record-quality indicators from the index: 0 documents without a provenance object, 2 documents with at least one claim lacking evidence, and 1,004 documents without a top-level title. 2,086 evidence links lack an evidence title/publisher field. “Provenance present” does not establish provenance correctness.

### What the domain collection actually represents

| Domain | Collection basis found | Evidence / readiness interpretation |
|---|---|---|
| Face | No face-domain term/rule/claim records in the development index. Some face-shape language appears as conditions in hair/grooming material, not a face knowledge base. | No evidence-backed face suitability recommendations. Do not infer “face shape” coverage from hairstyle records. |
| Hairstyles | 50 terms and 114 rules; sample hair claims cite vocational hairdressing guidance and education PDFs with page locators. Overlay expands profiles/rules. | Professional construction/tendency heuristics with stated caveats. External citations were not accessed here; many records are draft. Internal pilot exists. |
| Beard | Grooming terms/rules and claimed feasibility, length, coverage and maintenance relationships. Sources include professional/education citations and local grooming knowledge references. | Usable for internal feasibility experiments with explicit limits; no universal face suitability claims. |
| Colors | Color terms, palette/combination rules, relationships, and claims. Color analysis includes inferred or heuristic suitability, not an observed personal color diagnosis. | Basic color pairing can be tested as a heuristic. Personal palette matching needs stronger, diverse human-reviewed evidence and lighting/skin context. |
| Garments | Largest domain: garment/construction, fit, silhouette, material, textile and pattern terms; combination/fit rules and relations. | Useful taxonomy plus construction/compatibility heuristics. Body suitability and fit inferences are sensitive to missing measurements and should not be generalized. |
| Footwear | Terms, category/occasion rules, relations and compatibility references. | Controlled item compatibility and occasion matching is plausible; comfort/fit/quality claims lack product-specific proof. |
| Accessories | Accessory, bag and jewelry terms, pairing rules and relations. | Pairing/coordination can be tested with user preference controls; “suits you” needs evidence and profile context. |
| Outfits | Outfit terms, composition rules and claim references to garment/color/accessory components. | Supports rule-based composition experiments, but not a verified whole-look quality score. |
| Aesthetics | Aesthetic/culture terms, rules, mappings and local references. | Better for user-selected style tags and retrieval than inferred identity. Cultural labels need review for scope and stereotyping. |
| Occasions | Occasion/climate terms and practical rules with some source references. | Event constraints and dress-code retrieval can be trialed; cultural and regional dress-code coverage is incomplete. |
| Trends | Fourteen rules and 18 claims, with no trend term records in the classified corpus. | No demonstrated time freshness, observation pipeline or validation. Not ready for “trending now” recommendations. |

### Information categories

Directly source-supported means a claim has an external evidence reference, not that its source was read or that it entails the claim. Internal knowledge references point to other corpus records and can explain taxonomy or composition, but are not independent evidence. Inferred records are explicitly labeled `INFERRED`; professional styling heuristics are represented by `PROFESSIONAL` provenance and tendency-style claims. Unsupported/uncertain includes missing evidence, evidence whose locator does not establish the claim, ambiguous scope, draft lifecycle, and any claim of individualized suitability not tied to validated user-specific data. There is no auditable AI-generation marker for all inferred records, so “inferred” cannot safely be equated with a specific model or author.

## Representative evidence inspection

Representative records were selected from every populated major domain in the index and inspected at the claim/metadata level. In the hairstyle sample, `rule-hair-crown-side-volume` states a narrowly framed styling tendency and points to BharatSkills Basic Cosmetology, a South African hairdressing teacher guide, and a University of Malta syllabus, each with printed-page locators. Its own limitations say crown lift differs from front lift and that the comparison supplies no anatomical measurement or face-shape prescription. These links were **not opened**; the titles above are identified from URL path/locator or claim metadata and are not a claim of source access. Equivalent metadata-level sampling was performed for beard, color, garments, footwear, accessories, outfits, aesthetics, occasions and trends; exact sampled records and claim bodies are in `representative_claimed_records` in the JSON.

Across samples, internal references are often used to support derived records. This creates a dependency chain, not independent corroboration. External citations often have broad locators or are reused across claims. Because linked documents were not fetched, actual support match and publication status at the publisher cannot be assessed here. The corpus has no reliable publisher/title fields for most references, and no claim review status. These are report limitations and substantive evidence gaps.

## High-impact accuracy and evidence issues

1. **Overgeneralized suitability:** many style/shape/color claims are tendencies but can be exposed as prescriptions. The hair sample itself warns that category labels and styling aims are not equivalent. Avoid “best for your face/body/skin” without scoped, reviewed evidence and user context.
2. **Evidence match is not established:** a URL and page locator do not show that the source passage supports the exact claim. 2,086 links have no bibliographic title/publisher metadata and this audit did not access those sources.
3. **Circular/internal support:** local claim references make up 1,163 links. Where derived rules point to records that ultimately point back to each other, this can look like corroboration while adding no independent source. The index does not itself report a cycle audit; targeted graph review is required before treating local chains as evidence.
4. **Incomplete lifecycle/review data:** all overlay records are drafts; all 1,012 claim review statuses are absent; only 61 documents are published. A published document status is not a claim-level review verdict.
5. **Coverage gaps:** no face records; trends have rules/claims but zero canonical trend terms; 45 relationships are unclassified; top-level titles are absent from all indexed docs. Some domain counts therefore reflect schema mapping, not curated domain completeness.
6. **Weak basis for personalization:** profile attributes and visual judgments can be uncertain; corpus suitability claims do not establish predictive performance. No accuracy percentage or recommendation outcome is asserted.
7. **Evidence status ambiguity:** source type/provenance is not support level. The index has no trustworthy per-reference accessed/verified/published status, so such labels must not be implied.

## Module 4 retrieval versus decision consumption

`app.application.knowledge_resolution.resolve_domain_knowledge` loads documents, builds the corpus index, resolves requested concepts/rules, and emits trace entries. A retrieved item may be eligible or ineligible; the trace field `consumed_by_evaluator` starts false. Retrieval does not prove a downstream evaluator used it. Evidence and eligibility gates can further restrict use.

| Feature path | Existing evaluator / consumer | Corpus relation and status |
|---|---|---|
| Find My Hairstyle | `appearance_evaluation.evaluate_hairstyle_pilot_internal` → `evaluate_hairstyle_feasibility_pilot` | Resolves hair records/rules, then pilot evaluates constraints. Internal/test-only; not a customer route. |
| Find My Beard | `appearance_evaluation.evaluate_grooming_pilot_internal` → `evaluate_grooming_feasibility_pilot` | Resolves grooming records and evaluates journey constraints. Internal/test-only. |
| Find My Colors | `color_guidance.evaluate_selection` / `color_intelligence.evaluate_color` | Color knowledge access and scoring exist; corpus consumption is path-specific. A returned color score is not evidence of accurate personal color analysis. |
| Build Outfit | `outfit_builder` / `fashion_evaluation.evaluate_fashion_candidates` and outfit composition services | Existing candidate checks and composition can use garment, color, occasion and profile inputs; Module 4 record retrieval is not automatically evidence consumption in every route. |
| Scan My Outfit | outfit analysis and `aesthetic_guidance.evaluate_items` / `color_guidance.evaluate_items` | Analysis attributes are evaluated by feature-specific functions. Do not assume all corpus claims participate; trace-to-evaluator wiring must be verified per request. |
| Daily Outfit | `aesthetic_guidance.evaluate_today`, `color_guidance.evaluate_today`, contextual/decision composition | Rule and item evaluation exists; recommendation result may combine operational catalog/profile inputs. No audit-time runtime trace was produced. |
| Wardrobe recommendations | `fashion_evaluation.evaluate_fashion_candidates`, `color_guidance.evaluate_wardrobe_item`, wardrobe/outfit consumers | Garment/color knowledge can be retrieved/evaluated. Product availability/catalog and user constraints remain separate decision inputs. |
| Discover For You | `aesthetic_guidance.evaluate_discovery`, `color_guidance.evaluate_discovery`, look-feed consumer | Existing evaluators score provided items; corpus retrieval and record consumption depend on composition path and gate. |
| Event Styling | occasion/practical access and contextual/complete-look evaluators | Occasion records can be retrieved; complete-look consumer evaluates combined input. Evidence eligibility and regional coverage are limitations. |
| Style DNA | profile/style preference APIs plus aesthetic/color/material terms; `aesthetic_guidance.evaluate_profile` | Canonical terms can populate user-authored preferences. This is primarily preference capture/retrieval, not a validated inference of identity. |

The feature rows map existing code paths and knowledge families; they are not claims that a specific customer request was run. For an actual decision-consumption claim, collect the resolver trace and evaluator inputs/output from a representative controlled run and demonstrate the knowledge item’s use, rather than citing retrieval alone.

## Ten practical examples (record-grounded, not runtime claims)

These are concrete request shapes using actual record families and named sample records where the index supports them. They describe expected behavior of existing evaluator paths, not verified outputs. The evaluator path can consume only the inputs wired into it and may not directly consume every retrieved record.

| Feature | Customer inputs | Retrieved knowledge / actual evidence | Applicable rule and evaluator behavior | Expected benefit | Remaining limit |
|---|---|---|---|---|---|
| Find My Hairstyle | Hair profile/photo-derived attributes, requested style, time/maintenance constraints | Hair terms/profiles and rules; `rule-hair-crown-side-volume` has external URL/page references and explicit non-prescriptive limits | Hair resolver then internal hairstyle feasibility pilot compares constraints/maintenance; retrieval alone is not score consumption | Narrows styles by practical constraints and explains silhouette tendency | Internal-only pilot; external pages not accessed; no face prescription or user outcome validation |
| Find My Beard | Requested beard style, available grooming time, profile constraints | Grooming terms/rules and local/external claim links | Grooming resolver then internal grooming feasibility pilot checks requested style and constraints | Makes maintenance tradeoffs visible | Coverage, density and growth assumptions need user confirmation; pilot not customer wired |
| Find My Colors | User-selected colors, optionally profile color observations and use case | Color terms, palette rules and combination relations | `color_guidance.evaluate_selection` and color intelligence evaluate selections and context | Helps compare palette/combination options | Personal color suitability is not proven; lighting and self/vision estimates vary |
| Build Outfit | Occasion, owned items, preferences, weather/fit constraints | Garment/footwear/accessory/outfit terms, relationships and composition rules | Candidate and outfit composition evaluators check supplied candidates against constraints | More coherent candidate sets from wardrobe and occasion | Evidence quality varies; stock, fit and comfort need current item data |
| Scan My Outfit | Image, detected garments/colors, occasion or user question | Garment/color/accessory terms and analysis rules | Scan analysis extracts attributes; color/aesthetic item evaluators assess the extracted selection | Turns detected components into actionable feedback | Vision errors propagate; no proof that every Module 4 claim is consumed in route |
| Daily Outfit | Wardrobe, occasion, preferences, optional weather/context | Outfit, garment, color, occasion and climate knowledge | Today evaluators score candidate items; composition combines signals | Faster outfit selection with constraints exposed | Weather and occasion sources can be incomplete; no runtime result audited |
| Wardrobe recommendations | Wardrobe inventory, item attributes, preferences, occasion | Garment fit/material/silhouette and color compatibility; accessory/footwear records | Wardrobe item and fashion candidate evaluation filters/ranks candidates | Surfaces combinations and useful missing categories | Avoid body suitability claims; item attributes may be sparse or user-entered |
| Discover For You | Preference selections, feed candidates, saved/liked items | Aesthetic terms, outfit and color rules; many local references | Discovery evaluators score existing candidate items; profile preferences are explicit inputs | More relevant feed through declared interests | Inferred taste can become circular from prior recommendations; no relevance benchmark here |
| Event Styling | Event type, dress code, location/climate, wardrobe and comfort constraints | Occasion/climate terms and rules, outfit composition records | Occasion retrieval plus complete-look/contextual evaluator checks candidate look | Converts event constraints into a practical outfit shortlist | Region/culture coverage is incomplete; dress code rules need user correction |
| Style DNA | User-selected aesthetics, colors, materials and disliked options | Aesthetic/color/material canonical terms and aliases; local knowledge links | Profile evaluator can apply explicit selections; preference APIs persist canonical IDs | Gives a reusable, editable preference profile | Selection is not a psychometric or objective identity diagnosis; avoid auto-labeling |

## Readiness and prioritized corrections

| Readiness | Domains / use | Conditions |
|---|---|---|
| **Ready for controlled testing** | Basic garment/footwear/accessory/outfit compatibility; user-selected aesthetic tags; occasion retrieval | Keep outputs as heuristic suggestions, show constraints, allow correction, and log record IDs/trace; no claim of proven personal suitability. |
| **Internal pilot only** | Hairstyle and beard feasibility/maintenance | Keep existing pilot boundary; inspect source passages and obtain expert review for high-impact face/coverage claims before customer exposure. |
| **Targeted evidence improvements needed** | Personal color recommendations; face-shape suitability; body/fit suitability; event dress-code coverage | Add reviewed, scoped evidence with population/context limits and actual evaluator trace tests. Face currently has zero classified records. |
| **Not ready** | “Trending now” or trend-led ranking | Need canonical trend entities, dated/source-accessible signals, provenance and recency policy; current collection has only 14 rules. |

Priority order:

1. **Keep draft overlays out of customer decisions.** Preserve the existing lifecycle gate; do not equate SQLite searchability with eligibility.
2. **Review high-impact suitability claims.** Begin with face/body/color and hairstyle/beard claims; narrow language to observed or sourced tendencies and include applicability/limitations.
3. **Resolve evidence identity and support.** For every external reference capture source title, publisher, exact URL, page/passage, access date and what claim it supports; have a reviewer confirm the match. Record source-access status distinctly from metadata presence.
4. **Audit local reference graph.** Detect cycles and chains that reuse the same external source; count independent sources per claim and prevent circular links from increasing apparent support.
5. **Complete record lifecycle metadata.** Populate titles and claim-level review decisions, classify support level separately from provenance, and map relationship domains.
6. **Add controlled decision traces for the ten paths.** Demonstrate retrieval, eligibility, actual evaluator consumption and resulting explanation for representative cases before describing any feature as evidence-powered.
7. **Build domain-specific evaluation sets.** Use human-reviewed examples for color, face/body suitability, fit and event coverage; report measured outcomes only after evaluation.

## Method and limitations

Read-only audit inspected the development SQLite index (`dev_knowledge/views/knowledge.sqlite`), its JSON documents/evidence tables, registry and archive README, archive-backed corpus loader/resolver, Module 4 resolution composition and relevant application evaluator functions. The index is a generated view and may be stale if rebuilt sources changed after its generation; the README records a 1,004-document build and the index also contains exactly 1,004 documents. Archive verification/knowledge CLI commands were started but did not emit output in this environment, so this report relies on registry hashes/counts and indexed metadata rather than claiming a fresh successful full verification. Linked external publications were not fetched. No evaluator runtime, production endpoint, accuracy benchmark, recommendation output, or customer data was exercised.

**Skipped / unchecked:** no source-page fetch, live recommendation run, full cycle analysis, or accuracy test. **Risk:** evidence links can be stale or fail to support their associated claims; customer-facing suitability should remain gated pending targeted review.
