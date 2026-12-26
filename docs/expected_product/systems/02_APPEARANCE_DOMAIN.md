# D03-R1.2 — Appearance Domain Functional Architecture

**Status:** Founder approved, 26 December 2026. **Scope:** Expected product, not implementation evidence. **Dependencies:** D01, D02-R1, D03, D04-R1 and D03-R1.1. Existing UI/UX is frozen. No code changes or provider activation are authorized. The subsystem IDs below are approved elaborations, not a verified transcription of the original D03 registry.

## 1. Architecture and authority

S05 represents what the customer owns; S06 represents fashion knowledge; S07 represents eligible visual references; S08 coordinates exploration. A navy Oxford shirt may be an owned item, a canonical concept, a visual reference, or a discovery result. These are distinct representations. Saving a reference is neither ownership nor execution.

Home, Discover, AI Stylist, My Looks and Me use applicable S13–S15 coordination, customer foundation S01–S04, appearance domain S05–S08 and shared intelligence M2–M5. Outcomes belong to S16–S19; technical and operational support belongs to S20–S24. This is not a mandatory sequential call chain.

## 2. S05 — Wardrobe

### 2.1 Dimensions 01–03: Identity, purpose, contribution and boundaries

Maintain accurate structured customer-owned appearance resources for Outfit Builder, Today's Look, Stylist, recreation and look relationships. S05 owns item records; S06 owns general knowledge; S07 owns external references; S02 owns preferences; M2 interprets resources; M3 interprets fashion attributes; M4 generates and evaluates decisions; M5 validates; S16 owns saved and selected looks. Do not duplicate the decision engine.

### 2.2 Dimensions 04–05: Subsystems and individual functionality

| ID / subsystem | Input | Processing | Output | Functional rule |
|---|---|---|---|---|
| S05.01 Item management | Identity, item information, supported acquisition input | Validate ownership, establish unique record, create/retrieve/edit/remove | Current authoritative item | Inspiration does not automatically create ownership |
| S05.02 Classification | Description, image or selected category | Map supported taxonomy using S06 and supported classification | Category, subcategory, concept references | Uncertain classification is correctable |
| S05.03 Attributes | Customer input, image observations, knowledge | Represent color, fit, pattern, material, construction and reliability | Structured attributes | Do not invent material, size or fit |
| S05.04 Images | Authorized item images | Validate usability, associate correct item, coordinate protected storage | Authorized media references | Image is evidence, not the complete record |
| S05.05 Availability | Item lifecycle and supported availability information | Determine current eligibility | Availability state | Ownership does not establish availability |
| S05.06 Retrieval | Authorized identity and task requirements | Retrieve relevant eligible items and attributes | Task-specific resource set | No other customer's items or inspiration as owned resources |
| S05.07 Relationships | Item and look references | Maintain valid associations with look owners | Traceable item-to-look associations | S16 owns saved/selected looks |
| S05.08 Consistency | Edits, removal, availability changes, workflow references | Invalidate affected resource context and coordinate revalidation | Consistent resource state | Do not silently rewrite history |

### 2.3 Dimensions 06–08: Inputs, processing and outputs

Example logical record (not physical schema or UI fields): W001, customer U001, navy Oxford shirt, Tops/Shirt, Oxford button-down concept, navy, regular fit confirmed, solid pattern, material unknown, authorized image reference, customer owned, available, customer input/supported analysis, version V01.

Acquisition: approved Wardrobe interaction → identity/ownership validation → information and image acquisition (01/04) → classification and attributes (02/03 with knowledge) → required field and ownership validation → authoritative persistence (S20) → availability/retrieval (05/06) → relevant intelligence consumers. Optional image analysis failure need not block creation when approved manual input is sufficient.

### 2.4 Dimension 09: Ownership and lifecycle

Acquire → validate → classify → persist → retrieve → utilize → update → mark unavailable → remove from active resources. Preserve eligible historical relationships under retention policy. D06 defines physical deletion versus active removal.

### 2.5 Dimensions 10–12: Coordination, dependencies and intelligence

S01 identity; S02 preferences; S03 relevant fit/appearance; S04 occasion and constraints; S06 taxonomy; S07 inspiration distinct from ownership; M2 resource interpretation; M3 compatibility; M4 generation/evaluation; M5 ownership, availability and quality; S13 workflow; S15 Today's Look; S16 relationships; S17 execution/maintenance; S20–S23 storage, providers, runtime, protection.

### 2.6 Dimension 13: New and returning customers

| State | Expected behavior |
|---|---|
| Empty wardrobe, owned-only | Not ready; approved acquisition or explicit agreement to change task |
| Empty wardrobe, no owned-only constraint | Labeled inspiration fallback, no false ownership |
| Two tops, no bottoms or footwear | Assess feasibility; no invented missing resources; external inspiration only if allowed |
| Six available items | Potentially ready, not guaranteed suitable |
| Previously selected item removed | Exclude from new owned decisions; revalidate active results; preserve eligible history |

### 2.7 Dimension 14: Failure and recovery

Unusable image: approved manual/replacement path. Wrong classification: correction. Unknown attribute: preserve uncertainty. Persistence failure: no false success. Duplicate submission: prevent unintended duplicates. No suitable combination: honest limitation. Stale availability: revalidate. Removal during decision: re-evaluate. Unauthorized access: reject.

### 2.8 Dimension 15: Acceptance criteria

- [ ] Approved CRUD works with structured usable attributes.
- [ ] Unknown/inferred attributes are distinguishable.
- [ ] Inspiration never becomes ownership without authorization.
- [ ] Owned-only decisions use valid available resources.
- [ ] Changes affect relevant future decisions.
- [ ] Saved-look relationships remain consistent.
- [ ] Customer resources are isolated and protected.

### 2.9 Dimension 16: Extensibility

Additional approved categories, classification, optimization and maintenance reuse the same model. Commerce, purchasing and retailer inventory remain deferred.

## 3. S06 — Fashion Knowledge

### 3.1 Dimensions 01–03: Identity, purpose, contribution and boundaries

Maintain structured validated reusable fashion and appearance knowledge. S06 stores concepts, attributes, principles, relationships, evidence and limitations; M3 retrieves/interprets applicability; M4 combines applicable knowledge with customer context. No independent customer-specific decision engine in S06.

### 3.2 Dimensions 04–05: Subsystems and individual functionality

| ID / subsystem | Input | Processing | Output | Functional rule |
|---|---|---|---|---|
| S06.01 Taxonomy | Domains and category definitions | Maintain hierarchies and classification boundaries | Canonical taxonomy | No incompatible feature-specific definitions |
| S06.02 Identity | Concept definitions and aliases | Establish canonical identities and distinguish concepts | Unique concept references | Image is not a canonical identity |
| S06.03 Attributes | Structured concept characteristics | Represent construction, color, fit, material, maintenance and domain attributes | Concept attributes | Typical characteristics are not actual owned-item facts |
| S06.04 Principles/rules | Reviewed principles and evidence | Represent conditions, exceptions and limitations | Contextual rules | Principles are not universally mandatory |
| S06.05 Relationships | Concept references and relationships | Maintain compatibility, similarity, alternatives, components | Structured relationships | Require meaningful semantics |
| S06.06 Context | Occasion, environment, maintenance knowledge | Represent applicability and limitations | Contextual suitability knowledge | Workplace requirements vary |
| S06.07 Evidence | Research and reviewed observations | Maintain provenance, reliability, scope, limitations | Traceable evidence | Generated claims are not verified knowledge |
| S06.08 Validation | New/updated records | Check schema, identity, attributes, references, contradictions and content | Validated record or rejection | Schema validity is not factual correctness |
| S06.09 Lifecycle | Creation, correction, review, retirement | Version and distinguish development, approved and active records | Controlled state | No silent AI/feedback rewrite |
| S06.10 Access | Concept, relationship or task query | Supply relevant active knowledge and evidence | Retrieval result | Missing knowledge is not a negative judgment |

### 3.3 Dimensions 06–08: Inputs, processing and outputs

Example navy blazer: tailored jacket, navy color, tailored construction, single/double-breasted variations, relationships with shirts/chinos/trousers/loafers, principles of formality/fit/color balance, potentially smart/business casual, personal suitability depends on fit and requirements, not necessarily a substitute for a required suit, reviewed evidence and versioned record.

Knowledge types: identities, classification, attributes, principles, relationships, context, appearance suitability, practical execution/maintenance, evidence. Interview retrieval combines taxonomy, concepts, attributes, formality principles, compatibility relationships, context, evidence and applicable versions; M3 determines applicability to the actual interview.

### 3.4 Dimension 09: Ownership and lifecycle

Research → Excel structured workbook → JSON canonical representation → importer and validation → versioned controlled repository → search/retrieval → M3 interpretation → M5 feedback and controlled improvement. Existing development workflow is preserved; D06 determines production storage.

### 3.5 Dimensions 10–12: Coordination, dependencies and intelligence

S05 item taxonomy; S07 canonical visual links; S08 detail and relationships; M2 relevant customer context via workflow; M3 interpretation; M4 application; M5 grounding and deficiency detection; S14 explanations; S20 persistence; S21 approved integrations; S24 operations.

Five knowledge utilization levels: (1) existence, (2) correct retrieval, (3) interpretation and applicability, (4) application in decisions, (5) evidenced contribution to correctness/suitability. Document count does not prove effective use.

### 3.6 Dimension 13: New and returning customers

No customer data: general knowledge and education. Current occasion: contextual retrieval. Appearance attributes: suitability knowledge. Wardrobe: resource interpretation and compatibility. Returning: current task-relevant knowledge. Previous recommendations: current applicable knowledge for new decisions, historical traceability retained. Shared knowledge is not copied per customer.

### 3.7 Dimension 14: Failure and recovery

Missing concept: coverage limitation. Invalid record: reject/isolate. Broken relationship: prevent unsupported retrieval. Conflicting principles: retain context/evidence for M3. Outdated record: controlled review/version. Unsupported AI claim: prevent activation. Retrieval failure: approved fallback or limitation. Incomplete evidence: avoid certainty.

### 3.8 Dimension 15: Acceptance criteria

- [ ] Consistent concept identities, structured validated records and resolvable relationships.
- [ ] Contextual rules retain conditions and limitations.
- [ ] M3 retrieves relevant active knowledge; M4 uses applicable knowledge.
- [ ] M5 traces grounding and identifies deficiencies.
- [ ] Updates are controlled and versioned; feedback cannot silently rewrite knowledge.

### 3.9 Dimension 16: Extensibility

Additional domains, relationships, regional knowledge, evidence and retrieval may extend the model. Graph/vector databases or extra AI models require demonstrated need.

## 4. S07 — Visual Catalogue

### 4.1 Dimensions 01–03: Identity, purpose, contribution and boundaries

Maintain reliable structured legally usable fashion and appearance visual references. Connect images to identities, attributes, rights, quality and retrieval. S07 owns external references, not customer photos, wardrobe images, saved ownership or Discover UI.

### 4.2 Dimensions 04–05: Subsystems and individual functionality

| ID / subsystem | Input | Processing | Output | Functional rule |
|---|---|---|---|---|
| S07.01 Acquisition | Approved provider or authorized source | Acquire candidates through S21 | Candidate information | Provider access is not permission for every use |
| S07.02 Identity | Candidate and provider IDs | Establish stable identity and detect applicable duplicates | Reference ID | Avoid unnecessary duplicate identities |
| S07.03 Classification | Image, metadata, evidence | Map supported fashion categories | Validated classification | Provider keywords alone are insufficient |
| S07.04 Metadata | Attributes, descriptions, source | Maintain searchable information | Structured record | Preserve uncertainty |
| S07.05 Knowledge linking | Reference and S06 identities | Associate relevant concepts/components | Visual-to-knowledge links | Do not force unsupported links |
| S07.06 Quality | Candidate/existing reference | Evaluate usability, relevance, classification and content requirements | Eligible reference or rejection | Resolution alone does not establish relevance |
| S07.07 Rights/attribution | Terms, licenses, restrictions | Verify permitted retrieval, display, storage and reuse | Eligibility and attribution requirements | Unknown/incompatible rights prevent unauthorized activation |
| S07.08 Retrieval | Category, concept, query or task | Retrieve eligible relevant references and metadata | Usable reference set | No unrelated substitution to fill results |

### 4.3 Dimensions 06–08: Inputs, processing and outputs

Illustrative V001 textured crop: Hair/Hairstyle, textured crop concept, textured top and short sides, approved-provider reference, original asset location, classification pending/validated, quality eligible/rejected, rights pending/verified, attribution, concept version, active/unavailable. No actual license or approval is asserted.

### 4.4 Dimension 09: Ownership, providers and lifecycle

Visual providers supply candidates; trend providers supply signals interpreted by S08. S21 manages adapters, authentication, contracts, failures and usage controls. S07 manages catalogue identity, classification, linking, rights and quality. Visual content is required for intended external catalogue; trend intelligence supports approved trending; commerce deferred; professional knowledge providers conditional. Openverse candidate, Pexels conditional fallback, Unsplash pending approval/terms verification: investigation recommendations, not production approvals.

### 4.5 Dimensions 10–12: Coordination, dependencies and intelligence

Acquisition → staging → identity/deduplication → classification → knowledge linking → rights validation → quality validation → activation → monitoring. Check rights before downloading/staging bytes when required. S06 taxonomy; S08 retrieval; M2 conditional context; M3 linked concepts; M4 conditional solution visuals; M5 relevance and decision-to-visual consistency; S14 Stylist; S15 Home; S16 saved references; S20 permitted storage; S21 providers; S23 rights/privacy/credentials; S24 monitoring.

### 4.6 Dimension 13: New and returning customers

General eligible references for new users; category-specific retrieval for exploration; relevant personalization for known preferences; inspiration/recreation for wardrobe users; stable saved identities for returning users; eligible historical associations and unavailable-media handling when a reference disappears. No per-customer image duplication requirement.

### 4.7 Dimension 14: Failure and recovery

Provider outage: eligible existing catalogue/approved fallback. Rate limit: controlled retry and usage limits. Invalid image: reject/eligible replacement. Broken URL: mark unavailable and permitted recovery. Misclassification: correct metadata/retrieval. Missing link: no unsupported professional claims. Unverified rights: no unauthorized activation. Withdrawn rights: restrict use and coordinate removal. Duplicates: resolve identity.

### 4.8 Dimension 15: Acceptance criteria

- [ ] Stable reference identities, correct classification and applicable knowledge links.
- [ ] Intended rights and attribution respected.
- [ ] Invalid/unavailable content handled; eligible references retrievable.
- [ ] Customer photos and external visuals remain distinct.
- [ ] Provider failure does not unnecessarily disable unrelated functionality.
- [ ] Corrections do not corrupt customer-owned records.

### 4.9 Dimension 16: Extensibility

Additional approved providers, classification, regional coverage and reference types without Discover redesign. Retail feeds, pricing and inventory deferred.

## 5. S08 — Discovery

### 5.1 Dimensions 01–03: Identity, purpose, contribution and boundaries

Enable customers to find, explore, understand and evaluate appearance possibilities. Preserve Discover 2.0: category pages, Trending, For You, collections, natural-language search, filters, category-specific details, galleries, professional knowledge and Stylist handoff. S08 coordinates exploration; S07 owns visuals; S06 owns knowledge; M2 interprets customer information; M4 performs applicable decisions.

### 5.2 Dimensions 04–05: Subsystems and individual functionality

| ID / subsystem | Input | Processing | Output | Functional rule |
|---|---|---|---|---|
| S08.01 Categories | Selected category and browsing context | Retrieve eligible category content | Category-specific results | No unrelated category rows |
| S08.02 Collections | Definitions and eligible references | Organize meaningful membership | Collection results | Respect category and definition |
| S08.03 Search | Query and active scope | Interpret supported intent, map terms, retrieve | Results or empty state | Respect active category scope |
| S08.04 Filters | Supported filters and scope | Apply category-specific constraints | Filtered results | No irrelevant/unsupported filtering |
| S08.05 Trending | Eligible catalogue and trend evidence | Interpret signals and organize references | Grounded trends | No unsupported live popularity claims |
| S08.06 Personalization | M2 context, candidates, knowledge | Evaluate relevance and conditional ranking | Personalized or general results | No false strong personalization |
| S08.07 Detail intelligence | Reference ID and knowledge links | Assemble approved attributes, variations, professional knowledge, components | Grounded detail | No invented guidance |
| S08.08 Related content | Reference and relationships | Retrieve similar, alternative or related references | Relevant related content | Respect relationship semantics and category |
| S08.09 Inspiration/handoff | Selected reference and action | Save through S16 or transfer context to approved workflow | Saved association or handoff | Saving is not ownership, execution or success |

### 5.3 Dimensions 06–08: Inputs, processing and outputs

Category isolation: Clothing → clothing collections/references/attributes; Sneakers → applicable footwear; Accessories → accessories; Outfits → full looks/components; Grooming → hair/beard; Bags → bags; Watches → watches; Jewelry → jewelry. Search, filters and collections retain applicable scope. No UI changes.

Search example: “Show me classic smart-casual outfits with beige chinos.” Interpret outfit/style/component requirements → establish scope → resolve concepts/attributes → retrieve eligible visuals → apply filters → evaluate relevance → existing presentation. “Show me textured crops” is exploration; “Which suits my face and hair?” is a personal decision.

For You: authorized customer information → M2 relevant context → S07 candidates → M3 interpretation → applicable relevance evaluation → quality checks → approved presentation. Basic category retrieval, filtering and saving need not call M4 or AI.

Detail examples: hairstyle characteristics, maintenance, styling, variations and barber references; footwear identity, established material, style, occasion and combinations; complete outfit components, style, context and recreation. Preserve approved category-specific layouts.

### 5.4 Dimension 09: Ownership and lifecycle

S08 owns collection definitions and applicable query/filter context; S07 visual identities; S06 concepts/knowledge; S02 preferences; M2 derived understanding; S16 saved inspiration; S05 owned items; S04 current intention; M4 and applicable result services decisions. Query/filter state follows approved workflow lifecycle; saved associations persist through S16.

### 5.5 Dimensions 10–12: Coordination, dependencies and intelligence

S01 authorized customer operations; S02 preferences; S03 conditional appearance; S04 occasion; S05 recreation; S06 knowledge/relationships; S07 visuals; M2 customer context; M3 interpretation; M4 conditional personalized evaluation; M5 applicable checks; S13 workflow; S14 handoff; S16 saving; S19 evidence; S20–S24 technical/operational support.

### 5.6 Dimension 13: New and returning customers

| State | Behavior |
|---|---|
| No preferences | Diverse eligible general inspiration, no false suitability claims |
| Several classic saves | Inferred interest, do not exclude other styles automatically |
| Confirmed classic preference | Relevant prominence while retaining useful exploration |
| Interview intention | Contextual inspiration without inventing dress code |
| Corrected preference | Reassemble context; stop using superseded information as current |

### 5.7 Dimension 14: Failure and recovery

No results: honest empty state and supported alternatives. Wrong category: reject and correct scope. Unsupported filter: prevent misleading results. Missing visual: eligible fallback/unavailable state. Missing knowledge: no invented detail. Insufficient data: general/conditional exploration. Stale trend: no current-trend claim. Save failure: no false persistence. Handoff failure: preserve context and recover. Provider outage: continue unaffected catalogue operations where possible.

### 5.8 Dimension 15: Acceptance criteria

- [ ] Strict category isolation; relevant collections; scoped search and supported filters.
- [ ] Trending grounded in evidence; For You adapts to available information.
- [ ] Detail content uses applicable knowledge; meaningful related references.
- [ ] Saved inspiration persists through correct owner.
- [ ] Stylist handoff preserves reference and context.
- [ ] Approved UI/UX remains unchanged.

### 5.9 Dimension 16: Extensibility

Approved collections, catalogue growth, personalization, search and trends reuse shared knowledge and customer models.

## 6. Combined functional architecture

| Layer | Responsibility | Participants |
|---|---|---|
| AD01 | Fashion representation | S06 + M3 |
| AD02 | Customer resource representation | S05 + S01–S03 |
| AD03 | Visual representation | S07 + S06 |
| AD04 | Resource interpretation | S05 + M2 + M3 |
| AD05 | Knowledge-grounded exploration | S06 + S07 + S08 |
| AD06 | Personalized discovery | S08 + M2 + M3 + applicable M4/M5 |
| AD07 | Practical decision generation | S05 + M2 + M3 + M4 + M5 |
| AD08 | Inspiration-to-execution | S07 + S08 + S13 + S14 + S16/S17 |
| AD09 | Information consistency | S05–S08 + S20 + affected consumers |
| AD10 | Evidence and improvement | S06–S08 + S19 + M2 + M5 |

These are conditional logical layers, not additional systems or a rigid pipeline. Customer foundation provides authorized task context; S05 and S07 relate to S06 concepts; S08 coordinates exploration; shared intelligence and workflows produce task-specific decisions and outcomes.

### 6.1 Communication contracts

| ID | Producer | Consumer | Information |
|---|---|---|---|
| AD-C01 | S06 | S05 | Taxonomy and concept definitions |
| AD-C02 | S05 | M2 | Authorized resources and availability |
| AD-C03 | S06 | M3 | Relevant structured knowledge |
| AD-C04 | S06 | S07 | Canonical visual concept references |
| AD-C05 | S07 | S08 | Eligible visuals and metadata |
| AD-C06 | S06 | S08 | Detail knowledge and relationships |
| AD-C07 | M2 | S08 | Relevant personalization context |
| AD-C08 | S08 | S16 | Authorized saved-inspiration request |
| AD-C09 | S08 | S13/S14 | Selected reference and handoff context |
| AD-C10 | S05 | Affected workflows | Item changes and revalidation |
| AD-C11 | S06 | Affected consumers | Knowledge versions and corrections |
| AD-C12 | S07 | Affected consumers | Availability and usage changes |
| AD-C13 | S19 | M2/M5 | Behavioral and outcome evidence |
| AD-C14 | M5 | Owning systems | Deficiencies and improvement requirements |

D06 defines physical schemas, APIs, events and synchronization.

## 7. Practical combined execution scenarios

### A. Owned outfit for office presentation

Illustrative wardrobe: navy shirt, white T-shirt, beige chinos, black jeans, white sneakers, brown loafers. S01 establishes identity; S02 preferences; S04 presentation and owned-only constraint; S05 retrieves six available items; M2 assembles context; S06 retrieves concepts/principles; M3 interprets compatibility and occasion; M4 generates/evaluates; M5 validates constraints, availability and suitability; S07 conditionally supplies matching illustrative visuals; S13/S14 deliver; S16/S17 persist authorized selection and execution; S19 captures outcomes.

Potential business-casual candidate: navy shirt, beige chinos, brown loafers, subject to fit and actual requirements. With two tops, two bottoms and two footwear items there are eight raw combinations. Removing one item reduces the corresponding factor to one. Removal of any selected component requires re-evaluation, not an assumption that alternatives are valid. Smart casual requires its own evaluation. Strict formal suit requirement: no valid owned-only solution because no suit exists. Do not fabricate a solution.

### B. New customer discovers hairstyle

S08 retrieves hair references from S07 → S06 supplies textured crop detail → S16 saves inspiration → S08 hands reference to Stylist → S03/M2 assess missing relevant attributes → approved photo/manual acquisition → M3 interprets, M4 evaluates, M5 validates → grounded recommendation and applicable execution guidance. Discovery is not personal suitability.

### C. Recreate an inspiration outfit

Reference: white linen shirt, beige trousers, brown loafers. S07 identifies reference; S06 supplies component identities/relationships; S08 transfers inspiration; S04 represents recreation objective; S05 retrieves owned alternatives; M2 assembles resources/preferences; M3 interprets similarity/compatibility; M4 evaluates exact and approximate matches; M5 checks feasibility and false ownership. Communicate exact recreation, approximate recreation or unavailable solution accurately.

## 8. Authority and change propagation

| Information | Authority | Distinct from |
|---|---|---|
| Owned item | S05 | External visual |
| Fashion concept | S06 | Individual owned item |
| Fashion principle | S06 | Mandatory customer constraint |
| Visual reference | S07 | Personalized recommendation |
| Collection definition | S08 | Taxonomy |
| Explicit preference | S02 | Discovery interaction |
| Inferred interest | M2 | Confirmed preference |
| Current intention | S04 | Permanent objective |
| Saved inspiration | S16 | Ownership |
| Decision result | M4 and applicable result owner | Real-world outcome |
| Execution evidence | S17/S19 | Viewing or saving |

| Change | Required consequences |
|---|---|
| Remove navy shirt (S05) | M2 updated resources; M4 excludes from new owned decisions; Today's Look revalidates; eligible historical associations retained |
| Correct principle (S06) | M3 applicable updated version; future decisions corrected; active decisions revalidated where necessary; history traceable |
| Visual loses rights (S07) | Stop unauthorized display; handle saved associations; eligible matching substitute if available; ownership unchanged |
| Preference correction (S02) | M2 updated context; For You re-evaluates; future decisions use correction; knowledge unchanged |

## 9. Preliminary feature dependency matrix

| Feature | S05 | S06 | S07 | S08 |
|---|---|---|---|---|
| Today's Look | Conditional/core owned mode | Relevant | Conditional | Conditional |
| Outfit Builder | Core owned mode | Core | Conditional | Not generally required |
| Find My Hairstyle | Not required | Core | Relevant | Conditional |
| Beard guidance | Not required | Core | Relevant | Conditional |
| Outfit evaluation | Conditional | Core | Conditional | Not generally required |
| Discover categories | Not required | Relevant | Core | Core |
| Trending | Not required | Relevant | Core | Core |
| For You | Conditional | Relevant | Core | Core |
| Natural-language search | Conditional | Relevant | Core | Core |
| Professional detail | Not required | Core | Relevant | Core |
| Wardrobe recreation | Core | Core | Relevant | Handoff |
| Saved inspiration | Not required | Conditional | Reference | Handoff |
| Wardrobe management | Core | Relevant | Not generally required | Not required |
| Style Progress | Conditional | Conditional | Conditional | Not generally required |

D05 finalizes feature, subfeature and assistance-mode requirements.

## 10. Provider independence and failure isolation

| Capability | Provider contribution | Authority |
|---|---|---|
| Visual | Eligible candidates | S07 |
| Trend | External signals | S08 interpretation |
| AI classification | Estimates | S05/S07 validated attributes |
| Appearance analysis | Observations | S03 |
| Language model | Interpretation/communication | Applicable workflow and intelligence contracts |
| Research | Evidence | S06 reviewed knowledge |

S21 coordinates provider communication; owning systems validate and interpret.

| Failure | Affected | Expected unaffected |
|---|---|---|
| Visual provider outage | New acquisition | Existing eligible catalogue, wardrobe |
| Trend provider outage | Current refresh | General discovery, existing knowledge |
| AI classification outage | Automatic classification | Supported manual item management |
| Knowledge retrieval outage | Knowledge-dependent decisions | Account and basic records |
| Empty wardrobe | Owned outfit generation | General discovery, hairstyle exploration |
| Personalized ranking outage | Advanced personalization | Eligible general discovery where supported |
| Media storage outage | New media-dependent operations | Unaffected existing text/structured data operations |

## 11. Quality and efficiency

| System | Measurement |
|---|---|
| S05 | Ownership correctness; classification accuracy; availability consistency; relevant and complete resource retrieval |
| S06 | Reviewed knowledge correctness; required concept coverage; retrieval precision/recall; contribution to decisions |
| S07 | Image-concept relevance; usability/availability; intended rights compliance |
| S08 | Category correctness; query relevance; filter compliance; personalization relevance |
| Combined | Practical feasibility; processing time, provider calls and resource consumption |

D08 establishes numerical targets and production acceptance. Example: 30 tops × 20 bottoms × 10 footwear = 6,000 raw combinations. Early applicable eligibility filtering to 8 × 5 × 3 = 120 combinations, 98% fewer. General formula: raw T×B×F; filtered t×b×f; reduction 100×(1−filtered/raw). This is illustrative mathematics, not measured latency or accuracy. Filtering must preserve valid solutions; avoid unnecessary model calls.

## 12. Architectural rules

| ID | Rule |
|---|---|
| AD-R01 | Maintain authoritative ownership of customer-owned resources. |
| AD-R02 | Distinguish owned items from external inspiration. |
| AD-R03 | Maintain canonical fashion identities and taxonomy. |
| AD-R04 | Distinguish typical fashion attributes from actual item attributes. |
| AD-R05 | Fashion principles retain conditions and limitations. |
| AD-R06 | Knowledge is validated, versioned and traceable. |
| AD-R07 | Visual references maintain stable identities. |
| AD-R08 | Visual content satisfies applicable rights requirements. |
| AD-R09 | Visual references are correctly classified. |
| AD-R10 | Knowledge links are supported by meaningful evidence. |
| AD-R11 | Discovery preserves applicable category scope. |
| AD-R12 | Search and filters respect supported constraints. |
| AD-R13 | Personalization uses relevant authorized customer information. |
| AD-R14 | New customers receive appropriate general value. |
| AD-R15 | Owned-only decisions enforce ownership and availability. |
| AD-R16 | Missing resources or knowledge must not produce fabricated solutions. |
| AD-R17 | Provider output must not bypass authoritative validation. |
| AD-R18 | Information changes trigger applicable consistency checks. |
| AD-R19 | Historical records retain appropriate traceability. |
| AD-R20 | Discovery actions remain distinct from actual outcomes. |
| AD-R21 | Reuse shared intelligence rather than duplicate inside features. |
| AD-R22 | Efficiency improvements preserve decision quality. |
| AD-R23 | Preserve approved Wardrobe and Discover UI/UX. |
| AD-R24 | Separate expected architecture from implementation evidence. |

## 13. Approval and coverage

Previously approved baseline: S05–S08 boundaries, owned-resource responsibility, structured knowledge, visual catalogue, Discover 2.0, M2–M5 boundaries, commerce deferral and frozen UI/UX. Newly elaborated and now founder approved: 35 subsystem identifiers and input/processing/output definitions, ten combined layers, fourteen communication contracts, detailed operational/recovery rules and functional acceptance criteria. Final provider selection and current implementation quality remain unverified.

Founder review coverage: four systems; all 16 dimensions per system; 35 subsystem definitions (8+10+8+9); ownership/lifecycle; customer foundation; M2–M5; external providers; rights/knowledge validation; new/returning behavior; combined scenarios; cross-feature consistency; failure/recovery; quality/efficiency; acceptance; frozen UI/UX. Interactive examples from the review are represented as textual scenarios and illustrative calculations, not live implementations or actual catalogue images.

## 14. Roadmap

R1.1 Customer Foundation approved; R1.2 Appearance Domain approved. Eight of 24 systems elaborated; two of eight packages approved. This is definition coverage, not implementation progress. Next: R1.3 Shared Intelligence (reuse D04-R1), R1.4 Application Execution, R1.5 Customer Outcomes, R1.6 Technical Foundation, R1.7 Production Foundation, R1.8 Combined-System Architecture. D05 exact feature requirements; D06 physical contracts; D07 journeys; D08 measurable production standards.

Repository placement: `docs/expected_product/systems/02_APPEARANCE_DOMAIN.md`. Supporting specification; do not replace the D03 master registry. No repository modification performed.
