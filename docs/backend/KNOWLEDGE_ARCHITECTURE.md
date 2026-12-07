# Fansivibe — Knowledge Architecture

## Module 3 K1 — Hybrid knowledge ownership

K1 records the approved hybrid ownership model. This section governs Module 3 ownership and describes the runtime as inspected at `876d5bb`. The original Step 5 design below remains historical context, including its proposed database-backed look retrieval and shared service.

FFO owns curated concepts, terminology, semantic relationships and evidence references. Specialized operational catalogs own their stable look codes, payloads, visual references and supported operational metadata. An operational entry can reference a curated concept when the relationship is established. Several looks can represent one concept, and an unmapped look keeps its existing identity. A concept link does not change a ranking weight, replace a saved ID, or require a catalog migration. Module 3 owns reusable applicability and feasibility conditions. Module 4 owns evaluating those conditions for a customer, selection, ranking, trade-offs, alternatives and explanations.

Module 2 remains authoritative for personal attributes, preferences, goals, everyday constraints, evidence, corrections, history and behavioral learning. Product and offer stores own actual attributes, price and availability from their sources. Wardrobe and saved-look services own customer items, reviewed garment observations and saved outfits. Trend terminology can be curated in FFO. Source observations, observation windows, retention and market publication history belong to the specialized trend pipeline. Customer experience owns collection flows, presentation and interactions, while infrastructure owns persistence and provider operations.

### Subject authority matrix

“Current” identifies the source used for the stated purpose today; a scope gap means there is no authoritative implementation for that capability. Intended authorities describe ownership, with adoption and detailed contracts left to later packages.

| Subject | Current authority and supporting source | Existing consumers and ownership gap | Intended authority, package and benefiting journeys | Open boundary |
|---|---|---|---|---|
| Facial styling and visual harmony | Catalog prose and Python face-fit maps govern current guidance and scoring. Module 2 profile fields support personal observations. | Hair and grooming rankers use face shape; proportional effects and conditions lack a curated representation. | FFO owns general effects and conditions, Module 2 personal evidence, Module 4 evaluation. **K6**. AI Stylist, Hairstyle, Beard, Grooming, Glasses. | Typed conditions and qualifying observation evidence. |
| Hairstyle | Python hairstyle catalog owns active look codes and payloads; migration rows support references. The FFO hair schema and Flutter fixtures support other representations. | Analysis, Stylist and look discovery reuse the catalog; schema coverage has no populated hair terms and fixtures repeat content. | Keep operational looks. FFO owns families, characteristics and applicability. **K7**. AI Stylist and Hairstyle. | Mapping granularity and ownership of derived display claims. |
| Beard and general grooming | Python grooming catalog owns active look payloads, supported by seed references, the grooming schema and Dart fixtures. | Beard and General Grooming use one beard-oriented candidate set; Flutter variants differ. | Keep operational look identity. FFO owns grooming concepts and conditions, including beard-independent content when reviewed. **K8**. Beard and Grooming in AI Stylist. | Beard-independent candidate eligibility and journey adoption. |
| Color and coordination | DB reference codes govern wardrobe writes. Python rules govern current scoring. FFO terms and bridge maps support conceptual discovery. | Owned outfits and Complete Looks use different color semantics. | FFO owns color concepts and qualified coordination claims; item stores own observed color; Module 4 owns scoring. **K9**. Outfit Scan, Wardrobe, Discovery, AI Stylist, Home. | Contextual roles, crosswalk precision and intentional policy differences. |
| Clothing, garments and fit | Wardrobe vocabulary and item/product records own operational facts. FFO garment, textile and fit terms support retrieval and mapping; scan produces observations. | Wardrobe, outfits, For You and Complete Looks use projections with different field depth. Physical fit prerequisites are incomplete. | FFO owns general construction, material and fit concepts. Item owners retain product/garment measurements; Module 2 owns personal measurements. **K10**. Wardrobe, Outfit Scan, Discovery, AI Stylist. | Evidence required for physical fit and distinct fit/silhouette inputs. |
| Outfit composition, accessories and eyewear | Owned and Discovery engines own current assembly rules. FFO accessory terms and pairings and grooming eyewear prose support guidance. | Outfit generation, Today and Discovery consume different rules. The Wayfarer term is accessory vocabulary; dedicated eyewear fit or a production Glasses evaluator was not established in the inspected wiring. | FFO owns composition and visual suitability claims. Module 4 owns application and alternative selection. **K11**, with K6 for facial effects. Glasses, Home, Discovery, Outfit Scan, AI Stylist. | Physical and optical fit boundaries, required roles and layer constraints. |
| Style identity and aesthetics | Module 2 owns personal style identity. Vibe maps govern operational defaults; FFO terms, product tags and Home presets support matching and display. | Today, Stylist and For You use defaults or tags; aliases can conflate aesthetics and dress context. | FFO owns general aesthetic characteristics and qualified regional/history relationships. **K12**. Profile, Home, Discovery, AI Stylist. | Exact equivalence versus affinity and preservation of explicit preferences. |
| Occasion and practical styling | Python occasion list serves knowledge labels; event types, profile constraints and weather each have separate owners. Engine maps govern current matching. | Event Styling, Today, outfit generation and Stylist consume context. Some accepted labels have no suitability rule. | FFO owns general dress/context conditions; Events and Module 2 own the customer's situation; infrastructure owns weather observations. **K13**. Event Styling, Home, Wardrobe, AI Stylist. | Label-only versus strict dress-code support, exposure and temporary context. |
| Fashion trends and evolution | Specialized stores and services own available observations; catalog activity and Home fixtures have separate feeds. FFO provides trend schemas. | Discovery reports catalog activity; Home reads the prototype. Video/search/media components do not establish a unified market publisher. | FFO owns curated terminology and qualified history. Specialized trend infrastructure owns observations and publication. **K14**. Home, Discovery and future Stylist enrichment. | Canonical links, source independence, retention, calibration and publication readiness. |

### Existing access and compatibility contracts

| Access path | Runtime responsibility |
|---|---|
| [KnowledgeSource](../../backend/app/domain/ports/external.py#L24) and [CatalogKnowledgeSource](../../backend/app/infrastructure/external/knowledge.py#L167) | The protocol declares hairstyle exact lookup, candidate listing and catalog version. The concrete adapter additionally handles grooming, occasion and item lists and corpus reads. Analysis, Stylist, look discovery and save validation reuse the relevant look operations. Candidate lists omit deprecated records. Exact lookup retains their codes for references, and an unknown code returns an empty lookup result. |
| [Knowledge application](../../backend/app/application/knowledge.py#L44) and [router](../../backend/app/api/routers/knowledge.py#L62) | Look and occasion reads use the adapter; category, color and material reads use the vocabulary repository. FFO endpoints read the schema registry. Existing pagination, validation, public/auth semantics and response shapes remain the compatibility baseline. |
| [FFO corpus](../../backend/app/data/ffo/corpus.py#L170), [validation](../../backend/app/data/ffo/validation.py#L18), [bridge](../../backend/app/domain/services/ffo_bridge.py#L25) and [reasoning](../../backend/app/application/reasoning.py#L107) | Corpus indexing checks document envelopes, required keys and alias targets. Full trend projection validation is separate. The bridge loads term/alias indices at import and carries mapping metadata; reasoning loads lexical evidence via `ffo_retrieval`, not the catalog adapter. `ffo_compatibility` exists separately; inspected production outfit paths use their own evaluators. Corpus digest identity currently depends on document IDs and versions. |
| [Saved looks](../../backend/app/application/saved_looks.py#L141) and [look seeds](../../backend/alembic/versions/0003_grooming_knowledge.py#L125) | Runtime look validation and database reference rows are distinct. Preserve stable codes, existing analysis and saved payloads, exact historical references and version contracts. Check cross-store compatibility before adopting new links. |

### Follow-on scope and coordination

- **K2–K5** own validation depth, canonical mapping, evidence quality and publication/version lifecycle. **K6–K14** own subject content described above. **K15** owns cross-consumer contract baselines, compatibility and adoption checks. Existing access paths are sufficient for K1.
- **Draft evidence containment (K5 coordination).** [Lexical filters](../../backend/app/domain/services/ffo_retrieval.py#L273) omit a status gate and [reasoning assembly](../../backend/app/application/reasoning.py#L107) forwards matching evidence. The shipped draft can therefore enter a reasoning request when that feature is enabled. Agree customer eligibility and preview semantics with reasoning and CX owners. Actual deployed exposure is unverified.
- **Synthetic trend freshness containment (K14/CX coordination).** [The prototype source](../../backend/app/trending/domain.py#L189) stamps fixture observations with request time; [its feed](../../backend/app/api/routers/trending.py#L72) returns `isStale=False`. Home uses that separate feed; Discovery catalog activity does not establish live demand. Coordinate fixture or unavailable presentation independently of the publisher. Actual deployed exposure is unverified. No fix for either concern was visible in the checked-out refs.
- Subject-specific corpus changes can be prepared independently after common conventions are agreed. Shared aliases, schema changes, profile selectors, Module 4 rules, APIs, migrations and Flutter consumers require coordination. Compare against the then-current baseline and test semantic compatibility, including unchanged codes that acquire a different meaning.
- Future integration belongs in the existing Home, Discovery, AI Stylist conversation and appearance journeys, Outfit Scan, Event Styling, Wardrobe and Profile. Retain the current navigation structure, theme, typography and layouts. Improve existing components through progressive disclosure, comparison and actionable alternatives, with low-friction personalization. Preserve guest/account gating, saves and try-on. K1 requires no Flutter change.

### Early K15 verification baseline

K1 uses existing offline lookup, historical deprecation, corpus and schema API checks. Results and limitations are recorded in [CURRENT_STATE.md](../../CURRENT_STATE.md#module-3-k1--knowledge-ownership-and-architecture-2026-12-04). DB-backed vocabulary and saved-reference integration, deployed reasoning and trend behavior, and Flutter workflows require separate verification.

## Module 3 K2 — Schemas and structural validation

K2 enforces the registered Draft 2020-12 envelope and applies the selected entity schema to each term payload before indexing. The Knowledge API continues to serve the registry and schema bodies through its existing endpoints. There are **27 registered schemas and 76 shipped documents**.

- Envelope and terms: `knowledge_document` governs `term`, `alias`, `relationship` and `rule`. Domain schemas describe their own fields, types, enums, nested objects and array items. The corpus uses the existing JSON Schema dependency in [validation.py](../../backend/app/data/ffo/validation.py), with cached validators and the existing ISO timestamp parsing behavior. Declared schema dialect and FFO version are checked independently of each document's integer revision. An optional document `x-ffo-version` declaration must match the current registry.
- Registry inventory: `garment`, `footwear`, `accessory`, `jewelry`, `bag`, `hair`, `grooming`, `makeup`, `color`, `material`, `textile`, `pattern`, `silhouette`, `fit`, `aesthetic`, `occasion`, `climate`, `culture`, `designer`, `brand`, `trend`, `trend_signal`, `product`, `wardrobe_item`, `outfit`, `user_style`, `knowledge_document`. Only the document envelope was edited. The dedicated trend projection validation retains its existing contract.
- References and rules: [corpus.py](../../backend/app/data/ffo/corpus.py) still checks registered entity and relation kinds, duplicate IDs and local alias targets. Relationship endpoints may reference external concepts. Rules require an object for `when` and nonblank text for `effect`, with optional bounded confidence. Condition keys and values remain extensible.
- Compatibility: all shipped records pass without content edits. The current schemas determine where null, empty collections, false and zero are valid. Validation preserves values and permitted extension properties as supplied. It reports errors rather than manufacturing, coercing or filtering records. Operational look catalogs and historical exact lookup retain their current contracts.

### Nine-subject structural readiness

The same envelope and applicable term checks now cover all registered domains. Neither schema presence nor structural validity establishes curated coverage, suitability or consumer adoption.

| Subject | Current structural support | Remaining structure and handoff | Existing journeys supported by future adoption |
|---|---|---|---|
| Facial styling and visual harmony | Relationship and rule envelopes can carry general assertions. | K6 needs typed visual effects, target features, applicability and unknown handling, with personal observations from Module 2. | AI Stylist, Hairstyle, Beard, Glasses |
| Hairstyle | Hair schema supports style and basic hair attributes. | K7 needs cut construction, starting requirements, upkeep and alternatives. | Hairstyle, AI Stylist |
| Beard and general grooming | Grooming schema supports a style and extensible attributes. | K8 needs regional growth and feasibility fields plus beard-independent guidance. | Beard, Grooming, AI Stylist |
| Color and visual coordination | Color schema supports descriptors and relationships. | K9 needs typed contextual roles, contrast and lighting/finish conditions. | Home, Discovery, Outfit Scan, Wardrobe |
| Clothing, garments and fit | Garment, fit, textile, pattern and silhouette have separate schemas. | K10 needs construction depth, measures, ease and evidence of physical fit. | Discovery, Wardrobe, Outfit Scan |
| Outfit composition and accessories | Outfit components and accessory, footwear, bag and jewelry schemas exist. | K11 needs role constraints, layering prerequisites and eyewear visual-versus-physical distinctions. | Home, AI Stylist, Glasses, Outfit Scan |
| Style identity and aesthetics | Aesthetic and culture terms have schemas. | K12 needs characteristic-level comparisons and qualified relationships; personal identity stays in Module 2. | Profile, Home, Discovery |
| Occasion and practical styling | Occasion and climate schemas provide basic structure. | K13 needs distinct activity and dress-code conditions and practical requirements. | Event Styling, Home, Wardrobe |
| Fashion trends and evolution | Trend and signal schemas cover specialized projections. | K14 needs linked concepts and evidence semantics, with observation/publication lifecycle owned separately. | Home, Discovery |

K3 owns normalization, K4 owns evidence quality, K5 owns publication and revision policies, and K15 verifies consumer integration. K2 verifies structure. Draft evidence in reasoning and synthetic Home trend freshness remain distinct K5 and K14/CX containment tasks. The offline verification record is in [CURRENT_STATE.md](../../CURRENT_STATE.md#module-3-k2--knowledge-schemas-and-structural-validation-2026-12-04).

## Module 3 K3 — Canonical vocabulary and normalization

FFO term IDs identify general fashion concepts. Term names are display labels and alias documents retain their own IDs and targets. Operational look codes, Wardrobe and product identifiers, event codes and Module 2 attribute or preference values remain under their existing owners. A mapping does not rewrite any of those values.

### Resolution and adoption

- [Corpus indexing](../../backend/app/data/ffo/corpus.py) validates local alias targets and any declared alias kind, then indexes names, IDs and aliases by entity kind. Lookup normalizes case, whitespace, hyphens and underscores. It returns the original input and exact identity, equivalent label, related or directional mapping, ambiguity, or unknown. Normalized aliases targeting different concepts within one kind fail validation. A label shared by different kinds can be queried with a kind. An unscoped ambiguous result returns all candidates in deterministic order and picks none. Existing flat literal aliases remain available where unambiguous by literal spelling.
- [The existing alias configuration](../../backend/app/data/ffo/knowledge/aliases/canonical_aliases.json) qualifies existing aliases without changing corpus IDs or adding lookup aliases. Loose and baggy jeans are related to wide-leg jeans. Generic tote bag points to a narrower canvas-specific term. Where both endpoints are local terms, direct `IS_A` gives a broader or narrower target according to direction. Other direct relations express relatedness and external endpoints remain allowed.
- [The product bridge](../../backend/app/domain/services/ffo_bridge.py) checks target kind, preserves mapping provenance and legacy confidence, and exposes `mapping_kind` and `exact_canonical_ids` for opt-in use. Only exact identity and equivalent terminology enter the exact projection. Title and other unconfirmed heuristic matches remain approximate. Existing Discovery/For You and Complete Looks still use the legacy projection, including the existing FFO concept filter. Exact constraints for new consumers should use the exact projection. Switching any existing filter or ranker requires separate approval and compatibility tests.
- Home and Event Styling retain event, vibe and occasion resolution. AI Stylist, Hairstyle, Beard and Grooming retain operational look codes and existing facial profile normalization. Glasses has accessory vocabulary and grooming eyewear guidance, with no dedicated evaluator established in the inspected path. Outfit Scan retains its vision normalization and Wardrobe retains DB vocabulary. Profile retains its Module 2 options and personal evidence. Fashion reasoning and semantic retrieval retain their existing query and reference behavior.

### Nine-subject terminology readiness

| Subject | Existing distinction and K3 boundary | Later dependency and benefiting journeys |
|---|---|---|
| Facial styling and visual harmony | Profile face shape, proportions and prominence describe a person. Visual balance is a styling claim. Shared resolution adds no equivalence between them. | K6 effect terminology and K15 adoption for Stylist, Hairstyle, Beard and Glasses. |
| Hairstyle | Operational look codes and hair descriptors are separate. Fade, taper and undercut receive no automatic equivalence. | K7 family and construction vocabulary for Hairstyle and Stylist. |
| Beard and general grooming | Selected style differs from growth coverage, density, length, construction and maintenance. Beard-independent grooming remains a distinct content area. | K8 for Beard and Grooming. |
| Color and coordination | Navy resolves as a specific color; generic blue is not promoted to navy. Beige, navy and neutral coordination roles remain distinct from color family; the Python scoring discrepancy remains separate. | K9 and Module 4 for Outfit Scan, Discovery, Wardrobe and Home. |
| Garments and fit | Denim and cotton remain textile and material concepts linked by `MADE_FROM`. Fit and silhouette are scoped separately. Size labels, dimensions and inferred attributes retain their source meanings. | K10 and Module 2 for Outfit Scan, Wardrobe and Discovery. |
| Composition and accessories | Garment categories, outfit roles and accessory terms are distinct. A generic tote does not confirm canvas. Visual suitability and physical fit need different evidence. | K11 and K6 for Home, Stylist and Glasses. |
| Aesthetics and identity | Product tags, fashion aesthetics and a person's preferences differ. Old money and grunge remain approximate bridge hints. Legacy vibe defaults do not confer confirmed preferences. | K12 for Profile, Home and Discovery. |
| Occasion and practical styling | Occasion, activity, dress code, environment and personal constraint have separate meanings. Existing context defaults are not new ontology aliases. | K13 for Event Styling, Home and Stylist. |
| Trends | Concept identity is separate from time-sensitive observations and popularity. K3 adds no trend equivalences or market claims. | K14 and specialized publication for Home and Discovery. |

K4 owns evidence quality and K5 owns publication and lifecycle. K6–K14 supply subject terminology and K15 verifies adoption with Module 4 and customer experience. Draft reasoning evidence and synthetic Home trend freshness remain open in the inspected refs. The offline baseline is in [CURRENT_STATE.md](../../CURRENT_STATE.md#module-3-k3--canonical-vocabulary-and-normalization-2026-12-04).

## Module 3 K4 — Claim evidence and knowledge quality

The corpus continues to carry document-level provenance, revision and status. Its source class, including `AUTHORITATIVE`, records a curation classification. It does not substantiate a particular claim. K4 adds optional `claims` to the existing [knowledge-document envelope](../../backend/app/data/ffo/schemas/knowledge_document.schema.json) for provenance and applicability that vary within the same document.

Each annotation identifies a statement by an ID scoped to its document and a type. Types cover definitions, observed or construction characteristics, physical requirements, styling tendencies, conditional compatibility, practical guidance, aesthetic interpretations, historical or cultural claims, and market observations. An annotation can carry source references, scope, conditions, limitations, qualitative support, uncertainty and a recorded review of a document revision. Conditions are descriptive inputs, not executable applicability rules.

- Local evidence references resolve against the same corpus index; a record cannot cite itself as support. External references are nonblank bibliographic references or locators whose reachability and factual support still require review. References are never fetched during validation.
- Omitted evidence means unrecorded, null means explicitly unknown, and an empty list records no references. A claim recorded as supported requires a nonempty reference list. Reference presence and valid structure do not establish support. Duplicate claim IDs, malformed references, and review metadata pointing to a future document revision are rejected. False, zero and empty condition values remain literal.
- Source reliability, claim support, applicability, vocabulary mapping, Module 2 observation confidence, completeness of personal information, Module 4 suitability, and K5 publication status are separate dimensions. K4 introduces no numeric confidence scale, automatic review, publication promotion or scoring change.
- [Corpus evidence extraction](../../backend/app/data/ffo/corpus.py) preserves optional claim annotations in internal evidence content. Existing reasoning serialization and recommendation consumers retain their current interpretation. A valid evidence ID proves membership in the evidence pack; it does not prove that generated prose follows from it. Existing hairstyle and grooming catalog scores are operational ranking inputs, not calibrated probabilities. Generic explanations and missing context still require Module 4/K15 review.

### Evidence readiness by subject

| Subject | Existing support and representative limitation | K4 capability and later adoption |
|---|---|---|
| Facial styling and visual harmony | Catalog framing prose and face-shape boosts do not establish a universal visual effect or suitability. | Scoped styling-tendency evidence and uncertainty. K6/Module 4 for Hairstyle, Beard, Grooming, Glasses and Stylist. |
| Hairstyle | Look copy describes construction and upkeep without claim-level sources. | Separate construction, physical requirements and styling tendencies. K7/K15 for Hairstyle and Stylist. |
| Beard and general grooming | Growth feasibility, maintenance and beard-independent advice need distinct claims. | Conditions and limitations can express coverage and maintenance without guarantees. K8/K15 for Beard and Grooming. |
| Color and coordination | Color terms and palette heuristics serve different roles; lighting and individual preferences affect interpretation. | Separate definitions and contextual tendencies. K9/Module 4 for Discovery, Outfit Scan and Wardrobe. |
| Clothing, garments and fit | The denim/cotton triple records internal curation; image appearance does not establish measured physical fit. | Separate construction and physical requirements with scoped references. K10 for Outfit Scan, Wardrobe and Discovery. |
| Composition and accessories | The fitted/wide rule records a condition and effect, without claim-specific corroboration. Visual eyewear harmony differs from physical fit. | Annotate conditional compatibility and its exceptions. K11/K15 for Home, Stylist and Glasses. |
| Aesthetics and identity | The quiet-luxury/minimalism relationship contains a broad curated assertion without chronology. | Distinguish subjective aesthetic interpretation from historical assertion and personal identity. K12 for Profile, Home and Discovery. |
| Occasion and practical styling | Category rules and weather proxies do not establish an event's actual dress code or comfort. | Scope practical guidance to relevant settings and exceptions. K13/Module 4 for Event Styling, Home and Wardrobe. |
| Trends and evolution | Curated labels, catalog activity, fixture data and observed popularity have different evidence bases. | Market-observation annotations keep scope and limitations explicit. K14 and specialized trend infrastructure own freshness and publication for Home and Discovery. |

The shipped cropped/high-rise visual-effect rule, denim/cotton relationship, fitted/wide compatibility rule, quiet-luxury/minimalism relationship and grunge/punk historical relationship retain their existing assertions, revisions and statuses. Their source fields name internal FFO curation, and there is no inspectable cited publication in these records. Their real-world support remains unverified. The regression fixtures annotate copies and exercise validation without asserting evidence about those shipped claims.

### K3 follow-up and containment

K3 changed `knowledge/aliases/canonical_aliases.json`, adding relation metadata for the existing loose/baggy-jeans and tote-bag mappings. No individual alias document, target, ID or revision changed. The shared config has an FFO compatibility version and no per-document revision. The current digest hashes FFO version and document ID/revision pairs, so this config-only semantic change is outside its coverage. The current contract therefore calls for no alias-document revision bump. K5 should decide how semantic configuration and historical interpretation participate in content identity.

Draft reasoning evidence and synthetic Home trend freshness still require separate containment before affected release. Existing Discovery consumers still use the legacy approximate concept projection; K4 retains both projections and leaves adoption to Module 4/K15. K5 owns publication and revision enforcement, K6–K14 own later subject evidence, and K15 owns consumer integration. Test results and local verification limits are recorded in [CURRENT_STATE.md](../../CURRENT_STATE.md#module-3-k4--evidence-and-knowledge-quality-2026-12-04).

## Module 3 K5 — Publication and lifecycle

### Customer evidence eligibility

| Document state | New customer reasoning evidence |
|---|---|
| Draft | Excluded. |
| Reviewed | Excluded until separately published. |
| Published | Eligible for retrieval, subject to the existing query and reasoning checks. Status alone does not establish factual accuracy or individual suitability. |
| Deprecated | Excluded from new evidence. Existing internal corpus inspection retains the record. |

The customer reasoning application requests published-only lexical retrieval and rechecks the actual document and returned evidence status before passing evidence to the reasoner. A published document's optional claim annotation is omitted from that request if it cites an ineligible local document. Scoped hybrid retrieval applies the same policy to lexical fallback, new embeddings and hits from a prebuilt index. The live route currently uses lexical retrieval. Internal corpus inspection and benchmarks retain their existing scope. The customer request has no draft-preview switch. The reasoner's existing admission and reference selection receive the filtered pack.

An empty eligible pack returns the existing insufficient-evidence response shape and does not call the reasoner. Flutter already handles empty conclusions with missing evidence. All **76 shipped documents** remain intact: **66 published, 9 reviewed, 1 draft and 0 deprecated**. Legacy published documents need no backfilled claim annotation to stay eligible. Existing internally curated assertions still need qualified factual review before stronger claims are made.

### Identity, review and historical access

- The public reasoning envelope retains its revision-based `corpus_digest` contract and format. Internal `ffo-content/2` uses a separate SHA-256 identity over document bodies (including claim evidence and status), FFO version and registered schemas, relationship types, and effective shared alias qualifications. Document ordering, object key order, and JSON formatting do not change the identity. Meaningful array order is preserved. This identity is checked by semantic index reuse and corpus readiness. It does not fingerprint deployed ranking code, prompts or live observations.
- Claim reviews record the revision actually reviewed. `stale_claim_review_ids` reports pins to older revisions. K5 neither changes document status nor applies a blanket stale-claim exclusion. The workflow requires a revision bump and renewed review when relevant content, support or applicability changes. Detection by revision alone cannot establish that a same-version content edit was reviewed.
- Existing hairstyle and grooming candidate lists exclude deprecated looks, while exact lookup preserves them for references. Analysis retains its existing knowledge-version pin; canonical IDs, alias targets and saved records remain valid. Neither digest archives content. Full historical replay requires retained artifacts and is not implemented.

### Research-to-publication workflow for K6–K14

1. Define the subject coverage and practical user questions, then inventory existing knowledge and gaps.
2. Research reliable sources and permitted datasets. Record provenance, usage permissions, scope and limitations before collection.
3. Structure general knowledge in FFO or the relevant specialized catalog under DEC-031. Keep operational facts and personal information with their existing owners.
4. Apply K2 structural checks, K3 identity and semantic checks, and K4 evidence, applicability and limitation checks.
5. Have a qualified reviewer assess domain accuracy and practical usefulness, and record the revision reviewed. Resolve or qualify contradictory and unsupported claims. Keep unapproved work in draft or reviewed state.
6. Publish only the approved revision, verify its consumer eligibility and compatibility, then coordinate adoption with the existing feature and Module 4 owner.
7. Track corrections, revise evidence and applicability, renew affected reviews, and deprecate with stable references where required.

Structural validity, canonical identity, semantic relationship integrity, traceable sources, applicability, domain review, revision consistency and publication eligibility are separate gates. Automated checks cannot establish factual accuracy, useful coverage or usage permission.

Synthetic Home trend freshness remains a separate K14/CX containment item. Discovery keeps its existing approximate projection pending Module 4/K15 adoption. No domain research, dataset collection or expansion was started in K5. Verification is recorded in [CURRENT_STATE.md](../../CURRENT_STATE.md#module-3-k5--knowledge-publication-and-lifecycle-2026-12-04).

## Module 3 K6.2-R1 — Unknown draft provenance confidence

`provenance.confidence` is required for terms, aliases, relationships and rules. A draft can use explicit null for unknown or unassessed numerical confidence. Known zero and all other valid numeric values retain their existing meaning. Reviewed, published and deprecated documents require numeric confidence. Claim support, publication status, personal observation confidence and personalized suitability are independent.

| Component | Behavior |
|---|---|
| `corpus.validate_document`, `load_documents`, `build_index`, and `CatalogKnowledgeSource.retrieve_corpus_documents` | Load and validate null-confidence drafts, retain canonical and relationship checks, and preserve explicit null on internal reads. An omitted field or a null value on a non-draft fails validation. |
| `ffo_retrieval.retrieve` | Skips null-confidence documents before scoring or converting provenance to a float. Numeric evidence retains existing ordering and confidence. |
| `ffo_semantic.build_semantic_index` and `hybrid_retrieve` | Skip embedding null-confidence documents, stamp the entire index input and exclude ineligible candidates from prebuilt hits. Lexical fallback uses the same lexical path. |
| `ReasonFashionQuery.execute`, reasoning evidence conversion and reference selection | K5 scopes retrieval and rechecks publication before conversion. Published evidence stays numeric. References are selected from the admitted evidence and checked against the existing permission boundary. |
| Knowledge API and Flutter | The schema endpoint returns the updated schema. Customer responses carry the existing categorical reasoning confidence, with no nullable provenance field added. |
| `corpus.content_digest`, public `corpus_digest` and `main._check_corpus` | The internal digest includes the schema and invalidates older semantic indexes. The public digest still derives from document IDs and revisions. Corpus readiness accepts validated drafts. |

No rubric or automatic promotion accompanies this change. A null-confidence draft must acquire legitimately assessed numeric confidence before transition under the current policy. Any broader publication policy requires a separate decision.

## Module 3 K6.3B — Qualitative rule compatibility pilot

The envelope structurally accepts explicit null for rules across lifecycle states. Confidence remains required. Non-rule null values remain draft-only. Structural validation is separate from review and publication eligibility. Numeric retrieval, legacy public revision pins and response contracts retain their existing meaning.

Fixture callers inject independent review, usage and release digest pins. Review and usage bind the rule identity, revision, payload, K4 claims and reviews, and direct local source bodies while excluding status and publication time. Release uses a separate digest purpose and includes the complete rule, including status and publication time. External pins stay outside the digest input. Repository metadata and the public request cannot supply these pins. There is no production approval loader or persistent approval schema in the pilot.

The pilot treats all claims as essential. At least one must match the payload effect and conditions exactly. Reviewed maturity accepts limited or supported claims with current reviews, locators, applicability and limitations. Ranked qualitative rules require published status, supported claims and all three valid pins. Local evidence must be published numeric knowledge. Missing, stale or ineligible required evidence suppresses the entire rule before ranking or model assembly. Draft, reviewed and deprecated qualitative rules remain inspectable and unranked.

Lexical tiers and cosine ordering stay independent of confidence. Semantic indexes track both FFO content identity and the admitted qualitative ID set. Direct semantic search scores its already built snapshot. Hybrid reuse rechecks current corpus and approvals before returning evidence. Internal evidence carries explicit null and the prompt renders unassessed numerical provenance alongside reviewed claim support, conditions, limitations and evidence references. Legacy raw reasoning input retains its historical missing-confidence fallback for numeric evidence. Rule effects retain the existing reference namespace and admission checks.

Before adopting this path for actual records, approve a trusted approval source. The minimum proposed persisted representation is a separately controlled receipt keyed by rule identity and revision, with review and usage decision pins, decision identities and dates, and a separate release authorization pin and authorizer. The existing claim review stores reviewer identity, time and revision. It supplies neither a review-content pin nor the usage or release decisions. No persisted extension or real approval was added.

## Module 3 K6.3C1 — Trusted qualitative approval receipts

**Proposed, pending approval and verification of release controls.** Use one version-controlled receipt bundle alongside the corpus in the controlled backend release. No production receipt is authorized by this review. The K6.3B fixture path and DEC-034 remain in force.

### Receipt and authority

Use a versioned bundle with one effective entry per `doc_id` and `version`. A receipt records an active or withdrawn state. An active entry has three distinct decisions. Reuse K4's claim reviewer identity, timestamp and revision by reference. Receipt coverage associates every essential claim with its K4 review and a qualification verification reference. Multiple qualified reviewers can cover different claims. The review decision pins the whole reviewed rule. The usage decision covers each cited source and the specific publication use. The release decision authorizes the exact published artifact, including the status and publication timestamp that the pilot already hashes. Decisions carry authenticated event references. Keep credential evidence and any personal details in the access-controlled review record.

Non-loadable synthetic example. The timestamp, actors, events and digest placeholders below are illustrative.

```json
{
  "format_version": 1,
  "receipts": [
    {
      "doc_id": "rule-synthetic-example",
      "version": 2,
      "state": "active",
      "review": {
        "decision": "approved",
        "digest": "<review sha256>",
        "claims": [
          {
            "claim_id": "synthetic-claim",
            "k4_reviewer": "synthetic-reviewer",
            "reviewed_at": "2026-12-04T10:00:00Z",
            "qualification_ref": "synthetic-qualification-verification",
            "approval_event": "synthetic-review-event"
          }
        ]
      },
      "usage": {
        "decision": "approved",
        "digest": "<review-purpose sha256>",
        "actor": "synthetic-usage-approver",
        "decided_at": "2026-12-04T10:15:00Z",
        "scope": "Customer reasoning may use original prose and bibliographic citations.",
        "sources": [{"reference": "https://example.invalid/fixture", "locator": "Figure A"}],
        "approval_event": "synthetic-usage-event"
      },
      "release": {
        "decision": "authorized",
        "digest": "<release sha256>",
        "actor": "synthetic-release-authorizer",
        "decided_at": "2026-12-04T10:30:00Z",
        "approval_event": "synthetic-release-event"
      }
    }
  ]
}
```

A curator can prepare a candidate but cannot authorize their own release. Verify reviewers from authenticated repository or organization identities and an independently maintained qualification record. The authorized usage approver checks each current external reference and locator or local document ID against intended use. Release authorization comes from a separate authenticated release owner who verifies every review and usage decision, and approves the final receipt and exact deployable record. Repository events must bind the exact change. Dismiss stale approvals and prevent self-approval, direct pushes and routine bypass across content, receipts, trust rules and build workflow paths. If a specialist supplies an offline review, a designated owner must verify their identity and qualification and attach the evidence in the controlled review record before relying on it.

Embedded event references point to decisions over the content and usage pins. Verify those decisions in the release gate. Record final tree approval and build/deployment attestation outside the payload they authorize, so the receipt does not need to contain a reference to an approval over its own final bytes. The employed registry or release system must bind the approved source commit and bundle to the immutable image digest consumed by deployment.

### Trust and runtime loading

The production Dockerfile copies `backend/app` into the image. Production Compose consumes backend tags and shows no app volume mount on the primary or canary. The Dockerfile also gives the service user ownership of `/app`. The deployment runbook describes tagged-image rollback. These are compatible with co-packaging receipts and corpus, but do not establish a trusted release chain. The tracked tree has no CODEOWNERS or hosted review workflow. Hosting rules, actual reviewer roles, registry controls, release automation, root filesystem/mount settings and deployed image provenance cannot be verified from the checkout.

Before enabling production loading, demonstrate protected merge and path review, a controlled evidence or approval register, trusted CI bound to the reviewed commit, artifact identity and integrity from build to deployment, and a deploy identity that can promote only approved image digests. Lock down receipt and corpus paths against post-build writes and bind mounts. Audit exception and rollback access. A digest created by the person who authored a JSON file proves content correspondence only. The authenticated approval events and the controlled build and deployment chain establish authority. The existing shared operator key does not establish individual domain or release identity.

A future loader reads only the fixed bundled path from the trusted release artifact, with no request or writable directory override. Load corpus and receipts together once per process and validate against the same immutable document snapshot. Reconcile every essential K4 review and source reference, require exact rule ID and revision, enforce the pilot's review and usage and separate release digests, and project active receipts to the existing `QualitativeRuleApproval` map. Inject that snapshot into `ReasonFashionQuery` at the application composition boundary. Use the same snapshot for index construction, hybrid checks and readiness. The public API supplies neither receipts nor authorization. Process readiness and operator diagnostics must distinguish corpus health from receipt bundle health.

### Fail-closed behavior, withdrawal and index identity

- In a release with the qualitative route disabled, supply no approvals. When enabled, a missing, unreadable, malformed, conflicting or unverified bundle yields an empty qualitative approval map and a release/readiness error. Candidate rollout fails its check. Numeric evidence retains existing eligibility.
- Missing, stale, withdrawn or mismatched individual receipts produce no eligibility for that rule. Reject duplicate rule/revision keys. A malformed bundle must never fall back to cached approvals. Record bounded operator diagnostics without exposing decision identities or credential records to customers.
- Withdraw by superseding the active entry with a controlled tombstone keyed to the same rule and revision, recording the withdrawing authority, time and reason. Remove the rule from eligibility and optionally deprecate the knowledge document through its existing lifecycle. The deployed snapshot remains effective until cutover, so rehearse draining every serving primary, canary and replica and disabling the qualitative route for urgent withdrawal. A rollback after withdrawal must turn the route off or use a new artifact carrying the latest withdrawal state. An older artifact must never restore the withdrawn receipt. A requirement for immediate revocation without controlled cutover would rule out a repository-only approach.
- Keep the existing rule digest purposes and `ffo-content/2` and public revision digest algorithms. On corpus or schema changes the existing index identity changes. Add a separate canonical receipt snapshot digest to semantic index compatibility, covering validated receipt entries and tombstones so receipt changes invalidate reuse even when the admitted ID set is unchanged. Retain the admitted ID comparison and final evidence recheck. Stamp cached approvals and readiness with the same release snapshot and rebuild indexes on cutover.

### Alternatives and future file boundaries

| Option | Assessment |
|---|---|
| Repository-managed receipts with controlled artifact release | Smallest choice if protected approval, verified identities, artifact provenance and withdrawal controls are demonstrated. Fits the existing file-backed corpus and artifact packaging. Withdrawals depend on controlled cutover. |
| Existing application persistence | Could make withdrawal visible between deploys. No qualifying trusted reviewer and release authorization workflow was verified. Persistence alone supplies neither identity nor authorization, and adds storage, permissions, audit and cache coordination. Revisit only if release-time withdrawal proves insufficient and a trusted persistence path exists. |
| Separate approval service | Can support independent control or rapid revocation, with additional operational, authentication and availability cost. No demonstrated need for this during the bounded rule rollout. |

Proposed future files, subject to approval. Add `backend/app/data/ffo/knowledge/approvals/qualitative_rules.json` and a strict loader in `backend/app/data/ffo/approval_receipts.py`. Keep `corpus.py` as the digest and eligibility owner. Use `backend/app/main.py` and `backend/app/api/routers/reasoning.py` for immutable startup/readiness and trusted injection, and `backend/app/domain/services/ffo_semantic.py` for receipt-aware compatibility. Add `backend/tests/test_ffo_approval_receipts.py` and extend `backend/tests/test_ffo_qualitative_pilot.py`. Verify or establish controlled path review and release automation before choosing hosting-specific control files. Verify `backend/Dockerfile`, `backend/docker-compose.production.yml` and `docs/PRODUCTION_DEPLOYMENT.md` for artifact integrity and safe rollout/rollback. No database, User Model, Flutter, ranking, operational catalog or public response change is proposed.

## Module 3 K7.1 — Initial hairstyle taxonomy and construction knowledge

FFO owns reusable construction and feasibility evidence. The operational catalog retains recommendation IDs and presentation. The User Model owns personal observations and Module 4 owns individual suitability. Each new record is an unreviewed version-1 rule with explicitly unknown numerical confidence. Source locators and conditions are in the JSON records.

Use a hairstyle family as a grouping, a named style as a recognizable construction, and a variation as a specific alternative within a family. Sectioning, layering or point cutting are techniques. Taper, fade and undercut describe transitions or contrasts that can vary independently of the top style. Terminology can overlap, so compare the actual boundary and neither infer synonymy nor create an alias. Wave, curl, coil, density and growth direction describe the hair. Matte, polished, separated and slick describe finishes. Families can overlap across these dimensions and do not need gender categories.

| Family | Initial structured coverage | Remaining gap |
|---|---|---|
| Short cuts | [Uniform buzz cut and graduated crew cut](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-buzz-crew-construction.json) and [Caesar cut with straight fringe](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-caesar-fringe.json) | Guard-independent variation and daily maintenance comparisons |
| Crops | [Textured crop with low-fade variation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-crop-textured-top-construction.json) with front edge, crown texture and low fade separated | French crop naming, dry fringe variations and overlap with Caesar |
| Lifted | [Quiff, blended and disconnected sides](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-quiff-construction.json) and [Pompadour, connected example](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-pompadour-construction.json) | Brushed-up variation and crossover terminology in more cut examples |
| Parted | [Curtain fringe with a central opening](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-parted-curtain-fringe-construction.json) plus existing K6 part-placement guidance | Standalone side/centre profile boundaries and asymmetrical variations |
| Swept | [Slick-back and softer brushed-back finish](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-swept-back-finish-construction.json) | Broader product and effort comparisons across hold and texture |
| Natural texture | [Wavy, curly and coily hair in natural dry fall](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-texture-dry-shape.json) and [Sculpted tapered Afro](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-sculpted-tapered-afro.json) | More Afro constructions and texture-specific feasibility evidence |
| Pixie and short layered | [Asymmetrical reverse pixie example](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-textured-pixie-variation.json) | Blended, longer-fringe and other pixie variations |
| Bob and lob | [One-length bob and longer bob with interior layers](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-lob-perimeter-variation.json) | Graduated, angled and texture-specific profiles |
| Medium and long layered | [Shag and long layered construction with perimeter retention](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-shag-and-long-perimeter.json) plus existing K6 dry face-frame endpoint | Face-framing and long-layer variation profiles beyond basic construction |
| Braids | [Cornrows, including a feed-in variation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braided-cornrow-feed-in.json) | Individually sectioned plaits, additional techniques and cultural context |
| Twists and locs | [Two-strand twist styling and starter loc construction](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-twists-and-starter-loc-distinction.json) | Flat twists, mature loc care, cultural context and feasibility by method |
| Tied and arranged | [Ponytail base and wrapped bun updo](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-arranged-ponytail-and-bun.json) | More anchor heights and updos without a ponytail base |

The FFO hair term payload has `style`, basic length, parting, styling, texture and volume. It has no defined structured family or variation axis, regional construction, transition or practical feasibility fields. Keep those observations in the current rule and claim fields. Defer indexed hairstyle terms and aliases because shared canonical indexing is status-agnostic. No new relation or canonical anchor was needed. Use related terminology descriptively in review, without treating brushed-up, quiff and pompadour, or curtain fringe and centre part, as equivalents.

| Existing operational code | Proposed conceptual association |
|---|---|
| `textured_quiff` | Quiff construction with a separated finish. A candidate example, with no inherited suitability or maintenance claim. |
| `classic_pompadour` | Pompadour construction with backward sweep and front lift. The published catalog title does not make it identical to the specific Joth Davies perimeter variation. |
| `side_part` | Side part placement plus a taper and separate finish. Reference the K6 part-placement rule as context. |
| `brushed_up_undercut` | Brushed-up direction with shorter undercut sides. Its lift overlaps with the quiff comparison, while the undercut transition remains a distinct modifier. |

Reuse K6 crown and side volume, forehead coverage, part placement and dry face-frame endpoints as visual context. The K7 rules describe construction and starting conditions. They do not reassert K6 effects or map any style to a face shape.

**Source use and visual references.** The manufacturer tutorials are examples of professional technique, not evidence for popularity, universal suitability or fixed upkeep. Specialist course material scopes culturally meaningful cornrow, twist and loc constructions. Sources are cited in the records for internal review. Release and reproduction rights for third-party material remain unconfirmed. Independent reviewers should include a barber or hairdresser for cuts and a qualified natural-hair braider or loctician for the textured and arranged sections within their practice.

- For short cuts, crops, lifted and swept looks, use matched dry front, side and back views. Record front edge, crown, side transition and unstyled versus finished direction. Hold camera, head angle and hair density constant within comparisons.
- For parted, pixie, bob, lob and layered looks, show the front division and perimeter plus the side and back construction. Pair dry released ends with a controlled section or before/after view where necessary to distinguish interior layering from perimeter length.
- For textured styles, braids, twists, locs and updos, show dry resting shape and section or anchor placement. Use front, side and back plus close views of row paths or attachment where relevant. Document shrinkage, section coverage and starting condition. Separate starter locs from established locs and use permitted, consented reference material. Images cannot establish tension, comfort or suitability.

## Module 3 K7.2 — Regional construction and dry feasibility

Eleven unreviewed version-1 rule drafts deepen five hairstyle groups without adding indexed terms, aliases or operational mappings. The JSON records hold the source locators, applicable observations and limitations. A documented example establishes a construction option. An observed dry condition is needed before estimating individual feasibility.

| Group | New rule records | Comparison and future reference |
|---|---|---|
| Short | [Brush cut with taper or fade](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-brush-cut-upright-top.json), [Crown whorl and short top transition](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-short-crown-whorl-assessment.json) | Front, both sides and back, plus a dry crown close-up. Compare all-over length, retained short top, forward fringe and the crown whorl. Document starting density and whether some crown length was retained. |
| Crop | [French crop, textured crop and Caesar examples](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-french-crop-caesar-differentiation.json), [Shorter or longer crop fringe, with blunt or broken edge](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-crop-fringe-length-edge-feasibility.json) | Match front and profile views. Identify short versus longer dry fringe, continuous versus broken edge, top texture and side band independently. Control curl contraction, finish and camera angle. |
| Lifted | [Brushed-up top with a disconnected undercut](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-brushed-up-undercut-regions.json), [Low, mid and high fade placement versus shortest endpoint](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-fade-placement-and-endpoint.json), [Front-focused quiff, brushed-up top and raised backward pompadour](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-style-dry-hold-check.json) | Profile and back reveal front lift, crown, shorter sides and upper join. Compare blended and disconnected builds, low/mid/high placement at comparable endpoints, and finger-set versus directed drying. Record the unstyled starting hair. |
| Parted | [Classic side-part cut and natural part placement](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-classic-natural-side-part-profile.json), [Longer reversible fringe, centre opening or one-sided sweep](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-parted-reversible-fringe-variation.json) | View front and both sides with the same length left in place. Show the natural split, a deliberately moved part and each sweep direction. Hold lens, lighting and frame position constant. Capture dry rebound at the front. |
| Swept | [Graduated slick back with a looser finish option](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-slick-back-front-to-crown-length.json), [Connected and disconnected backward or side sweep](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-swept-connected-versus-disconnected.json) | Front, profile and back with the top released and brushed back. Show the nape, shorter crown or retained length, hidden join, edge treatment and combed versus loose finish. Compare the same cut where possible. |

Use commissioned or licensed references with appropriate consent and document the starting hair, regional dry lengths and technique. Keep images as observable construction references. No image establishes hold, upkeep or use across textures by itself.

The existing `textured_quiff` is a possible example for the dry-lift comparison. `classic_pompadour` also needs the retained backward sweep assessed. `side_part` can illustrate the separate side length and styled division. `brushed_up_undercut` is a composite of top direction and side contrast. Its catalog mentions faded sides, so it is not interchangeable with the documented single-length disconnected example. These are proposed associations. The input and analysis could later ask about usable dry length and natural fall. Results and comparisons could explain the regional changes, while Stylist could offer a lower-effort finish or defer a transformation until more length is available. Module 4 retains decisions about personal suitability. Reuse the existing K6 crown/side, forehead, part-placement, framing and sideburn rules for visual explanation.

The rule conditions represent scoped observations, not a canonical profile or executable individualized feasibility test. Hair schema fields still lack typed regional lengths, linked variations and comparable effort and transformation fields. Draft terms and aliases still participate in shared canonical lookup, so they remain deferred. Day-to-day hold, maintenance and grow-out need further evidence and qualified review.

## Module 3 K7.3 — Natural texture, pixie, bob and layered constructions

Twelve version-1 draft rules carry explicit unknown numerical provenance confidence. Each records the relevant regions, a dry assessment, a claim and source locators. Style, starting texture and finish are separate. Prior K6 rules still supply visual framing and crown/side emphasis. K7.1 and K7.2 retain the existing construction and assessment baselines.

| Family | New draft records | Remaining boundary |
|---|---|---|
| Natural texture | [Wave and curl arrangement with a diffuser](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-wave-curl-drying-arrangement.json), [Rounded curly cut with layered body](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-rounded-curly-layer-layout.json), [Rounded Afro with fuller lower perimeter or local taper](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-natural-rounded-afro-perimeter-choice.json) | Curl response, density and condition vary by region. No fixed shrinkage allowance, heat setting or guaranteed hold. |
| Pixie | [Connected head-following pixie](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-pixie-connected-head-following-profile.json), [Retained long fringe with a swept pixie finish](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-pixie-long-fringe-sweep-and-ear.json), [Pixie grow-out with a blended bixie option](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-pixie-growout-bixie-nape-bulk.json) | A reversible sweep and an undercut have different consequences. Grow-out depends on existing lengths and the next perimeter. |
| Bob and lob | [Blunt outside line with nape graduation or body layers](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-graduation-nape-weight.json), [Level, bilateral forward-angle and one-sided bob](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-angle-versus-side-asymmetry.json), [Curly or textured bob and shoulder-relative lob](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-bob-lob-curly-dry-endpoint.json) | A blunt edge does not disclose internal structure. A single photo cannot establish bilateral angle or shoulder contact. |
| Medium and long layered | [Medium soft shag with connected front sides](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-medium-shag-crown-fringe-join.json), [Long layering with a fixed front guide](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-long-front-guide-overdirection.json), [Fine-hair face perimeter and dense-back underlayer options](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-layered-fine-perimeter-and-dense-underlayer.json) | Existing short layers constrain new guides. Keep or remove weight locally according to the actual dry ends and covering lengths. |

Future visual references should use licensed or commissioned material with documented consent. Keep camera, lighting, head position, finish and starting conditions comparable. Capture:

- **Natural texture** · Front, side and back, with a close-up of the same dry curl beside its gently stretched state. For rounded versus tapered Afros, show the lower side and nape independently from the round upper body. Record density and whether the hair was picked, compressed or diffused.
- **Pixie** · Front, both profiles and rear. Compare short versus retained swept fringe and blended versus disconnected sides and nape. Include the same cut in a dry resting and styled state. Ear position, crown growth and directed drying can change what is visible.
- **Bob and lob** · Rear and profile for a blunt edge versus nape graduation. Show interior sections separately from the released perimeter. Use both profiles and a level front view for angled versus level and deliberate side asymmetry. Include a dry shoulder-relative check with the usual finish and no head tilt.
- **Layered cuts** · Front, profile and rear with the same part. Compare short and long face-frame endpoints and distinguish a shag crown/front-side connection from retained-perimeter layering. Record starting length, density, dry spring and the region where weight was removed.

Future analysis can request regional dry length and natural fall. Hairstyle details and AI Stylist can explain a local adjustment, compare a reversible finish or defer a transformation until length is available. Texture-aware suitability and lower-effort choices remain Module 4 decisions. Draft canonical lookup remains unresolved and existing rule fields do not provide a typed hairstyle profile. Claims rely on the cited technique demonstrations and scoped professional judgments. Require qualified regional and texture-specific review and assess release usage separately.

## Module 3 K7.4 — Braids, twists, locs and arranged styles

The version 1 drafts extend the existing cornrow, temporary twist, starter loc and ponytail-base examples. They distinguish how hair is sectioned, how it is held, what is added and what the finished arrangement shows. Read the rule conditions as prompts for assessment and wearer input. Loc creation and maintenance require a separate conversation from a temporary set. Preserve the wearer's preferred terminology and avoid inferring cultural identity from a hairstyle.

| Future comparison | Required views and visible features | Starting conditions, controls and confounders |
|---|---|---|
| Individual braids and scalp-attached rows | Front, side and back plus a root detail showing individual bases, row paths and the start of a free tail | Record dry regional reach, density, row width and added hair. Tail position can hide root attachment. |
| Section arrangements | Overhead and nape details showing square, triangular, rectangular or offset layout and spacing | Compare similar starting density and finished braid or loc size. A finished bundle may cover the parts. |
| Feed-in and root-start methods | Root and sequential side details showing the first added hair and changes in braid thickness | Record natural hair grip and extension amount. Control fiber texture, section size and lighting. A smooth transition can conceal the join. |
| Hanging two-strand and flat twists | Side, back and section detail around the pickup line and where the tail becomes free | Document dry shrinkage, local reach and whether extension material was used. Compare equivalent sections, since clustering can obscure pickup. |
| Temporary twists and starter locs | Matching side and root details, with a separate released finish when applicable | Document intent and starting method independently. Similar fresh starts can be visually indistinguishable. |
| Loc sections and established arrangements | Overhead grid, back and side with locs first released and then gathered | Record stage, usable loc length, density, approximate size and added hair. Gathering distorts part visibility and apparent length. |
| Ponytail anchor heights | Side and rear with front hairline and nape views for high, middle and low anchors | Use the same cut and dry texture. Record which regions reach and which are intentionally free. Head tilt and smoothing alter apparent placement. |
| Twisted, wrapped and looped buns | Side and rear with an assembly detail showing tail subdivision, wraps, loops, pins and bases | Match usable reach and anchor height where possible. Record hidden padding or accessories, which can change apparent volume. |
| Single-anchor, section-based and partial-up styles | Front, side, rear and section details before supports are concealed | Record shortest sections and dry reach to each local anchor. Check which lower sections are intentionally released. Hidden pins and multiple supports can look like a single base. |

For each comparison use licensed or commissioned material with consent for the specific views and intended use. Keep head position, lens, lighting and finish consistent. Record comfort separately from any image. Source links in drafts support internal original descriptions. Release usage and professional review remain pending.

Once approved, the comparisons could expand Hairstyle results and detail screens with texture-aware construction and regional feasibility explanations. AI Stylist could ask about dry reach, comfort, extension preference, maintenance and removal before discussing temporary options or longer-term transformations. Regional feasibility, accessory fit, maintenance effort and commitment are scoped rule conditions today. The corpus has no typed hairstyle profile or individualized eligibility calculation for them.

## Module 3 K7.5 — Cross-family feasibility and maintenance

The K7.1–K7.4 rules supply construction and starting observations. K7.5 adds reusable comparisons for restoring a finish, maintaining the underlying cut or installation, and deciding what additional information a style needs. All comparisons are version 1 drafts with limited practical support. Daily preparation, routine care, professional services and eventual removal are separate effort contributors.

| Existing family | Feasibility check | Preparation and maintenance comparison |
|---|---|---|
| Short cuts | Crown whorl, ears, sideburns and nape outline | Natural dry reset, outline touch-up, distinct transition or top work |
| Crops | Dry fringe reach, root direction and edge | Finger reset or local directional work, fringe refresh separate from fade maintenance |
| Lifted | Front and crown length, observed volume and lift | Local lift versus sectioned backward lift, tools and hold |
| Parted | Natural separation and sufficient front reach | Reopen the resting part or re-establish a displaced split, preserve usable fringe |
| Swept | Front-to-crown reach and growth conflicts | Finger sweep versus directed air and finish products, reassess side contrast during grow-out |
| Natural texture | Dry fall, stretched reach, density and region-specific rebound | Air dry or diffuse, local refresh and damp detangling for loose curls or coils |
| Pixie and short layered | Fringe, ear reach, nape and growth pattern | Local fringe reset, perimeter or transition refresh, retain length for grow-out where relevant |
| Bob and lob | Dry perimeter, shoulder contact and nape weight | Finish reset, perimeter trim versus re-establishing graduation or body layers |
| Medium and long layered | Shortest face frame, longer ends and regional weight | Reset visible sections, compare face-frame refresh with broader layering work |
| Braids | Local pickup, regional density, edges and added weight | Installation, access for care, refresh and takedown are separate commitments |
| Twists and locs | Temporary set or loc intent, regional grip, stage and root comfort | Releasing a twist set, maintaining loc roots and considering loc removal are distinct |
| Tied and arranged | Shortest section reach, anchor comfort and movement | Loose tie or partial-up option versus sectioned pins or a precise whole-head anchor |

### Module 2 field compatibility

| Input | Current implementation and remaining information |
|---|---|
| Hair type and density | Optional manual or selectively accepted values. Hair type describes curl pattern, while `hairTexture` records strand thickness. Run-scoped image estimates of type or density can be absent or uncertain. Hair type can appear in AI context. Neither drives deterministic hairstyle ranking. |
| Current length and regions | The profile can store a length category, representative manual centimetres, visible coverage and hairline contour, and selected current style. An image review can estimate a category and visible contour. No typed front, crown, sides or nape lengths, shortest participating section, stretched-to-dry comparison or anchor reach. |
| Growth | Optional manual growth direction and cowlick presence. These broad descriptors cannot locate a whorl or verify how hair will rest or respond. The detailed current hair fields have no hairstyle recommendation consumer. |
| Condition and boundaries | Appearance boundaries, practical restrictions and lifestyle preferences can be explicitly supplied. Hair or scalp condition, prior processing, heat and extension tolerance, and actual anchor comfort have no dedicated feasibility fields. |
| Desired appearance | Appearance goals and dislikes exist. The preferred-look ranking boost is an existing separate selection pathway. Current style, saved preference and a desired finish have separate meanings. Tools, product use and exact finish expectations may need direct input. |
| Effort and upkeep | Maintenance preference, daily styling minutes and weekly maintenance minutes are stored separately. AI Stylist can receive the two time allowances through owner context. Those allowances do not establish how long a technique takes. No standardized hairstyle effort, professional visit access or commitment field drives hairstyle feasibility. |

### Module 4 decision and future customer experience

- **Feasible:** Required sections reach the stated dry endpoint with an available method and comfortable support.
- **Conditionally feasible:** A specified technique, hold step or service may enable the finish once its condition is checked.
- **Insufficient information:** Ask for the smallest missing observation, such as dry nape reach or a wearer comfort check.
- **Conflicting requirements:** Explain which required step conflicts with the reported heat, time, tool or activity boundary.
- **Alternative construction:** Compare a nearby achievable endpoint, natural-fall finish, reduced added weight or partial-up option while preserving the intended goal where possible.
- **Professional assessment needed:** Escalate questions involving fragile edges, extensions, significant structural changes or loc removal to qualified assessment.

With approved knowledge, Hairstyle input could request relevant observations, results could explain the binding section or styling step, and comparisons and AI Stylist could separate daily work from longer-term care and transformation commitments. Relative humidity findings concern the documented experimental sets. Wind, movement and headwear are actual-use checks, with no predictive hold durations. Current FFO conditions are scoped text. A later canonical profile would need typed region and measurement state, comparable effort dimensions, life-cycle distinctions and publication-aware mapping. Professional review and source usage approval are still open.

## Module 3 K7.6 — Transformations and goal-preserving alternatives

The draft rules capture a starting construction, target effect, regional observation and conditional pathway. Existing K7.1–K7.4 examples establish the constructions, while K7.5 supplies dry reach, effort and comfort checks. Retain K6 for visual framing and volume interpretation. A reversible trial can test direction, coverage, outline or support using existing length. A changed outline or internal cutting guide removes length. An installed braid or twist involves attachment and takedown, and loc creation involves an ongoing structural commitment. Heat-assisted changes to the finish belong under K7.5 heat limitations. Chemical processing and assessment of altered or fragile hair remain specialist questions.

### Cumulative coverage by family

**A** = adequate for the bounded draft scope, **E** = expanded but incomplete, **I** = initial, **M** = missing. Classification and identity refer to descriptive coverage. Evidence rates the scope and quality of the available examples. Visual readiness means an existing comparison brief with views or controls. No approved visual assets are implied.

| Family | Classification | Identity | Construction | Variations | Hair compatibility | Visual effects | Styling | Maintenance | Practicality | Transformation | Alternatives | Evidence | Limitations | Visual readiness |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Short cuts | A | A | A | A | E | E | A | E | A | A | A | E | A | A |
| Crops | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Lifted | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Parted | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Swept | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Natural texture | A | A | A | E | E | A | A | E | A | A | A | E | A | A |
| Pixie and short layered | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Bob and lob | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Medium and long layered | A | A | A | A | E | A | A | E | A | A | A | E | A | A |
| Braids | A | A | A | A | E | E | A | E | A | A | A | E | A | A |
| Twists and locs | A | A | A | E | E | E | A | E | A | A | A | E | A | A |
| Tied and arranged | A | A | A | A | E | A | A | E | A | A | A | E | A | A |

The main gaps are comparative regional compatibility across textures, longitudinal upkeep and grow-out evidence, and suitability of specific extensions or loc methods. Short cut visual comparisons need wider growth-pattern coverage. Braid and loc visual effects also depend on parting visibility, attachment, stage and culturally appropriate terminology. The existing comparison briefs guide future licensed or consented reference acquisition. Publication and integration readiness depend on professional review, release usage decisions and publication-aware profile mapping.

### Information needed for a transformation

K7.5 documents current profile and preference support. Reuse durable, wearer-confirmed curl pattern, strand thickness, density, broad length, current cut and goals as context. Existing maintenance preference and daily or weekly time allowances constrain which options are practical. For each proposed change verify a temporary, region-specific observation where necessary. Dry reach, anchor reach, layer connections, direct comfort, processing history and extension tolerance are still missing as typed inputs. Visual estimates cannot confirm comfort or condition.

One question can resolve the main constraint in many cases. For a backward sweep, ask whether the dry fringe stays back after release. For a bob grow-out, ask where the shortest nape pieces rest in the usual dry finish. For a high bun, ask whether the dry nape reaches that tie comfortably. For locs, ask whether the wearer wants a removable finish or to begin locking. This is a future conversation design using the existing ownership boundaries. These observations could be run-specific and need no new durable profile fields for this draft scope.

### Future decision and application use

Module 4 could distinguish an immediate feasible option using observed reach, a conditionally feasible option pending a stated technique or support check, and a reversible experiment to test direction or coverage. An intermediate transformation maintains useful regions while another grows. A grow-out requirement names the region lacking reach. A goal-preserving alternative carries a named goal with an explicit trade-off. Conflicting requirements need a choice about the goal or constraint. Insufficient information calls for a focused observation, and structural change, fragile edges, extensions or loc removal can require professional assessment. Physical feasibility, visual suitability and preference remain independent decisions.

Approved knowledge could eventually explain requirements in Hairstyle results, separate immediate and longer-term options in comparisons, and give AI Stylist a grounded follow-up question or lower-effort alternative. The current rule representation has no canonical typed source and target profile, ordered transition stages, regional measurement and observation state, comparable commitment fields or publication-aware alternative relationships. Those boundaries belong in K7.7's readiness assessment before any customer integration.

## Module 3 K7.7A — Canonical hairstyle profile proposal

**Recommendation for review: approve Option B for a bounded internal K7.7B pilot.** Begin with explicit consumer scope and publication isolation. The corpus has zero hair terms today. The 70 K7 and 14 K6 draft rules remain the evidence and guidance layer. The [review examples and all 84 rule references](K7_7A_HAIRSTYLE_PROFILE_INVENTORY.md) are documentation.

### Existing paths and observed behavior

| Surface | Actual implementation and boundary |
|---|---|
| Representation and ingestion | [hair.schema.json](../../backend/app/data/ffo/schemas/hair.schema.json) requires free-text style and allows code, length, parting, texture, volume, styling and other properties. [knowledge_document.schema.json](../../backend/app/data/ffo/schemas/knowledge_document.schema.json) discriminates term, alias, relationship and rule, owns lifecycle and provenance, and permits K4 claim annotations. A term owns a canonical ID; aliases target it; relationships name subject, object and type; rules carry scoped when/effect. [corpus.py](../../backend/app/data/ffo/corpus.py) loads files, validates terms against registered payload schemas and checks duplicate IDs, alias targets and local claim evidence. Existing relationship endpoints can be external. |
| Canonical and commercial mapping | `build_index` builds labels, aliases, local relationships and `by_canonical` across statuses. `resolve_concept` normalizes labels and scopes by kind. `concept_relationship` derives direct broader, narrower and related semantics for local terms. [ffo_bridge.py](../../backend/app/domain/services/ffo_bridge.py) snapshots the index and exposes verified term/alias maps. Its product-kind gates exclude hair today, but shared term statuses matter to CandidateRetrieval, CompleteLooks, ForYou, discovery DTOs, filters, outfit compatibility and personalization. The trend CatalogConceptMatcher has its own vocabulary. |
| Operational look paths | [KnowledgeSource](../../backend/app/domain/ports/external.py) declares `lookup_hairstyle_look`, `retrieve_hairstyle_looks` and `knowledge_version`. [CatalogKnowledgeSource](../../backend/app/infrastructure/external/knowledge.py) adapts HAIRSTYLE_LOOKS, omits deprecated candidates and keeps exact code lookup for references. Its validated `retrieve_corpus_documents` returns all statuses for inspection and has no production app caller found. [Knowledge and look reads](../../backend/app/application/knowledge.py), [Discover](../../backend/app/application/discover.py), [profile current-style options](../../backend/app/api/routers/users.py), [saved looks](../../backend/app/application/saved_looks.py) and Stylist use operational look contracts. Public Knowledge FFO routes serve schemas. Current-style choices and learned preference options must retain their existing separate behavior. |
| Recommendation and transport | [analysis_rules.py](../../backend/app/domain/services/analysis_rules.py) runs `recommend_hairstyle` through candidate generation, filters, score, ranking and explanation using the port. [analysis.py](../../backend/app/application/analysis.py) owns CreateHairstyleRun, CreateHairstyleImageRun and EphemeralHairstyleAnalysis. [API schemas](../../backend/app/api/schemas/analysis.py) and [routes](../../backend/app/api/routers/analysis.py) use CreateHairstyleScanRequest and asynchronous AnalysisRun or the ephemeral path. [Value objects](../../backend/app/domain/value_objects.py) contain HairstyleRecommendation and HairstyleResult. Existing result IDs, seeds, reasons, saved payloads and knowledge-version pin remain operational. |
| FFO evidence | [ReasonFashionQuery](../../backend/app/application/reasoning.py) uses published-only lexical retrieval and rechecks status, eligibility and local evidence before prompt construction. The [reasoning router](../../backend/app/api/routers/reasoning.py) supplies no qualitative receipts. [Lexical retrieval](../../backend/app/domain/services/ffo_retrieval.py) and [semantic retrieval](../../backend/app/domain/services/ffo_semantic.py) are reusable services; internal defaults are broader. Numeric eligibility alone is not a publication test. Hybrid checks eligible IDs, content and qualitative admission. Direct semantic search scores its built snapshot. |

The read-only probe demonstrated exact draft resolution and a published alias reaching a draft target. Five of eight reviewed relationship rows currently resolve as direct local related edges. Three others lack local endpoints. A shared resolver switch therefore needs product, preference and mapping parity tests, including whether reviewed edges contribute a derived mapping kind.

### Identity, variation and evidence

Reuse the 12 families as descriptive coverage groups. Give a named construction one durable canonical ID and preferred name. The term owns intrinsic construction, while alias records own alternative terminology. Model quiff as front-centered lift and pompadour as front lift continuing into a backward sweep. French crop and Caesar can both face forward; fringe geometry and construction evidence decide whether a source label maps precisely. Fade and taper describe regional transitions. Undercut describes the separation of top and sides, independent of direction. Hair texture describes the starting hair or an arranged finish. Bob perimeter and internal graduation are independent axes. Temporary two-strand twists and starter locs can share a technique with separate identities and commitment. A ponytail or updo is a removable arrangement distinct from the underlying cut.

Retain K3 scoped exact ID, equivalent label and direct broader, narrower and related resolution. An approximate label or catalog adaptation can carry the applicable relation without becoming an identity match. Leave collisions ambiguous and unresolved, including source-specific usages. Prefer optional axis values over combined canonical IDs for every mix. Classification needs no gender restriction.

### Architecture comparison and minimum profile

| Option | Fit, publication and maintenance |
|---|---|
| A · Full content inside hair terms | Stable identity and a single read, but repeated K6/K7 claim wording and review, broad payload churn, larger publication units and duplication across adjacent domains. Existing schema permits extension properties but gives them no validated semantics. |
| B · Typed term plus reusable references | Small additive payload, durable ID, one revision and lifecycle envelope, typed construction and scoped K4 evidence reuse. New validation is needed for reference integrity and customer eligibility. Fits current catalog port, keeps history and transport compatibility, and lets grooming, glasses or clothing reuse the publication and evidence mechanisms with their own axes. |
| C · Specialized profile behind the adapter | Useful if independent versioning or a very different lifecycle becomes necessary. Today it adds a second content model, reference consistency and retirement work, duplicated validation and an extra read contract. It offers no demonstrated API, Flutter or historical benefit for the first pilot. |

Propose an optional `payload.profile` block in the existing hair schema. Keep required legacy `style` and current envelope. Require the profile block, when present, to have a bounded family code and construction class. Permit typed optional regional construction entries for front, fringe, top, crown, temples, sides, back, nape, sideburn transition, perimeter and internal layers. Model part, direction, volume placement, silhouette, finish, section pattern, anchor, fade/taper and blended/disconnected transitions as applicable controlled axes. Null or absent leaves an unsupported or inapplicable value unresolved as defined in the field contract. Distinguish explicitly unknown observations from known negative values. Leave lengths qualitative where evidence gives no defensible measurement. Phase in typed observation requirements only when the comparison and uncertainty rules are defined.

Use role-grouped references to exact document ID, revision and claim ID for construction, requirements, K6 visual effects, K7.5 styling/upkeep and K7.6 relationships. The profile owns a reference's role and whether it is essential. The referenced document owns the text, source locators, applicable conditions, support and review. Validate local references and allowed kind/role, reject duplicate references and self links, and keep optional ineligible evidence out of a customer projection. Explicit starting/target endpoints belong only to validated local relations. Keep qualified clinical or personal assessments outside executable rules. Use a future optional reference identifier for visual examples, with required viewpoints, depicted construction, consent/rights, review and limitations governed at the asset boundary. No asset store or numeric effort/suitability system is needed for the pilot.

### Publication scopes and compatibility

| Context | Draft and reviewed | Published | Deprecated |
|---|---|---|---|
| Internal validated authoring | Exact and scoped inspection, lifecycle visible | Inspect | Inspect |
| Customer term or alias resolution and preferences | Exclude from current labels and options | Allow eligible term; alias and target must both qualify | Exclude from current options and labels |
| Customer local relation and operational mapping | Exclude new edges and profile targets | Edge and both local endpoints must qualify. External evidence addresses never become local canonical targets. | Exclude from current traversal and enrichment |
| Historical exact lookup | Authorized internal lookup only | Exact ID and recorded revisions where retained | Preserve existing exact ID and stored snapshot. No alias substitution or resurrection as a candidate. |
| Customer reasoning and semantic evidence | Exclude from admission and embeddings | Apply K5/K6.3 eligibility and reference checks before scoring and prompting | Historical inspection only |

Keep the existing full index, then derive a scoped customer projection from validated records. Filter terms before label building, adjudicate aliases and relationships with their endpoint status, and use explicit purpose selection at customer call sites. A second full corpus validation over a status-filtered list alone is insufficient because legitimate internal references can become dangling. Resolve ambiguity within the eligible set and return an unresolved result when there is no eligible match. A withdrawn, stale or missing essential dependency suppresses profile enrichment. Suppress optional evidence individually. No internal content or ambiguous candidate names should be surfaced as fallback. Verify shipping mapping outputs before moving the product bridge. If reviewed-edge removal changes an existing product output, hold that consumer switch for explicit migration review. Keep the legacy path characterized and contained in the meantime. New hairstyle mappings must use the scoped projection from their first release.

Reuse K6.3B qualitative pins and rankability gates for referenced rules, without treating review, release digest or status as proof of trusted authorization. The fixture pilot covers qualitative rules, not new profile terms. Existing lifecycle requires numeric provenance for published terms; do not invent a number to release a profile. Decide how reviewed profile claims and release authorization are established in a later approved policy task. The K6.3C1 trusted source and deployment controls are still unverified. Withdrawals invalidate the affected admission set. Key customer semantic artifacts by content, eligible ID/revision set, resolver policy, and effective approvals; use existing digest and hybrid checks, adding an explicit admission fingerprint only where needed. Reject stale prebuilt artifacts and rebuild or use eligible lexical fallback. Preserve the existing public revision contract. Digests provide identity rather than authentication or archived content.

### Operational look mappings

| Stable code | Proposed relationship for review |
|---|---|
| `textured_quiff` | A candidate for an exact link to a validated textured-quiff variant once the profile's scope matches. Today the catalog description supports a related example with separated front lift and unspecified side construction. |
| `classic_pompadour` | Related to the illustrated classic pompadour. The card's clean sides do not establish the cited blend, lower weight or neckline. |
| `side_part` | Related to canonical side-part direction with a tapered-side combination. A broad part placement and the catalog's full style are different scopes. |
| `brushed_up_undercut` | Related composite, with upward direction, undercut and faded sides. A disconnected example with an even short band cannot stand in for the catalog fade. |

Keep catalog code, title, description, reasons, styling tips, maintenance, best-for, score seed and existing media or presentation contracts as operational. Existing time and fit copy stays legacy catalog content. FFO profiles describe construction and qualify supporting knowledge independently. Add a code-to-profile association only after the profile is eligible and the scope is reviewed. Exact/equivalent links can identify the profile. Broader, narrower or related links can suggest an explicitly approximate comparison. Missing, stale and withdrawn associations omit the optional enrichment. Existing card, candidate, saved history and lookup behavior continue with the operational code.

### Module 2, Module 4 and Flutter

Reuse confirmed `hairType`, `hairDensity`, `hairTexture` (strand thickness), `hairLengthCategory`, `hairLengthCm`, `hairGrowthDirection`, `cowlickPresent`, `hairCoveragePattern`, `hairlineBoundaryShape` and `currentHairstyleId` from the [manual hair contract](../../backend/app/domain/current_hair_beard.py) and the existing appearance scalars. The [image observation registry](../../backend/app/domain/hair_beard_observations.py) supports uncertain run-scoped estimates for a subset, including broad type, density, length category and hairline. Distinguish selective acceptance from inference. Detailed current hair has no deterministic recommendation consumer. Reuse preference goals, dislikes, boundaries, `maintenancePreference`, `dailyStylingMinutes`, `weeklyMaintenanceMinutes` and lifestyle context from [users.py](../../backend/app/application/users.py) and [OwnerContext](../../backend/app/domain/owner_context.py). Regional dry/stretched reach, actual endpoint reach, condition and comfort remain unknown unless supplied or assessed. Keep temporary checks run-scoped. No demonstrated need for new persistent fields in this pilot.

In Module 4, accept an eligible versioned profile and an observation set with source, confidence state, region and applicable measurement context. Compare structured predicates only when values are directly comparable. Keep physical feasibility, K6 visual effects, wearer goals/preferences, lifestyle and realistic upkeep separate. Unknown observation and conflicting requirement are distinguishable outcomes. Suggest an eligible alternative with its changed feature and prerequisite. Explanations reference the admitted claim and conditions. No numerical suitability or effort score is proposed.

Flutter's existing [FaceScanScreen](../../newproject/flutter_application_1/lib/features/hairstyle/presentation/face_scan_screen.dart) and [FaceProcessingScreen](../../newproject/flutter_application_1/lib/features/hairstyle/presentation/face_processing_screen.dart) use HairstyleService and [HairstyleClient](../../newproject/flutter_application_1/lib/features/hairstyle/data/hairstyle_client.dart) with authenticated upload/poll and ephemeral paths. [HairstyleResultScreen](../../newproject/flutter_application_1/lib/features/hairstyle/presentation/hairstyle_result_screen.dart) shows the top result, reasons and alternatives. [HairstyleDetailsScreen](../../newproject/flutter_application_1/lib/features/hairstyle/presentation/hairstyle_details_screen.dart) already has styling, maintenance, best-for and save functions. Later, put verified requirements and construction in details, keep reasons in their current placement, and consider variants/transformations in the detail or existing alternatives flow. Use Stylist or a targeted optional follow-up for a missing observation. Preserve navigation, presentation and current wire models during K7.7B.

### Bounded K7.7B implementation sequence, pending approval

1. Characterize current behavior with fixtures and a published product/preference/catalog parity snapshot. Extend `backend/tests/test_ffo_corpus.py`, `test_ffo_bridge.py`, `test_ffo_compatibility.py`, `test_knowledge.py`, `test_knowledge_reads_api.py`, `test_style_preferences.py` and `test_analysis_api.py` for applicable boundaries. Include the reviewed-edge parity discrepancy.
2. In `backend/app/data/ffo/corpus.py`, reuse `build_index`, `resolve_concept` and `concept_relationship` to derive the customer scope. Keep internal and historical exact access. Test draft/reviewed terms and aliases, collisions, unknown labels, published aliases and relationships with ineligible endpoints, deprecated exact resolution, and legacy mapping parity. Switch `backend/app/domain/services/ffo_bridge.py` only after its parity gate is met.
3. Add the optional profile shape to `backend/app/data/ffo/schemas/hair.schema.json`, validate references in `corpus.py` through the existing `validation.py` mechanism, and use the current adapter in `backend/app/infrastructure/external/knowledge.py` for internal profile reads. Leave `backend/app/domain/ports/external.py` unchanged until there is an actual decision consumer. Add representative drafts under `backend/app/data/ffo/knowledge/documents/` with planned names `term-hair-textured-quiff.json`, `term-hair-classic-pompadour.json`, `term-hair-french-crop.json`, `term-hair-graduated-bob.json`, `term-hair-cornrows.json`, `term-hair-two-strand-twists.json` and `term-hair-ponytail.json`. Validate wrong role/kind/revision, missing or stale evidence, and essential versus optional admission. Extend `backend/tests/test_ffo_seed_v01.py` and `test_ffo_evidence_content.py`.
4. Verify customer evidence admission through `backend/app/domain/services/ffo_retrieval.py`, `ffo_semantic.py` and `backend/app/application/reasoning.py`. Modify those files only where tests demonstrate a missing gate or fingerprint. Extend `backend/tests/test_ffo_retrieval.py`, `test_ffo_semantic.py`, `test_ffo_qualitative_pilot.py` and `test_reasoning_integration.py` for approval withdrawal, ineligible target references, stale artifacts and safe fallback. Keep customer wire routes and rankings unchanged. Require separate release-policy approval before publishing any profile.

No database migration is indicated. A rollback can disable the optional profile projection and omit the new draft bundle while retaining stable existing codes, schemas consumed by existing callers, and stored snapshots. Rebuild semantic artifacts from the restored release identity. Do not reuse a canonical ID after a release changes its meaning. K7.7A authorizes no implementation, migration, promotion or UI changes.

## Module 3 K7.7B.1 — Publication-aware canonical resolution

The full validated `build_index` retains every lifecycle status, its existing validation and its authoring lookups. `customer_canonical_index` projects current canonical maps from that validated index using the same label and alias normalization. `lookup_historical_term` provides an exact, case-sensitive canonical-ID lookup for published and deprecated terms. It does not use labels, aliases or relationships. No public API selects among these scopes.

| Lifecycle | Internal authoring | Customer canonical scope | Historical exact term |
|---|---|---|---|
| Draft | Included | Excluded | Excluded |
| Reviewed | Included | Excluded | Excluded |
| Published | Included | Included when dependencies are eligible | Included |
| Deprecated | Included | Excluded | Included |

Aliases require published alias and target. Missing targets and kind mismatches are still full-corpus validation errors. Ineligible aliases cannot create customer ambiguity. Existing scoped homonyms and exact, equivalent, broader, narrower, related and unresolved semantics are retained. Customer canonical relationships require both local published terms and a published edge. An unresolved endpoint can still denote an external concept under the existing envelope. External edges remain inspectable and eligible as published evidence when known local endpoints qualify, but cannot become canonical traversal edges. Current relationship data does not let evidence distinguish an external ID from an omitted intended local ID. There is no transitive inference.

The switched consumers are the product bridge's verified maps and qualifier, published-only lexical retrieval, the customer hybrid eligibility list, and reasoning evidence assembly. A fresh customer hybrid index embeds only eligible records. Existing compatible full-corpus prebuilt indexes still pass through the current eligible-ID filter. Stale digests and qualitative approval changes retain existing rejection behavior. The general semantic index builder and direct semantic search remain internal-purpose or caller-scoped. Reasoning also rechecks local claim references. K6.3B's separate rankability gates are unchanged.

All five reviewed local edges changed from `related` internally to unavailable in the customer canonical projection. They are leather-belt → pleated-trousers, quiet-luxury → minimalist, white-sneakers → dark-denim-jeans, trench-coat → oxford-shirt, and wide_leg_jeans → fitted-top. Three other reviewed rows had no traversable local edge before or after. The product bridge compatibility probe found zero differences in 573 cases covering mapping tables, corpus labels across attributes, and composite materials. The regression compares full mapping records and exact projections. Shipped term and alias maps retain 54 and 10 entries respectively. Preferences retain their existing sources: schema-backed colors, materials and garment categories; published aesthetic and pattern terms; and operational current-hairstyle options. Operational recommendations, saved look lookup, request/response contracts and ranking were not rewired.

No actual corpus or schema revision changed. The internal content and public revision digests stay identical. No profile terms, production receipts or publication policy changes are introduced. If rollback is needed, revert the projection consumers together so bridge maps and qualification share one scope. Recheck publication and referential eligibility before enabling any new profile consumer after rollback.

## Module 3 K7.7B.2 — Typed internal hairstyle drafts

The existing hair schema accepts an optional `payload.profile` for a hair term. Legacy terms still require only the existing style property. In a typed profile, family and construction class are controlled values. `construction` carries optional regional descriptors and independent part, direction, volume placement, finish, technique, section geometry, anchor and tail characteristics. The region keys cover front, fringe, top, crown, temples, sides, back, nape, sideburn transition, perimeter and internal layers. Closed nested objects reject unsupported keys and descriptor values. Omitted axes are outside the authored description. Null means an applicable value remains unknown. `variation_axes` lists independent choices, with no additional identity for their combinations. There are no measured length thresholds, fixed effort or upkeep ratings.

`claim_references` pins `doc_id`, integer `revision`, `claim_id`, `role`, and `essential`. Each profile requires an essential construction reference. Shared corpus indexing validates target existence, exact revision, claim ownership, compatible rule kind, construction claim type, duplicate target claims and profile dependency cycles through local evidence. Visual effects can use a scoped hair, grooming or accessory rule. Other roles use hair rules. The schema rejects unknown roles and malformed structure. Reference validation does not authorize the referenced wording for customers. The passage of the reference checks depends on the current corpus revision, with no silent resolution to a newer claim.

| Canonical draft | Main typed characteristics |
|---|---|
| `hair-textured-quiff` | Localized front lift, separated top, variable transition |
| `hair-classic-pompadour` | Front lift and backward top/crown sweep, blended sides and tapered nape in the cited example |
| `hair-french-crop` | Compact top and forward defined fringe, perimeter and transition axes |
| `hair-graduated-bob` | Nape graduation and weight, connected side guide, independently variable perimeter |
| `hair-cornrows` | Attached row path, direction, section geometry, extension and tail variation axes |
| `hair-two-strand-twists` | Individual hanging sections, two-strand technique, temporary intent |
| `hair-ponytail` | Single anchor, free tail, height, finish and reach variation axes |

All seven are version 1 drafts with explicit null envelope confidence. The existing envelope accepts that value for draft hair terms and rejects it for reviewed, published and deprecated terms. Construction, feasibility, visual effects, maintenance and transformation use existing K6/K7 references. Temporary twists and starter locs retain distinct intent; crop and Caesar comparisons retain their construction qualifiers. Internal corpus inspection resolves all seven terms and their references. K7.7B.1 excludes these terms from current customer canonical resolution and customer retrieval. No alias, relationship or operational catalog association targets a profile. The semantic content digest reflects both schema and document changes, while the public revision digest retains its legacy full revision-map semantics. Publication counts and customer canonical counts remain stable.

The profile describes intrinsic construction rather than personal observations. A later consumer can use confirmed hair quantity and curl pattern, length, growth direction and cowlick, plus goals and time allowances. Regional dry reach, comfort and current construction can be gathered for the specific decision. Module 4 still owns feasibility, suitability and preference conclusions. Future Hairstyle details may show construction and requirements, with variations or transformations presented alongside existing alternatives. There is no adapter projection, recommendation change, wire model change outside the additive FFO schema read, or UI change in this increment.

K7.7B.3 can verify an internal, version-pinned adapter projection using these drafts and compatibility fixtures, with missing or ineligible profile and reference fallback to the existing operational look. Customer association and release still require separate approval, trustworthy authorization and profile-term publication policy. Visual assets, ordered transformation stages and personalized evaluation remain out of scope.

## Module 3 K7.7B.3 — Internal hairstyle profile adapter

`CatalogKnowledgeSource.lookup_internal_hairstyle_profile` takes an exact canonical ID and returns a profile view or None. It performs no alias, operational-code or title matching. `retrieve_internal_hairstyle_profiles` lists typed profiles in canonical ID order from one validated corpus snapshot. Both share the existing corpus loader and error translation. Invalid corpus data still raises `KnowledgeError` on internal reads. The operational `KnowledgeSource` protocol and recommendation call sites have no new dependency.

The view contains the canonical ID, document ID, name, revision, status, provenance, family, construction class, typed construction and variation axes. Claims are projected in profile reference order. Each entry preserves the pin, role, essential flag, source rule status and provenance, and the complete claim object including applicability, limitations, support, uncertainty, review and evidence locators. The adapter returns defensive copies. It assigns no aggregate confidence.

The isolated eligibility preview checks the term and each referenced rule using existing customer evidence and rankability rules. Missing, stale or ineligible essential claims suppress the whole preview. Optional claims that fail these checks are omitted as whole claims, including their wording and references. Included claims retain their original conditions and limitations. No optional claim is used to establish core construction. Production profile publication policy and trusted authorization remain outside this check. A positive fixture is only an eligibility exercise. Internal strict validation is unchanged, and the original catalog lookup stays available even when a profile read fails.

### Operational comparisons

| Code | Internal association | Boundary |
|---|---|---|
| `textured_quiff` | Related to `hair-textured-quiff` | Shared lift and separated finish. The card does not establish the canonical regional construction. |
| `classic_pompadour` | Related to `hair-classic-pompadour` | Shared front lift and backward sweep. The card's clean sides do not establish the cited blend and neckline. |
| `side_part` | Unresolved | No matching canonical profile in the pilot. |
| `brushed_up_undercut` | Unresolved | No matching canonical profile in the pilot. |

`inspect_hairstyle_look_association` returns the original operational look and any related internal comparison candidate separately. Missing canonical profiles or absent associations leave the comparison empty. Related qualification cannot identify a profile as an exact operational equivalent. No API, recommendation, saved history, or customer enrichment consumes this method.

### Actual profile projection

| Canonical ID | Revision/status | Resolved claims | Intrinsic construction |
|---|---|---:|---|
| `hair-classic-pompadour` | 1 / draft | 6 | Raised front, backward top and crown, blended sides and tapered nape in the example |
| `hair-cornrows` | 1 / draft | 5 | Scalp-attached braid following the row |
| `hair-french-crop` | 1 / draft | 6 | Compact forward top and defined fringe |
| `hair-graduated-bob` | 1 / draft | 6 | Nape graduation and weight line, side connection to nape |
| `hair-ponytail` | 1 / draft | 5 | Single anchor and free-hanging tail |
| `hair-textured-quiff` | 1 / draft | 6 | Upward lifted front, separated top and unknown side connection |
| `hair-two-strand-twists` | 1 / draft | 5 | Individual sections using a two-strand twist, with hanging tails |

- **Textured quiff.** The actual axes are volume, transition, finish and regional length. The essential construction claim describes front lift and possible blended or disconnected transitions. The feasibility claim asks how much the dry front and across-top section can hold. The K6 visual claim conditions vertical emphasis on close sides and crown lift. Styling compares a finger reset with directed air and hold. Maintenance separates edge work from changes to the retained top. The transformation compares a local quiff with the longer reach needed for a fuller backward lift. Preserve the dry-hold and heat/product constraints. [Construction and evidence](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-quiff-construction.json) · [Feasibility](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-lifted-style-dry-hold-check.json) · [Visual effects](../../backend/app/data/ffo/knowledge/documents/rule-hair-crown-side-volume.json)
- **Cornrows.** The actual axes are section geometry, extension use and tail arrangement. The essential claim describes close-to-scalp rows and documents feed-in as a separate choice. The reach claim describes pickup along the row and a free tail after pickup stops. Installation and maintenance claims distinguish scalp access, drying and takedown. The alternatives compare a shorter attached row or own-hair arrangement where the sections hold. The extension claim carries load, edges and takedown checks. No photo verifies comfort, condition or suitability, and none of these claims supplies a safe wear period. [Construction and evidence](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braided-cornrow-feed-in.json) · [Row path and tail](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-cornrow-path-and-tail.json) · [Extension care](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-braid-extension-care-and-takedown.json)
- **Ponytail.** The actual axes are anchor placement, finish and regional length. The essential claim defines the single anchor and free tail. The feasibility claim compares reach to high, mid-back and low placements. Maintenance compares resetting a whole-head anchor with nearer or local supports. The transformation checks remaining usable tail before a bun. The alternative retains face clearance with a partial-up arrangement while shorter sections stay free. Comfort, movement and fastening remain wearer-specific. [Construction and evidence](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-arranged-ponytail-and-bun.json) · [Regional reach](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-ponytail-anchor-and-regional-reach.json) · [Bun transformation](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-transformation-partial-up-to-whole-anchor-or-bun.json) · [Partial-up alternative](../../backend/app/data/ffo/knowledge/documents/rule-hairstyle-updo-section-pins-and-partial-finish.json)

To inspect the unsummarized output offline from the backend, use `python -B -c "import json; from app.infrastructure.external.knowledge import CatalogKnowledgeSource; print(json.dumps(CatalogKnowledgeSource().retrieve_internal_hairstyle_profiles(), indent=2))"` with `FANSIVIBE_DISABLE_DOTENV=1`.

### Combined K7 coverage and remaining work

The [K7.6 matrix](#cumulative-coverage-by-family) still governs rule-level evidence, construction, variants, physical feasibility, visual effects, styling and maintenance, transformation, alternatives and visual reference planning for each family. All 12 have rule-level coverage. Visual readiness means reference briefs. No family has customer integration.

| Family | Canonical drafts projected internally | Remaining dataset scope |
|---|---|---|
| Short cuts | None | Buzz, crew and transition variants |
| Crops | French crop | Caesar and other scoped crops |
| Lifted | Textured quiff, classic pompadour | Further lift and connection variants |
| Parted | None | Part placement and complete part-led constructions |
| Swept | None | Direction and controlled or loose finish combinations |
| Natural texture | None | Dry shapes, Afro outline and textured layering |
| Pixie and short layered | None | Pixie, bixie and longer framing |
| Bob and lob | Graduated bob | One-length, angled and textured counterparts |
| Medium and long layered | None | Shag, retained perimeter and localized face frame |
| Braids | Cornrows | Individual braids and variant paths or starts |
| Twists and locs | Two-strand twists | Separate starter and established loc identities, flat twists |
| Tied and arranged | Ponytail | Buns, multi-anchor and section-based updos |

Dataset expansion is separate from professional/evidence review, source and visual asset rights, profile publication policy, trusted release controls, Module 4 decisions, customer API and Flutter integration, and live end-to-end checks. Before Module 4, define which revealed observations are necessary for each construction. Length, curl, density, growth and cowlick may come from confirmed profile values. Regional reach and comfort can be asked when relevant, with unknowns preserved. Goals, preferences, upkeep and available time inform choices separately from physical feasibility and visual effects. Standardized effort metrics, broad questionnaires and persistent storage of every observation can be deferred. Future results may retain their existing reasons and alternatives, while approved construction, requirements, styling, maintenance and transformation comparisons fit in details. No current UI or request contract changes.

The bounded internal K7 pilot can close after review. K8A beard knowledge can reuse the evidence, lifecycle and reference lessons without waiting for hairstyle customer release.

## Historical Step 5 architecture

> **STEP 5 (final) — BACKEND ARCHITECTURE.** Defines the **Knowledge system**
> of Fansivibe — how curated knowledge (style/color/hair/grooming/clothing/
> outfit principles) is stored, validated, versioned, and served to the
> Decision Engine and features, **kept strictly separate from user-generated
> data.**
>
> ```
>            ┌───────────────────────────────┐
>            │  Decision Engine (M6)         │   calls KnowledgeSource port
>            └──────────────┬────────────────┘
>                           │  port (DR-6 / BA-11)
>            ┌──────────────▼────────────────┐
>            │  Knowledge Service (M5)       │  validate → lookup → retrieve
>            └──────────────┬────────────────┘
>                           │
>      ┌────────────────────┼─────────────────────┐
>      │                    │                     │
>   static files        DB tables            cache
>   (rules, vocab)    (looks, catalog)     (hot reads)
> ```
>
> **Status (updated 2026-10-04 — implemented, banner below is stale):**
> knowledge IS implemented — in-code catalog (`KNOWLEDGE_VERSION 1.1`),
> DB-backed vocab tables + `looks` (per-row `content_version`),
> `CatalogKnowledgeSource` adapter, FFO corpus (1.0 + digest), KN-3
> deprecate-filtering, per-run `knowledge_version` pins. NOT as designed:
> no `occasions`/`items` tables (frozen in-code config, DEC-014), no
> per-vocab repository ports (single `VocabularyRepository`), no hot-read
> cache. Known dual-source reality (follow-up, not redesigned here):
> saves validate against the live catalog while feedback checks the DB
> `looks` table — a content bump can diverge them; outfit derive reads
> the live catalog unpinned per request.
>
> Original STEP-5 banner (stale, kept for history): architecture design
> only, nothing implemented, current `catalog.py` unchanged.
>
> **Source of truth:** the real Fansivibe repository. The separate reference
> project's knowledge implementation is **not** used (BMM-0, no blind
> copying).
>
> **Grounding facts (BAR-0):**
> - Today all knowledge is **one static Python file** (`backend/app/data/
>   catalog.py`): a wardrobe mirror, 2+ looks, 2 hairstyles, 2 grooming
>   styles, a tip, an insight, `OCCASIONS`, `OCCASION_TO_LOOK`, and
>   `NAVIGATION_MAP`. The assistant reads it directly (K9.1 today is satisfied
>   by this single file).
> - The knowledge module (M5) owns E5 `Look` + the vocabulary tables
>   (`categories`, `colors`, `occasions`, `size_categories`, `items`) in the
>   STEP 4 schema; it is **system-owned** data, never user-owned, and is
>   **never deleted** by erasure (TRX-8 keeps knowledge tables).
> - **Knowledge is separate from user data by construction:** different
>   tables, different owners, different lifecycle — no user write ever lands
>   in a knowledge table, and no knowledge write is ever user-scoped.

---

## 1. Purpose and scope

This document defines:

1. **The concepts** — knowledge source, repository, validation, version,
   lookup, retrieval, and the relationship with the Decision Engine.
2. **The knowledge types** — style rules, color rules, face-shape guidance,
   hairstyle knowledge, grooming knowledge, clothing knowledge, outfit
   principles.
3. **The storage decision for each type** — static / versioned /
   database-backed / file-backed / cached.
4. **The separation guarantees** — how knowledge never mixes with
   user-generated data.

It does **not** implement the knowledge service, define SQL, or write content.

**Grounding rules from accepted docs:**
- **K9.1 / BA-11 (single knowledge source):** one canonical knowledge
  service; no feature hardcodes its own category/occasion lists; the
  assistant, discover, and generation all read knowledge through the port.
- **DR-6 (knowledge adapters → knowledge interfaces):** consumers depend on
  `KnowledgeSource`; the concrete catalog lives behind the adapter
  (`infrastructure/external/knowledge.py`), seeded from today's `catalog.py`.
- **BA-3:** the knowledge *port* lives in domain; adapters in infrastructure.
- **TRX-8:** knowledge tables are never deleted (erasure excludes them).

---

## 2. Source of truth and inputs

| Input | Role |
| --- | --- |
| `backend/app/data/catalog.py` | The real, current knowledge content (static, single-file) — the seed. |
| `FANSIVIBE_DOMAIN_MODEL_V1.md` | E5 `Look` + vocabulary value objects; ownership (§7): knowledge is system-owned. |
| `TABLE_DEFINITIONS.md` | The knowledge tables (`looks`, `categories`, `colors`, `occasions`, `size_categories`, `items`). |
| `DATABASE_DESIGN_RULES.md` | PR-3 stable codes / deprecate-not-delete; PR-7 current-state-vs-history; phased build order. |
| `SECURITY_PRIVACY_DESIGN.md` | Knowledge is public/system data, not user PII; erasure excludes it (TRX-8). |
| `BACKEND_MODULE_MAP.md` | M5 `knowledge`: responsibility, repositories, routers, P0→P2. |
| `BACKEND_FOLDER_STRUCTURE.md` | `domain/ports/external.py` (`KnowledgeSource`), `infrastructure/external/knowledge.py`, `application/knowledge.py`, `api/v1/knowledge.py`. |
| `DEPENDENCY_RULES.md` | DR-6 (knowledge adapters → knowledge interfaces), F-10 (no cross-feature internal access). |
| `DECISION_ENGINE_ARCHITECTURE.md` | Candidate Generation consumes knowledge (stage 2); knowledge is the source of all candidates + vocabulary. |
| `AI_INTEGRATION_ARCHITECTURE.md` | Knowledge is data; AI is inference — never merged (DR-6 note in the AI doc). |
| `TRANSACTION_BOUNDARIES.md` | TRX-8 (knowledge never deleted); catalog content updates are single-row writes (§4). |

---

## 3. Knowledge concepts

### 3.1 Knowledge source

- **Definition:** the canonical, single place Fansivibe knowledge comes from
  (K9.1). Exposed as the `KnowledgeSource` **port** in
  `domain/ports/external.py`; implemented by the knowledge adapter
  (`infrastructure/external/knowledge.py`), which serves **both** static
  rules and DB-backed content.
- **Who consumes it:** the Decision Engine (candidate generation, scoring
  vocabulary validation), `discover` (feed), `knowledge` API
  (`GET /knowledge/*`), and `wardrobe` (item reference validation).
- **What it guarantees:** a single vocabulary across features — no feature
  list, no per-feature constants (BA-11).

### 3.2 Knowledge repository

- **Definition:** the persistence layer for **database-backed** knowledge —
  the `looks` + vocabulary tables. Implements the domain repository ports
  (`LookRepository`, `CategoryRepository`, `ColorRepository`,
  `OccasionRepository`, `ItemRepository`).
- **Storage separation (KN-0):** knowledge tables are **system-owned rows**,
  never user-scoped. There is no `user_id` on any knowledge table; user data
  (wardrobe, saved looks, signals) lives in separate tables. This is the
  hard separation — enforced by schema (PR-5) and by the append-only/
  read grants on knowledge tables.

### 3.3 Knowledge validation

- **Definition:** every knowledge write is validated before acceptance: type
  correctness, code stability (PR-3: codes are stable, content changes
  versioned, never destructive), references exist (FK to vocabularies),
  enum membership (occasion/category/color within controlled vocab), and
  content policy (no subjective judgment / no appearance shaming — SAFETY).
- **Where it runs:** in the knowledge application/domain service on seed and
  admin updates (P2); every read is validated too (a retrieved look whose
  category was deprecated is filtered, not served).

### 3.4 Knowledge version

- **Definition:** knowledge has a **content version** (`knowledge_version`)
  distinct from schema version and engine version:
  - **Schema version** — which DB migration (M3).
  - **Content version** — the curated content revision (bumped on any seed /
    admin update; recorded per look row and served in API headers /
    metadata).
  - **Engine version** — rules code version (used for provenance alongside
    `model_version` in analysis, TRX-5).
- **Why:** recommendations and analyses that cite knowledge must be
  reproducible (a saved look snapshot is frozen at save time; later content
  edits never rewrite history).

### 3.5 Knowledge lookup

- **Definition:** the direct, keyed access path — "give me the look with this
  id", "give me the category codes", "what occasion is this". Exact-match,
  index-friendly, used for reference and validation (e.g. wardrobe validates
  category/color against lookup results).

### 3.6 Knowledge retrieval

- **Definition:** the **filtered/derived** access path — "give me looks for
  occasion X with colors in Y, ordered by…". Used by the Decision Engine's
  Candidate Generation and by Discover. Retrieval may apply scoring seeds but
  never user-specific scores (personalization is the engine's job, applied
  after retrieval).

### 3.7 Relationship with the Decision Engine

- The Decision Engine **never owns knowledge**; it receives it via the
  `KnowledgeSource` port.
- Pipeline mapping: **Candidate Generation** (stage 2) calls `retrieve()` for
  candidates; **Filtering** (stage 3) uses vocabulary for hard constraints;
  **Scoring/Explanation** (stages 4/6) read style/color/outfit rules for
  weights and reasons.
- **Direction (DR-6):** engine → port → adapter; knowledge never reaches the
  engine's outputs as a side channel, and the engine never writes knowledge.

---

## 4. Knowledge types and their storage decision

For each knowledge type: what it is, current state, and the storage
decision (static / versioned / DB-backed / file-backed / cached). The
decision follows one rule:

**KN-1 (storage by lifecycle):** knowledge that **changes rarely and is
tied to product semantics** (codes, rules, guidance) is **static/file-backed
+ cached**; knowledge that is **curated content with many rows** (looks,
items) is **DB-backed + versioned**; everything is **served through one
versioned interface** so the choice is swappable.

| Knowledge type | What it is (from catalog.py) | Storage decision | Notes |
| --- | --- | --- | --- |
| **Style rules** | outfit principles, "refined office", "effortless casual", tips | **static, versioned** (file-backed content + content version) | Rules are few and curated; versioned so explanations cite the rule revision. |
| **Color rules** | color vocab, palette guidance, color-combination hints | **static, versioned** (file-backed + validated against `colors` table) | Codes are stable (PR-3); guidance text versioned. |
| **Face-shape guidance** | "suits oval faces", per-face-shape cues | **static, versioned** (file-backed) | Guidance text; referenced by hair/grooming scoring. |
| **Hairstyle knowledge** | TEXTURED_QUIFF, CLASSIC_POMPADOUR (attributes, upkeep, scores) | **DB-backed + versioned** (rows in `looks` with hair type) | Curated content with many rows; each row carries content_version. |
| **Grooming knowledge** | STRUCTURED_GOATEE, CLASSIC_STUBBLE (attributes, upkeep) | **DB-backed + versioned** (rows in `looks` with grooming type) | Same as hairstyle. |
| **Clothing knowledge** | WARDROBE mirror (items), categories, textures, materials | **DB-backed + versioned** (`items`, `categories`, `colors`) | Item catalog serves wardrobe reference + validation. |
| **Outfit principles** | OCCASION_TO_LOOK mapping, occasion→look rules | **static, versioned** (file-backed rule table) | The occasion→look map is a rule set, not content rows. |
| **Navigation map** | NAVIGATION_MAP (assistant actions → routes) | **static** (not versioned) | UI contract constant, not knowledge the engine scores on. |

### 4.1 The five storage modes (KN-1 detail)

| Mode | Used for | Example | Why |
| --- | --- | --- | --- |
| **Static** | rules, vocab codes, nav map | `OCCASIONS`, `NAVIGATION_MAP`, style rules | Semantic constants; change only with product decisions, deployed with code. |
| **Versioned** | everything served that is cited by saved output | style rules, looks, items | Saved snapshots stay reproducible (frozen at save time, TRX-3/TRX-4). |
| **Database-backed** | curated content with many rows | `looks`, `items`, `categories`, `colors`, `occasions`, `size_categories` | STEP 4 schema already defines them; queryable, FK-validated, system-owned. |
| **File-backed** | static + versioned rules/guidance (seed source) | style/color/face-shape guidance; seed data for DB | Content authored by the team, versioned in the repo; seeded into DB where rows are needed. |
| **Cached** | hot read paths, stable content | `retrieve()` results, vocab lookups | Content changes rarely; cache invalidates on content_version bump. |

### 4.2 What is DB-backed today vs. later

| Table (STEP 4) | Status |
| --- | --- |
| `categories`, `colors`, `occasions`, `size_categories`, `items` | P0 subset of knowledge (M5 P0: vocabulary for wardrobe + assistant validation). |
| `looks` (catalog) | P0 seed (the current 2+ looks) → P2 full curation/feed. |

**Migration note (M1-safe):** today `catalog.py` is the single source
(K9.1 holds). It becomes the **seed file** for the knowledge adapter — the
file-backed content is preserved and served through the `KnowledgeSource`
port; DB tables are populated by the M3 migration for the P0 vocabulary
subset. No content is lost or rewritten.

---

## 5. Versioning and persistence rules

### 5.1 Version model

| Version | What it versions | Bumped when | Used for |
| --- | --- | --- | --- |
| `schema_version` | DB migrations (M3) | migration added | schema changes |
| `knowledge_version` | curated content | any seed/admin content update | cache invalidation, API header, provenance of cited knowledge |
| `engine_version` | rules code | rules code changes | provenance alongside `model_version` in analysis (TRX-5) |

### 5.2 Persistence rules

- **KN-2 (system-owned):** knowledge rows are owned by the system, not a
  user. There is **no `user_id`** on any knowledge table; user data is
  always in separate tables. This is the definitive separation.
- **KN-3 (stable codes, deprecate-not-delete, PR-3):** codes (category,
  color, occasion) never change meaning and are never deleted; deprecated
  entries are marked and filtered from retrieval, never removed — so old
  saved looks and analyses that reference them remain valid.
- **KN-4 (immutable-to-history):** once a look/snapshot is saved or an
  analysis cites knowledge, the cited content version is frozen; later
  knowledge edits never mutate that history (TRX-3/TRX-4, consistent with
  history rules).
- **KN-5 (read-grants):** knowledge tables are **read-mostly**: the API can
  only read them; writes happen via the knowledge application service
  (seed/admin, P2) under the DB role grants (append-only policy per
  `DATABASE_DESIGN_RULES.md`).
- **KN-6 (no user writes):** no user use case ever writes to a knowledge
  table (wardrobe writes `wardrobe_items`, not `items`; saved looks write
  `saved_looks`, not `looks`). Enforced by schema grants and by the
  repository layering (DR-4/DR-6).

### 5.3 Caching rules

- **KN-7 (cache on content version):** retrieval/lookup results are cached
  keyed by `knowledge_version`; a content bump invalidates the cache. No
  cache ever holds user data (cache is knowledge-only).
- **KN-8 (cache is optional):** caching is an optimization; the system
  behaves identically with cache disabled (cold reads are correct, just
  slower). No stale-write path — caches are read-through, never written back.

---

## 6. Separation from user-generated data (the hard guarantee)

| Aspect | Knowledge | User-generated data |
| --- | --- | --- |
| Tables | `looks`, `categories`, `colors`, `occasions`, `size_categories`, `items` | `users`, `user_state`, `wardrobe_items`, `saved_looks`, `learning_signals`, `user_events`, `analysis_runs`, `subscriptions`, `style_score_records`, `activity_days` |
| Owner | system | user (user_id-scoped) |
| Lifecycle | seeded, versioned, deprecate-not-delete | created/updated/deleted per user action |
| Erasure (TRX-8) | **never deleted** | cascaded delete with the user |
| Writes via | knowledge service (seed/admin, P2) | user use cases (UC-*) |
| Read grants | read-only to API, write via service role | scoped by user_id (BA-8) |
| Cache | knowledge-only (KN-7) | none (user data never cached) |
| Privacy class | public/system data | PII-sensitive (appearance, images, signals) |

**KN-9 (boundary rule):** no knowledge operation reads user data, and no user
operation writes knowledge. Cross-*references* (e.g. a saved look's `look_id`
→ knowledge `looks`, SET NULL on delete, BC-36/37) are provenance links, not
ownership — knowledge is never user-owned and user rows are never
knowledge-owned.

---

## 7. Knowledge flow (end to end)

```
assistant / discover / wardrobe / analysis
        │  call KnowledgeSource port (DR-6)
        ▼
KnowledgeService (application/knowledge.py)
        │  validate request + version
        ├─────────────► lookup()       ── exact keyed reads (validation, refs)
        ├─────────────► retrieve()     ── filtered/derived reads (engine candidates)
        │
        ▼
knowledge adapter (infrastructure/external/knowledge.py)
   ┌────┴────────────┬──────────────────┐
 static rules      DB repositories    cache
 (file-backed,      (looks, items,     (keyed by
  versioned)         vocabularies)      knowledge_version)
   └────────────┬──────────────────────┘
                ▼
      Decision Engine (stages 2/3/4/6)  — consumes via port only
```

- **lookup vs retrieve (KN-10):** `lookup()` is exact and cheap (used for
  validation and reference); `retrieve()` is filtered/derived (used for
  generation/feeds). The Decision Engine uses `retrieve()` for candidates and
  `lookup()` for vocabulary validation; neither path is user-scoped.

---

## 8. Report, assumptions, constraints

**What changed (this step):** added `KNOWLEDGE_ARCHITECTURE.md` — the
Knowledge system design (concepts, storage decisions, versioning,
separation guarantees, flows). No implementation.

**Skills used:** repository analysis (current `catalog.py`; domain model E5 +
vocabularies; STEP 4 schema; STEP 5 module map M5, folder structure,
dependency rules, decision engine, AI integration) — architecture
documentation only.

**Files changed:** `docs/backend/KNOWLEDGE_ARCHITECTURE.md` (new).

**Validation run:**
- Every concept (source/repository/validation/version/lookup/retrieval/
  decision-engine relationship) maps to accepted docs: K9.1/BA-11 (single
  source), DR-6 (port), M5 (module), STEP 4 tables, TRX-8 (never deleted).
- Every knowledge type in the task maps to real content in `catalog.py`
  (style rules, color vocab, face-shape guidance, hairstyle/grooming/clothing
  knowledge, outfit principles, occasion→look map) and got an explicit
  storage decision (§4).
- The knowledge↔user-data separation (§6) is grounded in schema ownership
  (PR-5), erasure (TRX-8), and read-grants — not asserted.
- `git status --short`: only this new doc + `CURRENT_STATE.md` update; no
  code, directories, or files created.
- No `pytest` run needed: no code changed.

**Remaining issues / follow-ups:**
- The seed file shape (what becomes file-backed vs. seeded to DB) is a
  content decision for the M3 migration, not this design.
- Caching strategy details (TTL, invalidation mechanism) are implementation
  concerns for M4/P2, guided by KN-7/KN-8.
- No `DECISIONS.md` entry needed: no accepted architectural decision made
  (documentation only); open items remain in `BACKEND_ARCHITECTURE_RULES.md`
  §8/§10 (K9.1 knowledge shape, seeding source).

**Assumptions recorded:**
- "Knowledge" = system-owned curated content (E5 + vocabularies), per the
  domain model; the assistant's `catalog.py` is its current single-file seed.
- Storage choice is by lifecycle (KN-1): static/versioned for rules,
  DB-backed/versioned for content rows, cached for hot reads.
- The reference project's knowledge implementation was intentionally **not**
  consulted for content or structure (BMM-0); the design is derived only
  from Fansivibe's real data and schema.

**Constraints honored:** BAR-0 (knowledge is the domain model's system-owned
data; assistant DTOs frozen), BA-3/BA-11/DR-6 (pure domain port, single
source, adapters behind interfaces), PR-3/PR-5/PR-7 (stable codes, ownership,
current-vs-history), TRX-8 (knowledge never deleted), KN-9 (no cross-boundary
writes), the UI Change Safety Rule (no UI touched), and the Scope rule (this
document only).
