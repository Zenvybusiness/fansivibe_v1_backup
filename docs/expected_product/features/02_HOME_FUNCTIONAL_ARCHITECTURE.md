# D05-R1.2 — Complete Home Functional Architecture

FANSIVIBE — Expected Product Definition

**Status:** Founder-approved functional definition. Documentation only; implementation and exact historical UI approval verification remain outstanding. Primary system S15. Preserve D01–D04, D05-R1.1, all approved UI/UX and existing working functionality. No new screens, controls, navigation, infrastructure or production authorization.


## 1. Evidence and preservation boundaries

D01 establishes personalized starting point, Today’s Look, intentions, quick assistance and style progress. D02 establishes shared customer understanding, information authority and task-specific readiness. D03 establishes S13 workflow orchestration, S14 Stylist and S15 Home. D04 establishes conditional M2–M5 activation and quality. DEC-017/018 retain authority over the Today decision contract. UI-03 documents Home states, interactions and contextual handoffs but was marked for product-owner review. FRA-03C.4 provides screen/state evidence, not universal approval. UX/IA policies establish canonical ownership, contextual shortcuts, guest behavior and navigation continuity. D05-R1.1V-R3 verified the working inventory counts, not every approved control. Distinguish established requirements, existing evidence, newly approved functional elaborations and unresolved differences. Existing implementation is not presumed complete.


## 2. Purpose and architecture

Home answers: what is relevant today, what should I wear or consider, what objective am I pursuing, what assistance do I need, and how am I progressing? Avoid static random recommendations or generic promotion masquerading as personalization. S15 composes the experience using authoritative supporting systems, S13 orchestration and conditional M2 understanding, M3 knowledge, M4 decision and M5 validation. This is logical architecture, not a screen layout.


## 3. Inherited inventory

| Family | Functions |
| --- | --- |
| H01 Personalized Home | 5 |
| H02 Today’s Look | 6 |
| H03 Intentions | 6 |
| H04 Quick Assistance | 5 |
| H05 Style Progress | 5 |
| Total | 27 |


## 4. H01 — Personalized Home

Establish a relevant starting experience using current information, objectives, resources, decisions and eligible outcomes; do not repeatedly request known information.

| ID | Functionality | Processing | Output |
| --- | --- | --- | --- |
| H01.01 | Relevant customer context | Retrieve authorized current task-relevant information | Reliable Home context |
| H01.02 | New and returning customer presentation | Determine available information and eligible functionality | Appropriate starting experience |
| H01.03 | Current objective awareness | Retrieve valid intentions and ongoing objectives | Current objective context |
| H01.04 | Relevant information refresh | Identify changed, outdated or invalid information | Updated Home state |
| H01.05 | Contextual content selection | Select eligible content by relevance and readiness | Useful Home presentation |

S15 assembles context but does not own a new customer profile. Retrieve account/session S01, confirmed preferences S02, appearance S03, intentions S04, wardrobe S05, derived understanding M2, saved/selected looks S16, actions S17, progress S18 and outcomes S19. Consider guest/authenticated state, readiness, intentions, decisions, activities, freshness and permissions. A returning customer is not new merely because cache is unavailable. Distinguish current objectives from expired, completed or abandoned ones. Profile corrections, preference updates, wardrobe changes, actions, intentions and outcomes trigger relevant refresh; deleting a garment does not invalidate historical haircut evidence. Content relevance is not popularity or engagement probability.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | H01 Personalized Home |
| DIM02 Customer problem | Customer does not know what is relevant or where to begin |
| DIM03 Benefit | Relevant understandable starting experience |
| DIM04 Entry and interactions | Existing approved Home entry and refresh |
| DIM05 Functionality | H01.01–H01.05 |
| DIM06 New customer | Use available facts; no fabricated personalization |
| DIM07 Returning customer | Restore eligible context and continuity |
| DIM08 Readiness | Assess components independently |
| DIM09 Inputs | Account, profile, intentions, resources, progress, availability |
| DIM10 Ownership | S01–S05, S16–S19 and M2 retain authority |
| DIM11 Systems | S01–S05, S13, S15–S24 as applicable |
| DIM12 Subsystems | Context assembly, retrieval, relevance, refresh, synchronization, isolation |
| DIM13 Intelligence | M2 when understanding needed; M3–M5 only for relevant content tasks |
| DIM14 Processing | Retrieve, validate, assess relevance, compose, refresh |
| DIM15 Rules | No invented facts, stale authority or unauthorized information |
| DIM16 Validation | Customer scope, freshness, availability, consistency |
| DIM17 Outputs | Contextually appropriate Home presentation |
| DIM18 Persistence | Authoritative information stays with owners |
| DIM19 Communication | Receive authorized updates from other features |
| DIM20 Outcomes | Customer identifies relevant next assistance |
| DIM21 Learning | Eligible activity contributes evidence through S19/M2 |
| DIM22 Efficiency | Reuse valid context; refresh affected components |
| DIM23 Security and recovery | Isolate accounts; degrade independently |
| DIM24 Acceptance | Correct guest, new, returning and changed states |


## 5. H02 — Today’s Look

Support genuine relevant appearance decisions for the current situation; never random outfits masquerading as personalization. Preserve DEC-017/018.

| ID | Functionality | Processing | Output |
| --- | --- | --- | --- |
| H02.01 | Current appearance requirements | Identify objective, occasion and situational constraints | Today task context |
| H02.02 | Relevant customer preferences | Retrieve confirmed preferences and eligible derived understanding | Personalization context |
| H02.03 | Available resource consideration | Retrieve applicable owned resources or eligible references | Feasible resource set |
| H02.04 | Suitable look retrieval or generation | Retrieve or construct candidates and evaluate | Suitable candidate look |
| H02.05 | Recommendation validation | Validate mandatory requirements, feasibility and suitability | Validated result or bounded limitation |
| H02.06 | Relevant look continuation | Preserve eligible result context | Consistent continuation |

Execution: approved activation → S13 workflow/readiness → S02 preferences, S03 appearance, S04 intention, S05 resources → M2 objective and constraints → M3 eligible fashion knowledge and compatibility → M4 retrieve/generate, filter, evaluate and select → M5 verify evidence, feasibility, suitability, consistency and limitations → S15 result → S13/S14 continuation or S16/S17/S19 preservation/action. Reusing a validated applicable result need not repeat every module.

Required information: objective to extent necessary; occasion when suitability matters; confirmed/eligible preferences when available; appearance only where relevant; wardrobe for owned-only; environmental context only if approved and available; practical constraints whenever relevant; eligible grounded knowledge; prior result only if still valid. Never require universal profile completion.

Rules: enforce mandatory requirements before selection; do not violate hard exclusions; ordinary dislikes follow approved policy; owned-only uses actual available resources; temporary preference is task-scoped; missing information leads to clarification, limitation or approved fallback; no candidate means accurate limitation; draft knowledge is not authorized recommendation evidence; revalidate changed context; never assume wear or execution.

Scenarios: guest with no authenticated wardrobe or confirmed preferences receives eligible general guidance, not personalized owned-item claims. New registered customer with basic preferences but missing wardrobe/appearance is conditionally ready for bounded guidance and necessary clarification. Returning customer with confirmed minimal preference, office objective and available wardrobe may receive validated outfit. Owned-only formal request with no formal garments yields no feasible candidate and only constraint-respecting approved alternatives.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | H02 Today’s Look |
| DIM02 Customer problem | Uncertainty about suitable appearance today |
| DIM03 Benefit | Relevant feasible appearance decision |
| DIM04 Entry and interactions | Preserve approved Today controls and DEC-017/018 |
| DIM05 Functionality | H02.01–H02.06 |
| DIM06 New customer | General or limited personalized assistance |
| DIM07 Returning customer | Reuse relevant context and resources |
| DIM08 Readiness | Evaluate requirements for requested decision |
| DIM09 Inputs | Occasion, objective, preferences, appearance, resources, constraints |
| DIM10 Ownership | S02–S07, M2 and applicable decision owners |
| DIM11 Systems | S02–S07, S09–S24 as applicable |
| DIM12 Subsystems | Readiness, context, retrieval, generation, constraints, evaluation, validation, continuity |
| DIM13 Intelligence | M2–M5 for new personalized decisions |
| DIM14 Processing | Establish objective, retrieve context, evaluate, validate, communicate |
| DIM15 Rules | Mandatory constraints, knowledge eligibility, resource truth |
| DIM16 Validation | Independent M5 checks and domain validation |
| DIM17 Outputs | Validated look, explanation or bounded limitation |
| DIM18 Persistence | Decision and saved-result ownership with appropriate systems |
| DIM19 Communication | Eligible handoff to Stylist, Discover or My Looks |
| DIM20 Outcomes | Useful decision support |
| DIM21 Learning | Eligible feedback and actual outcomes only |
| DIM22 Efficiency | Reuse valid results; eliminate infeasible candidates early |
| DIM23 Security and recovery | Protect context; avoid false recommendations during failure |
| DIM24 Acceptance | Grounded feasible result or accurate limitation |


## 6. H03 — Intentions

Understand what the customer is currently trying to achieve; align advice with objective.

| ID | Functionality | Processing | Output |
| --- | --- | --- | --- |
| H03.01 | Establish customer intention | Capture or confirm objective | Identified intention |
| H03.02 | Identify occasion or objective | Interpret purpose and situation | Structured objective context |
| H03.03 | Capture relevant requirements | Acquire task-specific constraints and preferences | Relevant requirements |
| H03.04 | Continue existing intention | Retrieve eligible intention and associated work | Restored continuity |
| H03.05 | Update changed circumstances | Validate changes and identify affected decisions | Updated context |
| H03.06 | Maintain intention lifecycle | Manage validity, completion, cancellation and expiration | Accurate intention state |

Persistent preference (minimal outfits) belongs to S02; current interview objective and temporary formal preference belong to S04/task context; derived understated style understanding belongs to M2; reported comfort outcome belongs to S19. Temporary requirements do not replace permanent preferences. Logical lifecycle: established → active → assistance in progress → completed; suspended or updated may return to active; cancellation and expiration are separate exits. Exact persisted states/transitions reserved for D06/D07. Intention completion does not prove real-world success.

Existing UI-03/navigation evidence includes Today/event context to Builder. Preserve objective, requirements, occasion and constraints in the appropriate workflow; avoid repeated acquisition, reassess changed event context and maintain intention/decision relationships. Exact event types, options and UI paths remain unresolved.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | H03 Intentions |
| DIM02 Customer problem | Unclear or changing appearance objectives |
| DIM03 Benefit | Assistance aligned with actual goals |
| DIM04 Entry and interactions | Preserve approved intention interactions |
| DIM05 Functionality | H03.01–H03.06 |
| DIM06 New customer | Acquire objective without unnecessary profiling |
| DIM07 Returning customer | Retrieve eligible current or previous intentions |
| DIM08 Readiness | Objective sufficiently understood for assistance |
| DIM09 Inputs | Objective, occasion, timing, constraints |
| DIM10 Ownership | S04 intention; S02 persistent preferences |
| DIM11 Systems | S02, S04, S13–S17, S20–S24 and applicable intelligence |
| DIM12 Subsystems | Acquisition, interpretation, lifecycle, restoration, handoff |
| DIM13 Intelligence | M2 interpretation; M3–M5 when solving intention |
| DIM14 Processing | Capture, validate, classify, maintain, transfer |
| DIM15 Rules | Separate temporary requirements from permanent preferences |
| DIM16 Validation | Scope, validity, contradictions, current state |
| DIM17 Outputs | Reliable intention context |
| DIM18 Persistence | S04 with S20 |
| DIM19 Communication | Authorized objective transfer |
| DIM20 Outcomes | Assistance aligned with objective |
| DIM21 Learning | Intentions inform context, not automatically permanent preferences |
| DIM22 Efficiency | Reuse valid intention context |
| DIM23 Security and recovery | Protect sensitive context; restore only eligible intentions |
| DIM24 Acceptance | Correct acquisition, update, continuation and lifecycle |


## 7. H04 — Quick Assistance

Reach appropriate functionality without unnecessary navigation or repeated acquisition. Destination owns functionality; Home must not duplicate outfit analysis.

| ID | Functionality | Processing | Output |
| --- | --- | --- | --- |
| H04.01 | Identify requested assistance | Recognize approved selected capability or request | Assistance objective |
| H04.02 | Route to approved functionality | Resolve canonical eligible destination | Correct feature activation |
| H04.03 | Transfer relevant customer context | Assemble permitted objective and resource context | Valid handoff context |
| H04.04 | Activate appropriate workflow | Delegate to S13 and destination | Initialized workflow |
| H04.05 | Continue eligible assistance | Restore relevant unfinished work | Consistent continuation |

Logical destinations: Discover exploration, AI Stylist decision assistance, My Looks resources/continuation, Me personal information. Only approved shortcuts and paths may be exposed. Handoff may carry customer scope, source feature, objective, intention reference, selected resource, constraints, information version, workflow reference and return context. Not every field is necessary; exact schemas in D06. Known Build Outfit shortcut should use deterministic routing, not an AI call merely to identify the selected tool.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | H04 Quick Assistance |
| DIM02 Customer problem | Difficulty reaching relevant assistance |
| DIM03 Benefit | Efficient activation |
| DIM04 Entry and interactions | Preserve approved shortcuts and paths |
| DIM05 Functionality | H04.01–H04.05 |
| DIM06 New customer | Activate eligible assistance with limited context |
| DIM07 Returning customer | Reuse valid information and unfinished work |
| DIM08 Readiness | Destination-specific requirements |
| DIM09 Inputs | Selected action, objective, context |
| DIM10 Ownership | S13 workflow; destination functionality |
| DIM11 Systems | S13–S15, S20–S24 and destination systems |
| DIM12 Subsystems | Routing, readiness, context transfer, conditional execution, recovery |
| DIM13 Intelligence | Conditional; no unnecessary AI |
| DIM14 Processing | Identify, authorize, resolve, transfer, activate |
| DIM15 Rules | Canonical destination and approved navigation |
| DIM16 Validation | Destination eligibility and context integrity |
| DIM17 Outputs | Correctly activated workflow |
| DIM18 Persistence | Eligible workflow state where required |
| DIM19 Communication | Source-to-destination handoff |
| DIM20 Outcomes | Customer reaches useful assistance |
| DIM21 Learning | Shortcut activity is interaction evidence, not confirmed preference |
| DIM22 Efficiency | Deterministic routing and minimal context transfer |
| DIM23 Security and recovery | Reject invalid, unauthorized or unavailable destinations |
| DIM24 Acceptance | Correct routing, context and recoverable interruption |


## 8. H05 — Style Progress

Present meaningful appearance development; S18 owns authoritative progress and calculations. Home and Me must not independently calculate conflicting values.

| ID | Functionality | Processing | Output |
| --- | --- | --- | --- |
| H05.01 | Retrieve authoritative progress | Retrieve eligible S18 representation | Current progress |
| H05.02 | Present relevant milestones | Select meaningful milestones for Home | Relevant milestone summary |
| H05.03 | Reflect eligible customer actions | Retrieve validated action evidence | Accurate action progress |
| H05.04 | Present meaningful outcome information | Use eligible outcome and satisfaction evidence | Supported outcome summary |
| H05.05 | Maintain consistency with Me | Reuse authoritative progress and versions | Consistent presentation |

S16 decisions, S17 actual actions, S19 outcomes and S04 objectives feed S18; Home and Me consume the same authoritative representation. Viewing is exposure; saving is preserved interest; selection is a decision; completed haircut is reported or eligible execution evidence; satisfaction is outcome evidence; maintenance is ongoing action; correcting preference improves understanding; repeated app opening is engagement, not improvement. Saving twenty outfits is not necessarily more improvement than wearing one suitable outfit and reporting a positive outcome. Example: explore hairstyle → select → report haircut completion → report satisfaction → maintain hairstyle. Present only supported milestones under approved UI. No new numerical score, attractiveness rating or gamification formula.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | H05 Style Progress |
| DIM02 Customer problem | Difficulty understanding meaningful development |
| DIM03 Benefit | Reliable visibility of progress |
| DIM04 Entry and interactions | Existing approved Home progress presentation |
| DIM05 Functionality | H05.01–H05.05 |
| DIM06 New customer | Honest initial state without invented achievements |
| DIM07 Returning customer | Retrieve eligible current progress |
| DIM08 Readiness | Applicable evidence for claimed progress |
| DIM09 Inputs | Objectives, decisions, actions, outcomes |
| DIM10 Ownership | S18 progress; S17 actions; S19 outcomes |
| DIM11 Systems | S04, S15–S20, S22–S24 and applicable M2/M5 |
| DIM12 Subsystems | Retrieval, milestones, evidence, calculation, synchronization |
| DIM13 Intelligence | Conditional M2/M5; no unnecessary decision generation |
| DIM14 Processing | Retrieve, validate, select, present |
| DIM15 Rules | Engagement is not appearance improvement |
| DIM16 Validation | Evidence eligibility, consistency, freshness |
| DIM17 Outputs | Supported progress summary |
| DIM18 Persistence | S18 and evidence owners |
| DIM19 Communication | Consistency Home, Me and outcome features |
| DIM20 Outcomes | Customer understands supported progress |
| DIM21 Learning | Eligible outcomes inform customer understanding |
| DIM22 Efficiency | Retrieve valid summaries without recalculation |
| DIM23 Security and recovery | Protect progress; handle missing evidence honestly |
| DIM24 Acceptance | Consistent evidence-based progress |


## 9. Supplementary requirements

| ID | Requirement | Relationship |
| --- | --- | --- |
| HX01 | Preserve existing Today decision contract | H02 |
| HX02 | Preserve event-related assistance context | H03, H04 |
| HX03 | Preserve eligible unfinished work | H01, H03, H04 |
| HX04 | Support applicable guest exploration and conversion boundaries | H01, H04 |
| HX05 | Preserve approved back-navigation and return context | H04 |
| HX06 | Handle loading, empty, unavailable and error states | H01–H05 |
| HX07 | Restore only genuinely available work | H01, H03, H04 |
| HX08 | Maintain canonical feature ownership | H02, H04, H05 |
| HX09 | Preserve approved Home information hierarchy | H01–H05 |
| HX10 | Maintain existing valid in-memory state where applicable | H01–H05 |
| HX11 | Avoid misleading progress and score presentation | H05 |
| HX12 | Respect current tab naming and placement until reconciliation | H04, H05 |

Supplementary requirements are not new customer-facing features. Consult UI-03 during implementation comparison.


## 10–11. All 24 system relationships and subsystem activation

| System | Name | Relationship | Activation | Subsystem responsibilities | Features |
| --- | --- | --- | --- | --- | --- |
| S01 | Identity & Account | Customer scope and session | Protected operations | Identity, authentication, session, ownership, isolation | H01–H05 |
| S02 | Customer Profile | Confirmed preferences and information | Contextual | Profile, preferences, lifestyle, constraints, corrections, metadata | H01–H03 |
| S03 | Appearance | Relevant appearance information | Task-dependent | Attributes, observations, corrections | H01,H02 |
| S04 | Intention & Context | Current objective and situation | Contextual | Intention, occasion, situational constraints, lifecycle, restoration, handoff | H01–H04 |
| S05 | Wardrobe | Actual available resources | Outfit-dependent | Item attributes, availability, retrieval, relationships, consistency | H01,H02 |
| S06 | Fashion Knowledge | Eligible knowledge | Decision-dependent | Retrieval, context, evidence, validation, eligibility | H02 |
| S07 | Visual Catalogue | Eligible references | Content-dependent | Identity, metadata, quality, rights, retrieval | H01,H02 |
| S08 | Discovery | Exploration continuation | Handoff-dependent | Personalized exploration, retrieval, handoff | H01,H04 |
| S09 | Customer Understanding M2 | Customer interpretation | Conditional | Context retrieval, preferences, situational understanding, readiness, reliability, learning | H01–H05 conditional |
| S10 | Fashion Intelligence M3 | Applicable knowledge | Conditional | Retrieval, applicability, compatibility, context, grounding | H02 |
| S11 | Decision Engine M4 | Candidate evaluation and selection | Decision-dependent | Formulation, retrieval, generation, constraints, suitability, ranking, explanation | H02 |
| S12 | Quality & Improvement M5 | Quality gates and improvement | Task-dependent | Input/knowledge quality, recommendation validation, consistency, uncertainty, outcomes | H01–H05 conditional |
| S13 | Workflow Orchestration | Readiness, routing, execution | Workflow-dependent | Routing, requirements, readiness, context, coordination, state, recovery, completion | H01–H04 |
| S14 | AI Stylist | Assistance continuation | Handoff-dependent | Interpretation, guidance, delegation, response, continuity | H02,H04 |
| S15 | Home Experience | Contextual composition | Primary | Home context, Today, intentions, quick routing, personalization, progress, refresh | H01–H05 |
| S16 | Looks Management | Saved/selected relationships | Contextual | Saved inspiration, selection, relationships, retrieval, consistency | H01,H02,H04 |
| S17 | Action & Maintenance | Ongoing/completed actions | Contextual | Planning, execution, completion, lifecycle | H01,H02,H05 |
| S18 | Style Progress | Authoritative progress | Progress-dependent | Goals, progress, journey, calculation, synchronization | H01,H05 |
| S19 | Feedback & Outcomes | Eligible evidence | Outcome-dependent | Feedback, execution outcomes, satisfaction, history, intelligence integration | H01,H02,H05 |
| S20 | Data & Persistence | Reliable access and integrity | As required | Retrieval, integrity, relationships, versioning, retention | H01–H05 |
| S21 | Integration & Providers | External capabilities | Conditional | Communication, APIs, provider integration, recovery | Conditional |
| S22 | Application Runtime | Initialization, state, sync | Runtime | Initialization, navigation, state, synchronization, session, cache, recovery | H01–H05 |
| S23 | Security & Privacy | Protection and authorization | Throughout | Authorization, isolation, sensitive protection, consent, retention, audit | H01–H05 |
| S24 | Operations & Reliability | Visibility and recovery | Throughout | Monitoring, observability, performance, reliability, recovery, release governance | H01–H05 |

Not all systems execute on every Home open. Exact original subsystem IDs remain subject to D03 registry reconciliation. S15 seven responsibility areas: context H01; Today H02; intentions H03; quick routing H04; personalization H01/H02; progress H05; refresh and consistency H01–H05.


## 12. Intelligence activation

| Operation | M2 | M3 | M4 | M5 |
| --- | --- | --- | --- | --- |
| Open Home | Conditional | — | — | — |
| Retrieve valid progress | — | — | — | — |
| New personalized Today | Required | Required | Required | Required |
| Reuse valid Today | Conditional | — | — | Conditional |
| Interpret new intention | Required | — | — | Conditional |
| Known shortcut | — | — | — | — |
| Contextual assistance | Conditional | Conditional | Conditional | Conditional |
| Interpret eligible feedback | Required | — | — | Required |
| Refresh changed wardrobe context | Conditional | — | Conditional | Conditional |

Activation expectations, not verified implementation.


## 13. Customer readiness

Ready: required information and capabilities available. Conditionally ready: useful bounded assistance possible. Fallback available: requested operation unavailable but approved alternative exists. Not ready: necessary information, authorization or capability missing. Assess per task, not universal profile percentage. Example: confirmed preferences available but no wardrobe, current occasion established, no progress evidence: personalized context available; general assistance potentially available; owned-only Today needs resources; intention context available; shortcuts destination-specific; progress initial/empty. If wardrobe and occasion available, owned-only may be task-ready subject to authorization, quality and constraints.


## 14. Customer model

Scopes: persistent confirmed preferences; situational upcoming interview; session/task current outfit request; historical wear or haircut. Reliability: confirmed use where relevant/current; inferred only permitted scope and reliability; uncertain not established fact; missing ask only if necessary; outdated refresh or limit; conflicting resolve through authority or clarify. Never convert inferred to confirmed silently.


## 15. Data ownership

| Owner | Data | Home permission |
| --- | --- | --- |
| S01 | Account identity | Authorized consumption |
| S02 | Confirmed profile | Relevant consumption |
| S03 | Appearance observations | Relevant consumption |
| S04 | Current intention | Acquire/update through owner |
| S05 | Owned garments | Relevant retrieval |
| S06 | Fashion knowledge | Eligible retrieval |
| S07 | Visual references | Eligible retrieval |
| S08 | Exploration state | Authorized continuity |
| S09 | Derived understanding | Task-relevant consumption |
| S10 | Applied knowledge | Decision-dependent consumption |
| S11 | Recommendation result | Validated result consumption |
| S12 | Quality result | Respect delivery consequence |
| S13 | Workflow state | Activate/continue |
| S14 | Stylist conversation | Authorized handoff |
| S15 | Home composition | Experience-specific ownership |
| S16 | Saved/selected looks | Authorized retrieval/delegation |
| S17 | Action state | Authorized retrieval |
| S18 | Progress | Authoritative summary retrieval |
| S19 | Outcome evidence | Relevant consumption |
| S20 | Technical persistence | Approved data access |
| S21 | Integration state | Capability-dependent |
| S22 | Runtime state | Approved runtime behavior |
| S23 | Privacy/access rules | Mandatory enforcement |
| S24 | Operational telemetry | Approved operational use |

Exact schemas, database structures and API contracts reserved for D06.


## 16. Cross-tab communication

| Direction | Relationship |
| --- | --- |
| Home → Discover | Relevant exploration context where approved |
| Discover → Home | Eligible saved or relevant exploration information |
| Home → AI Stylist | Current objective and task context |
| AI Stylist → Home | Eligible decision/workflow continuity |
| Home → My Looks | Continue saved, selected or actionable decisions |
| My Looks → Home | Actual resources, decisions and eligible actions |
| Home → Me | Information management through approved interactions |
| Me → Home | Authoritative profile, preference and progress changes |

Logical information relationships, not eight new direct navigation paths. Example: navy shirt removed from wardrobe; S05 updates availability, affected outfit relationships identified, S15 detects invalid feasibility, S13 activates revalidation/regeneration, M4 evaluates alternatives if required, M5 validates, Home presents updated result or limitation. Historical wear remains separate.


## 17. Logical communication contracts

| ID | Source → Destination | Purpose |
| --- | --- | --- |
| HC01 | S01 → S15 | Authorized customer scope |
| HC02 | S02 → S15/M2 | Current confirmed preferences |
| HC03 | S03 → M2/S15 | Relevant appearance information |
| HC04 | S04 → S15/S13 | Current intention context |
| HC05 | S05 → S13/M4 | Actual wardrobe resources |
| HC06 | S06/M3 → M4 | Eligible applied knowledge |
| HC07 | S15 → S13 | Home workflow activation |
| HC08 | M2 → S13/M4 | Relevant customer understanding |
| HC09 | M4 → M5 | Candidate and supporting evidence |
| HC10 | M5 → S13/S15 | Quality consequence and validated result eligibility |
| HC11 | S13 → S15 | Workflow result or limitation |
| HC12 | S15/S13 → S14 | Approved assistance handoff |
| HC13 | S16 → S15 | Relevant saved/selected look information |
| HC14 | S17 → S15 | Eligible action continuity |
| HC15 | S19 → S18 | Eligible outcome evidence |
| HC16 | S18 → S15 | Authoritative progress |
| HC17 | S22 ↔ S15 | Runtime state and refresh |
| HC18 | S23 → S15/S13 | Access and privacy requirements |
| HC19 | S24 ↔ S15 | Approved reliability and recovery information |
| HC20 | Authoritative owners → S15 | Relevant corrections and invalidation |

Logical contracts do not finalize REST endpoints, event brokers, database tables or physical infrastructure.


## 18. Combined execution stages

| ID | Stage | Responsibility |
| --- | --- | --- |
| CE01 | Activation | Open Home or activate existing capability |
| CE02 | Objective | Establish customer goal |
| CE03 | Requirements | Determine information and constraints |
| CE04 | Readiness | Assess possibility |
| CE05 | Resources | Retrieve context/resources |
| CE06 | Knowledge | Retrieve applicable knowledge where needed |
| CE07 | Execution | Compose, route or decide |
| CE08 | Validation | Validate data, decision quality and limitations |
| CE09 | Communication | Present appropriate result |
| CE10 | Persistence | Preserve eligible decisions/workflow relationships |
| CE11 | Action and outcome | Connect actual activity |
| CE12 | Learning | Eligible evidence for controlled improvement |

Stages conditional; progress retrieval does not require outfit generation.


## 19. New-customer scenario

Hypothetical Arjun wants everyday appearance improvement without detailed profile or wardrobe. S01/S22 establish context; H01 presents eligible assistance without invented attributes. H03 captures objective in S04. H04 activates approved Stylist/Discover capability with context. S02 and applicable owners acquire information; M2 interprets without unsupported claims. Applicable M2–M5 produce suitable recommendation according to readiness. S16 saves/selects result. On return H01 presents eligible continuity and H05 supported progress. Useful assistance is progressive, not dependent on knowing everything.


## 20. Returning-customer scenario

Arjun has confirmed minimal preference, interview objective, owned-only constraint and prior comfort feedback. Illustrative wardrobe: navy shirt, white T-shirt, beige chinos, black jeans, brown loafers, white sneakers. Potential candidate navy shirt/beige chinos/brown loafers, subject to interview dress requirements, eligible knowledge and M5. S01/S22/S23 restore scope; S02/M2 preferences; S04 intention; S05 resources; S13 requirements; S06/M3 knowledge; M4 candidates; M4/M5 mandatory constraints; M5 validation; S15 presentation; S16 selection; S17/S19 actual reported wear; S18 progress; H05 summary. If formal suit required and absent, do not claim candidate satisfies requirement.


## 21. Learning and improvement

Individual learning: interaction/outcome → S19 eligible evidence → M5 evidence quality → M2 understanding → authoritative correction where permitted → future Home relevance. Decision improvement: investigate unsuitable Today results through M5 and controlled procedures; one negative outcome must not rewrite global rules or production ranking. Knowledge improvement: genuine gaps enter governed S06 process; review, evidence and usage authorization required before eligibility. Draft knowledge does not become customer-facing because recommendation needs it.


## 22. Efficiency

| Operation | Expected behavior |
| --- | --- |
| Open Home | Retrieve required valid context |
| Progress | Reuse authoritative summary |
| Unchanged Today | Reuse only if valid |
| Preference update | Invalidate affected context |
| Remove wardrobe item | Reassess affected recommendations |
| Known shortcut | Deterministic routing |
| Resume | Restore eligible state |
| New recommendation | Required intelligence |
| Provider unavailable | Preserve independent capabilities |
| Sign out | Invalidate protected context |

Illustrative candidate filtering: 12 tops × 8 bottoms × 6 shoes = 576 combinations. At hypothetical independent 50% eligibility per category, floor counts 6 × 4 × 3 = 72, 87.5% fewer. General formula product of category counts; filtered product of floored eligible counts. Not measured performance or actual compatibility model. Never bypass constraints, knowledge eligibility, isolation or M5. Numerical targets reserved for D08.


## 23. Security and privacy

| Area | Protection |
| --- | --- |
| Identity | Correct account scope |
| Guest | No unauthorized authenticated information for guests |
| Profile | Only relevant permitted profile information |
| Appearance photographs | Protect sensitive appearance media and derived information |
| Wardrobe | Prevent cross-account wardrobe access |
| Intentions | Protect personal intentions |
| Recommendations | Prevent other customers’ recommendations appearing |
| Progress | Protect progress and outcome history |
| Provider communication | Only approved necessary provider transfers |
| Local state | Invalidate protected local state on account changes |
| Logging | Avoid unnecessary sensitive logging |
| Deletion | Respect authoritative deletion and retention |

Account switch example: A requests Today, signs out, B signs in before result arrives. Late A result must not appear for B. S01/S13/S22/S23 maintain scope throughout.


## 24. Failure handling and recovery

| Failure | Behavior |
| --- | --- |
| Missing profile | Eligible limited assistance |
| Missing wardrobe | No owned-item claims |
| Outdated wardrobe | Refresh or limit affected decisions |
| Missing intention | Establish objective when necessary |
| Conflicting preferences | Resolve scope or clarify |
| No suitable candidate | Accurate limitation |
| Knowledge unavailable | Do not fabricate evidence |
| AI provider unavailable | Preserve independent functionality |
| Progress retrieval failure | Do not invent progress |
| Saved-look retrieval failure | Preserve unaffected components |
| Network interruption | Maintain eligible state and recover |
| Lost save response | Reconcile outcome before retry |
| Stale recommendation | Revalidate affected decision |
| Unauthorized access | Deny safely |
| Account switch | Prevent leakage |
| Application restart | Restore only eligible current work |
| Invalid handoff | Do not route corrupted/unauthorized context |
| Quality validation failure | Block or limit result |

Provider outage example: personalized context, existing intentions, deterministic shortcuts and authoritative progress potentially remain available; new AI-dependent Today limited/unavailable. Actual availability depends on independent dependencies; no fabricated fallback or bypassed validation.


## 25. Production reliability

| Area | Requirement |
| --- | --- |
| Monitoring | Detect loading/execution failures |
| Observability | Trace workflows without sensitive data |
| Analytics | Distinguish usage, decisions, actions, outcomes |
| Performance | Avoid unnecessary blocking/repetition |
| Scalability | Support expected demand |
| Cost efficiency | Minimize unnecessary AI/provider calls |
| Configuration | Approved environment behavior |
| Deployment | Prevent incompatible Home/backend releases |
| Recovery | Restore valid state and relationships |
| Incident handling | Identify affected capabilities and recover safely |
| Platform | Verify approved Android/iOS behavior |
| Release governance | Evidence before production authorization |

Inherit D03-R1.7. FD-P04D-01 historical backup policy remains separate operational evidence; no infrastructure authorization or policy change.


## 26. Acceptance scenarios — not executed

### H01

- [ ] HA01 — Guest receives eligible content without fabricated personalization.

- [ ] HA02 — New customer receives appropriate initial experience.

- [ ] HA03 — Returning customer retrieves relevant established context.

- [ ] HA04 — Confirmed profile corrections affect relevant Home information.

- [ ] HA05 — Current intention distinguished from expired intention.

- [ ] HA06 — Outdated context refreshed or limited.

- [ ] HA07 — Unavailable information does not become invented facts.

- [ ] HA08 — Home retrieves from authoritative owners.

- [ ] HA09 — Independent components remain usable during unrelated failures.

- [ ] HA10 — Account scope maintained during composition.

### H02

- [ ] HA11 — Current objective correctly established.

- [ ] HA12 — Relevant occasion requirements applied.

- [ ] HA13 — Confirmed preferences influence appropriate decision.

- [ ] HA14 — Ordinary dislikes and hard exclusions distinct.

- [ ] HA15 — Owned-only uses actual available resources.

- [ ] HA16 — Unavailable wardrobe items not recommended as available.

- [ ] HA17 — Mandatory constraints enforced before selection.

- [ ] HA18 — Eligible knowledge supports decision.

- [ ] HA19 — Draft/unauthorized knowledge not used as eligible evidence.

- [ ] HA20 — M5 blocks invalid recommendations.

- [ ] HA21 — No feasible candidate produces accurate limitation.

- [ ] HA22 — Previous results reused only when applicable.

- [ ] HA23 — Wardrobe changes invalidate affected recommendations.

- [ ] HA24 — Explanation consistent with decision evidence.

### H03

- [ ] HA25 — Establish eligible intention through approved interaction.

- [ ] HA26 — Occasion and objective correctly associated.

- [ ] HA27 — Temporary requirements do not overwrite persistent preferences.

- [ ] HA28 — Continue existing valid intention.

- [ ] HA29 — Changed circumstances update affected context.

- [ ] HA30 — Completed/expired intentions not presented as active.

- [ ] HA31 — Interrupted intention recovered where eligible.

- [ ] HA32 — Intention completion not proof of real-world success.

### H04

- [ ] HA33 — Approved shortcut activates canonical feature.

- [ ] HA34 — Known destination needs no unnecessary AI routing.

- [ ] HA35 — Objective context survives handoff.

- [ ] HA36 — Selected resource survives handoff.

- [ ] HA37 — Destination readiness correctly assessed.

- [ ] HA38 — Unauthorized/unavailable destination handled safely.

- [ ] HA39 — Approved back-navigation preserves eligible context.

- [ ] HA40 — Only genuinely available unfinished work resumed.

### H05

- [ ] HA41 — Retrieve authoritative S18 progress.

- [ ] HA42 — Home and Me consistent underlying progress.

- [ ] HA43 — No fabricated new-customer achievements.

- [ ] HA44 — Saving not counted as wear.

- [ ] HA45 — Selection not counted as execution.

- [ ] HA46 — Actual actions contribute only eligible evidence.

- [ ] HA47 — Satisfaction distinct from universal correctness.

- [ ] HA48 — Unavailable progress handled honestly.

### Combined

- [ ] HA49 — Profile changes propagate to affected Home functionality.

- [ ] HA50 — Wardrobe changes propagate to affected Today decisions.

- [ ] HA51 — Cross-tab handoffs preserve customer scope.

- [ ] HA52 — Late signed-out account results rejected.

- [ ] HA53 — Network interruption preserves eligible workflow continuity.

- [ ] HA54 — Lost operation responses do not create duplicate records.

- [ ] HA55 — Provider outage does not unnecessarily disable independent capabilities.

- [ ] HA56 — Sensitive information protected in provider communication and logs.

- [ ] HA57 — Restart restores only valid state.

- [ ] HA58 — Performance regressions detected.

- [ ] HA59 — Approved Android and iOS Home behavior verified.

- [ ] HA60 — Release authorization requires functional and production evidence.


## 27. Functional safeguards

| ID | Safeguard |
| --- | --- |
| HR01 | Preserve all approved Home UI/UX |
| HR02 | Home is not independent customer model |
| HR03 | Home is not independent decision engine |
| HR04 | Home is not independent progress calculation engine |
| HR05 | Respect authoritative ownership |
| HR06 | Distinguish confirmed and inferred information |
| HR07 | Use only relevant context |
| HR08 | Assess readiness per functionality |
| HR09 | Do not invent personal attributes |
| HR10 | Do not invent owned resources |
| HR11 | Preserve persistent/temporary preference distinction |
| HR12 | Enforce mandatory constraints |
| HR13 | Preserve approved hard exclusions |
| HR14 | Use only eligible fashion knowledge |
| HR15 | Respect independent quality validation |
| HR16 | Communicate uncertainty accurately |
| HR17 | Do not force recommendation without suitable candidate |
| HR18 | Preserve Today decision contract |
| HR19 | Preserve canonical ownership |
| HR20 | No unapproved navigation |
| HR21 | Transfer only relevant authorized context |
| HR22 | Resume only genuinely available work |
| HR23 | Separate recommendation, selection, execution, outcome |
| HR24 | Engagement is not appearance improvement |
| HR25 | Home and Me progress consistency |
| HR26 | Avoid unnecessary intelligence execution |
| HR27 | Reuse only valid authorized information |
| HR28 | Recover independent functionality where possible |
| HR29 | Maintain customer isolation throughout |
| HR30 | Protect sensitive information and privacy |
| HR31 | Evidence before claiming implementation completion |
| HR32 | Specification approval is not production release authorization |


## 28. Existing versus expected functionality

| Area | Existing evidence | Expected complete requirement |
| --- | --- | --- |
| Personalized Home | Broad approved scope and UI-03 | Reliable context-driven presentation |
| Today | Existing contract and documented functionality | Grounded feasible validated decisions |
| Intentions | Broad scope and event context | Accurate lifecycle and continuity |
| Quick Assistance | Contextual shortcuts and navigation evidence | Canonical routing and context transfer |
| Progress | Approved capability | Authoritative evidence-based consistency |
| Guest | Approved UX policies | Eligibility and conversion boundaries |
| Restoration | Design-policy evidence | Only valid available work |
| Loading/failure | Screen/state evidence | Independent recovery and truthful limitations |

Implementation completion not established. Future source, integration and end-to-end audit required.


## 29. Unresolved differences

| ID | Unresolved area | Resolution stage |
| --- | --- | --- |
| HU01 | Exact approved Home section inventory | D05 reconciliation |
| HU02 | Exact Today controls and option values | D05 reconciliation |
| HU03 | DEC-017/018 contract-to-implementation comparison | Future implementation audit |
| HU04 | Approved intention types and event options | D05/D07 |
| HU05 | Exact Quick Assistance destinations | D05-R1.7 |
| HU06 | Approved guest interactions and conversion boundaries | D07 |
| HU07 | Home and Me progress presentation details | D05-R1.6 |
| HU08 | Exact progress calculation and milestone rules | D05/D07 |
| HU09 | Wardrobe/Profile versus My Looks/Me naming | D05-R1.8 |
| HU10 | Exact data and handoff schemas | D06 |
| HU11 | Concurrent changes and invalidation mechanism | D06 |
| HU12 | Environmental context and provider scope | D06/D08 |
| HU13 | Original D03 registry equivalence | Architecture reconciliation |
| HU14 | Numerical performance and availability thresholds | D08 |
| HU15 | Historical decision-register conflicts | Separate authorized documentation reconciliation |
| HU16 | Actual Home implementation and production readiness | Future implementation audit |

None authorizes UI changes or weaker requirements. DEC-054 and FD-P04D-01 are distinct historical decisions; no conflict repair authorized here.


## 30. Coverage and approval

5 families, 27 inherited functions, 120 dimension mappings, 24 system relationships, 7 S15 responsibility areas, 12 supplementary requirements, 20 logical contracts, 60 acceptance scenarios, 32 safeguards, 16 unresolved areas. Founder approved D05-R1.2 functional definition; exact historical UI approval and implementation acceptance remain pending. Interactive examples converted to static structured text. Acceptance IDs HA01–HA60 are documentation-local labels. No repository or application changes.


## 31–32. D05 continuation and document placement

R1.1 working inventory documented; R1.2 Home approved; R1.3 Discover next; R1.4 AI Stylist, R1.5 My Looks, R1.6 Me, R1.7 cross-feature integration and R1.8 final reconciliation pending. Proposed repository path: docs/expected_product/features/02_HOME_FUNCTIONAL_ARCHITECTURE.md. Do not begin implementation or infer exact screen approval from this document.
