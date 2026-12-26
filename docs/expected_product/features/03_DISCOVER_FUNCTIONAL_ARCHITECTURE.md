# D05-R1.3 — Complete Discover Functional Architecture

FANSIVIBE — Expected Product Definition

**Status:** Founder-approved functional definition; documentation only. Preserve D01–D04, D05-R1.1 and approved D05-R1.2 Home, all approved UI/UX and existing working functionality. Primary system S08. No implementation, repository, database, infrastructure, new screens or production authorization.

## 1. Evidence and preservation

D01 establishes personalized discovery, trends, categories, collections, search, filters and professional knowledge. D02 establishes customer authority, readiness, reliability and learning. D03 establishes S06/S07/S08; D04 establishes conditional M2–M5 execution. UI-04A is isolated prototype evidence for exploration, references, filters, complete looks and assistance handoffs. D07 acceptance evidence was reported on a separate branch with production activation disabled at that checkpoint. IA-P08 product/offer/Complete Looks/Budget and QC-03 price/currency responsibilities are retained as reported design requirements; exact source text and current activation are not independently verified here. UX/IA policies preserve canonical destinations, contextual shortcuts and navigation continuity. D05-R1.1V-R3 findings retain historical reconciliation gaps. Existing evidence is not proof of current implementation or approval of every control. The local inventory is the authority for inherited identifiers and labels; the elaborations below are founder-approved functional definitions, not historical approval evidence. DEC-054 and FD-P04D-01 remain distinct historical decisions in an unresolved register conflict; neither is edited. D03 original-registry reconciliation remains outstanding.

## 2. Purpose and architecture

Discover provides intelligent appearance exploration, inspiration and understanding: what possibilities exist, what may be relevant, what is popular, what a reference means, and how to continue toward a decision. It is not merely an image feed or final decision engine. S08 consumes eligible S06 knowledge and S07 visual catalogue, relevant customer understanding and conditional M2–M5 intelligence; supporting systems supply workflow, looks, outcomes, persistence, security and operations. This logical representation does not change approved layout, placement, controls or navigation. Home establishes relevant objectives; Discover explores; Stylist evaluates and creates. Preserve all five tabs and seven customer jobs. The D01–D08 feature namespace does not replace document or historical milestone identifiers.

## 3. Inherited inventory

| Family | Functions |
| --- | --- |
| D01 For You | 7 |
| D02 Trending | 5 |
| D03 Explore by Category | 8 |
| D04 Collections and Complete Looks | 5 |
| D05 Search | 5 |
| D06 Filters | 5 |
| D07 Visual Reference Details | 7 |
| D08 Professional Knowledge | 5 |
| Total | 47 |

## 4. D01 — For You

Personalized exploration, not a final decision.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D01.01 | Customer-context retrieval | Retrieve relevant authorized customer information |
| D01.02 | Preference-based exploration | Identify eligible preference-aligned references |
| D01.03 | Relevant category selection | Apply category-specific relevance requirements |
| D01.04 | Personalized content ranking | Order eligible references by applicable relevance |
| D01.05 | Suitability-aware prioritization | Consider supported suitability without overstating certainty |
| D01.06 | New-customer fallback | Provide useful exploration with limited information |
| D01.07 | Refresh after relevant corrections | Reflect authoritative corrections in future exploration |

Retrieve confirmed preferences S02, appearance S03, objectives S04, wardrobe S05, decisions S16 and eligible outcomes S19. M2 assembles relevant reliable context; S07/S08 retrieve candidates; enforce eligibility and mandatory constraints before ranking. M3/M4 participate when evaluation requires; M5 validates claims and limitations. Consider aesthetic, garment, color, appearance, occasion, lifestyle, comfort, wardrobe, budget, previous decisions, outcomes and freshness only where relevant. Distinguish relevance, preference alignment, suitability, feasibility, popularity and quality. A hairstyle may match aesthetic without established hair requirements. General clothing browsing does not require face photos. Cold start uses eligible general content; returning customers gain useful personalization without narrowing after one click. Ranking separates eligibility, explicit objective, mandatory constraints, preferences, supported relevance/suitability, quality, variety/redundancy and stable contextual presentation. Weights, algorithms and diversity thresholds remain unresolved; no commercial influence or engagement-maximization policy. Example: confirmed minimal preference, office needs and neutral wardrobe may prioritize eligible minimal office references; ownership requires actual records; streetwear click does not replace confirmed preference; temporary occasion may change context.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D01 For You |
| DIM02 Customer problem | Generic content is difficult to relate to personal needs |
| DIM03 Benefit | Relevant progressively personalized exploration |
| DIM04 Entry and interactions | Approved For You controls and navigation |
| DIM05 Functions | D01.01–D01.07 |
| DIM06 New customer | Eligible general exploration and progressive personalization |
| DIM07 Returning customer | Reuse relevant preferences, context and outcomes |
| DIM08 Readiness | Depth depends on reliable available information |
| DIM09 Inputs | Preferences, appearance, objectives, resources and eligible behavior |
| DIM10 Ownership | S02–S05, S16, S19 and M2 retain authority |
| DIM11 Systems | S01–S13, S16, S19–S24 as applicable |
| DIM12 Subsystems | Context retrieval, personalization, relevance, ranking, correction and retrieval |
| DIM13 Intelligence | M2 understanding; M3/M4 applicable evaluation; M5 quality |
| DIM14 Processing | Retrieve context, identify candidates, enforce eligibility, rank and present |
| DIM15 Rules | No fabricated personalization or unsupported suitability |
| DIM16 Validation | Relevance claims, reliability and candidate eligibility |
| DIM17 Outputs | Relevant exploratory references and supported context |
| DIM18 Persistence | Authorized exploration state and evidence through owners |
| DIM19 Communication | Receive customer updates and transfer eligible reference context |
| DIM20 Outcomes | Identify relevant possibilities |
| DIM21 Learning | Eligible behavior and actual outcomes inform controlled learning |
| DIM22 Efficiency | Reuse valid context; avoid unnecessary full decision execution |
| DIM23 Security and recovery | Protect personal information; degrade to eligible general exploration |
| DIM24 Acceptance | Cold start, personalization, correction and bounded suitability |

## 5. D02 — Trending

Explore supported popular or emerging possibilities, separately from personal suitability.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D02.01 | Trending content retrieval | Retrieve eligible references with supported trend information |
| D02.02 | Category-specific trends | Retrieve trends within selected category |
| D02.03 | Relevant trend metadata | Maintain source, scope, timing and reliability |
| D02.04 | Trending result presentation | Present supported trends through approved interactions |
| D02.05 | Distinguish popularity from personal suitability | Prevent popularity becoming unsupported recommendation |

Trend metadata includes stable identity, permitted source, observation period, geographic and category scope, freshness and supported measurement methodology where applicable. Curated editorial content, supported popularity and live trends are distinct. Live consumer-demand signals are deferred; no new live provider. Trending and For You may retrieve the same reference but ranking purpose and claims differ. A popular hairstyle is not automatically personally suitable.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D02 Trending |
| DIM02 Customer problem | Difficulty identifying current fashion developments |
| DIM03 Benefit | Understand supported popular or emerging possibilities |
| DIM04 Entry and interactions | Approved Trending mode and category controls |
| DIM05 Functions | D02.01–D02.05 |
| DIM06 New customer | Explore eligible trends without profile |
| DIM07 Returning customer | Preserve eligible exploration continuity |
| DIM08 Readiness | Eligible reference and trend evidence |
| DIM09 Inputs | Reference metadata, category, source, scope and freshness |
| DIM10 Ownership | S07 reference data; S08 ranking; source owners retain evidence |
| DIM11 Systems | S06–S08, S12, S20–S24; customer systems conditionally |
| DIM12 Subsystems | Trend retrieval, metadata, category retrieval, ranking and validation |
| DIM13 Intelligence | M2/M3/M5 conditional; M4 not required for ordinary popularity retrieval |
| DIM14 Processing | Retrieve, validate, classify, order and present |
| DIM15 Rules | Popularity is not suitability; no unsupported live-trend claims |
| DIM16 Validation | Source, scope, freshness and presentation accuracy |
| DIM17 Outputs | Eligible trend references and supported context |
| DIM18 Persistence | Approved trend/reference data and exploration state |
| DIM19 Communication | Reference continuation into relevant workflows |
| DIM20 Outcomes | Discover supported popular possibilities |
| DIM21 Learning | Interaction may inform interest, not establish preference or market demand |
| DIM22 Efficiency | Reuse eligible trend datasets within validity limits |
| DIM23 Security and recovery | Protect customer scope; no fabricated trends during source failure |
| DIM24 Acceptance | Accurate trends and separate suitability |

## 6. D03 — Explore by Category

Explore established appearance domains with appropriate category semantics.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D03.01 | Clothing | Explore eligible garments and styles |
| D03.02 | Sneakers | Preserve entry while accounting for broader footwear |
| D03.03 | Hairstyles | Explore eligible hairstyle references |
| D03.04 | Beards | Explore eligible beard styles |
| D03.05 | Accessories | Explore eligible accessories |
| D03.06 | Outfits | Explore coordinated combinations |
| D03.07 | Grooming | Explore eligible grooming references and guidance |
| D03.08 | Category-specific content retrieval | Apply taxonomy, metadata and retrieval requirements |

Logical domains: hair, beard/grooming, clothing, footwear, accessories and complete looks. Visible categories need not map one-to-one. Seven working entries, eight prototype categories and ten D07 entry points require reconciliation. D03.02 retains Sneakers label and identifier while logical footwear includes eligible sneakers, loafers, boots, formal shoes and other types; no new buttons or rename. Bags, Watches and Jewelry are existing D07 candidates; preserve evidence, exact placement/independence/visibility unresolved. Clothing attributes include type, material, color, silhouette, style and fit; footwear type, color, material, formality, compatibility; hair identity, length, texture, maintenance; beard identity, length and grooming; accessories type, material, color, formality and relationships; outfits components, coordination, occasion and aesthetic; grooming routine purpose and practical guidance. These are semantic examples, not approved filter values or database fields. Resolve canonical category/subcategories, retrieve eligible members, apply relevant filters, preserve source mode and return state, avoid unrelated constraints and handle unknown/empty accurately.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D03 Explore by Category |
| DIM02 Customer problem | Difficulty finding content in a particular appearance area |
| DIM03 Benefit | Structured relevant domain exploration |
| DIM04 Entry and interactions | Approved category tiles, paths and return behavior |
| DIM05 Functions | D03.01–D03.08 |
| DIM06 New customer | Explore without unnecessary profile requirements |
| DIM07 Returning customer | Preserve category and personalization continuity |
| DIM08 Readiness | Eligible taxonomy and category content |
| DIM09 Inputs | Category identity, attributes, mode and filters |
| DIM10 Ownership | S06 taxonomy; S07 references; S08 retrieval |
| DIM11 Systems | S06–S08, S10, S12, S13, S20–S24; customer systems conditionally |
| DIM12 Subsystems | Taxonomy, classification, category retrieval, filters and continuity |
| DIM13 Intelligence | M2 personalization; M3 semantics; M4/M5 as required |
| DIM14 Processing | Resolve category, retrieve eligible content, apply context and present |
| DIM15 Rules | No taxonomy drift or unsupported category claims |
| DIM16 Validation | Membership, metadata, eligibility and scope |
| DIM17 Outputs | Category-specific references |
| DIM18 Persistence | Approved metadata and eligible exploration state |
| DIM19 Communication | Category context into search, detail and assistance |
| DIM20 Outcomes | Explore intended appearance area |
| DIM21 Learning | Bounded category interest evidence |
| DIM22 Efficiency | Reuse indexes and metadata |
| DIM23 Security and recovery | Protect scoped state; handle empty/unavailable categories |
| DIM24 Acceptance | Correct taxonomy, retrieval, context and navigation |

## 7. D04 — Collections and Complete Looks

Explore coordinated appearance possibilities and component relationships.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D04.01 | Collection retrieval | Retrieve eligible collections and references |
| D04.02 | Collection exploration | Support approved exploration of contents |
| D04.03 | Complete-look representation | Present identity, composition and context |
| D04.04 | Individual look components | Identify supported components and relationships |
| D04.05 | Related appearance possibilities | Retrieve eligible related collections, looks or components |

Collection is a group of references around a theme; complete look is one coordinated representation; components are individual supported elements; related references have meaningful relationships. Saved look is S16 preserved reference; selected look is a decision; owned outfit involves actual S05 resources. Example: navy shirt, beige trousers, brown loafers, neutral watch form smart-casual inspiration; personal suitability, wardrobe availability and selection are not established. Do not invent brands, prices, ownership or exact product matches. Recreation transfers identity, components, objective and constraints; destination checks owned resources, eligible alternatives, mandatory requirements, personal/contextual suitability and feasibility. M4/M5 participate for actual decision.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D04 Collections and Complete Looks |
| DIM02 Customer problem | Difficulty understanding coordinated possibilities |
| DIM03 Benefit | Explore combinations and meaningful relationships |
| DIM04 Entry and interactions | Approved collection and Complete Looks interactions |
| DIM05 Functions | D04.01–D04.05 |
| DIM06 New customer | Explore without complete profile |
| DIM07 Returning customer | Apply relevant context and continuity |
| DIM08 Readiness | Valid collection, look and component relationships |
| DIM09 Inputs | Collection metadata, look identity, components and context |
| DIM10 Ownership | S07 composition; S08 exploration; S16 decisions |
| DIM11 Systems | S05–S08, S10–S16, S20–S24 as applicable |
| DIM12 Subsystems | Collection retrieval, component relationships, related references and handoff |
| DIM13 Intelligence | M3 relationships; M2/M4/M5 applicable personalization and recreation |
| DIM14 Processing | Retrieve, validate relationships, present and transfer context |
| DIM15 Rules | Inspiration is not ownership or guaranteed suitability |
| DIM16 Validation | Identity, component accuracy and relationship integrity |
| DIM17 Outputs | Collections, complete looks and component information |
| DIM18 Persistence | Catalogue relationships and authorized saved-look records |
| DIM19 Communication | Reference context into Stylist or Looks |
| DIM20 Outcomes | Understand coordinated possibilities |
| DIM21 Learning | Bounded collection and component interaction evidence |
| DIM22 Efficiency | Reuse identities and component metadata |
| DIM23 Security and recovery | Protect customer relationships; handle unavailable components |
| DIM24 Acceptance | Correct membership, composition and continuation |

## 8. D05 — Search

Find relevant content without requiring knowledge of internal taxonomy.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D05.01 | Search request interpretation | Resolve query, category and supported meaning |
| D05.02 | Relevant content retrieval | Retrieve eligible matching references or knowledge |
| D05.03 | Category-aware search | Apply category scope and semantic distinctions |
| D05.04 | Search result presentation | Present through approved interactions |
| D05.05 | Empty and unavailable result handling | Distinguish no matches from unavailable retrieval |

Preserve original query and active context; resolve terms/aliases, retrieve eligible candidates, enforce explicit constraints and filters, rank by query relevance, validate and present. Examples: white sneakers (type/color), minimal office outfits (aesthetic/occasion), short textured hairstyles (length/texture), brown loafers (footwear even if visible category Sneakers), navy/beige combination (eligible knowledge or references), black formal shoes under budget (verified prices only). Simple keyword search need not call AI. Customer who prefers black but searches white sneakers receives white results; preferences may refine, not contradict. Distinguish no eligible matches, misunderstood query (clarify or bounded interpretation), filters excluding all (preserve filters), service failure, unavailable prices and ineligible knowledge.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D05 Search |
| DIM02 Customer problem | Difficulty locating specific appearance content |
| DIM03 Benefit | Efficient retrieval of relevant possibilities |
| DIM04 Entry and interactions | Approved search controls, result paths and return state |
| DIM05 Functions | D05.01–D05.05 |
| DIM06 New customer | Search without unnecessary personal information |
| DIM07 Returning customer | Context without overriding explicit requests |
| DIM08 Readiness | Interpretable request and eligible retrieval |
| DIM09 Inputs | Query, category, filters, mode and context |
| DIM10 Ownership | S08 search state; S06 semantics; S07 reference data |
| DIM11 Systems | S06–S08, S10, S12, S20–S24; M2 conditionally |
| DIM12 Subsystems | Query interpretation, aliases, retrieval, ranking and empty handling |
| DIM13 Intelligence | M3 semantic interpretation; M2/M4/M5 only as required |
| DIM14 Processing | Interpret, retrieve, filter, rank, validate and present |
| DIM15 Rules | Explicit request precedes ordinary inferred preference |
| DIM16 Validation | Query relevance, scope and eligibility |
| DIM17 Outputs | Relevant results or accurate limitation |
| DIM18 Persistence | Eligible search state and permitted history only |
| DIM19 Communication | Search context into filters, details and continuation |
| DIM20 Outcomes | Find relevant content |
| DIM21 Learning | Contextual interest evidence |
| DIM22 Efficiency | Indexed deterministic retrieval where sufficient |
| DIM23 Security and recovery | Protect history; distinguish empty from failure |
| DIM24 Acceptance | Accurate retrieval, precedence and recovery |

## 9. D06 — Filters

Narrow exploration using meaningful category-specific attributes.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D06.01 | Available filter options | Retrieve approved applicable options |
| D06.02 | Category-specific filtering | Apply meaningful category attributes |
| D06.03 | Combined filter application | Apply supported combinations under defined semantics |
| D06.04 | Filtered result retrieval | Retrieve eligible references satisfying constraints |
| D06.05 | Filter state continuity | Preserve applicable filters through approved navigation |

Illustrative dimensions: clothing type/color/aesthetic/occasion; footwear type/color/style/formality; hair length/texture/style/maintenance; beard style/length/grooming; accessories type/color/material/style; outfits occasion/aesthetic/components; product verified price/currency/attributes. Exact controls, values and placement unresolved. Structured example: five hypothetical references: navy office minimal; beige everyday minimal; navy office classic; black everyday classic; beige office minimal. Minimal + Office yields navy and beige office minimal; add Navy yields one; add Black instead yields none, preserving selections. Reset clears illustrative selections. Intersection across dimensions is illustrative; within-filter multi-selection follows approved contract. Separate temporary filters, persistent preferences, mandatory constraints, category options and inferred interests. Unknown attributes cannot satisfy strict filters; incompatible filters cannot silently carry across categories.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D06 Filters |
| DIM02 Customer problem | Too many irrelevant results |
| DIM03 Benefit | Precise manageable exploration |
| DIM04 Entry and interactions | Approved filter controls and application behavior |
| DIM05 Functions | D06.01–D06.05 |
| DIM06 New customer | Use filters independently of profile completeness |
| DIM07 Returning customer | Preserve applicable exploration state |
| DIM08 Readiness | Valid attributes and supported options |
| DIM09 Inputs | Category, mode, query, selections and metadata |
| DIM10 Ownership | S06 semantics; S07 attributes; S08 filter state |
| DIM11 Systems | S06–S08, S12, S20–S24 |
| DIM12 Subsystems | Option retrieval, attribute validation, combined filtering and continuity |
| DIM13 Intelligence | Normally deterministic; M3/M5 when interpretation or quality requires |
| DIM14 Processing | Resolve options, validate selections, apply constraints and retrieve |
| DIM15 Rules | No silent filter removal or unsupported matches |
| DIM16 Validation | Options, semantics and matching results |
| DIM17 Outputs | Filtered references or accurate empty state |
| DIM18 Persistence | Eligible session or exploration state |
| DIM19 Communication | Preserve filters across approved paths |
| DIM20 Outcomes | Narrow exploration effectively |
| DIM21 Learning | Contextual evidence, not permanent preference |
| DIM22 Efficiency | Indexed filtering and minimal recomputation |
| DIM23 Security and recovery | Isolate state and recover valid selections |
| DIM24 Acceptance | Combined filtering, empty handling and continuity |

## 10. D07 — Visual Reference Details

Transform visual inspiration into understandable information and continuation.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D07.01 | Reference identity and visual presentation | Retrieve correct eligible identity and visual asset |
| D07.02 | Relevant appearance attributes | Retrieve supported characteristics |
| D07.03 | Reference description | Present accurate grounded description |
| D07.04 | Related references | Retrieve meaningfully related eligible possibilities |
| D07.05 | Save inspiration | Preserve through S16 |
| D07.06 | Personalized evaluation handoff | Transfer reference and objective context into assistance |
| D07.07 | Outfit recreation handoff where approved | Continue eligible complete-look or component recreation |

Reference identity, eligible visual asset, classification, supported attributes, grounded description, provenance, rights, eligible knowledge links, related references, separate customer context and approved continuation are required. S07 describes reference; S02/S03/M2 describe customer; evaluation combines relevant information only when requested. Short textured hairstyle example: describe supported identity, length, texture and maintenance; personal evaluation requires relevant customer context; barber guidance preserves identity and supported description through approved path. DEC-054 permits bounded descriptive face knowledge development retrieval, not new inference, attractiveness/symmetry scoring or unsupported suitability. View S08 is exposure; save S16 is relationship; evaluate S13/M2–M5 is assistance; select S16 is decision; recreate S13/M2–M5 is resource-aware workflow; barber guidance S14/S17 is practical guidance/plan; actual action S17/S19 is evidence. Saving is not selection; evaluation is not wear.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D07 Visual Reference Details |
| DIM02 Customer problem | Inspiration lacks information and continuation |
| DIM03 Benefit | Understand and act on references |
| DIM04 Entry and interactions | Approved detail screens and contextual actions |
| DIM05 Functions | D07.01–D07.07 |
| DIM06 New customer | View eligible details without unnecessary profiling |
| DIM07 Returning customer | Apply relevant continuity and approved personalization |
| DIM08 Readiness | Valid reference identity; evaluation requires task readiness |
| DIM09 Inputs | Reference ID, metadata, assets, context and action |
| DIM10 Ownership | S07 reference; S16 saves; S13 workflow; S17 plans |
| DIM11 Systems | S03–S08, S09–S17, S19–S24 as applicable |
| DIM12 Subsystems | Identity, metadata, rights, description, related retrieval, saving and handoff |
| DIM13 Intelligence | M3 grounded explanation; M2–M5 requested personalized decisions |
| DIM14 Processing | Retrieve, validate, present and activate approved continuation |
| DIM15 Rules | No invented attributes, ownership or suitability |
| DIM16 Validation | Integrity, eligibility, description and handoff context |
| DIM17 Outputs | Understandable reference and eligible continuation |
| DIM18 Persistence | Catalogue records, saved relationships and eligible workflow state |
| DIM19 Communication | Discover to Stylist, Looks or action continuation |
| DIM20 Outcomes | Understand and continue inspiration |
| DIM21 Learning | View, save, selection and execution separate |
| DIM22 Efficiency | Reuse metadata; avoid unnecessary reanalysis |
| DIM23 Security and recovery | Protect private media and relationships; handle unavailable references |
| DIM24 Acceptance | Accurate details, saving and handoff |

## 11. D08 — Professional Knowledge

Provide reliable accessible contextual fashion knowledge governed by S06.

| ID | Exact inherited label | Expected processing and output |
| --- | --- | --- |
| D08.01 | Relevant fashion concepts | Retrieve eligible concepts, terms and definitions |
| D08.02 | Appearance principles | Retrieve supported applicable principles |
| D08.03 | Professional guidance | Present eligible practical professional guidance |
| D08.04 | Contextual knowledge presentation | Relate knowledge to reference or objective |
| D08.05 | Knowledge eligibility validation | Enforce authorization and quality rules |

Domains include hair terminology/maintenance, beard and grooming routines, clothing terminology/aesthetics/coordination/fit, footwear types/formality/relationships, accessories identity/styling and complete-look composition. Distinguish definitions, supported principles, contextual guidance, personal recommendations and subjective preferences. S06 record → lifecycle/evidence → usage eligibility → M3 applicability → M5 grounding/uncertainty → eligible presentation. Preserve DEC-032/033 and bounded DEC-054; draft development retrieval is not customer-facing eligibility. Where required, supported essential claims, current review, content-bound usage assessment and separate release authorization must all hold. Exclude unsupported claims or communicate limitations; do not present subjective taste as universal fact. No medical or dermatological diagnosis authorization.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | D08 Professional Knowledge |
| DIM02 Customer problem | Difficulty understanding fashion and appearance principles |
| DIM03 Benefit | Reliable understandable actionable knowledge |
| DIM04 Entry and interactions | Approved knowledge surfaces and contextual presentation |
| DIM05 Functions | D08.01–D08.05 |
| DIM06 New customer | Eligible general knowledge without unnecessary profiling |
| DIM07 Returning customer | Contextually relevant knowledge where appropriate |
| DIM08 Readiness | Eligible knowledge and sufficient context for claims |
| DIM09 Inputs | Identity, claims, evidence, lifecycle, usage scope and context |
| DIM10 Ownership | S06 authority; M3 interpretation; M5 quality |
| DIM11 Systems | S06–S08, S10, S12, S13, S20–S24; M2/M4 conditionally |
| DIM12 Subsystems | Concepts, attributes, principles, relationships, evidence, lifecycle and access |
| DIM13 Intelligence | M3/M5 as required; M2 personalization; M4 actual decisions only |
| DIM14 Processing | Retrieve, establish eligibility, interpret, validate and communicate |
| DIM15 Rules | No draft leakage or unsupported professional claims |
| DIM16 Validation | Evidence, authorization, applicability and uncertainty |
| DIM17 Outputs | Eligible understandable knowledge |
| DIM18 Persistence | Governed records and applicable trace relationships |
| DIM19 Communication | Eligible knowledge into exploration and assistance |
| DIM20 Outcomes | Understand appearance possibilities |
| DIM21 Learning | Governed knowledge-gap improvement |
| DIM22 Efficiency | Reuse validated knowledge and indexes |
| DIM23 Security and recovery | Respect access restrictions; handle unavailable evidence |
| DIM24 Acceptance | Accurate eligible contextual bounded guidance |

## 12. Product, offer and budget responsibilities

Preserve reported IA-P08 design responsibilities without authorizing marketplace expansion. Product exploration distinguishes verified identity from generic image; supported attributes, taxonomy, eligible visuals, related products, applicable price and contextual relevance are required. Offer identity must link to correct product/reference, permitted source, QC-03 price representation, validity, expiration and material conditions; never fabricate discount or availability. No new retailer integrations, scraping or live stock monitoring. Budget is a customer requirement, not product price. Example (hypothetical INR): shirt 1299, trousers 1899, sneakers 2499, loafers 3499, jacket unknown. At 3000, first three individually qualify; loafers exceed budget; jacket cannot be established. Shirt plus trousers costs 3198 before other applicable costs. Complete-look total requires reliable prices for every necessary component and consistent currency basis; missing components, delivery and other applicable costs are not zero. Exact controls, currency conversion and navigation remain subject to approved contracts. Live prices/inventory, checkout, payment, affiliates, autonomous purchasing and commercial ranking influence are not authorized.

## 13. Supplementary requirements

These are preservation obligations, reported approved responsibilities or unresolved candidates, not twenty new UI features.

| ID | Requirement |
| --- | --- |
| DX01 | Preserve approved product exploration responsibility (D03–D07) |
| DX02 | Preserve approved offer exploration responsibility (D03–D07) |
| DX03 | Preserve approved Budget exploration responsibility (D04–D06) |
| DX04 | Respect QC-03 price and currency requirements (D04–D07) |
| DX05 | Account for complete footwear-domain coverage (D03/D05/D06) |
| DX06 | Retain Bags, Watches and Jewelry as reconciliation candidates (D03) |
| DX07 | Preserve For You and Trending mode distinctions (D01/D02) |
| DX08 | Preserve applicable category source-mode context (D01–D03) |
| DX09 | Preserve authorized guest exploration (D01–D08) |
| DX10 | Respect explicit account-conversion boundaries (D07 and applicable actions) |
| DX11 | Preserve eligible search and filter return state (D03/D05–D07) |
| DX12 | Preserve existing reference-to-Stylist context handoff (D07) |
| DX13 | Preserve eligible outfit recreation responsibility (D04/D07) |
| DX14 | Preserve approved reference-related barber guidance responsibility (D07/D08) |
| DX15 | Retain Style Battles and Dream Outfit evidence for reconciliation (D01–D04) |
| DX16 | Maintain visual provenance and usage-rights requirements (D01–D08) |
| DX17 | Distinguish visual references from identifiable products (D03–D07) |
| DX18 | Preserve loading, empty, unavailable and error-state requirements (D01–D08) |
| DX19 | Preserve canonical ownership of saves, decisions and actions (D04/D07) |
| DX20 | Preserve knowledge and trend eligibility boundaries (D01/D02/D08) |

## 14–15. System relationships and relevant inherited subsystems

| System | Relationship and activation | Relevant subsystem responsibilities |
| --- | --- | --- |
| S01 Identity & Account | Guest/authenticated scope; protected operations | Identity, authentication, session, ownership, isolation |
| S02 Customer Profile | Confirmed preferences; personalization | Profile, preferences, constraints, lifestyle, correction, metadata |
| S03 Appearance | Relevant appearance; suitability-dependent | Attributes, observations, hair, beard, corrections |
| S04 Intention & Context | Current objective; contextual | Intention, occasion, situational constraints, restoration, handoff |
| S05 Wardrobe | Actual resources; conditional matching/recreation | Resource attributes, availability, retrieval, relationships |
| S06 Fashion Knowledge | Principal taxonomy, principles, guidance | Taxonomy, identity, attributes, principles, relationships, context, evidence, validation, lifecycle, access |
| S07 Visual Catalogue | Principal references and visuals | Acquisition, identity, classification, metadata, knowledge linking, quality, rights, retrieval |
| S08 Discovery | Primary retrieval, ranking, search and filters | Category retrieval, collections, search, filters, Trending, personalization, details, related references, handoff |
| S09 Customer Understanding M2 | Conditional interpretation | Customer retrieval, preference interpretation, behavior, situational context, readiness, reliability, conflict, context assembly, learning |
| S10 Fashion Intelligence M3 | Conditional semantic knowledge | Concepts, attributes, retrieval, rule applicability, relationships, context, comparison, grounding, uncertainty |
| S11 Decision Engine M4 | Decision-dependent suitability and recreation | Formulation, retrieval, generation, constraints, compatibility, personal/contextual suitability, preferences, ranking, selection, explanation, trace |
| S12 Quality & Improvement M5 | Task-dependent quality | Input/knowledge quality, constraint/recommendation validation, consistency, uncertainty, completeness, outcomes, measurement, improvement |
| S13 Workflow Orchestration | Workflow-dependent readiness and continuation | Routing, requirements, readiness, context, coordination, conditional execution, state, recovery |
| S14 AI Stylist | Handoff-dependent assistance | Interpretation, assistance, explanation, delegation, handoff, continuity |
| S15 Home Experience | Contextual continuity | Home context, personalization, relevant continuation |
| S16 Looks Management | Action-dependent saves and decisions | Saved inspiration, selection, relationships, retrieval, consistency |
| S17 Action & Maintenance | Handoff-dependent practical execution | Action planning, practical guidance, maintenance, lifecycle |
| S18 Style Progress | Outcome-dependent progress | Progress, journey, calculation, synchronization |
| S19 Feedback & Outcomes | Conditional evidence | Acquisition, feedback, execution outcomes, satisfaction, classification, learning integration |
| S20 Data & Persistence | As required reliable retrieval | Retrieval, media, integrity, relationships, versioning, retention |
| S21 Integration & Providers | Conditional approved capabilities | Communication, APIs, adapters, dependency recovery, compatibility |
| S22 Application Runtime | Runtime navigation and state | Navigation, state, synchronization, session, network, cache, recovery |
| S23 Security & Privacy | Throughout | Authorization, isolation, sensitive protection, consent, provider privacy, retention, audit |
| S24 Operations & Reliability | Throughout | Configuration, monitoring, observability, analytics, performance, scalability, cost, recovery, release governance |

All nine S08 areas: category retrieval D03; collections D04; search D05; filters D06; Trending D02; personalization D01; details D07; related references D04/D07; contextual handoff D07 and approved continuation. S06 owns fashion knowledge; S07 owns visual references; S08 consumes both, not duplicate authorities. Not all 24 systems execute for every operation. No replacement subsystem IDs.

## 16. Shared intelligence activation

| Operation | M2 | M3 | M4 | M5 |
| --- | --- | --- | --- | --- |
| General browsing | — | — | — | — |
| Structured keyword search | — | — | — | — |
| Semantic search | — | C | — | C |
| Ordinary filtering | — | — | — | — |
| Personalized For You | R | C | C | C |
| Ordinary Trending | — | — | — | C |
| Validated reference details | — | — | — | — |
| Contextual knowledge explanation | C | R | — | R |
| New personal suitability evaluation | R | R | R | R |
| Personalized outfit recreation | R | R | R | R |
| Save inspiration | — | — | — | — |
| Interpret eligible feedback | R | — | — | R |

R = required logical responsibility; C = conditional; — = ordinarily no new execution. Existing validation must remain valid and deterministic integrity checks still apply. Logical participation does not necessarily call an LLM or provider.

## 17. Customer readiness

Guest: eligible general exploration and approved interactions. Newly registered: progressive personalization. Partial profile: use relevant confirmed facts with limitations. Established: context-aware exploration. Current intention: situational context. Wardrobe: actual resources where relevant. Historical outcomes: eligible evidence within scope. Conflicts: resolve relevant conflicts before stronger personalization. For You needs eligible catalogue and context for stronger personalization; Trending supported evidence; categories eligible taxonomy/content; collections valid membership; search interpretable query/retrieval; filters valid options/attributes; details eligible identity/metadata; knowledge eligible records/context; evaluation task-specific customer readiness; budget reliable prices. Ready, Conditionally ready, Fallback available, Not ready remain inherited states. Example: without preferences general browsing remains potentially available and personalization limited; without appearance personal hairstyle evaluation may need information; without wardrobe owned-only recreation is unknown; without prices strict budget eligibility is unestablished. Presence of each input makes evaluation possible, not necessarily ready; other requirements still apply.

## 18. Customer model and evidence

Discover consumes shared understanding and contributes eligible evidence, never a second customer model. Persistent: confirmed minimal preference; situational: wedding search; session/task: current hairstyle category and filters; historical: saved references and reported outcomes. Confirmed use within scope; inferred within permitted reliability; uncertain avoid strong claims; missing continue or acquire necessary information; outdated refresh/limit; conflicting resolve through authority. View establishes exposure, not preference; details interest/investigation, not suitability; search current objective, not permanent preference; filter current requirement, not permanent attribute; save preserved interest, not ownership/selection; select decision, not execution; recreate decision support, not wear; reported wear execution evidence, not satisfaction; reported satisfaction outcome, not universal correctness; correction authoritative within scope, not permission for unrelated inference.

## 19. Data ownership

S01 identity; S02 confirmed preferences; S03 appearance; S04 intention; S05 wardrobe; S06 taxonomy/concepts/claims; S07 reference identity, visuals, classification using S06 semantics and relationships; S07/S08 collection membership authority pending exact contract; approved source owner product/offer facts; S08 search/filter state and ranking representation; M2 derived understanding; M3 applied knowledge; M4 decision; M5 quality consequence; S13 workflow; S14 assistance; S15 Home; S16 saved/selected looks; S17 actions/maintenance; S18 progress; S19 feedback/outcomes; S20 technical persistence; S21 provider state; S22 runtime; S23 privacy; S24 operational telemetry. Discover consumes authorized relevant facts, owns only experience-specific state, delegates saves/decisions and submits eligible evidence. Exact product/offer and collection ownership, database schemas, APIs and physical storage remain D06 responsibilities.

## 20. Cross-tab communication

Home establishes objectives; approved exploration may use interview context for office/formal looks; Discover makes eligible continuity available without deciding Home presentation. Stylist evaluates, compares, personalizes or recreates; transfer identity, objective and constraints and revalidate readiness. My Looks owns saves and decisions; wardrobe ownership remains S05. Me supplies confirmed preferences and permitted derived understanding; corrections refresh affected personalization; behavior enters S19/M2, not direct profile overwrite. Logical relationships do not authorize new direct navigation paths. Preserve D05-R1.2.

## 21. Logical communication contracts

| ID | Requirement |
| --- | --- |
| DC01 | S01 → S08: customer scope and session eligibility |
| DC02 | S02 → M2/S08: relevant confirmed preferences |
| DC03 | S03 → M2: relevant appearance context |
| DC04 | S04 → S08/S13: current exploration objective |
| DC05 | S05 → S13/M4: actual resources for matching/recreation |
| DC06 | S06 → S07/S08: eligible taxonomy and attribute semantics |
| DC07 | S06 → M3: eligible fashion knowledge |
| DC08 | S07 → S08: reference identity, metadata and visuals |
| DC09 | Approved source/S21 → S08: eligible trend/product/offer information |
| DC10 | M2 → S08: relevant customer understanding |
| DC11 | S08 → M3: applicable semantic/knowledge interpretation request |
| DC12 | S08/S13 → M4: requested suitability or recreation decision |
| DC13 | M4 → M5: candidate decision and supporting evidence |
| DC14 | M5 → S08/S13: applicable quality consequence |
| DC15 | S08 → S13: approved assistance activation |
| DC16 | S13 → S14: reference-aware Stylist continuation |
| DC17 | S08 → S16: save/retrieve eligible reference relationship |
| DC18 | S16 → S08: authoritative saved/selected state where relevant |
| DC19 | S13/S14 → S17: eligible practical action continuation |
| DC20 | S08 → S19: permitted exploration evidence |
| DC21 | S15 ↔ S08: relevant Home exploration continuity |
| DC22 | S22 ↔ S08: runtime state, navigation and synchronization |
| DC23 | S23 → S08/S13: authorization and privacy enforcement |
| DC24 | S24 ↔ S08: approved reliability and operational information |

All contracts require customer isolation, authority, version validity, eligibility and recovery. Logical specializations of combined-system architecture, not API endpoints or event schemas.

## 22. Execution stages

| ID | Requirement |
| --- | --- |
| CE01 | Activation: open Discover or existing function |
| CE02 | Objective: category, query, interest or assistance |
| CE03 | Requirements: filters, constraints and context |
| CE04 | Readiness: retrieval or decision readiness |
| CE05 | Resources: eligible references and customer resources |
| CE06 | Knowledge: applicable eligible knowledge |
| CE07 | Execution: retrieve, filter, rank, explain or delegate |
| CE08 | Validation: reference, metadata, claims and decision quality |
| CE09 | Communication: results or limitations |
| CE10 | Persistence: eligible state or relationships |
| CE11 | Action and outcome: actual decisions/actions where relevant |
| CE12 | Learning: governed eligible evidence |

Ordinary browsing uses a subset; recreation requires more.

## 23. New customer scenario

Hypothetical Arjun joins with no detailed preferences, appearance uploads or wardrobe. S01/S22 establish state; S08 general eligible exploration. D03 clothing; D05 minimal outfits; D06 filters; D04/D07 complete-look components and descriptions; D03/D07 hairstyle information without suitability claim. On personalized evaluation request S13 checks readiness and acquires only necessary information; M2–M5 execute through Stylist; S16 saves eligible inspiration; subsequent Discover may improve using eligible evidence. Immediate exploration value without full profile or invented attributes.

## 24. Returning customer scenario

Arjun has confirmed minimal aesthetic, comfort preference, interview objective and wardrobe. Illustrative candidates: minimal office look (aesthetic/objective relevance), classic formal look (occasion relevance), casual weekend look (general style but less interview relevance), popular streetwear (trend relevance, suitability unknown). Not measured ranking or proposed UI. Restore S01/S22/S23; retrieve S02/S04; M2 interprets; S07/S08 retrieve; S06/M3 concepts; S08 ranks with applicable intelligence; M4/M5 validate stronger suitability; D04/D07 details; S13 owned recreation; S05 actual wardrobe; M2–M4 feasible alternatives; M5 validates; S16 selection; S17/S19 actual execution if reported; S18/Home/Me eligible progress. Never skip from relevant image to final decision.

## 25. Cross-feature inspiration to execution

Home interview objective → Discover relevant complete looks → reference components → Stylist recreation request → actual wardrobe → M2–M5 requirements, knowledge, feasibility and suitability → My Looks selected decision/action plan → reported real-world wear/outcome → Home and Me authoritative progress → future Discover controlled learning. Each tab retains its own responsibility and shares authoritative context.

## 26. Learning and continuous improvement

Individual: eligible exploration → S19 acquisition/classification → M5 applicable evidence quality → M2 understanding → authorized correction/derived update → future personalization. One view weak contextual evidence; repeated exploration possible sustained interest; explicit confirmation authoritative within scope; correction authoritative; save preserved interest; positive actual outcome relevant evidence; negative outcome limitation/dissatisfaction. No fixed weights. Discovery/decision improvement: M5/S24 assess irrelevant ranking, misleading suitability, incomplete retrieval, repetition and incorrect categories; no single interaction automatically changes policy; evidence, evaluation, versioning and authorization required. Knowledge/catalogue improvement: missing footwear types, incomplete hairstyle attributes, incorrect collection components, unsupported explanations and outdated product/offer records enter S06/S07 governed processes; no invented metadata or draft publication.

## 27. Efficiency and concurrency

Initial content/context only; category retrieval; indexed filters and exact keyword search; semantic interpretation only when necessary; reuse valid reference metadata, related relationships, trend data within freshness and M2 context; deterministic authorized saves; necessary decision intelligence for personal evaluation; restore eligible state from Stylist; refresh affected results on correction; independent retrieval during provider failure. Illustrative funnel: 1000 records × 80% eligible = 800; × 25% relevant category = 200; × 40% query/filter match = 80 for applicable ranking. Hypothetical, not measured catalogue or performance; actual retrieval order/indexing follows implementation contracts; eligibility cannot be omitted. Handle late category responses, rapid search/filter changes, duplicate batches, expired sessions, partial asset failures, invalid cached references and restoration. Older response cannot overwrite newer active query. Exact caching, pagination, cancellation and performance targets remain implementation/D08 responsibilities.

## 28. Security and privacy

Guest cannot access authenticated information; personalization uses relevant permitted context; protect sensitive appearance/media; enforce visual eligibility/rights; no other customer's private uploads; approved search retention; isolate filters and saved relationships; validate product/offer source; minimal authorized provider data; prevent draft/restricted leakage; approved behavioral consent/learning; minimize sensitive logs; invalidate protected state on account changes; enforce deletion/retention. Example: A requests personalized filtered results, signs out, B signs in; late A response must not appear for B, including saved indicators, history, filters and explanations. S01/S08/S20/S22/S23 enforce scope. Maintain source, rights and provenance; synthetic imagery not misrepresented as professional photography where material. Preserve visual strategy/review; no unauthorized scraping or private customer photos as public references.

## 29. Failure handling and recovery

| ID | Requirement |
| --- | --- |
| DF01 | Missing preferences: eligible general exploration |
| DF02 | Missing appearance: no unsupported suitability |
| DF03 | Missing wardrobe: no owned feasibility claim |
| DF04 | Empty category: accurate empty state |
| DF05 | Catalogue failure: distinguish from empty |
| DF06 | Invalid metadata: exclude/limit affected references |
| DF07 | Search interpretation failure: approved clarification or bounded fallback |
| DF08 | No filter matches: preserve constraints and empty state |
| DF09 | Image unavailable: preserve supported information where appropriate |
| DF10 | Metadata unavailable: no invented attributes |
| DF11 | Trend source unavailable: no unsupported popularity claims |
| DF12 | Stale trends: respect freshness and permitted presentation |
| DF13 | Price unavailable: no strict budget eligibility |
| DF14 | Expired offer: not current valid offer |
| DF15 | Ineligible knowledge: exclude |
| DF16 | AI provider unavailable: preserve independent browsing/retrieval |
| DF17 | Evaluation failure: no fabricated suitability |
| DF18 | Interrupted save: reconcile outcome before repeat |
| DF19 | Duplicate save: preserve relationship without duplication |
| DF20 | Invalid handoff: reject or recover safely |
| DF21 | Network interruption: preserve eligible state |
| DF22 | Out-of-order response: reject stale result |
| DF23 | Account switch: reject prior-account protected results |
| DF24 | Withdrawn reference: respect withdrawal and handle saved relationships |
| DF25 | Customer correction: refresh affected personalization |
| DF26 | Restart: restore only eligible valid state |

AI outage example: browsing, deterministic search/filters, eligible details, validated knowledge and saves potentially available; new AI-dependent evaluation/recreation limited or unavailable. Actual availability depends on independent dependencies; not outage-test evidence.

## 30. Production reliability

Monitoring detects retrieval/ranking/media/handoff failures; observability traces relevant requests/decisions without unnecessary personal data; analytics distinguish exposure, interest, saves, selection and outcomes; performance responsive exploration; scalability catalogue growth/demand; cost avoid unnecessary AI/provider calls; integrity stable identities/relationships/metadata; configuration approved environment behavior; provider failure handling; deployment compatibility across catalogue/app/backend; recovery eligible data/state; security isolation/access/privacy; verify approved Android and iOS experiences; release governance requires evidence and authorization. No new infrastructure, provider, numerical threshold or release authorization.

## 31. Acceptance scenarios

Future verification requirements, not passed tests.

### D01

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA01 | Guest receives eligible general exploration without fabricated personalization | Not verified |
| DA02 | New customer receives appropriate cold start | Not verified |
| DA03 | Returning customer uses relevant confirmed preferences | Not verified |
| DA04 | Category selection reflects applicable customer context | Not verified |
| DA05 | Explicit current requirements precede ordinary inferred preferences | Not verified |
| DA06 | Personal relevance distinguished from suitability | Not verified |
| DA07 | Missing appearance does not produce unsupported suitability | Not verified |
| DA08 | Authoritative corrections affect relevant personalization | Not verified |
| DA09 | Exploration does not automatically overwrite confirmed preferences | Not verified |
| DA10 | Personalized results respect customer isolation | Not verified |

### D02

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA11 | Retrieve eligible supported trend information | Not verified |
| DA12 | Category-specific trends correctly scoped | Not verified |
| DA13 | Maintain trend provenance and timing | Not verified |
| DA14 | Popularity not represented as personal suitability | Not verified |
| DA15 | Unavailable/stale trend evidence handled accurately | Not verified |
| DA16 | Trending and For You retain distinct ranking purposes | Not verified |

### D03

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA17 | Clothing correctly classified/retrieved | Not verified |
| DA18 | Footwear does not silently exclude supported non-sneaker types | Not verified |
| DA19 | Hairstyles use appropriate metadata | Not verified |
| DA20 | Beards correctly classified | Not verified |
| DA21 | Accessories use appropriate taxonomy relationships | Not verified |
| DA22 | Outfits preserve complete-look relationships | Not verified |
| DA23 | Grooming references/guidance eligible | Not verified |
| DA24 | Category changes do not retain incompatible filters | Not verified |
| DA25 | Category source mode survives approved navigation | Not verified |
| DA26 | Existing category candidates reconciled without unauthorized UI changes | Not verified |

### D04

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA27 | Retrieve eligible collections correctly | Not verified |
| DA28 | Collection membership accurate | Not verified |
| DA29 | Complete Looks preserve stable identities | Not verified |
| DA30 | Components correctly represented | Not verified |
| DA31 | Related looks have meaningful supported relationships | Not verified |
| DA32 | Inspiration not represented as owned outfit | Not verified |
| DA33 | Recreation preserves reference context | Not verified |
| DA34 | Unavailable components do not produce invented product matches | Not verified |

### D05

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA35 | Exact supported terms retrieve relevant references | Not verified |
| DA36 | Eligible aliases resolve correctly | Not verified |
| DA37 | Category-aware search preserves scope | Not verified |
| DA38 | Explicit queries not silently overridden by personalization | Not verified |
| DA39 | Search and filters operate consistently | Not verified |
| DA40 | Empty results distinguished from retrieval failure | Not verified |
| DA41 | Unavailable prices do not create false budget matches | Not verified |
| DA42 | Older search responses do not overwrite newer requests | Not verified |

### D06

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA43 | Options match approved category | Not verified |
| DA44 | Category filters use appropriate attributes | Not verified |
| DA45 | Combined filters follow approved semantics | Not verified |
| DA46 | Unknown attributes do not satisfy strict filters without evidence | Not verified |
| DA47 | No matches preserve actual constraints | Not verified |
| DA48 | Valid filter state survives approved return navigation | Not verified |
| DA49 | Category changes handle incompatible state | Not verified |
| DA50 | Temporary filters do not overwrite persistent preferences | Not verified |

### D07

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA51 | Correct identity and visual asset retrieved | Not verified |
| DA52 | Attributes supported and accurate | Not verified |
| DA53 | Descriptions do not invent facts | Not verified |
| DA54 | Related references preserve meaningful relationships | Not verified |
| DA55 | Saving delegates to authoritative Looks Management | Not verified |
| DA56 | Duplicate saves preserve integrity | Not verified |
| DA57 | Personal evaluation receives relevant context | Not verified |
| DA58 | Recreation receives component and objective context | Not verified |
| DA59 | Barber guidance respects approved scope and evidence | Not verified |
| DA60 | Withdrawn/unavailable references handled accurately | Not verified |

### D08

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA61 | Eligible concepts accurately retrieved | Not verified |
| DA62 | Principles retain supported scope | Not verified |
| DA63 | Professional guidance grounded and bounded | Not verified |
| DA64 | Contextual explanations use relevant knowledge | Not verified |
| DA65 | Draft-only knowledge not exposed | Not verified |
| DA66 | Required evidence, review and release checks enforced | Not verified |
| DA67 | DEC-054 does not authorize unsupported face inference | Not verified |
| DA68 | Knowledge gaps enter governed improvement rather than fabrication | Not verified |

### Product, Offer and Budget

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA69 | Generic references distinguished from verified products | Not verified |
| DA70 | Product/offer claims retain provenance | Not verified |
| DA71 | Price/currency follow QC-03 | Not verified |
| DA72 | Expired offers not presented as valid | Not verified |
| DA73 | Unknown prices do not satisfy strict budgets | Not verified |
| DA74 | Complete-look budget accounts for necessary components and limitations | Not verified |

### Combined execution, security and production

| ID | Expected acceptance result | Status |
| --- | --- | --- |
| DA75 | Home objective survives approved Discover handoff | Not verified |
| DA76 | Stylist continuation preserves scope and readiness | Not verified |
| DA77 | Profile corrections propagate to personalization | Not verified |
| DA78 | Late prior-account responses rejected | Not verified |
| DA79 | Provider failure does not unnecessarily disable independent retrieval | Not verified |
| DA80 | Approved Android/iOS behavior and release requirements verified | Not verified |

## 32. Functional safeguards

| ID | Requirement |
| --- | --- |
| DR01 | Preserve approved Discover UI/UX |
| DR02 | Discover is not an independent customer model |
| DR03 | Discover is not an independent fashion knowledge authority |
| DR04 | Discover is not an independent visual catalogue authority |
| DR05 | Respect authoritative customer information ownership |
| DR06 | Distinguish confirmed and inferred information |
| DR07 | Use only relevant authorized personal context |
| DR08 | Assess readiness per requested functionality |
| DR09 | Do not fabricate personalization |
| DR10 | Distinguish personal relevance from suitability |
| DR11 | Distinguish popularity from suitability |
| DR12 | Preserve explicit current search/exploration requirements |
| DR13 | Do not silently violate mandatory constraints |
| DR14 | Preserve category-specific attribute semantics |
| DR15 | Do not silently narrow footwear domain |
| DR16 | Do not silently introduce new visible categories |
| DR17 | Preserve existing category candidates for reconciliation |
| DR18 | Do not invent reference attributes |
| DR19 | Preserve visual provenance and usage rights |
| DR20 | Distinguish generic references from verified products |
| DR21 | Do not invent prices, discounts or availability |
| DR22 | Preserve approved price and currency rules |
| DR23 | Do not claim unknown-price items satisfy strict budgets |
| DR24 | Do not authorize commerce expansion |
| DR25 | Use only eligible customer-facing knowledge |
| DR26 | Prevent draft leakage |
| DR27 | Respect DEC-054 restrictions |
| DR28 | Preserve independent quality validation |
| DR29 | Communicate uncertainty accurately |
| DR30 | Distinguish saving, selection, ownership and execution |
| DR31 | Preserve canonical feature ownership |
| DR32 | Preserve approved navigation and handoff paths |
| DR33 | Transfer only relevant authorized context |
| DR34 | Restore only valid eligible state |
| DR35 | Prevent stale responses overwriting current state |
| DR36 | Avoid unnecessary AI/provider execution |
| DR37 | Maintain customer isolation |
| DR38 | Treat behavior according to actual meaning |
| DR39 | Require evidence before claiming implementation completion |
| DR40 | Do not authorize production release through specification approval |

## 33. Existing evidence versus expected functionality

| Area | Reported existing evidence | Expected requirement |
| --- | --- | --- |
| For You | Adaptive experience and personalization work | Reliable context-aware exploration and correction |
| Trending | Existing mode/category work | Supported popularity distinct from suitability |
| Categories | UI-04A and D07 | Correct domain coverage and approved taxonomy |
| Footwear | Sneakers/Footwear naming difference | Full logical domain |
| Accessories | Bags, Watches, Jewelry candidates | Reconcile responsibilities |
| Collections | Collection and Complete Looks evidence | Accurate grouping and exploration |
| Search | Existing search functionality | Reliable interpretation and retrieval |
| Filters | Category-specific work | Combined filtering and continuity |
| Reference details | Visual-reference functionality | Grounded attributes, descriptions, relationships |
| Save | Prototype and implementation evidence | Authoritative persistence |
| Recreation | Contextual handoff evidence | Feasible validated workflow |
| Barber guidance | Reference-related prototype evidence | Eligible practical continuation |
| Professional Knowledge | Architecture and knowledge responsibilities | Governed customer-facing knowledge |
| Product | IA-P08 reported design approval | Accurate bounded information |
| Offers | IA-P08 reported design approval | Supported identity and validity |
| Budget | IA-P08/QC-03 reported requirements | Reliable budget exploration |
| Guest | Approved UX policies as reported | Correct exploration/conversion boundaries |
| State restoration | Design/navigation evidence | Valid-state continuity |
| Style Battles | Prototype/design evidence | Pending exact approval reconciliation |
| Dream Outfit | Prototype/design evidence | Pending exact approval reconciliation |

Do not infer implementation completion from reports or prototypes, or absence from initial inventory as proof of missing functionality.

## 34. Unresolved differences

| ID | Requirement |
| --- | --- |
| DU01 | Exact approved screen and section inventory — D05 reconciliation |
| DU02 | Exact For You personalization controls — D05 reconciliation |
| DU03 | Exact production ranking methodology and weights — future implementation audit |
| DU04 | Approved trend sources, scope and freshness — D06/D08 |
| DU05 | Seven versus eight versus ten category entries — D05-R1.8 |
| DU06 | Sneakers versus Footwear visible naming — D05-R1.8 |
| DU07 | Bags, Watches and Jewelry placement — D05-R1.8 |
| DU08 | Exact category filter options — D05 reconciliation |
| DU09 | Exact multi-selection and combination semantics — D05/D06 |
| DU10 | Approved collection inventory and relationships — D05 reconciliation |
| DU11 | Exact Complete Looks component presentation — D05 reconciliation |
| DU12 | Approved search capabilities and result interactions — D05 reconciliation |
| DU13 | Exact reference detail actions — D05-R1.7 |
| DU14 | Exact barber guidance entry/destination — D05-R1.4/R1.7 |
| DU15 | Recreation source-to-destination contract — D05-R1.4/R1.7 |
| DU16 | Product/offer ownership and scope — D06 |
| DU17 | Exact Budget controls and QC-03 details — D05/D06 |
| DU18 | Style Battles approval/implementation — D05-R1.8 |
| DU19 | Dream Outfit approval/implementation — D05-R1.8 |
| DU20 | Guest save/account conversion — D07 |
| DU21 | Current branch, feature flags and implementation availability — future audit |
| DU22 | Exact persistence/API/cache/handoff schemas — D06 |
| DU23 | Numerical performance/availability/reliability targets — D08 |
| DU24 | Actual implementation and production readiness — future audit |

Inherited D03 original registry, historical decision-register conflicts and Wardrobe/Profile versus My Looks/Me naming discrepancy remain unresolved.

## 35–38. Coverage, combined architecture and approval

Eight families, 47 exact inherited identifiers and labels, 192 dimension mappings, 24 system relationships, nine S08 areas, 20 supplementary requirements, 24 communication contracts, 80 acceptance scenarios, 40 safeguards and 24 unresolved areas. Home (27) and Discover (47) share S01–S05/M2 and eligible decisions/outcomes, S06/S07/M3–M5 and supporting S01–S24. Home establishes relevance and objectives; Discover explores and understands; Stylist provides deeper decisions. 74/227 inherited functions defined (32.6% documentation coverage, not implementation). R1.1 documented with reconciliation gaps; R1.2 Home approved; R1.3 Discover founder-approved by current instruction; R1.4 AI Stylist next (58); R1.5 My Looks (44); R1.6 Me (51); R1.7 integration; R1.8 reconciliation. No further package started.

Detailed processing rules, supplementary IDs, communication contracts and acceptance scenarios are approved functional elaborations, not proof of historical approval or implementation. Interactive illustrations converted to structured textual examples; no UI changes. Acceptance IDs DA01–DA80 and failure IDs DF01–DF26 are local documentation identifiers only. Exact inherited labels copied from local inventory; current Windows repository not independently re-audited. Historical evidence is from supplied reports; unresolved differences remain. No source, repository, database, infrastructure or production changes.
