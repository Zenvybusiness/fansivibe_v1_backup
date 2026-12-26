# D05-R1.8 — Complete Feature Architecture and Final D05 Consolidation

Founder approved. Documentation only. No implementation, repository changes, UI redesign, migration, provider activation or release authorization. D01–D04 and D05-R1.1–R1.7 remain authoritative within their respective scopes. This consolidation does not supersede detailed requirements. V = directly verified documentation; A = approved requirement; E = historical implementation evidence; F = approved functional elaboration; U = unresolved. Approval is not implementation evidence.

## 1. Source hierarchy and verification

D01 defines expected product and seven customer jobs; D02 customer information and lifecycle; D03 system ownership; D04 intelligence semantics; D05 feature behavior and integration. D06 data and communication, D07 journeys and D08 production acceptance remain pending.

| Source | SHA-256 |
|---|---|
| [01_FEATURE_INVENTORY.md](01_FEATURE_INVENTORY.md) | `57275c545536dd41fe095ba87f38b443a7511facdbfa139e97df0476c5e40569` |
| [02_HOME_FUNCTIONAL_ARCHITECTURE.md](02_HOME_FUNCTIONAL_ARCHITECTURE.md) | `2b26696a14721b7a13a6226707c5b9cf075fa1f9f6efa343f696fe39c8bd89b9` |
| [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md) | `4dd39636d3259f1afa1bc6071fb9d39a28999e23950634ec83b0a8e8755d434b` |
| [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md) | `0e24573dd9e7db9c73f75fcb94923f668b17924dfb0e3a106c9f4cc66025042d` |
| [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md) | `b41ef980471bd2b9f5db2ab925f2e482f7dd01f4ae9604324ff7050a8855a94e` |
| [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md) | `a3e19ec0c2369d0cf1d43f5c5216abe858e2046c7a0b01c13446d4fc45da463c` |
| [07_CROSS_FEATURE_INTEGRATION.md](07_CROSS_FEATURE_INTEGRATION.md) | `1d1adbfe5fa66f99ac58be192120da2c7f4dbfdecb7c2c7776e18228ec3ed91d` |

All 227 exact inventory pairs match the integration register. Dimension row counts: Home 120, Discover 192, AI Stylist 192, My Looks 144, Me 192; total 840. Each dimension identifier appears once per family in aggregate. Five experiences, 35 families, 18 CF capabilities, 24 systems, four intelligence modules, 41 intelligence responsibilities, seven jobs, ten tab pairs, 48 integration contracts, 12 workflows. The 204 subsystem responsibility working registry is reconstructed; exact historical identifiers and completeness are not certified.

## 2. Naming, overlap and design reconciliation

Home remains Home; Discover also appears as Discovery; AI Stylist as Stylist; My Looks as Wardrobe; Me as Profile. My Looks logically includes saved, selected, owned, action, tried and maintenance responsibilities; Wardrobe specifically owns actual resources. Me includes Profile, Style DNA, preferences, appearance, progress, goals, settings and privacy. Neither naming difference authorizes renaming or relocation. Preserve expected identity, historical terminology, implementation terminology, functional ID and UI approval status separately.

Three repeated-label groups (seven entries): AS04.06/AS05.06/AS07.07 Recommendation explanation — shared M4/M5 reasoning with domain-specific evidence; H05.01/ME05.01 Retrieve authoritative progress — shared S18; AS08.03/ML02.01 Select appearance decision — shared S16 with distinct entry contexts. Retain every entry.

Preserve UX-P01–P08 and IA-P01–P08 within approved scope. FRA-03C.4 historical 96 screen/state records (68 scoped mounted, 28 incomplete/proposed) are not 96 approved production screens. UI-03 Home owner-review distinctions remain; UI-04A Discover is standalone prototype evidence. D07 category branch and feature flag require reconciliation. Route counts are implementation evidence, not approval. Distinguish founder-approved UI, approved functional behavior, mounted implementation, prototype, proposed/incomplete state and historical tests. Freeze layout, placements, navigation, controls, subpages, overlays, return paths, contextual shortcuts and approved loading/error states and native behavior. Document limitations separately for approval; no automatic redesign.

## 3. Additional functionality traceability

- EA01 — Garment extraction — Wardrobe responsibility
- EA02 — Virtual try-on — bounded Stylist scope unresolved
- EA03 — Saved outfit wear — actual event and saved relationship
- EA04 — Product and offer distinction — IA-P08
- EA05 — Budget and currency — QC-03
- EA06 — Complete-look recreation — reference continuity
- EA07 — Professional barber guidance — eligible practical assistance
- EA08 — Contextual outfit-builder entry — Home/intention context
- EA09 — Profile-based outfit personalization — historical integration
- EA10 — Category-specific navigation — context and return
- EA11 — Guest and account boundaries — approved access
- EA12 — Ordinary aesthetic dislikes — bounded preference semantics
- EA13 — Hard aesthetic exclusions — representation unresolved
- EA14 — Request-scoped overrides — distinct from persistent preferences; support unresolved
- EA15 — Appearance and garment correction — authority and reliability
- EA16 — Footwear taxonomy breadth — beyond sneaker-only assumptions
- EA17 — Private media lifecycle — original and derived relationships
- EA18 — Actual customer outcome continuity — feedback, progress, learning

EA identifiers supplement the 227 inherited entries; they do not authorize new screens. Seven jobs: Understand (Me/Discover/Stylist), Discover (Discover/Home), Evaluate (Stylist/Discover), Choose (Stylist/My Looks), Create (Stylist/My Looks), Execute (My Looks/Stylist), Maintain (My Looks/Home/Me). Three layers: experience, shared intelligence S09–S12, supporting systems; S13 coordination is not a fourth layer.

## 4. Intelligence authority and execution

# D04-R1 — Complete Intelligence and Decision Architecture

Status: D04 and D04-R1 founder approved, 2026-12-26. Consolidated architecture record; not implementation evidence. Preserve approved UI/UX. Retain four modules, 41 original responsibilities, six execution modes, eight quality gates, three learning cycles. Refinements are logical responsibilities, not additional engines.

## Module responsibilities
| Module | Internal responsibilities in ID order |
|---|---|
| M2.01–M2.10 | Customer retrieval; attribute interpretation; preference intelligence; behavioral intelligence; situational intelligence; readiness evaluation; information reliability; conflict resolution; context assembly; customer learning |
| M3.01–M3.09 | Fashion concept interpretation; attribute intelligence; knowledge retrieval; rule applicability; relationship intelligence; context knowledge; fashion comparison; knowledge grounding; knowledge uncertainty |
| M4.01–M4.12 | Problem formulation; candidate retrieval; candidate generation; constraint evaluation; compatibility evaluation; personal suitability; context suitability; preference evaluation; ranking and comparison; recommendation selection; decision explanation; decision traceability |
| M5.01–M5.10 | Input quality; knowledge quality; constraint validation; recommendation validation; consistency evaluation; uncertainty evaluation; output completeness; outcome evaluation; quality measurement; improvement feedback |

M2 interprets authorized customer information; M3 interprets authoritative fashion knowledge; M4 evaluates solutions; M5 validates reliability and improvement evidence. Orchestration coordinates task execution. M5 operates throughout applicable stages.

## Refinements by module
- M2: cold start, task objective vs long-term goals, attribute readiness, preference strength, relevance, consistent versions, reversible learning.
- M3: applicability conditions, precedence and conflict resolution, coverage, evidence strength, regional context, cross-domain compatibility, knowledge version consistency. Distinguish existence, retrieval, interpretation, application and contribution.
- M4: strategy selection, objective prioritization, feasibility, trade-offs, diversity, uncertainty, re-evaluation, multi-domain composition. Strategies: retrieval, generation, evaluation, comparison, selection, improvement, planning and optimization where applicable. Filter hard constraints before ranking. Support no valid solution.
- M5: independent authoritative checks, gate applicability, defect severity, final explanation validation, stale decisions, regression, bounded recovery. Critical violations block delivery; minor limitations may permit qualified delivery.

## Customer understanding states
U0 unknown; U1 identified; U2 task-ready; U3 partially understood; U4 established; U5 continuously evolving. These are illustrative logical states, not mandatory sequential onboarding or global readiness tiers. A customer may be ready for one task but not another. Understanding can decrease after correction, deletion or staleness.

New customer: general exploration without personal data → task intention → M2 identifies material missing attributes → approved collection or limited alternative → M3 retrieves applicable knowledge → M4 evaluates supported candidates → M5 validates → customer selects/acts → authorized persistence and feedback → future tasks reuse relevant evidence. Selection is not execution; execution is not proof of success. Never invent wardrobe items or personal attributes.

## Combined sublayers
| ID | Responsibility | Participants |
|---|---|---|
| CL01 | Intention and objective | Orchestration, M2 |
| CL02 | Customer state and readiness | M2, M5 |
| CL03 | Resource and context assembly | M2, domains |
| CL04 | Knowledge applicability | M3, M5 |
| CL05 | Decision strategy | Orchestration, M4 |
| CL06 | Candidate and feasibility | M3, M4 |
| CL07 | Evaluation and composition | M2, M3, M4 |
| CL08 | Quality and uncertainty | M5, authoritative systems |
| CL09 | Solution communication | M4, M5, Stylist |
| CL10 | Persistence and continuity | Domains, data |
| CL11 | Outcome and learning | M2, M5 |
| CL12 | Improvement and governance | M3, M4, M5 |

Conditional flow; stages can branch, skip or repeat within limits. Preserve compatible context/knowledge/resource versions and propagate uncertainty.

## Execution modes
I01 general knowledge (M3, applicable quality); I02 personalized discovery (M2/M3, conditional ranking and quality); I03 personalized recommendation (M2–M5); I04 combination generation (M2–M5 plus resources); I05 evaluation/comparison (M2–M5); I06 learning/improvement (M2/M5 plus outcomes). Simple save operations need no new intelligence decision.

## Quality gates
QG01 input; QG02 knowledge; QG03 constraints; QG04 suitability; QG05 consistency; QG06 explanation; QG07 completeness; QG08 uncertainty. Outcomes: pass, pass with limitations, re-evaluate, request information, reject. Quality layers: data, execution, decision, communication, outcome, system. Independent checks do not necessarily require another AI call.

## Communication contracts
IC01 M2 customer context; IC02 M3 fashion intelligence; IC03 orchestration decision request; IC04 M4 decision result; IC05 M5 quality result; IC06 feedback outcome evidence; IC07 knowledge improvement; IC08 customer correction. Exact schemas belong to D06.

| ID | Refinement contract |
|---|---|
| IC-R01 | Task objective and decision strategy selection |
| IC-R02 | Information authority boundaries |
| IC-R03 | Fashion rule applicability and precedence |
| IC-R04 | Suitability, confidence and feasibility separation |
| IC-R05 | Combined intelligence orchestration |
| IC-R06 | Cross-domain decision composition |
| IC-R07 | Independent quality verification |
| IC-R08 | Versioning, regression and change control |
| IC-R09 | Benchmark and evaluation architecture |
| IC-R10 | AI authority and validation boundaries |
| IC-R11 | New customer and cold-start intelligence |
| IC-R12 | Attribute-level task readiness |
| IC-R13 | Progressive customer model evolution |
| IC-R14 | Cross-feature information reuse and continuity |
| IC-R15 | Decision adaptation and re-evaluation |
| IC-R16 | Customer correction, learning reversal and information freshness |

## Architecture rules (IR01–IR16, in order)
1. Relevant authorized customer information.
2. Distinguish confirmed, inferred and uncertain information.
3. Ground fashion knowledge in evidence and limitations.
4. Hard requirements override preference scores.
5. Distinguish candidate generation and evaluation.
6. Ground recommendations in actual decision evidence.
7. Support no-valid-solution outcomes.
8. Quality checks have defined consequences.
9. Task-specific intelligence participation.
10. AI cannot bypass authoritative data or validation.
11. Trace important decisions.
12. Actions are not real-world success.
13. Evidence-based, correctable, controlled learning.
14. Version knowledge and decision changes appropriately.
15. Measure performance, accuracy and cost.
16. Preserve approved UI/UX.

## Authority and hybrid processing
Wardrobe owns owned-item facts; customer domains own confirmed attributes; task owns explicit requirements; M3 owns interpreted fashion evidence; M4 evaluates; M5 verifies. Use deterministic constraints, structured retrieval, rules, ranking, computer vision with uncertainty, and LLM language understanding/grounded explanation as appropriate. AI cannot silently change confirmed data, override constraints, invent resources or rewrite authoritative knowledge.

## Decision and learning lifecycle
Acquire → validate → retrieve → interpret → evaluate → quality check → deliver → authorized persistence → outcome → controlled improvement. Record objective, relevant context/resource/knowledge versions, criteria, candidate decisions, evidence, quality and limitations. Retain only justified data. Three learning cycles: individual customer (M2), decision improvement (M5/M4), reviewed knowledge improvement (M5/M3/S06). No mandatory autonomous retraining.

## Evaluation and efficiency
Separate suitability, evidence confidence, feasibility, constraint compliance and actual outcome. Scores are not calibrated probabilities unless validated. E01 component, E02 module, E03 combined, E04 feature, E05 customer lifecycle/outcomes. Evaluate M2 attribute/context/readiness correctness; M3 coverage, retrieval precision/recall, applicability and grounding; M4 validity, suitability, ranking, consistency and faithful explanation; M5 defect detection, false acceptance/rejection, recovery and overhead. Measure relevance, confidence change, action, real outcome, time to solution, repeat use. Include incomplete/conflicting data, empty/large wardrobes, provider failures, cross-domain requests, corrections and regression cases. Filter early, bound retries and candidates, avoid redundant calls, measure latency/cost and quality trade-offs. D08 sets thresholds.

## Cross-feature continuity and failure handling
Home, Discover, AI Stylist, My Looks and Me use shared authorized domain data. Wardrobe changes affect future owned-item decisions; saved inspiration provides limited preference evidence; confirmed actions and corrections update appropriate records. Revalidate stale resources. Missing information → clarification or limited solution; no candidates → honest limitation; provider failure → supported fallback or recoverable error; unauthorized access → block. Complete appearance decisions evaluate both domain-level suitability and overall coherence/feasibility.

## Next stages
D05 exact feature dependencies and readiness; D06 data/API/event schemas and persistence; D07 complete journeys; D08 measurable acceptance. No repository implementation has been verified by this document.


## 5. Consolidation rules and audit framework

Required logical intelligence responsibility does not imply fresh computation or provider invocation. D04 governs intelligence semantics; D05 activation and reuse cannot bypass grounding or quality. One logical customer model: S01 identity, S02 confirmed preferences, S03 appearance, S04 intentions, S05 resources, S16–17 decisions/actions, S19 evidence; M2 derives relevant understanding, S20 persists, S23 protects. Style DNA presents eligible understanding, not a second model. Preserve confirmed, inferred, uncertain, missing, outdated and conflicting states; persistent, situational, session and historical scopes. A party request is not a permanent preference. Correct authoritative sources and reconcile affected derived state.

Readiness example (textual): authorization and confirmed preferences present, wardrobe and hair information absent. General exploration may proceed within guest rules; preference-based exploration and private Profile retrieval have illustrative prerequisites established; owned-only creation and personalized hairstyle decision require missing relevant information. Other dependencies and validation still apply. Do not require universal Profile completion. U0–U5 are illustrative, not mandatory stages.

Traceability chain: D01 purpose → D02 customer → D03 authority → D04 intelligence → D05 ID/family/dimensions → CF/XC/CW → D06 contracts → D07 journeys → D08 production acceptance → actual implementation evidence. Each entry retains exact ID, label, family, experience and source; family dimensions supply customer job, authority, intelligence and applicable dependencies. Record UI evidence, acceptance, classification, implementation status and unresolved dependencies. Entry-specific contract, screen, code and test mappings remain pending where not established. Do not invent them.

Example AS02: Create; 04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md; S02/S04/M2 context, S05 resources, S06/M3 knowledge, M4 decision, M5 quality, S13 coordination, S14 presentation, S16/S17 continuity; CF03/06–09/11/15–16 as applicable; CW04. D06 contracts pending; implementation not independently verified. Audit actual available garments, constraints, compatibility, validation and decision persistence, not just screen existence.

Audit statuses: verified complete (implementation and acceptance evidence); implemented unverified; partial; missing (investigated absence); blocked; conflicting; deferred; not assessed. Record revision, source paths, runtime behavior, persistence, tests and results, dependencies and limitations. Historical passes do not transfer automatically to another revision. Missing report mention is not proof of absence.

Historical evidence: Home UI-03/Today; Discover For You/Trending/category/prototype; Build Outfit Profile personalization; Scan browser E2E pass but native camera unverified; Wardrobe management/wear; migration 0049 OUT-03V; Profile personalization; ordinary dislikes with hard exclusions and overrides unresolved; Module 4 knowledge/decision verification not all integrations; M5 current completeness unknown; backend CI source-confirmed issues with raw logs unavailable; web/Android builds not full native acceptance. Current status requires audit.

Historical decision conflict: preserve DEC-054 bounded descriptive face knowledge draft-only development retrieval (no new inference/suitability authority) and FD-P04D-01 backup policy separately with provenance. Historical policy RPO 24h, RTO 4h, daily backup, 30-day retention, encryption, monthly isolated restore verification; not new D05 thresholds. No decision-register repair authorized. DEC-032/033 knowledge eligibility remains applicable.

## 6. Consolidated unresolved register

- FU01 — Complete historical approved screen inventory — Design reconciliation
- FU02 — My Looks/Wardrobe naming and placement — Design reconciliation
- FU03 — Me/Profile naming and placement — Design reconciliation
- FU04 — Exact Home controls and interactions — Design reconciliation
- FU05 — Intention types and quick-assistance destinations — Design reconciliation
- FU06 — Discover categories, collections and footwear breadth — Design reconciliation
- FU07 — Exact search, filters and reference-detail actions — Design reconciliation
- FU08 — Stylist entry points and mode naming — Design reconciliation
- FU09 — Build Outfit options and branches — Design reconciliation
- FU10 — Scan My Outfit supported interaction scope — Design reconciliation
- FU11 — Hairstyle, beard and grooming interaction scope — Design reconciliation
- FU12 — Virtual try-on exact approved scope — Design reconciliation
- FU13 — Garment extraction and correction interactions — Design reconciliation
- FU14 — Saved, selected and tried-look presentation — Design reconciliation
- FU15 — Profile and Style DNA exact fields and controls — Design reconciliation
- FU16 — Goals, lifestyle and progress presentation — Design reconciliation
- FU17 — Account, settings and privacy controls — Design reconciliation
- FU18 — Canonical navigation, overlays and return behavior — Design reconciliation
- FU19 — Original D03 subsystem registry and identifiers — Historical architecture reconciliation
- FU20 — Canonical customer information schemas — D06
- FU21 — Information reliability and freshness representation — D06
- FU22 — Task context and handoff contracts — D06
- FU23 — Workflow-state and operation identity — D06
- FU24 — Synchronization and correction propagation — D06
- FU25 — Media ownership and lifecycle relationships — D06
- FU26 — Canonical wear and outcome relationships — D06
- FU27 — Product, offer and budget contracts — D06
- FU28 — Hard exclusion and request-override representation — Policy/D06
- FU29 — Learning evidence weights and thresholds — D04 governance
- FU30 — Decision scoring and evaluation policies — D04 governance
- FU31 — Progress and milestone calculation rules — S18/D06
- FU32 — Guest-to-account continuity — D07
- FU33 — Complete journey branches and interruptions — D07
- FU34 — Provider selection and dependency guarantees — D08
- FU35 — Performance, scalability and cost thresholds — D08
- FU36 — Retention, deletion and recovery requirements — D06/D08
- FU37 — Historical decision-register conflicts — Authorized reconciliation
- FU38 — Current repository and branch integration status — Implementation audit
- FU39 — Current CI and integration-test status — Implementation audit
- FU40 — Native Android/iOS and production acceptance — Production verification

All original V01–V18, tab unresolved IDs and XU01–XU32 remain intact in the verbatim annexes. These 40 areas organize, not replace or exhaust them.

Scope: approved general exploration, personalized decisions, actual wardrobe, saved/selected continuity, practical guidance and eligible learning; IA-P08 bounded products/offers; bounded virtual try-on and garment extraction. Live inventory/pricing, checkout/payment and affiliate integrations deferred. Autonomous purchasing, production self-rewriting and redesigned screens not authorized. Social networking and barber booking not established; unapproved notifications require separate approval.

## 7. Consolidation acceptance (documentation checks, not implementation passes)

- [ ] FC01 — Preserve five experiences
- [ ] FC02 — Preserve 35 families
- [ ] FC03 — Preserve 227 exact IDs and labels
- [ ] FC04 — Preserve 840 mappings
- [ ] FC05 — Preserve supplementary requirements
- [ ] FC06 — Preserve seven jobs
- [ ] FC07 — Preserve 24 systems
- [ ] FC08 — Preserve subsystem responsibilities and unresolved provenance
- [ ] FC09 — Preserve four modules
- [ ] FC10 — Preserve 41 intelligence responsibilities
- [ ] FC11 — Preserve 18 shared capabilities
- [ ] FC12 — Preserve three layers
- [ ] FC13 — Preserve approved layouts and placements
- [ ] FC14 — Preserve navigation and interactions
- [ ] FC15 — Document naming differences
- [ ] FC16 — Distinguish approved designs and prototypes
- [ ] FC17 — Distinguish mounted and proposed states
- [ ] FC18 — No silent new screens or controls
- [ ] FC19 — Reconcile repeated labels without deletion
- [ ] FC20 — Preserve domain ownership
- [ ] FC21 — Preserve ten tab pairs
- [ ] FC22 — Preserve communication contracts
- [ ] FC23 — Preserve twelve workflows
- [ ] FC24 — Prevent duplicate models and engines
- [ ] FC25 — Preserve confirmed versus inferred
- [ ] FC26 — Preserve task readiness
- [ ] FC27 — Preserve progressive acquisition
- [ ] FC28 — Preserve knowledge eligibility and constraints
- [ ] FC29 — Preserve decision/action/outcome distinctions
- [ ] FC30 — Preserve governed learning and corrections
- [ ] FC31 — Preserve security and isolation
- [ ] FC32 — Preserve media privacy and permitted use
- [ ] FC33 — Preserve retention and deletion
- [ ] FC34 — Preserve recovery and efficiency
- [ ] FC35 — Preserve Android/iOS acceptance
- [ ] FC36 — No unapproved infrastructure or thresholds
- [ ] FC37 — Link every entry to family specification
- [ ] FC38 — Preserve acceptance and safeguard references
- [ ] FC39 — Identify unresolved UI/function differences
- [ ] FC40 — Identify pending D06 mappings
- [ ] FC41 — Identify pending D07/D08 mappings
- [ ] FC42 — Distinguish approval and implementation evidence
- [ ] FC43 — Preserve historical conflicts without repair
- [ ] FC44 — Retain original unresolved IDs
- [ ] FC45 — Preserve deferred and unauthorized scope
- [ ] FC46 — No completion claim without evidence
- [ ] FC47 — No repository or UI modifications
- [ ] FC48 — Require founder approval before closure

## 8. Final safeguards

- FR01 — Preserve D01–D04
- FR02 — Preserve D05-R1.1–R1.7
- FR03 — Preserve 227 exact identifiers and labels
- FR04 — Preserve 840 mappings
- FR05 — Preserve 18 shared capabilities
- FR06 — Preserve 24 system authorities
- FR07 — Preserve 41 intelligence responsibilities
- FR08 — Preserve seven jobs
- FR09 — Do not treat families as new screens
- FR10 — Do not silently rename UI
- FR11 — Do not merge repeated labels alone
- FR12 — Do not invent historical approvals
- FR13 — Distinguish prototype and mounted implementation
- FR14 — Distinguish approval and verified implementation
- FR15 — One logical customer model
- FR16 — Preserve ownership and corrections
- FR17 — Preserve task readiness
- FR18 — Preserve knowledge eligibility
- FR19 — Preserve actual feasibility
- FR20 — Preserve lifecycle integrity
- FR21 — Preserve governed learning
- FR22 — Preserve inherited acceptance
- FR23 — Preserve inherited recovery
- FR24 — Preserve inherited security
- FR25 — Preserve unresolved IDs and sources
- FR26 — Do not silently resolve policy conflicts
- FR27 — Do not prematurely finalize contracts
- FR28 — Do not prematurely finalize vendors or infrastructure
- FR29 — Do not claim production readiness
- FR30 — No repository or UI changes
- FR31 — Require actual audit evidence
- FR32 — Require founder approval before closure

## 9. Transition and closure
D06: authoritative entities, ownership, relationships, scopes, reliability, versions, validation, payloads, lifecycle, synchronization and recovery. S01–04/ME01–06 customer, S03 appearance, S05/ML03 resources, S06–08/M3 knowledge/catalogue, M2 derived model, M4/M5 decisions, S16/ML01–02/AS08 looks, S17/ML04–06 actions, S18–19/H05/ME05 outcomes/progress, CF10 media, CF/XC communication, S13/S22/CW workflows, S20 integrity, S23/ME08 privacy. Logical contracts do not authorize tables, APIs or migrations.
D07: first entry, guest/account, progressive acquisition, returning restoration, exploration, decisions, resources, execution, outcomes, ongoing usage, interruption, privacy and account lifecycle. Include incomplete information, changed objectives, rejected recommendations, unavailable resources, failures, long absence and privacy controls; preserve navigation.
D08: measurable functional reliability, intelligence quality, security, privacy, performance, scalability, cost, monitoring, observability, incidents, backup/restoration, native Android/iOS, accessibility and release governance. Preserve existing approved policies; new thresholds require appropriate approval.
New customer: eligible general exploration → objective → necessary acquisition → supported decision → actual action and evidence. Returning customer: restore authorized context → current need → reuse/reassess preferences/resources/outcomes → supported assistance → eligible learning. No permanent preference inferred from every action.
Operating model: five tabs consume shared workflow, authoritative context and resources; M2/M3 inform M4, M5 validates throughout; eligible assistance → S16 decisions/S17 actions → S19 actual experience → S18 progress and M2/M5 governed learning; S20–24 support all stages. No mandatory linear sequence.
D05 eight of eight packages approved after this document; D01–D05 five of eight expected-product packages (62.5%, not development effort). Historical reconciliation remains open; implementation not assessed and production readiness not established. The final document preserves source specifications verbatim below, rather than replacing them with summaries. Newly organized EA/FU/FC/FR IDs are local consolidation identifiers. Structural verification does not certify exact historical completeness or word-for-word equivalence to all prior chat reviews.

## 10. Inherited source annexes — complete preservation
The following seven source documents are embedded unchanged, including all inherited traceability, dimensions, supplementary requirements, acceptance, safeguards, recovery and unresolved identifiers. Relative links refer to the original sibling files. Repeated identifiers in annexes are references to the same requirements, not additional functions.


---

## Annex — 01_FEATURE_INVENTORY.md

# D05-R1.1 — Complete Feature and Subfeature Inventory

Status: working inventory approved for documentation; exact approved-design reconciliation pending. No implementation authorized.

## 1. Scope and boundaries

Preserve D01, D02-R1, D03-R1.1–R1.8, D04-R1, all 24 systems, 204 subsystem responsibilities, M2–M5 and all approved UI/UX, navigation, layouts, placements and interactions. This inventory defines functionality beneath the experience, not new screens. Exact master approved screen and interaction inventory is not verified.

## 2. Classification

Tab: primary area. Feature: capability solving a customer problem. Subfeature: capability within a feature. Individual functionality: operation supporting it. Supporting systems are not automatically features. Established means supported by prior architecture; functional elaboration means derived behavior; verification required means exact feature or placement unconfirmed; outside scope means not approved. All IDs below are provisional D05-local identifiers, not repository task IDs.

## 3. Home

S15 principal; S04, S13, S16, S18 and M2–M5 as applicable. Verify Today’s Look controls, intention options and quick-assistance destinations. Home is not an independent recommendation engine.

5 feature families; 27 functional entries.

### H01 — Personalized Home

Purpose: Present relevant customer context.

- H01.01 — Relevant customer context

- H01.02 — New and returning customer presentation

- H01.03 — Current objective awareness

- H01.04 — Relevant information refresh

- H01.05 — Contextual content selection

### H02 — Today's Look

Purpose: Provide relevant appearance assistance for today.

- H02.01 — Current appearance requirements

- H02.02 — Relevant customer preferences

- H02.03 — Available resource consideration

- H02.04 — Suitable look retrieval or generation

- H02.05 — Recommendation validation

- H02.06 — Relevant look continuation

### H03 — Intentions

Purpose: Establish and continue customer objectives.

- H03.01 — Establish customer intention

- H03.02 — Identify occasion or objective

- H03.03 — Capture relevant requirements

- H03.04 — Continue an existing intention

- H03.05 — Update changed circumstances

- H03.06 — Maintain intention lifecycle

### H04 — Quick Assistance

Purpose: Activate appropriate appearance capabilities.

- H04.01 — Identify requested assistance

- H04.02 — Route to approved functionality

- H04.03 — Transfer relevant customer context

- H04.04 — Activate appropriate workflow

- H04.05 — Continue eligible assistance

### H05 — Style Progress

Purpose: Present relevant progress and continuity.

- H05.01 — Retrieve authoritative progress

- H05.02 — Present relevant milestones

- H05.03 — Reflect eligible customer actions

- H05.04 — Present meaningful outcome information

- H05.05 — Maintain consistency with Me

## 4. Discover

S06–S08 principal; conditional M2–M5. Verify category registry, collections, filters and detail actions. Trending popularity is not personal suitability.

8 feature families; 47 functional entries.

### D01 — For You

Purpose: Personalized exploration.

- D01.01 — Customer-context retrieval

- D01.02 — Preference-based exploration

- D01.03 — Relevant category selection

- D01.04 — Personalized content ranking

- D01.05 — Suitability-aware prioritization

- D01.06 — New-customer fallback

- D01.07 — Refresh after relevant corrections

### D02 — Trending

Purpose: Explore relevant popular content.

- D02.01 — Trending content retrieval

- D02.02 — Category-specific trends

- D02.03 — Relevant trend metadata

- D02.04 — Trending result presentation

- D02.05 — Distinguish popularity from personal suitability

### D03 — Explore by Category

Purpose: Domain-specific exploration.

- D03.01 — Clothing

- D03.02 — Sneakers

- D03.03 — Hairstyles

- D03.04 — Beards

- D03.05 — Accessories

- D03.06 — Outfits

- D03.07 — Grooming

- D03.08 — Category-specific content retrieval

### D04 — Collections and Complete Looks

Purpose: Explore coordinated appearance possibilities.

- D04.01 — Collection retrieval

- D04.02 — Collection exploration

- D04.03 — Complete-look representation

- D04.04 — Individual look components

- D04.05 — Related appearance possibilities

### D05 — Search

Purpose: Find relevant content.

- D05.01 — Search request interpretation

- D05.02 — Relevant content retrieval

- D05.03 — Category-aware search

- D05.04 — Search result presentation

- D05.05 — Empty and unavailable result handling

### D06 — Filters

Purpose: Refine exploration results.

- D06.01 — Available filter options

- D06.02 — Category-specific filtering

- D06.03 — Combined filter application

- D06.04 — Filtered result retrieval

- D06.05 — Filter state continuity

### D07 — Visual Reference Details

Purpose: Understand individual appearance references.

- D07.01 — Reference identity and visual presentation

- D07.02 — Relevant appearance attributes

- D07.03 — Reference description

- D07.04 — Related references

- D07.05 — Save inspiration

- D07.06 — Personalized evaluation handoff

- D07.07 — Outfit recreation handoff where approved

### D08 — Professional Knowledge

Purpose: Access relevant fashion and appearance knowledge.

- D08.01 — Relevant fashion concepts

- D08.02 — Appearance principles

- D08.03 — Professional guidance

- D08.04 — Contextual knowledge presentation

- D08.05 — Knowledge eligibility validation

## 5. AI Stylist

S13/S14 principal; M2–M5 as applicable. Build creates; Scan evaluates; hair solves hair problems; comparison evaluates alternatives; recommendations propose possibilities; conversation interprets and communicates. Verify exact names, options and paths. AS IDs do not replace existing AS07-R4 or other task IDs.

8 feature families; 58 functional entries.

### AS01 — Conversational Assistance

Purpose: Understand and address customer requests.

- AS01.01 — Customer request interpretation

- AS01.02 — Conversation context

- AS01.03 — Objective recognition

- AS01.04 — Relevant clarification

- AS01.05 — Task-specific assistance activation

- AS01.06 — Grounded response

- AS01.07 — Conversation continuity

### AS02 — Build Outfit

Purpose: Create suitable clothing combinations.

- AS02.01 — Occasion selection

- AS02.02 — Style or mood requirements

- AS02.03 — Customer preference consideration

- AS02.04 — Owned wardrobe resource selection

- AS02.05 — Mandatory constraint identification

- AS02.06 — Outfit generation

- AS02.07 — Candidate evaluation

- AS02.08 — Suitable outfit selection

- AS02.09 — Explanation

- AS02.10 — Save or continue result

### AS03 — Scan My Outfit

Purpose: Analyze and evaluate an existing outfit.

- AS03.01 — Approved camera or image acquisition

- AS03.02 — Image validation

- AS03.03 — Garment and appearance observation

- AS03.04 — Outfit composition understanding

- AS03.05 — Compatibility evaluation

- AS03.06 — Contextual suitability evaluation

- AS03.07 — Improvement guidance

- AS03.08 — Uncertainty and limitation handling

### AS04 — Hairstyle Assistance

Purpose: Understand and evaluate hairstyle suitability.

- AS04.01 — Relevant appearance information acquisition

- AS04.02 — Hair and face information interpretation

- AS04.03 — Hairstyle reference understanding

- AS04.04 — Personalized suitability evaluation

- AS04.05 — Suitable hairstyle recommendation

- AS04.06 — Recommendation explanation

- AS04.07 — Practical barber guidance where approved

- AS04.08 — Save or continue hairstyle decision

### AS05 — Beard and Grooming Assistance

Purpose: Support suitable grooming decisions.

- AS05.01 — Relevant beard and grooming context

- AS05.02 — Appearance compatibility

- AS05.03 — Suitable beard or grooming options

- AS05.04 — Practical grooming guidance

- AS05.05 — Maintenance requirements

- AS05.06 — Recommendation explanation

### AS06 — Appearance Comparison

Purpose: Compare alternative appearance options.

- AS06.01 — Alternative selection

- AS06.02 — Comparison objective

- AS06.03 — Relevant comparison criteria

- AS06.04 — Personal suitability comparison

- AS06.05 — Trade-off explanation

- AS06.06 — Supported decision guidance

### AS07 — Personalized Recommendations

Purpose: Provide suitable appearance solutions.

- AS07.01 — Customer objective recognition

- AS07.02 — Relevant context assembly

- AS07.03 — Knowledge and resource retrieval

- AS07.04 — Recommendation generation or retrieval

- AS07.05 — Suitability evaluation

- AS07.06 — Quality validation

- AS07.07 — Recommendation explanation

### AS08 — Result and Action Continuity

Purpose: Help customers use and continue decisions.

- AS08.01 — Result presentation

- AS08.02 — Save eligible recommendation

- AS08.03 — Select appearance decision

- AS08.04 — Continue applicable action plan

- AS08.05 — Preserve relevant context

- AS08.06 — Acquire eligible feedback

## 6. My Looks

S05/S16/S17/S19 principal; conditional M2–M5. Saved, selected, planned, tried/worn, evaluated and maintained are distinct lifecycle meanings, not mandatory sequence or new screens. Verify sections and actions.

6 feature families; 44 functional entries.

### ML01 — Saved Looks

Purpose: Preserve appearance inspiration and solutions.

- ML01.01 — Save visual inspiration

- ML01.02 — Save generated looks

- ML01.03 — Retrieve saved looks

- ML01.04 — View saved-look details

- ML01.05 — Preserve source relationships

- ML01.06 — Remove saved representation

- ML01.07 — Continue relevant assistance

### ML02 — Selected Looks

Purpose: Maintain customer appearance decisions.

- ML02.01 — Select appearance decision

- ML02.02 — Retrieve selected looks

- ML02.03 — Maintain decision context

- ML02.04 — Evaluate current feasibility

- ML02.05 — Continue selected decision

- ML02.06 — Update selection state

### ML03 — Wardrobe

Purpose: Manage actual owned appearance resources.

- ML03.01 — Add owned item

- ML03.02 — Approved item image acquisition

- ML03.03 — Item classification

- ML03.04 — Item attribute management

- ML03.05 — View wardrobe items

- ML03.06 — Retrieve relevant wardrobe resources

- ML03.07 — Edit item information

- ML03.08 — Manage availability

- ML03.09 — Remove item

- ML03.10 — Maintain outfit relationships

- ML03.11 — Record applicable wear information

### ML04 — Action Plans

Purpose: Support practical execution.

- ML04.01 — Create applicable action plan

- ML04.02 — Retrieve action requirements

- ML04.03 — Barber guidance

- ML04.04 — Grooming guidance

- ML04.05 — Outfit execution guidance

- ML04.06 — Maintain action state

- ML04.07 — Record completion

- ML04.08 — Continue interrupted action

### ML05 — Tried Looks

Purpose: Maintain actual trial and wear evidence.

- ML05.01 — Record actual trial

- ML05.02 — Record outfit wear

- ML05.03 — Retrieve tried-look history

- ML05.04 — Maintain relevant look relationships

- ML05.05 — Acquire satisfaction evidence

- ML05.06 — Preserve actual outcome context

### ML06 — Maintenance

Purpose: Support ongoing appearance maintenance.

- ML06.01 — Retrieve maintenance requirements

- ML06.02 — Relevant hair maintenance

- ML06.03 — Relevant grooming maintenance

- ML06.04 — Maintain approved action continuity

- ML06.05 — Record maintenance completion

- ML06.06 — Provide eligible progress evidence

## 7. Me

S01–S04/S18/S23 principal; M2 and applicable M5. Me is not the entire customer model. Style DNA is derived understanding, not independent confirmed preferences. Verify fields, controls and privacy placement; protection remains mandatory.

8 feature families; 51 functional entries.

### ME01 — Profile

Purpose: Manage relevant personal information.

- ME01.01 — Retrieve customer profile

- ME01.02 — Present confirmed information

- ME01.03 — Edit approved profile information

- ME01.04 — Validate customer updates

- ME01.05 — Maintain relevant information freshness

- ME01.06 — Propagate authorized corrections

### ME02 — Style DNA

Purpose: Present relevant customer style understanding.

- ME02.01 — Retrieve relevant style understanding

- ME02.02 — Present established style characteristics

- ME02.03 — Distinguish confirmed and inferred information

- ME02.04 — Reflect eligible preference evidence

- ME02.05 — Update understanding after relevant corrections

### ME03 — Preferences

Purpose: Manage confirmed appearance preferences.

- ME03.01 — Preferred aesthetics

- ME03.02 — Appearance and clothing preferences

- ME03.03 — Colour preferences

- ME03.04 — Occasion preferences

- ME03.05 — Comfort and practical preferences

- ME03.06 — Dislikes and applicable exclusions

- ME03.07 — Preference correction

- ME03.08 — Preference update propagation

### ME04 — Appearance Information

Purpose: Manage relevant appearance characteristics.

- ME04.01 — Hair information

- ME04.02 — Beard information

- ME04.03 — Face information

- ME04.04 — Body and fit information

- ME04.05 — Approved appearance photograph management

- ME04.06 — Appearance observations

- ME04.07 — Customer corrections

- ME04.08 — Information freshness

### ME05 — Style Progress

Purpose: Understand relevant personal progress.

- ME05.01 — Retrieve authoritative progress

- ME05.02 — Relevant goals and milestones

- ME05.03 — Action-based progress

- ME05.04 — Outcome-based progress

- ME05.05 — Progress history where approved

- ME05.06 — Consistency with Home

### ME06 — Goals and Lifestyle

Purpose: Maintain relevant personal objectives and context.

- ME06.01 — Relevant lifestyle information

- ME06.02 — Appearance goals

- ME06.03 — Persistent practical requirements

- ME06.04 — Current improvement objectives

- ME06.05 — Goal updates

- ME06.06 — Relevant context correction

### ME07 — Account and Settings

Purpose: Manage account and approved settings.

- ME07.01 — Account information

- ME07.02 — Authentication and session management

- ME07.03 — Approved account settings

- ME07.04 — Approved application settings

- ME07.05 — Sign-out behavior

- ME07.06 — Account lifecycle

### ME08 — Privacy and Customer Control

Purpose: Manage permitted information usage and lifecycle.

- ME08.01 — Relevant privacy information

- ME08.02 — Applicable consent and permitted-use choices

- ME08.03 — Sensitive information management

- ME08.04 — Customer media protection

- ME08.05 — Applicable information deletion

- ME08.06 — Account deletion lifecycle

## 8. Inventory totals

| Tab | Families | Entries |

|---|---:|---:|

| Home | 5 | 27 |

| Discover | 8 | 47 |

| AI Stylist | 8 | 58 |

| My Looks | 6 | 44 |

| Me | 8 | 51 |

| Total | 35 | 227 |

Count verification: the prior review reported 227 entries. The actual enumerated total is 227. The table above is authoritative for this file. Counts are working entries, not unique screens or backend operations.

## 9. Shared application capabilities

- CF01 — Application initialization — S22

- CF02 — Account and guest context — S01/S23

- CF03 — Customer information retrieval — S01–S05/M2

- CF04 — Customer information acquisition — S02–S04

- CF05 — Approved navigation and handoff — S13/S22

- CF06 — Task readiness — S13/M2

- CF07 — Knowledge retrieval — S06/M3

- CF08 — Decision processing — M4

- CF09 — Quality validation — M5

- CF10 — Media acquisition and processing — S03/S05/S07/S21

- CF11 — Persistence and retrieval — S20

- CF12 — Synchronization and refresh — S20–S22

- CF13 — Feedback and outcome acquisition — S19

- CF14 — Customer learning — M2/M5

- CF15 — Security and privacy — S23

- CF16 — Error handling and recovery — S13/S20–S24

- CF17 — Production reliability — S24

- CF18 — Accessibility and platform behavior — S22/S24

## 10. Customer job coverage

- Understand — ME01–ME04, D07–D08, AS01, AS04–AS05

- Discover — D01–D08, H02

- Evaluate — AS03–AS07, D07

- Choose — AS04–AS08, ML02

- Create — AS02, AS07, ML03

- Execute — ML04–ML05, AS08

- Maintain — ML06, H05, ME05–ME06

All seven jobs are represented; this does not establish implementation completeness.

## 11. Preliminary intelligence activation

| Feature | M2 | M3 | M4 | M5 |

|---|---|---|---|---|

| Today’s Look | Yes | Yes | Yes | Yes |

| Home progress retrieval | — | — | — | Conditional |

| For You | Yes | Yes | Conditional | Yes |

| Trending | Conditional | Conditional | — | Conditional |

| General fashion information | — | Yes | — | Yes |

| Build Outfit | Yes | Yes | Yes | Yes |

| Scan My Outfit | Conditional | Yes | Yes | Yes |

| Hairstyle recommendation | Yes | Yes | Yes | Yes |

| Appearance comparison | Conditional | Yes | Yes | Yes |

| Basic wardrobe retrieval | — | — | — | — |

| Save existing look | — | — | — | — |

| Profile editing | Conditional | — | — | Conditional |

| Feedback interpretation | Yes | — | — | Yes |

| Style progress calculation | Conditional | — | — | Conditional |

Preliminary only; exact activation is conditional on task requirements. Domain validation and security always apply where relevant.

## 12. Overlap separation

- Today’s Look vs Build Outfit — distinct entry contexts, shared decisions

- For You vs Stylist — exploration ranking vs task-specific decisions

- Trending vs For You — popularity vs relevance

- Discover references vs Saved Looks — external reference vs customer saved representation

- Wardrobe vs Saved Looks — ownership vs inspiration

- Scan My Outfit vs Tried Looks — evaluation vs execution

- Selected Looks vs Action Plans — decision vs practical action

- Home vs Me progress — authoritative S18

- Profile vs Style DNA — confirmed vs derived

- Conversation vs Intentions — conversational state vs objective

- Feedback vs Progress — evidence vs calculation

- Privacy settings vs security — controls vs enforcement

## 13. Verification gaps

- V01 — Complete approved Home inventory

- V02 — Today’s Look controls and result interactions

- V03 — Intention types and quick-assistance destinations

- V04 — Discover category and collection registry

- V05 — Category filters and detail actions

- V06 — Exact Stylist names and entry points

- V07 — Build Outfit options and branches

- V08 — Scan My Outfit functionality

- V09 — Hair, beard and grooming flows

- V10 — My Looks sections and lifecycle actions

- V11 — Wardrobe management operations

- V12 — Profile and Style DNA fields

- V13 — Preference types, values and controls

- V14 — Style Progress components and evidence rules

- V15 — Account, settings and privacy interactions

- V16 — Guest, onboarding and account establishment

- V17 — Cross-tab navigation and handoffs

- V18 — Reconcile existing design and feature approval documents

## 14. Outside scope

- E-commerce and checkout — deferred

- Live retailer inventory — deferred

- Live pricing — deferred

- Affiliate integrations — deferred

- Advanced virtual try-on — not established

- Social networking — not established

- Barber appointment booking — not established

- Autonomous purchasing — not established

- New tabs or redesigned screens — unauthorized

- Unapproved notifications and automation — separate approval required

## 15. Feature mapping framework (24 dimensions)

- DIM01 — Feature identity and purpose

- DIM02 — Customer problem

- DIM03 — Expected customer benefit

- DIM04 — Entry points and approved interactions

- DIM05 — Individual functionalities

- DIM06 — New customer behavior

- DIM07 — Returning customer behavior

- DIM08 — Customer readiness

- DIM09 — Required inputs

- DIM10 — Data sources and ownership

- DIM11 — Required systems

- DIM12 — Required subsystems

- DIM13 — M2–M5 activation

- DIM14 — Processing and execution logic

- DIM15 — Business rules and constraints

- DIM16 — Decision and quality validation

- DIM17 — Expected outputs

- DIM18 — Persistence and continuity

- DIM19 — Cross-feature and cross-tab communication

- DIM20 — Customer actions and outcomes

- DIM21 — Feedback and continuous learning

- DIM22 — Efficiency and performance

- DIM23 — Security, limitations and failure recovery

- DIM24 — Complete acceptance criteria

## 16. Inventory acceptance checklist

- AC01 — All five tabs represented

- AC02 — Every approved feature has stable ID

- AC03 — Every approved subfeature recorded

- AC04 — Functionality distinguishable from UI controls

- AC05 — Shared capabilities not incorrectly duplicated

- AC06 — All seven customer jobs covered

- AC07 — All approved appearance domains represented

- AC08 — Relationships preserve system authority

- AC09 — Existing names and IDs reconciled

- AC10 — Guest and account flows represented

- AC11 — Exact approved UI interactions preserved

- AC12 — Unverified functionality identified

- AC13 — Deferred functionality excluded

- AC14 — All families reconciled with approved sources

## 17. D05 roadmap

- R1.1 — Feature inventory

- R1.2 — Home

- R1.3 — Discover

- R1.4 — AI Stylist

- R1.5 — My Looks

- R1.6 — Me

- R1.7 — Cross-feature integration

- R1.8 — Complete feature architecture reconciliation

## 18. Closure and next step

Working inventory defined; exact approved inventory reconciliation pending. D05-R1.1V must read approved design and feature documents, extract every feature, subfeature, screen, interaction, navigation path and operation, compare against this registry, and identify missing, duplicated, renamed, unapproved and unresolved entries. Do not modify source, design, configuration, database or repository. Do not certify exact coverage until evidence supports it.

This Markdown consolidates the substantive preceding review, converts interactive examples to text, and preserves the distinction between established families and proposed detailed entries. No implementation or tests performed.


---

## Annex — 02_HOME_FUNCTIONAL_ARCHITECTURE.md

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


---

## Annex — 03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md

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


---

## Annex — 04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md

# D05-R1.4 — Complete AI Stylist Functional Architecture

FANSIVIBE — Expected Product Definition

**Status:** Founder-approved functional definition; documentation only. Preserve D01–D04, D05-R1.1, approved Home and Discover, existing functionality and all approved UI/UX. No implementation, repository, database, infrastructure, new screens or release authorization. Primary system S14. Historical evidence is not current verification. The local inventory establishes exact inherited labels; detailed rules are approved functional elaborations, not proof of historical approval. D05-R1.1V-R3 reconciliation gaps remain. DEC-054 and FD-P04D-01 are independent decisions in an unresolved register conflict; neither is edited. D03 original registry reconciliation remains outstanding.

## 1. Purpose and evidence

Home establishes needs; Discover explores possibilities; AI Stylist understands, evaluates, compares, creates and improves appearance decisions; My Looks preserves resources and decisions and supports execution; Me exposes customer information and control. S14 owns the assistance experience, S13 coordinates workflows, M2 understands customers, M3 applies eligible knowledge, M4 makes decisions, M5 independently validates and supports governed improvement. Providers supply authorized technical capabilities, not policy or final authority. Preserve the seven customer jobs and approved interaction layout, placement, navigation and controls. AS identifiers do not replace historical AS07-R4 implementation identifiers.

Existing evidence: AS07-R4 Batch 4 conservative profile-to-option mappings; Scan My Outfit browser E2E report using real Flutter web release, FastAPI, visual model and isolated PostgreSQL; physical camera unverified. Module 4 decision-engine work and DQR-01 partial ordinary-dislike implementation are relevant; hard aesthetic exclusions and request-scoped overrides remained unresolved. Existing Discover reference evaluation, Complete Looks recreation, barber guidance, wardrobe and saved-outfit wear work must be reconciled, not replaced. Four classifications apply: existing functionality (reported evidence), approved requirement (prior product/architecture), functional elaboration (this approval), unresolved difference (requires reconciliation). No current Windows repository audit was performed.

## 2. AS01 — Conversational Assistance

Natural access to appearance problem solving.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS01.01 | Customer request interpretation | Understand supported request |
| AS01.02 | Conversation context | Maintain relevant conversation context |
| AS01.03 | Objective recognition | Establish intended outcome |
| AS01.04 | Relevant clarification | Acquire necessary missing information only |
| AS01.05 | Task-specific assistance activation | Activate approved workflow |
| AS01.06 | Grounded response | Communicate eligible knowledge or validated decision |
| AS01.07 | Conversation continuity | Preserve relevant subsequent context |

Interpret request → objective → context → readiness → workflow → shared intelligence → response → continuation. General definitions need eligible knowledge, not full personalization. Interview tomorrow means contextual outfit task; outfit photo means evaluation; alternatives mean comparison; recreate with wardrobe means resource-aware creation; barber request means eligible practical guidance. “I like classic clothing” is potential persistent preference subject to confirmation; “bold tonight” situational; “another option” task continuation; “no longer like oversized shirts” correction; “wore yesterday” execution evidence; “uncomfortable” outcome. Never automatically persist conversation as profile. Reuse reliable facts; clarify only material missing/conflicting requirements, e.g. formal interview dress code.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS01 Conversational Assistance |
| DIM02 Customer problem | Difficulty expressing appearance problems |
| DIM03 Benefit | Natural contextual access |
| DIM04 Entry and interactions | approved conversation controls |
| DIM05 Functions | AS01.01–AS01.07 |
| DIM06 New customer | General assistance with progressive acquisition |
| DIM07 Returning customer | Reuse reliable context |
| DIM08 Readiness | Recognized objective determines readiness |
| DIM09 Inputs | Request, conversation, customer context, references |
| DIM10 Ownership | S14 conversation, S04 intention, M2 understanding, authoritative facts remain with domain owners |
| DIM11 Systems | S01–S14, S16–S24 as applicable |
| DIM12 Subsystems | Interpretation, context, routing, clarification, coordination, continuity |
| DIM13 Intelligence | Conditional M2–M5 |
| DIM14 Processing | Interpret, establish objective, assess readiness, execute, communicate |
| DIM15 Rules | No fabricated context, unsupported claims or unnecessary questions |
| DIM16 Validation | Objective, grounding, scope, response quality |
| DIM17 Outputs | Explanation, assistance or accurate limitation |
| DIM18 Persistence | Authorized conversation and task state |
| DIM19 Communication | Approved activation and contextual handoff |
| DIM20 Outcomes | Useful assistance for actual problem |
| DIM21 Learning | Classify eligible evidence via S19/M2 |
| DIM22 Efficiency | Reuse context and activate only necessary capabilities |
| DIM23 Security and recovery | Protect conversation and recover valid task state |
| DIM24 Acceptance | Correct interpretation, clarification, grounding, continuity |

## 3. AS02 — Build Outfit

Create coordinated suitable feasible clothing combinations.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS02.01 | Occasion selection | Establish occasion |
| AS02.02 | Style or mood requirements | Establish aesthetic or mood |
| AS02.03 | Customer preference consideration | Apply relevant confirmed and eligible derived preferences |
| AS02.04 | Owned wardrobe resource selection | Retrieve actual available wardrobe |
| AS02.05 | Mandatory constraint identification | Establish mandatory requirements |
| AS02.06 | Outfit generation | Generate or retrieve coordinated candidates |
| AS02.07 | Candidate evaluation | Evaluate compatibility feasibility suitability |
| AS02.08 | Suitable outfit selection | Identify eligible alternatives and support choice |
| AS02.09 | Explanation | Explain composition and decision reasoning |
| AS02.10 | Save or continue result | Preserve or continue eligible decision |

Inputs: occasion, mood, preferences, wardrobe, practical constraints and eligible fashion knowledge. S13 establishes requirements/readiness; M2/M3 context and knowledge; M4 generation, compatibility, feasibility, suitability and preference alignment; M5 independent validation. Preserve reported occasion IDs casual, office, date, party, travel and mood IDs minimal, classic, bold, eclectic; conservative semantic mapping only, unsupported values ignored, incoming event occasion precedes profile defaults. Not exhaustive approved registry. Owned-only uses actual available items; incomplete wardrobe means limitation; inspiration is not ownership; missing required garment identified; unavailable item not immediately feasible; budget uses supported prices only; selected component respected. Mandatory dress code and owned-only requirements precede preferences. Explicit supported exclusions enforced per policy; ordinary dislikes soft treatment; bold tonight situational; unknown fit remains unknown. DQR-01 bounded soft penalty evidence does not authorize new weights, fields, migrations or overrides. Example: navy shirt, beige trousers, brown loafers required, neutral watch optional. If all three required items available, resource feasibility established but fit/compatibility/context still need evaluation; otherwise retrieve alternatives or identify missing components. No purchases or new product integration.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS02 Build Outfit |
| DIM02 Customer problem | Difficulty creating coordinated outfits |
| DIM03 Benefit | Personalized feasible creation |
| DIM04 Entry and interactions | approved builder controls options navigation |
| DIM05 Functions | AS02.01–AS02.10 |
| DIM06 New customer | Acquire relevant occasion style resources |
| DIM07 Returning customer | Reuse preferences wardrobe intentions |
| DIM08 Readiness | Sufficient task and resource information |
| DIM09 Inputs | Occasion mood preferences resources constraints knowledge |
| DIM10 Ownership | S04 objectives S05 wardrobe M4 decisions S16 saved/selected |
| DIM11 Systems | S02–S14 S16–S24 as applicable |
| DIM12 Subsystems | Resource retrieval generation compatibility constraints suitability ranking continuity |
| DIM13 Intelligence | M2–M5 personalized decisions |
| DIM14 Processing | Assemble retrieve generate evaluate validate present |
| DIM15 Rules | Mandatory constraints before soft preferences no fabricated ownership |
| DIM16 Validation | Component integrity feasibility compatibility contextual suitability |
| DIM17 Outputs | Validated candidates and explanation |
| DIM18 Persistence | Eligible trace saved or selected outfit |
| DIM19 Communication | Home/Discover context Wardrobe My Looks |
| DIM20 Outcomes | Usable outfit decision |
| DIM21 Learning | Actual wear and satisfaction inform eligible assistance |
| DIM22 Efficiency | Reuse resources prune invalid candidates |
| DIM23 Security and recovery | Protect wardrobe recover interrupted generation |
| DIM24 Acceptance | Correct constraints personalization feasibility validation continuation |

## 4. AS03 — Scan My Outfit

Understand and improve existing photographed outfits.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS03.01 | Approved camera or image acquisition | Acquire through approved interactions |
| AS03.02 | Image validation | Establish media usability |
| AS03.03 | Garment and appearance observation | Identify supported visible characteristics |
| AS03.04 | Outfit composition understanding | Establish visible components and relationships |
| AS03.05 | Compatibility evaluation | Evaluate coordination |
| AS03.06 | Contextual suitability evaluation | Evaluate relevant requirements |
| AS03.07 | Improvement guidance | Identify supported practical improvements |
| AS03.08 | Uncertainty and limitation handling | Communicate missing information and limitations |

Pipeline: authorized acquisition, permission/file/usability validation, visible observation, composition, customer/occasion context, eligible fashion evaluation, feasible improvements, M5 quality, findings and limitations. Visible navy top and beige trousers are observations subject to lighting; obscured footwear uncertain; exact material, brand, ownership, comfort, occasion and wear history require evidence. Evaluate color, garment compatibility, aesthetic, context, visible fit, practical feasibility, preferences and improvement. No attractiveness scores, unsupported measurements or body judgments. Example: navy top and beige trousers can coordinate; smart-casual suitability depends on details and occasion; footwear unclear, evaluate when identified; fit, material and comfort not established. Reported browser release, real backend, visual model, isolated database and browser E2E passed at historical checkpoint; physical camera not verified; no fresh native or production acceptance.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS03 Scan My Outfit |
| DIM02 Customer problem | Difficulty understanding existing outfit |
| DIM03 Benefit | Grounded evaluation and improvement |
| DIM04 Entry and interactions | approved camera image result interactions |
| DIM05 Functions | AS03.01–AS03.08 |
| DIM06 New customer | Bounded general evaluation |
| DIM07 Returning customer | Apply confirmed context/preferences |
| DIM08 Readiness | Usable media and sufficient context for claims |
| DIM09 Inputs | Authorized image objective context eligible knowledge |
| DIM10 Ownership | S03 observations S20 media M4 evaluation M5 validation |
| DIM11 Systems | S03–S14 S19–S24 as applicable |
| DIM12 Subsystems | Media acquisition observation composition compatibility improvement uncertainty |
| DIM13 Intelligence | M3–M5 M2 conditional |
| DIM14 Processing | Validate observe interpret evaluate improve communicate |
| DIM15 Rules | Separate observation and inference no unsupported judgments |
| DIM16 Validation | Media usability observation support eligibility quality |
| DIM17 Outputs | Supported findings and improvements |
| DIM18 Persistence | Authorized media observations trace |
| DIM19 Communication | Appearance wardrobe Stylist Looks continuity |
| DIM20 Outcomes | Understand and improve outfit |
| DIM21 Learning | Corrections and outcomes eligible evidence |
| DIM22 Efficiency | Reuse valid observations |
| DIM23 Security and recovery | Protect media handle acquisition/provider failure |
| DIM24 Acceptance | Grounded processing uncertainty native verification |

## 5. AS04 — Hairstyle Assistance

Understand and choose achievable hairstyle possibilities.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS04.01 | Relevant appearance information acquisition | Acquire necessary authorized appearance information |
| AS04.02 | Hair and face information interpretation | Interpret supported hair and face information |
| AS04.03 | Hairstyle reference understanding | Retrieve eligible reference identity and characteristics |
| AS04.04 | Personalized suitability evaluation | Evaluate applicable customer/reference relationships |
| AS04.05 | Suitable hairstyle recommendation | Identify supported alternatives |
| AS04.06 | Recommendation explanation | Explain suitability limitations trade-offs |
| AS04.07 | Practical barber guidance where approved | Prepare eligible practical continuation |
| AS04.08 | Save or continue hairstyle decision | Preserve or continue decision |

Use supported hair length, texture, authorized descriptive information, preferences, maintenance, styling effort, lifestyle, workplace requirements, eligible references and professional knowledge. Assess readiness and knowledge eligibility before M2–M4 suitability and M5 validation. DEC-054 permits bounded descriptive development knowledge, not new automated face-shape inference, facial symmetry/attractiveness scoring, biometric recognition, unsupported proportions or customer-facing draft evidence. Reference appeal is not immediate feasibility; length, characteristics, effort and professional assessment matter. Approved barber guidance preserves selected reference identity, supported characteristics, confirmed requirements, practical limitations and maintenance; no invented exact cutting measurements or techniques from unclear images. S17 owns action lifecycle.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS04 Hairstyle Assistance |
| DIM02 Customer problem | Difficulty choosing achievable hairstyle |
| DIM03 Benefit | Grounded hairstyle decision assistance |
| DIM04 Entry and interactions | approved acquisition selection result paths |
| DIM05 Functions | AS04.01–AS04.08 |
| DIM06 New customer | General exploration progressive acquisition |
| DIM07 Returning customer | Reuse valid hair preferences outcomes |
| DIM08 Readiness | Sufficient authorized information for personal claims |
| DIM09 Inputs | Hair eligible appearance references preferences constraints |
| DIM10 Ownership | S03 appearance S07 references S06 knowledge M4 decision S17 plan |
| DIM11 Systems | S02–S14 S16–S24 as applicable |
| DIM12 Subsystems | Appearance interpretation reference retrieval suitability explanation handoff |
| DIM13 Intelligence | M2–M5 personalized decisions |
| DIM14 Processing | Acquire retrieve evaluate validate explain |
| DIM15 Rules | Respect DEC-054 restrictions |
| DIM16 Validation | Supported characteristics feasibility eligibility uncertainty |
| DIM17 Outputs | Alternatives explanation approved guidance |
| DIM18 Persistence | Authorized appearance and decision |
| DIM19 Communication | Discover Me My Looks |
| DIM20 Outcomes | Appropriate hairstyle and practical steps |
| DIM21 Learning | Actual outcomes and corrections |
| DIM22 Efficiency | Reuse observations and metadata |
| DIM23 Security and recovery | Protect media handle insufficient information |
| DIM24 Acceptance | Grounded recommendations bounded inference continuity |

## 6. AS05 — Beard and Grooming Assistance

Choose and maintain practical grooming.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS05.01 | Relevant beard and grooming context | Retrieve relevant authorized context |
| AS05.02 | Appearance compatibility | Evaluate supported appearance relationships |
| AS05.03 | Suitable beard or grooming options | Retrieve or generate eligible alternatives |
| AS05.04 | Practical grooming guidance | Communicate supported practical steps |
| AS05.05 | Maintenance requirements | Establish ongoing requirements |
| AS05.06 | Recommendation explanation | Explain benefits limitations trade-offs |

Consider beard style, hair/beard coordination, grooming routine, maintenance effort and frequency, resources, lifestyle, preferences, corrections and continuity. Combined hairstyle/beard recommendations require M3 applicable relationships, M4 combined evaluation and M5 validation, not concatenation of separate outputs. Provide eligible appearance guidance and supported maintenance information; no medical diagnosis, disease inference from photo, new treatment system or health-profile collection.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS05 Beard and Grooming Assistance |
| DIM02 Customer problem | Difficulty choosing and maintaining grooming |
| DIM03 Benefit | Practical personalized assistance |
| DIM04 Entry and interactions | approved beard/grooming paths |
| DIM05 Functions | AS05.01–AS05.06 |
| DIM06 New customer | General guidance progressive acquisition |
| DIM07 Returning customer | Reuse preferences outcomes |
| DIM08 Readiness | Relevant context for personalized advice |
| DIM09 Inputs | Beard preferences references lifestyle eligible knowledge |
| DIM10 Ownership | S03 appearance S06 knowledge M4 decision S17 maintenance |
| DIM11 Systems | S02–S14 S16–S24 as applicable |
| DIM12 Subsystems | Context compatibility guidance maintenance explanation |
| DIM13 Intelligence | Conditional M2–M5 |
| DIM14 Processing | Assemble identify evaluate validate |
| DIM15 Rules | No unsupported appearance or medical inference |
| DIM16 Validation | Eligibility applicability practicality limitations |
| DIM17 Outputs | Options and maintenance guidance |
| DIM18 Persistence | Authorized context decisions |
| DIM19 Communication | Me Discover action continuity |
| DIM20 Outcomes | Choose and maintain grooming |
| DIM21 Learning | Maintenance experience satisfaction |
| DIM22 Efficiency | Reuse knowledge/context |
| DIM23 Security and recovery | Protect appearance handle missing evidence |
| DIM24 Acceptance | Grounded options practical guidance safe scope |

## 7. AS06 — Appearance Comparison

Understand differences and trade-offs for actual objective.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS06.01 | Alternative selection | Establish alternatives |
| AS06.02 | Comparison objective | Establish decision objective |
| AS06.03 | Relevant comparison criteria | Identify relevant criteria |
| AS06.04 | Personal suitability comparison | Evaluate consistent customer context |
| AS06.05 | Trade-off explanation | Explain advantages limitations differences |
| AS06.06 | Supported decision guidance | Support grounded choice |

Establish distinct identities, objective, mandatory requirements, comparable criteria, consistent evaluation, uncertainty and trade-offs. No universal winner or fabricated scores. Example: interview alternative A formal navy top, dark trousers, brown footwear; B relaxed light top, blue trousers, light footwear. Formal dress requirement potentially matches A and mismatches B; aesthetic classic versus casual; comfort unknown for both; ownership requires verification; suitability depends on actual context. If formal requirement mandatory A may be more relevant; casual environment may differ. Missing evidence is not a low or high score; both may remain reasonable.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS06 Appearance Comparison |
| DIM02 Customer problem | Difficulty choosing alternatives |
| DIM03 Benefit | Understand trade-offs |
| DIM04 Entry and interactions | approved comparison controls/result paths |
| DIM05 Functions | AS06.01–AS06.06 |
| DIM06 New customer | General comparison bounded personalization |
| DIM07 Returning customer | Apply confirmed context consistently |
| DIM08 Readiness | Identifiable alternatives and objective |
| DIM09 Inputs | Alternatives objective criteria context knowledge |
| DIM10 Ownership | Source owners alternatives M4 comparison M5 validation |
| DIM11 Systems | S02–S14 S16–S24 as applicable |
| DIM12 Subsystems | Candidate interpretation criteria suitability ranking explanation |
| DIM13 Intelligence | M3–M5 M2 conditional |
| DIM14 Processing | Establish criteria evaluate explain |
| DIM15 Rules | No universal winner invented evidence |
| DIM16 Validation | Comparable criteria evidence integrity uncertainty |
| DIM17 Outputs | Supported comparison guidance |
| DIM18 Persistence | Eligible comparison and selected decision |
| DIM19 Communication | Discover existing decisions Looks |
| DIM20 Outcomes | Understand trade-offs choose |
| DIM21 Learning | Choice and outcomes separate |
| DIM22 Efficiency | Reuse valid comparable evaluations |
| DIM23 Security and recovery | Protect comparisons recover unavailable alternatives |
| DIM24 Acceptance | Fair comparison correct objective grounded guidance |

## 8. AS07 — Personalized Recommendations

Solve individual appearance objectives with shared decision engine.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS07.01 | Customer objective recognition | Establish actual problem |
| AS07.02 | Relevant context assembly | Assemble reliable applicable context |
| AS07.03 | Knowledge and resource retrieval | Retrieve eligible knowledge references resources |
| AS07.04 | Recommendation generation or retrieval | Identify candidate solutions |
| AS07.05 | Suitability evaluation | Evaluate requirements and relationships |
| AS07.06 | Quality validation | Enforce independent quality |
| AS07.07 | Recommendation explanation | Explain reasoning limitations |

Evaluate objective, mandatory constraints, preferences, supported appearance, occasion/lifestyle, actual resources, compatibility, personal suitability, feasibility, knowledge eligibility, quality and uncertainty. Generated candidate is not a recommendation until evaluated and validated. Example A meets mandatory requirements, proceed; B violates owned-only, exclude; C aesthetic relevant but feasibility uncertain; D supported compatibility/context, proceed to quality validation. Eight strategies: retrieval eligible possibilities; recommendation suitable options; generation coordinated candidates; evaluation existing appearance; comparison alternatives; improvement meaningful changes; planning practical steps; optimization within constraints. No engagement, revenue or unsupported attractiveness optimization.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS07 Personalized Recommendations |
| DIM02 Customer problem | Generic advice fails individual needs |
| DIM03 Benefit | Grounded relevant feasible recommendations |
| DIM04 Entry and interactions | approved recommendation surfaces |
| DIM05 Functions | AS07.01–AS07.07 |
| DIM06 New customer | Bounded recommendations progressive acquisition |
| DIM07 Returning customer | Reuse reliable context resources outcomes |
| DIM08 Readiness | Sufficient information for depth |
| DIM09 Inputs | Objective context constraints resources knowledge references |
| DIM10 Ownership | M2 understanding M3 knowledge M4 decision M5 quality |
| DIM11 Systems | S01–S14 S16–S24 as applicable |
| DIM12 Subsystems | Objective context retrieval generation evaluation validation explanation |
| DIM13 Intelligence | M2–M5 task dependent |
| DIM14 Processing | Establish retrieve/generate evaluate validate communicate |
| DIM15 Rules | No unsupported recommendation or mandatory violation |
| DIM16 Validation | D04 gates and consequences |
| DIM17 Outputs | Validated recommendation explanation limitations |
| DIM18 Persistence | Eligible trace and selected continuation |
| DIM19 Communication | Shared intelligence Home Discover Looks |
| DIM20 Outcomes | Useful decision support |
| DIM21 Learning | Feedback and actual outcomes controlled improvement |
| DIM22 Efficiency | Reuse context select strategy |
| DIM23 Security and recovery | Protect sensitive context reject unsupported fallback |
| DIM24 Acceptance | Relevant feasible grounded validated recommendations |

## 9. AS08 — Result and Action Continuity

Preserve and act on assistance.

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| AS08.01 | Result presentation | Present validated assistance and limitations |
| AS08.02 | Save eligible recommendation | Preserve result via Looks Management |
| AS08.03 | Select appearance decision | Record actual choice |
| AS08.04 | Continue applicable action plan | Transfer eligible context to execution |
| AS08.05 | Preserve relevant context | Maintain valid result/workflow relationships |
| AS08.06 | Acquire eligible feedback | Acquire permitted corrections and outcomes |

Lifecycle meanings: recommended M4/M5, saved S16, selected S16, planned S17, tried/worn S16/S19, evaluated S19, maintained S17, progress/learning S18/M2/M5. Not mandatory sequence or new screens. Present objective, finding, supported reasoning, constraints, feasibility, uncertainty and approved continuation. Feedback: not my style = preference evidence; do not own shirt = resource correction; photo wrong = observation correction; chose hairstyle = selection; got haircut = execution; difficult maintenance = practical outcome; liked wearing = satisfaction; absent feedback = unknown. No automatic equivalence between states.

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | AS08 Result and Action Continuity |
| DIM02 Customer problem | Advice difficult to preserve and execute |
| DIM03 Benefit | Reliable continuation |
| DIM04 Entry and interactions | approved result save selection continuation controls |
| DIM05 Functions | AS08.01–AS08.06 |
| DIM06 New customer | Eligible continuation/account boundaries |
| DIM07 Returning customer | Reuse valid results decisions actions |
| DIM08 Readiness | Eligible result and authorization |
| DIM09 Inputs | Validated result choice context feedback |
| DIM10 Ownership | S16 decisions S17 plans S19 outcomes S18 progress |
| DIM11 Systems | S01–S05 S09–S24 as applicable |
| DIM12 Subsystems | Presentation persistence selection handoff feedback continuity |
| DIM13 Intelligence | No new decision for ordinary save M2/M5 learning |
| DIM14 Processing | Present delegate preserve acquire |
| DIM15 Rules | Distinct recommendation saving selection execution satisfaction |
| DIM16 Validation | Eligibility authorization lifecycle feedback meaning |
| DIM17 Outputs | Preserved decision action or feedback |
| DIM18 Persistence | Authoritative saved selected planned outcome relationships |
| DIM19 Communication | My Looks Home Me intelligence |
| DIM20 Outcomes | Act and learn |
| DIM21 Learning | Eligible outcomes governed learning |
| DIM22 Efficiency | Reuse validated results |
| DIM23 Security and recovery | Protect relationships reconcile interruptions |
| DIM24 Acceptance | Correct lifecycle persistence continuation evidence |

## 10. Supplementary requirements

| ID | Requirement |
| --- | --- |
| AX01 | Preserve existing occasion mapping (existing evidence) |
| AX02 | Preserve conservative mood mapping (existing evidence) |
| AX03 | Preserve event precedence (existing evidence) |
| AX04 | Ignore unsupported profile values (existing evidence) |
| AX05 | Preserve browser integration (existing evidence) |
| AX06 | Physical camera acceptance (unresolved) |
| AX07 | Discover reference evaluation handoff (approved) |
| AX08 | Complete Looks recreation (approved) |
| AX09 | Home Today shared decisions (approved) |
| AX10 | Barber guidance continuation (approved) |
| AX11 | Ordinary dislike treatment (existing policy evidence) |
| AX12 | Separate hard aesthetic exclusions (unresolved) |
| AX13 | Request-scoped override limitations (unresolved) |
| AX14 | DEC-054 boundaries (approved) |
| AX15 | Independent knowledge and recommendation eligibility (approved) |
| AX16 | Guest versus protected operations (approved architecture, exact interactions unresolved) |
| AX17 | Approved result presentation/navigation (approved) |
| AX18 | Separate observations from confirmed facts (elaboration) |
| AX19 | Correction regeneration and version relationships (elaboration) |
| AX20 | Independent functionality during provider failure (elaboration) |

## 11. System and subsystem relationships

| System | Relevant subsystem responsibilities | Activation |
| --- | --- | --- |
| S01 Identity & Account | identity authentication account session ownership isolation | Protected operations |
| S02 Customer Profile | profile preferences lifestyle persistent constraints corrections metadata | Personalization |
| S03 Appearance | attributes hair beard face body/fit media acquisition analysis correction | Appearance-dependent |
| S04 Intention & Context | intention occasion situational constraints lifecycle restoration handoff | Task-dependent |
| S05 Wardrobe | item management classification attributes images availability retrieval relationships consistency | Resource-dependent |
| S06 Fashion Knowledge | taxonomy identity attributes principles relationships context evidence validation lifecycle access | Knowledge-dependent |
| S07 Visual Catalogue | acquisition identity classification metadata knowledge linking quality rights retrieval | Reference-dependent |
| S08 Discovery | personalized exploration categories details related references handoff | Handoff-dependent |
| S09 Customer Understanding M2 | retrieval interpretation preferences behavior situation readiness reliability conflicts context assembly learning | Personalized assistance |
| S10 Fashion Intelligence M3 | concepts attributes retrieval applicability relationships context comparison grounding uncertainty | Knowledge-dependent |
| S11 Decision Engine M4 | formulation retrieval generation constraints compatibility personal suitability contextual suitability preferences ranking selection explanation trace | Decision-dependent |
| S12 Quality & Improvement M5 | input quality knowledge quality constraints recommendation consistency uncertainty completeness outcomes measurement improvement | Applicable quality |
| S13 Workflow Orchestration | routing definition requirements readiness context coordination conditional execution state recovery completion | Workflow-dependent |
| S14 AI Stylist | conversation interpretation assistance mode guidance delegation response explanation handoff continuity | Primary |
| S15 Home Experience | context Today’s Look intentions quick routing progress | Contextual |
| S16 Looks Management | representation saved inspiration selection tried looks lifecycle relationships retrieval consistency | Action-dependent |
| S17 Action & Maintenance | plans barber grooming outfit execution maintenance completion lifecycle | Action-dependent |
| S18 Style Progress | goals habits progress journey calculation synchronization | Outcome-dependent |
| S19 Feedback & Outcomes | acquisition decision feedback execution satisfaction classification history intelligence integration | Evidence-dependent |
| S20 Data & Persistence | customer/domain/knowledge/media data retrieval integrity relationships versioning retention | As required |
| S21 Integration & Providers | internal communication APIs AI providers adapters recovery compatibility | Conditional |
| S22 Application Runtime | initialization navigation state synchronization session network cache lifecycle recovery | Runtime |
| S23 Security & Privacy | authentication authorization isolation sensitive information consent media credentials provider privacy retention audit | Throughout |
| S24 Operations & Reliability | environments deployment configuration monitoring observability analytics backup performance scalability cost incidents release governance | Throughout |

S14 must not duplicate customer model, knowledge or decision engine. S13 coordinates, not owns domain facts; M2 derived understanding not confirmed profile; M3 applied knowledge not independent database; M4 decision not customer choice; M5 quality not autonomous policy; S16 look relationships not ownership; S17 plans not fabricated execution. Subsystem mappings do not replace D03 registry.

| S14 responsibility | Feature coverage |
| --- | --- |
| Conversation | AS01 |
| Request interpretation | AS01, AS07 |
| Assistance mode | AS01–AS07 |
| Customer guidance | AS02–AS07 |
| Workflow delegation | AS01–AS07 |
| Response presentation | AS01, AS08 |
| Explanation | AS01–AS08 as applicable |
| Contextual handoff | AS01, AS02, AS04, AS08 |
| Continuity | AS01, AS08 |

## 12. Intelligence, validation and knowledge eligibility
M2 retrieves only relevant information, distinguishes confirmed/inferred/uncertain/missing/outdated/conflicting, persistent versus situational, assesses readiness and corrections. M3 retrieves eligible concepts, principles and relationships and determines applicability. M4 retrieves/generates, enforces constraints, evaluates compatibility, personal/contextual suitability, preference, ranking and explanation; distinguishes invalid, uncertain and eligible candidates. M5 independently validates and identifies recurring issues; no automatic approval of M4/provider output.

| Operation | M2 | M3 | M4 | M5 |
| --- | --- | --- | --- | --- |
| General fashion definition | 0 | 1 | 0 | 1 |
| Conversation objective recognition | 1 | 0 | 0 | 1 |
| Personalized Build Outfit | 2 | 2 | 2 | 2 |
| General outfit image observation | 0 | 1 | 0 | 2 |
| Outfit suitability evaluation | 1 | 2 | 2 | 2 |
| Personal hairstyle recommendation | 2 | 2 | 2 | 2 |
| General grooming guidance | 0 | 2 | 0 | 2 |
| Personal grooming recommendation | 2 | 2 | 2 | 2 |
| Appearance comparison | 1 | 2 | 2 | 2 |
| Outfit recreation | 2 | 2 | 2 | 2 |
| Personalized improvement | 2 | 2 | 2 | 2 |
| Save validated result | 0 | 0 | 0 | 0 |
| Retrieve existing valid result | 0 | 0 | 0 | 0 |
| Record selection | 0 | 0 | 0 | 0 |
| Interpret eligible feedback | 2 | 0 | 0 | 2 |

2 required logical responsibility; 1 conditional; 0 no new execution ordinarily required. Not necessarily new LLM calls. Authorization, integrity and eligibility always apply.

## 12.1 Quality gates

| ID | Requirement |
| --- | --- |
| QG01 | Input quality: sufficient reliability |
| QG02 | Knowledge quality: eligible applicable evidence |
| QG03 | Mandatory constraints satisfied |
| QG04 | Suitability supported |
| QG05 | Consistency of claims components relationships |
| QG06 | Explanation grounded in evaluation |
| QG07 | Completeness addresses objective |
| QG08 | Uncertainty communicated |

Consequences: pass deliver; pass with limitations deliver supported portion; reevaluate affected processing; request necessary information; reject or bounded fallback. Example: mandatory failure rejects/reevaluates; ineligible knowledge removed or reevaluated; insufficient context prompts or bounds assistance; missing uncertainty corrects communication; all four satisfied still requires other gates. No preference score hides mandatory failure.

Eligible published knowledge only within approved purpose. Reviewed but unreleased not automatically authorized; draft development-only where permitted; unsupported essential claims excluded; invalid/expired reviews revalidate or exclude; missing usage authorization not approved guidance; conflicts resolved by governed applicability; external AI statements validated. DEC-032/033/054 remain; where required, supported essential claims, current review, content-bound usage assessment and separate release authorization all necessary. Providers may support interpretation, observation and generation, not identity, authorization, permanent preferences, publication eligibility, overrides, final quality, production policy or retention/usage.
## 13. Readiness and customer scenarios
Ready: execute; conditionally ready: supported limited assistance; fallback available: eligible alternative; not ready: acquire necessary information or stop. No universal profile percentage. General fashion needs interpretable request and eligible knowledge; general outfit objective/basic requirements; personalized outfit relevant preferences/constraints; owned-only actual wardrobe; scan usable authorized image; contextual scan occasion too; general hair eligible references/knowledge; personalized hair sufficient authorized information; grooming practical context/knowledge; comparison identifiable alternatives/objective; recommendation relevant context/resources; save/select eligible result and authorization; plan valid decision/practical requirements. Example readiness flags: preferences absent limits personalization; wardrobe absent prevents owned-only feasibility; image absent prevents scan; hair context absent may require more information. Other evidence and capability checks still apply.

New customer Arjun requests date outfit without profile or wardrobe: establish session, recognize objective, M2 assess missing context, clarify only material requirements, M3 eligible principles, M4 general alternatives without ownership claims, M5 validate, S14 present inspiration versus feasibility, approved save/choice. Owned-only requires wardrobe information. Returning Arjun opens Build Outfit from Home for interview, minimal/classic, owned-only, past comfort matters. S01/S22/S23 scope; S04/S15 objective; S02 preferences; S05 wardrobe; S19 outcomes; M2 context; M3 knowledge; M4 candidates; M5 validation; S14 presentation; S16 choice; S17 action; S19 experience; S18 progress; M2/M5 learning. A available and relevant proceeds; B missing garment excluded; C available but dress/comfort uncertain limited. Do not repeat reliable questions or apply stale conflicting preferences.
## 14. Data ownership and scope
S01 identity; S02 confirmed profile/persistent preferences; S03 appearance and observations; S04 intention, S04/S13 situational constraints; S05 owned resources; S06 taxonomy/claims; S07 references; S08 exploration; M2 derived understanding; M3 applied knowledge; M4 evaluation/trace; M5 quality consequence; S13 workflow; S14 conversation; S15 Home presentation; S16 saved/selected; S17 plans/maintenance; S18 progress; S19 corrections/outcomes; S20 technical persistence; S21 provider state; S22 runtime; S23 privacy; S24 telemetry. S14 consumes relevant authorized information and delegates updates to owners. Exact tables, storage, API and events later. Persistent classic preference, situational interview, task candidate/mood, historical wear/satisfaction distinct. Confirmed use within scope; inferred permitted reliability; uncertain no strong claim; missing acquire or bound; outdated refresh/limit; conflicting resolve authoritatively. Corrections affect relevant future decisions, not unrelated historical facts.
## 15. Cross-tab communication
Home supplies objective, occasion, constraints; Today and Build share decision capabilities. Discover supplies eligible reference identity, attributes, objective and constraints; popularity/relevance not validated recommendation. My Looks supplies wardrobe, saved/selected, plans/outcomes; delegate saves/selection/actions, no duplicate owned records. Me exposes profile, preferences, appearance and controls; authoritative correction, no conversation shadow profile. No new navigation paths. Combined example: Home objective → Discover reference → Stylist evaluation → M2 context → M3 knowledge → M4 suitability/feasibility → M5 validation → My Looks selection → real execution → S19 feedback → Home/Me eligible progress → future assistance.

## 16. Logical communication contracts

| ID | Requirement |
| --- | --- |
| AC01 | S01 → S14/S13 scope/session eligibility |
| AC02 | S02 → M2 confirmed profile/preferences |
| AC03 | S03 → M2/S13 authorized appearance |
| AC04 | S04 → S13/S14 intention/context |
| AC05 | S05 → M4/S13 actual resources |
| AC06 | S06 → M3 eligible knowledge |
| AC07 | S07 → S13/M3 reference identity/attributes |
| AC08 | S08 → S13/S14 Discover handoff |
| AC09 | S14 → S13 interpreted objective |
| AC10 | S13 → M2 context request |
| AC11 | M2 → S13/M4 task understanding |
| AC12 | S13 → M3 knowledge request |
| AC13 | M3 → M4 applied knowledge |
| AC14 | S13 → M4 strategy requirements resources |
| AC15 | M4 → M5 candidate evaluation evidence |
| AC16 | M5 → S13/M4 consequence limitations |
| AC17 | S13 → S14 validated result/fallback |
| AC18 | S14 → S13 clarification/continuation |
| AC19 | S14/S13 → S03 observation/correction |
| AC20 | S14/S13 → S02 authorized preference update |
| AC21 | S14/S13 → S04 intention |
| AC22 | S15 ↔ S13/S14 Home/Today continuity |
| AC23 | S14 → S16 save |
| AC24 | S14 → S16 selection |
| AC25 | S16 → S13/S14 saved/selected context |
| AC26 | S13/S14 → S17 action |
| AC27 | S14/S17 → S19 corrections/outcomes |
| AC28 | S19 → M2/M5 learning evidence |
| AC29 | S18 → S14 progress |
| AC30 | S20/S21 ↔ S13/S14 persistence/providers |
| AC31 | S22/S23 ↔ S13/S14 runtime/privacy/isolation |
| AC32 | S24 ↔ S13/S14 monitoring/recovery |

All contracts enforce scope, ownership, eligibility, version, privacy and recovery. No uncontrolled writes, new endpoints or physical schemas.

## 17. Execution stages

| ID | Requirement |
| --- | --- |
| CE01 | Feature activation |
| CE02 | Objective recognition |
| CE03 | Requirements |
| CE04 | Readiness |
| CE05 | Resources |
| CE06 | Knowledge |
| CE07 | Strategy execution |
| CE08 | Validation |
| CE09 | Communication |
| CE10 | Persistence |
| CE11 | Action and outcome |
| CE12 | Learning |

Execute only necessary stages.
## 18. Learning and efficiency
Customer evidence → S19 classification → M5 quality → M2 reliability → authorized correction/derived update → future assistance. Rejection investigate reason, not blanket dislike; garment correction updates observation; occasion situational; confirmed preference authoritative; save interest; selection choice; wear execution; discomfort practical outcome; satisfaction eligible positive outcome; no feedback unknown. M5/S24 recurring failures (unsuitable results, constraints, incomplete explanations, resource assumptions) require evidence, regression, versioning, authorization; no autonomous policy rewrite. S06 governs knowledge gaps/conflicts, no invented or auto-published claims.

Retrieve eligible existing knowledge for simple questions, reuse conversation, simplest adequate interpretation, prune infeasible outfit candidates, reuse valid observations/hair context/reference metadata/comparable evaluations, reevaluate affected components only, deterministic save, reuse valid results, preserve independent capabilities, process relevant permitted feedback. Illustrative funnel: 100 candidates × 60% resource feasible = 60; × 50% constraints = 30; × 80% evidence = 24 for deeper evaluation; not actual thresholds or required order. Other hypothetical counts use floor at each step. Concurrent requests, changed objectives, repeats, interrupted media and stale responses must not overwrite newer state. Reuse only while context/resources/eligibility/constraints valid. Performance, cache lifetimes, routing, concurrency and infrastructure unresolved.
## 19. Security and privacy
Correct authenticated scope, private conversation, relevant authorized profile/appearance, private media access/storage, camera permissions/control, observation uncertainty/purpose, wardrobe ownership, private decisions, authorized saved relationships, minimum permitted provider data, no credential leakage in response/log/client, no restricted knowledge leakage, permitted feedback/learning, authoritative retention/deletion, minimize sensitive logs, invalidate previous account state, approved analytics. Uploaded images not public Discover references, training data or catalogue assets; outfit evaluation not permission for unrelated facial inference/profiling. Provider retention/deletion per approved contracts. Example A uploads then signs out, B signs in: late A result/media/context must never appear for B; reject/isolate/recover only correct scope.

## 20. Failure recovery

| ID | Requirement |
| --- | --- |
| AF01 | Uninterpretable request: clarify or bound |
| AF02 | Missing objective: establish context |
| AF03 | Missing preferences: limit personalization |
| AF04 | Conflicting information: resolve |
| AF05 | Outdated context: refresh or limit |
| AF06 | Missing wardrobe: no owned feasibility claim |
| AF07 | Unavailable item: exclude/reevaluate |
| AF08 | No feasible candidates: communicate no fabricated ownership |
| AF09 | Mandatory violation: reject/reevaluate |
| AF10 | Camera denied: approved alternatives |
| AF11 | Acquisition interrupted: recover or valid input |
| AF12 | Invalid image: reject |
| AF13 | Poor image quality: limit or request |
| AF14 | Uncertain observation: preserve uncertainty |
| AF15 | Visual provider unavailable: no fabricated findings |
| AF16 | Language provider unavailable: preserve independent capabilities |
| AF17 | Ineligible knowledge: exclude |
| AF18 | Withdrawn reference: revalidate/remove |
| AF19 | Missing hair context: limit suitability |
| AF20 | Unsupported grooming inference: omit |
| AF21 | Comparison alternative unavailable: limit/recover |
| AF22 | M5 failure: appropriate consequence |
| AF23 | Changed objective: invalidate/reevaluate |
| AF24 | Late response: prevent overwrite |
| AF25 | Interrupted save: reconcile actual persistence |
| AF26 | Duplicate save/selection: preserve integrity |
| AF27 | Invalid plan handoff: reject/recover |
| AF28 | Network interruption: preserve valid state |
| AF29 | Account switch: reject previous scope |
| AF30 | Restart: restore eligible state |
| AF31 | Deleted information: respect deletion and validity |
| AF32 | Feedback unavailable: unknown outcome |

Provider outage may leave eligible knowledge retrieval, existing valid results, saving and wardrobe available; new provider-dependent generation/conversation limited or unavailable. Actual dependencies determine availability; no outage acceptance claimed.

## 21. Production requirements
Monitor conversation/generation/evaluation/media/handoff failures; trace workflows and quality without unnecessary sensitive data; analytics distinguish request/result/selection/execution/satisfaction; responsive efficient processing; concurrent scalability; avoid unnecessary provider cost; preserve data relationships; approved environment configuration; provider compatibility; compatible frontend/backend/model deployment; authorized backup/recovery; isolation and authorization; native Android and iOS camera/permissions and approved interactions; evidence and release authorization. Browser acceptance does not replace native. No vendor, model, numerical threshold or release authorized.

## 22. Acceptance scenarios (future verification, not passed tests)

| ID | Requirement |
| --- | --- |
| AA01 | Interpret supported requests |
| AA02 | Preserve conversation context |
| AA03 | Recognize actual objective |
| AA04 | Acquire only necessary missing information |
| AA05 | Reuse reliable information |
| AA06 | Activate approved workflow |
| AA07 | Distinguish general knowledge and personalized decisions |
| AA08 | Ground responses |
| AA09 | Preserve conversation continuation |
| AA10 | Do not persist situational requests as preferences |
| AA11 | Preserve occasion selection |
| AA12 | Preserve mood requirements |
| AA13 | Apply supported profile mappings |
| AA14 | Preserve event precedence |
| AA15 | Ignore unsupported profile values |
| AA16 | Retrieve actual wardrobe |
| AA17 | Enforce owned-only |
| AA18 | Distinguish mandatory constraints and preferences |
| AA19 | Preserve ordinary dislike treatment |
| AA20 | Generate coordinated candidates |
| AA21 | Evaluate compatibility and context |
| AA22 | Explain feasible alternatives and limitations |
| AA23 | Preserve save/continuation |
| AA24 | No invented ownership/availability |
| AA25 | Approved image acquisition |
| AA26 | Respect camera permissions/fallback |
| AA27 | Reject invalid media |
| AA28 | Identify supported visible characteristics |
| AA29 | Separate observation/inference |
| AA30 | Establish composition |
| AA31 | Evaluate compatibility |
| AA32 | Apply occasion |
| AA33 | Ground improvements |
| AA34 | Communicate obscured/uncertain information |
| AA35 | Handle visual provider failure without fabrication |
| AA36 | Verify physical camera/native separately |
| AA37 | Acquire relevant authorized appearance |
| AA38 | Interpret supported hair |
| AA39 | Respect DEC-054 |
| AA40 | Retrieve eligible hairstyle references |
| AA41 | Distinguish inspiration/suitability |
| AA42 | Evaluate maintenance/feasibility |
| AA43 | Provide supported personalized hairstyles |
| AA44 | Explain suitability/limitations |
| AA45 | Preserve barber guidance scope |
| AA46 | Preserve hairstyle save/continuation |
| AA47 | Retrieve authorized grooming context |
| AA48 | Evaluate appearance compatibility |
| AA49 | Provide eligible grooming options |
| AA50 | Ground practical guidance |
| AA51 | Preserve maintenance |
| AA52 | Explain trade-offs |
| AA53 | Avoid medical/physical inference |
| AA54 | Preserve hair/beard coordination |
| AA55 | Identify alternatives |
| AA56 | Recognize comparison objective |
| AA57 | Comparable criteria |
| AA58 | Respect mandatory requirements |
| AA59 | Consistent customer context |
| AA60 | Distinguish missing evidence from poor suitability |
| AA61 | Explain trade-offs |
| AA62 | Supported guidance without certainty fabrication |
| AA63 | Recognize recommendation objective |
| AA64 | Assemble reliable context |
| AA65 | Retrieve eligible knowledge/resources |
| AA66 | Select strategy |
| AA67 | Distinguish candidates/recommendations |
| AA68 | Enforce constraints |
| AA69 | Separate personal/contextual suitability |
| AA70 | Evaluate feasibility |
| AA71 | Independent M5 |
| AA72 | Ground explanation/uncertainty |
| AA73 | Present eligible claims |
| AA74 | Save through S16 |
| AA75 | Distinguish save/selection |
| AA76 | Preserve action continuation |
| AA77 | Preserve context/relationships |
| AA78 | Acquire permitted corrections/feedback |
| AA79 | Distinguish execution/delivery |
| AA80 | Unknown absent feedback |
| AA81 | Activate applicable M2–M5 only |
| AA82 | Enforce knowledge publication/usage |
| AA83 | Prevent draft leakage |
| AA84 | Preserve Home/Today |
| AA85 | Preserve Discover evaluation context |
| AA86 | Preserve Complete Looks recreation |
| AA87 | Authoritative wardrobe |
| AA88 | Reflect Me corrections |
| AA89 | Separate dislikes/exclusions |
| AA90 | S19/M2/M5 learning |
| AA91 | Protect private media/conversation |
| AA92 | Prevent unauthorized provider transfer |
| AA93 | Reject previous account late result |
| AA94 | Prevent stale overwrite |
| AA95 | Reconcile interrupted persistence |
| AA96 | Handle duplicate save/selection |
| AA97 | Preserve independent capabilities in outage |
| AA98 | Respect retention/deletion |
| AA99 | Verify Android/iOS |
| AA100 | Require production evidence/authorization |

## 23. Safeguards

| ID | Requirement |
| --- | --- |
| AR01 | Preserve approved UI/UX |
| AR02 | Preserve existing functionality |
| AR03 | No duplicate decision engine |
| AR04 | No independent customer model |
| AR05 | Respect authoritative ownership |
| AR06 | Distinguish confirmed/inferred |
| AR07 | Relevant authorized context only |
| AR08 | Task-specific readiness |
| AR09 | No unnecessary profile completion |
| AR10 | No repeated reliable acquisition |
| AR11 | Preserve explicit objective |
| AR12 | Persistent versus situational preferences |
| AR13 | Approved builder semantics |
| AR14 | Event precedence |
| AR15 | No unsupported mappings |
| AR16 | Mandatory versus ordinary preferences |
| AR17 | Dislikes versus hard exclusions |
| AR18 | No unauthorized overrides |
| AR19 | No fabricated ownership |
| AR20 | No unsupported feasibility |
| AR21 | Generation versus validated recommendation |
| AR22 | Observation versus inference |
| AR23 | No invented image characteristics |
| AR24 | Preserve uncertainty |
| AR25 | Protect appearance media |
| AR26 | Respect DEC-054 |
| AR27 | No facial attractiveness/symmetry scoring |
| AR28 | No biometric recognition |
| AR29 | No unsupported medical inference |
| AR30 | Eligible knowledge only |
| AR31 | Prevent draft leakage |
| AR32 | Independent quality |
| AR33 | No hidden constraint violations |
| AR34 | Ground explanations |
| AR35 | Comparison consistency/uncertainty |
| AR36 | Recommendation/save/selection distinct |
| AR37 | Selection versus execution |
| AR38 | Execution versus satisfaction |
| AR39 | Authoritative action/maintenance |
| AR40 | Approved navigation/handoff |
| AR41 | Relevant authorized transfer only |
| AR42 | Prevent stale overwrite |
| AR43 | Customer isolation |
| AR44 | Avoid unnecessary AI/provider operations |
| AR45 | Governed learning |
| AR46 | No autonomous policy changes |
| AR47 | Evidence before implementation completion claims |
| AR48 | No release authorization by specification |

## 24. Unresolved differences

| ID | Requirement |
| --- | --- |
| AU01 | Exact approved screen/section inventory — D05 reconciliation |
| AU02 | Conversation entry/controls — D05 |
| AU03 | History/persistence — D05/D06 |
| AU04 | Builder option registry — D05 |
| AU05 | Current occasion/mood mapping — implementation audit |
| AU06 | Owned-only/resource controls — D05 |
| AU07 | Constraint/preference precedence — D05/D06 |
| AU08 | Hard aesthetic exclusion representation — policy/audit |
| AU09 | Request-scoped override contract — policy |
| AU10 | Scan camera/image interactions — D05 |
| AU11 | Physical Android camera — native verification |
| AU12 | Physical iOS camera — native verification |
| AU13 | Scan observation/result schema — D06 |
| AU14 | Hairstyle entry paths — D05 |
| AU15 | Hair/face acquisition boundaries — governance |
| AU16 | Hairstyle suitability methodology — D04/D05 |
| AU17 | Barber entry/presentation/destination — D05-R1.7 |
| AU18 | Beard/grooming interactions — D05 |
| AU19 | Comparison controls/criteria — D05 |
| AU20 | Ranking/scoring methodology — audit |
| AU21 | Result/save/selection/regeneration — D05 |
| AU22 | Discover evaluation/recreation contracts — D05-R1.7 |
| AU23 | Home objective/Today contracts — D05-R1.7 |
| AU24 | Guest/account conversion — D07 |
| AU25 | Decision/media/API/persistence schemas — D06 |
| AU26 | Provider configuration/capabilities — D08 |
| AU27 | Performance/reliability/cost thresholds — D08 |
| AU28 | Current branch implementation production readiness — audit |

## 25. Evidence versus expected functionality and reconciliation
Conversation, hair, beard, comparison and action responsibilities are established product architecture, not proof of implementation. Build Outfit mappings and Scan browser E2E have historical implementation reports; native camera remains open. Wardrobe integration and saved-outfit wear migration evidence must preserve actual resource and execution relationships. Barber guidance has Discover-related evidence; exact paths unresolved. Module 4 decision work and knowledge governance support shared validated decisions, not universal production completion. DQR-01 ordinary dislike partial evidence, distinct hard exclusions and request overrides unresolved. S16 saving, S17 execution and S19 outcomes require authoritative persistence and evidence; D02/D04 learning governed. Do not classify absent inventory as absent functionality or prototype as production completion. Historical register conflict, original D03 reconciliation and exact tab names remain unresolved.

## 26. Coverage and status
8 families, 58 inherited entries, 192 dimension mappings, 24 system relationships, 9 S14 areas, 20 supplementary requirements, 32 communication contracts, 100 acceptance scenarios, 48 safeguards, 32 recovery scenarios, 28 unresolved areas. Home 27 + Discover 47 + Stylist 58 = 132/227 (58.1%) inherited functions defined and approved, not implementation completion. My Looks 44 and Me 51 pending, then cross-feature integration and final reconciliation. Interactive examples represented as textual scenarios. Local AA identifiers assigned for acceptance scenarios. This is a reconstructed Markdown specification with consolidated wording, not a verbatim transcript. No repository changes or new implementation authorization.


---

## Annex — 05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md

# D05-R1.5 — Complete My Looks Functional Architecture

FANSIVIBE — Expected Product Definition. Founder-approved; documentation only. Preserve D01–D04, D05-R1.1–R1.4, all existing functionality and approved UI/UX. No repository, implementation, database, infrastructure, new screens or release authorization. My Looks is a logical responsibility grouping; existing Wardrobe naming and placement remain unresolved. E = reported existing evidence; A = inherited approved requirement; F = approved functional elaboration; U = unresolved difference. Historical reports are not current implementation verification. D03 registry reconciliation and historical decision-register conflicts remain open.

## 1. Purpose and evidence
Home establishes needs; Discover explores possibilities; AI Stylist evaluates and creates decisions; My Looks preserves resources, decisions, actions and experiences; Me exposes customer information and control. S05, S16 and S17 own the primary responsibilities; S19 classifies actual outcomes, S18 owns progress, M2/M5 consume eligible evidence. Preserve DEC-012 saving versus wear, DEC-013 saved-look distinctions, UX-P03 garment extraction primarily in Wardrobe. OUT-03V reported migration `0049_saved_outfit_wear.py`, nullable `wardrobe_wear_groups.saved_look_id`, FK `fk_wardrobe_wear_groups_saved_look` ON DELETE SET NULL, index `ix_wardrobe_wear_groups_user_saved_look_worn_at`. Preserve optional saved-look association and applicable wear history subject to deletion policy; current repository not re-audited. No new physical schema is approved.

## 2. Feature families and architecture dimensions

### ML01 — Saved Looks

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| ML01.01 | Save visual inspiration | Preserve eligible visual references |
| ML01.02 | Save generated looks | Preserve eligible generated results |
| ML01.03 | Retrieve saved looks | Retrieve authorized saved representations |
| ML01.04 | View saved-look details | Present source, components and decision context |
| ML01.05 | Preserve source relationships | Maintain reference, decision and resource relationships |
| ML01.06 | Remove saved representation | Remove saved relationship without unintended deletion |
| ML01.07 | Continue relevant assistance | Resume approved evaluation or recreation |

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | ML01 Saved Looks |
| DIM02 Customer problem | Difficulty retaining possibilities |
| DIM03 Benefit | Organized inspiration and result continuity |
| DIM04 Entry and interactions | Approved save, retrieve, detail and removal interactions |
| DIM05 Functions | ML01.01–ML01.07 |
| DIM06 New customer | Approved guest/account saving boundaries |
| DIM07 Returning customer | Retrieve authorized saved relationships |
| DIM08 Readiness | Eligible source and authorization |
| DIM09 Inputs | Reference/result identity, source context and customer action |
| DIM10 Ownership | S16 saved relationships, source owners retain facts |
| DIM11 Systems | S01,S05–S08,S11–S14,S16,S19–S24 |
| DIM12 Subsystems | Representation, saving, retrieval, relationships, consistency |
| DIM13 Intelligence | No new decision for ordinary saving, conditional intelligence for continuation |
| DIM14 Processing | Validate source, authorize, persist and retrieve |
| DIM15 Rules | Saving is not ownership, selection, execution or satisfaction |
| DIM16 Validation | Source identity, authorization, eligibility, integrity |
| DIM17 Outputs | Saved representation, detail or continuation |
| DIM18 Persistence | Saved relationship and necessary source metadata |
| DIM19 Communication | Discover, Home, Stylist, S16 |
| DIM20 Outcomes | Revisit and continue possibilities |
| DIM21 Learning | Interest evidence only |
| DIM22 Efficiency | Reuse references/results without regeneration |
| DIM23 Security and recovery | Isolation and interrupted-save reconciliation |
| DIM24 Acceptance | Correct saving, retrieval, removal and continuity |

### ML02 — Selected Looks

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| ML02.01 | Select appearance decision | Record explicit choice |
| ML02.02 | Retrieve selected looks | Retrieve authorized selected decisions |
| ML02.03 | Maintain decision context | Preserve objective, source and evaluation |
| ML02.04 | Evaluate current feasibility | Assess current achievability |
| ML02.05 | Continue selected decision | Transfer eligible practical context |
| ML02.06 | Update selection state | Reflect authorized choice changes |

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | ML02 Selected Looks |
| DIM02 Customer problem | Difficulty acting on chosen appearance |
| DIM03 Benefit | Choice-to-execution continuity |
| DIM04 Entry and interactions | Approved selection and continuation interactions |
| DIM05 Functions | ML02.01–ML02.06 |
| DIM06 New customer | Eligible selection under account boundaries |
| DIM07 Returning customer | Retrieve previous/current decisions |
| DIM08 Readiness | Identifiable decision and authorization, feasibility separate |
| DIM09 Inputs | Choice, source, objective, resources |
| DIM10 Ownership | S16 selection, S04 intention, S05 resources, M4/M5 evaluation |
| DIM11 Systems | S01–S05,S07,S09–S17,S19–S24 |
| DIM12 Subsystems | Selection, relationships, retrieval, feasibility, lifecycle |
| DIM13 Intelligence | Conditional M2–M5 reevaluation, no new execution for ordinary selection |
| DIM14 Processing | Validate identity, record choice, preserve context, assess continuation |
| DIM15 Rules | Selection is not wear, ownership or satisfaction |
| DIM16 Validation | Authority, identity, current feasibility |
| DIM17 Outputs | Selected decision and continuation |
| DIM18 Persistence | Selection relationship and history |
| DIM19 Communication | Stylist, Home, Wardrobe, Action Plans |
| DIM20 Outcomes | Act on actual choice |
| DIM21 Learning | Choice evidence distinct from experience |
| DIM22 Efficiency | Reevaluate affected requirements only |
| DIM23 Security and recovery | Prevent unauthorized changes and stale overwrite |
| DIM24 Acceptance | Correct selection, retrieval, changes and feasibility |

### ML03 — Wardrobe

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| ML03.01 | Add owned item | Establish authorized owned record |
| ML03.02 | Approved item image acquisition | Acquire approved garment images |
| ML03.03 | Item classification | Establish supported taxonomy |
| ML03.04 | Item attribute management | Maintain supported characteristics |
| ML03.05 | View wardrobe items | Present authorized resources |
| ML03.06 | Retrieve relevant wardrobe resources | Supply applicable available resources |
| ML03.07 | Edit item information | Apply customer corrections |
| ML03.08 | Manage availability | Maintain availability |
| ML03.09 | Remove item | Remove or retire under lifecycle rules |
| ML03.10 | Maintain outfit relationships | Preserve garment/outfit relationships |
| ML03.11 | Record applicable wear information | Maintain actual wear relationships |

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | ML03 Wardrobe |
| DIM02 Customer problem | Difficulty organizing and using actual resources |
| DIM03 Benefit | Resource-aware assistance |
| DIM04 Entry and interactions | Approved acquisition, viewing, editing and removal |
| DIM05 Functions | ML03.01–ML03.11 |
| DIM06 New customer | Empty wardrobe and progressive acquisition |
| DIM07 Returning customer | Maintain existing resources |
| DIM08 Readiness | Operation-specific, owned-only requires available resources |
| DIM09 Inputs | Item information, images, corrections, availability, wear |
| DIM10 Ownership | S05 resource authority, S06 taxonomy, S20 persistence, S19 outcomes |
| DIM11 Systems | S01–S07,S09–S14,S16–S24 |
| DIM12 Subsystems | Item management, classification, attributes, images, availability, retrieval, relationships, consistency |
| DIM13 Intelligence | Conditional M3/M5 classification, M2–M5 personalized decisions |
| DIM14 Processing | Acquire, validate, classify, correct, persist, retrieve, maintain |
| DIM15 Rules | No fabricated ownership, attributes, availability or wear |
| DIM16 Validation | Ownership, taxonomy, reliability, media, integrity |
| DIM17 Outputs | Authoritative resources and availability |
| DIM18 Persistence | Identities, attributes, images, relationships, history |
| DIM19 Communication | Home, Stylist, Discover recreation, Looks, Me |
| DIM20 Outcomes | Feasible decisions using actual resources |
| DIM21 Learning | Eligible wear, corrections and outcomes |
| DIM22 Efficiency | Reuse classifications, filter early, minimize image processing |
| DIM23 Security and recovery | Private images, isolation, interrupted operation recovery |
| DIM24 Acceptance | Correct acquisition, classification, retrieval, editing, availability, relationships |

### ML04 — Action Plans

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| ML04.01 | Create applicable action plan | Establish eligible practical steps |
| ML04.02 | Retrieve action requirements | Retrieve resources and prerequisites |
| ML04.03 | Barber guidance | Preserve supported hairstyle guidance |
| ML04.04 | Grooming guidance | Preserve supported grooming instructions |
| ML04.05 | Outfit execution guidance | Establish outfit preparation requirements |
| ML04.06 | Maintain action state | Maintain accurate progress |
| ML04.07 | Record completion | Record actual completion |
| ML04.08 | Continue interrupted action | Restore valid incomplete action |

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | ML04 Action Plans |
| DIM02 Customer problem | Difficulty translating decisions into action |
| DIM03 Benefit | Practical execution |
| DIM04 Entry and interactions | Approved guidance and plan interactions |
| DIM05 Functions | ML04.01–ML04.08 |
| DIM06 New customer | Eligible guidance without unnecessary profile |
| DIM07 Returning customer | Continue existing actions |
| DIM08 Readiness | Eligible decision/objective and practical information |
| DIM09 Inputs | Decision, references, requirements, resources, evidence |
| DIM10 Ownership | S17 action, S16 decision, S05 resources, S19 outcomes |
| DIM11 Systems | S02–S07,S09–S14,S16–S24 |
| DIM12 Subsystems | Planning, barber, grooming, outfit execution, completion, lifecycle |
| DIM13 Intelligence | Conditional M2–M5 planning, ordinary completion no new recommendation |
| DIM14 Processing | Establish requirements, steps, state and continuation |
| DIM15 Rules | Plans are not execution, guidance supported |
| DIM16 Validation | Eligibility, feasibility, identity, completion evidence |
| DIM17 Outputs | Guidance, state, continuation |
| DIM18 Persistence | Action relationships and history |
| DIM19 Communication | Stylist, Selected Looks, Home, Tried Looks, Maintenance |
| DIM20 Outcomes | Act on decision |
| DIM21 Learning | Actual completion and difficulties |
| DIM22 Efficiency | Reuse validated guidance, update affected actions |
| DIM23 Security and recovery | Protect plans, restore interrupted actions |
| DIM24 Acceptance | Correct guidance, state, completion, continuity |

### ML05 — Tried Looks

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| ML05.01 | Record actual trial | Establish supported actual trial |
| ML05.02 | Record outfit wear | Preserve actual wear and garment relationships |
| ML05.03 | Retrieve tried-look history | Retrieve authorized history |
| ML05.04 | Maintain relevant look relationships | Preserve source, decision and resource relationships |
| ML05.05 | Acquire satisfaction evidence | Acquire permitted satisfaction |
| ML05.06 | Preserve actual outcome context | Maintain actual circumstances |

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | ML05 Tried Looks |
| DIM02 Customer problem | Difficulty learning from actual experiences |
| DIM03 Benefit | Reliable history and outcomes |
| DIM04 Entry and interactions | Approved wear, trial, history and feedback interactions |
| DIM05 Functions | ML05.01–ML05.06 |
| DIM06 New customer | Empty history until evidence |
| DIM07 Returning customer | Retrieve genuine experiences |
| DIM08 Readiness | Actual supported event and authorization |
| DIM09 Inputs | Trial/wear evidence, resources, context, feedback |
| DIM10 Ownership | S16 tried relationships, S05 wear association, S19 outcomes |
| DIM11 Systems | S01–S05,S09,S12–S14,S16–S24 |
| DIM12 Subsystems | Tried looks, wear relationships, history, feedback, classification |
| DIM13 Intelligence | No new recommendation for wear, M2/M5 learning |
| DIM14 Processing | Validate event, preserve relationships, record and classify |
| DIM15 Rules | Save/selection not wear, wear not satisfaction |
| DIM16 Validation | Event, ownership, relationships, duplicate handling |
| DIM17 Outputs | Actual history and classified outcomes |
| DIM18 Persistence | Event records and historical relationships |
| DIM19 Communication | Wardrobe, Stylist, Home progress, Me, learning |
| DIM20 Outcomes | Understand actual experience |
| DIM21 Learning | Actual evidence without overgeneralization |
| DIM22 Efficiency | Deterministic persistence and reuse |
| DIM23 Security and recovery | Protect history, reconcile interrupted/duplicate submissions |
| DIM24 Acceptance | Correct wear, history, relationships and outcomes |

### ML06 — Maintenance

| ID | Exact inherited label | Expected responsibility |
| --- | --- | --- |
| ML06.01 | Retrieve maintenance requirements | Retrieve eligible ongoing requirements |
| ML06.02 | Relevant hair maintenance | Support hairstyle maintenance |
| ML06.03 | Relevant grooming maintenance | Support beard/grooming maintenance |
| ML06.04 | Maintain approved action continuity | Continue approved activities |
| ML06.05 | Record maintenance completion | Record actual completion |
| ML06.06 | Provide eligible progress evidence | Supply eligible S18 evidence |

| Dimension | Functional specification |
| --- | --- |
| DIM01 Identity | ML06 Maintenance |
| DIM02 Customer problem | Difficulty sustaining appearance |
| DIM03 Benefit | Ongoing continuity |
| DIM04 Entry and interactions | Approved maintenance and completion interactions |
| DIM05 Functions | ML06.01–ML06.06 |
| DIM06 New customer | Eligible general requirements |
| DIM07 Returning customer | Continue valid activities |
| DIM08 Readiness | Relevant appearance and eligible requirements |
| DIM09 Inputs | Appearance, guidance, lifestyle, action state, completion |
| DIM10 Ownership | S17 maintenance, S03 appearance, S19 outcomes, S18 progress |
| DIM11 Systems | S02–S04,S06,S09–S14,S16–S24 |
| DIM12 Subsystems | Hair, grooming, maintenance, completion, progress |
| DIM13 Intelligence | Conditional M2–M5 new guidance/reevaluation |
| DIM14 Processing | Retrieve requirements, continue, record completion, provide evidence |
| DIM15 Rules | No fabricated completion or unauthorized automation |
| DIM16 Validation | Knowledge eligibility, applicability, completion integrity |
| DIM17 Outputs | Guidance and actual activity state |
| DIM18 Persistence | Maintenance relationships and history |
| DIM19 Communication | Stylist, Action Plans, Home, Me |
| DIM20 Outcomes | Sustain appearance |
| DIM21 Learning | Actual effort and experience |
| DIM22 Efficiency | Reuse guidance, refresh affected requirements |
| DIM23 Security and recovery | Protect activity, restore continuity |
| DIM24 Acceptance | Correct requirements, completion and progress |

## 3. Detailed lifecycle and resource rules
Saved inspiration establishes interest, generated outfit saving preserves a result, saved recommendation preserves guidance; none establishes ownership, suitability, choice or execution. S07 owns reference, S06 knowledge, M4 decision, M5 eligibility, S16 saved relationship, S05 garment, S20 persistence. Withdrawn sources or changed context require accurate historical versus current usability distinction. Removing saved relationship must not delete original reference, unrelated decisions, wardrobe or actual wear. Snapshot and duplicate semantics unresolved.

Selection is explicit customer choice, not automatic top rank. Customer may choose a nonrecommended alternative; preserve choice and limitations. Example: three saved interview outfits, one selected, navy shirt and charcoal trousers available, brown formal shoes unavailable. Preserve selection and communicate incomplete feasibility; offer eligible alternative through approved workflow. Revalidate affected requirements when occasion, hair or resources change.

Wardrobe acquisition: authorized image or customer information → integrity validation → supported extraction/regions → observation → eligible taxonomy → attribute interpretation → approved review/correction → establish ownership → persist item/media relationships. Exact cropping, multi-garment and review controls unresolved; image containing multiple garments does not establish ownership of all. Logical information groups: stable identity, customer ownership, category/subtype, color/pattern/visible characteristics, material/fit/size only when reliable, eligible style/formality, practical comfort/usage, availability, media, reliability, relationships and history. These are not approved fields or physical schema. Confirmed navy shirt is authoritative; dark blue observation may be affected by lighting; cotton suggestion unconfirmed; customer correction authoritative; unseen size unknown. Ownership and availability separate: navy shirt, beige trousers, brown loafers available; white shirt owned but unavailable; black blazer saved inspiration only. Three available owned resources; still evaluate compatibility and suitability. Filter relevant resources before provider processing; do not send all images. Distinguish available, unavailable, uncertain, inspiration and external references. Edits preserve identity and relationships; removal does not imply never owned/worn; retention/deletion rules govern.

Action plans translate choice into practical steps: hairstyle reference and supported description/barber guidance, beard/grooming requirements, outfit components/preparation, improvement objective. Example: preserve hairstyle reference, review supported characteristics, confirm practical requirements with barber, complete haircut, report actual result. First two steps completed does not establish haircut; completion does not establish satisfaction. Logical states established/pending/in progress/completed/interrupted/no longer applicable are not new visible controls. No booking, purchases, reminders or external integrations authorized.

Tried Looks: establish actual event → validate look/resource relationships → preserve history → acquire permitted comfort/practicality/satisfaction → S19 classification → S18/M2/M5. Logical relationships customer, wear group, actual wardrobe components, optional saved look, decision context, occurrence, separate outcome. Physical schema unresolved except reported migration. Example Monday office outfit worn/comfortable; Wednesday casual worn/outcome unknown; Friday interview selected only. Two actual events, one reported outcome. Repeated genuine wear distinct from duplicate retries. No feedback means unknown.

Maintenance: supported hair/beard/grooming requirements, practical effort and lifestyle, actual completion, reevaluation on appearance change, eligible S18 evidence. No clothing-care expansion, laundry automation, repair services, booking or autonomous schedules. S18 alone interprets progress.

Lifecycle meanings: inspiration/recommendation → saved → selected → planned → tried/worn → evaluated → maintained → progress/learning. Not mandatory sequence or screens. Wardrobe lifecycle independent: add, classify, correct, unavailable, available, remove. Example evidence combinations: saved only establishes interest; selected establishes choice independently; planned establishes practical intention; worn establishes execution; positive/negative satisfaction requires actual experience and reported outcome; missing feedback unknown. Preparation not wear; removal not erasure of unrelated history. No automatic permanent preference from satisfaction.

| ID | Requirement |
| --- | --- |
| MX01 | Preserve DEC-012 saving-versus-wear (A) |
| MX02 | Preserve DEC-013 saved-look distinctions (A) |
| MX03 | Preserve existing saved-outfit wear relationship (E) |
| MX04 | Preserve nullable saved-look association (E) |
| MX05 | Preserve migration 0049 behavior pending verification (E) |
| MX06 | Garment extraction primarily Wardrobe (A) |
| MX07 | Reconcile extraction/review interactions (U) |
| MX08 | Distinguish ownership and availability (F) |
| MX09 | Preserve classification and attribute corrections (A/F) |
| MX10 | Distinguish observation and confirmed information (F) |
| MX11 | Preserve Home resource integration (A) |
| MX12 | Preserve Stylist owned-resource integration (A) |
| MX13 | Preserve Discover inspiration/recreation (A) |
| MX14 | Prevent fabricated ownership from saved references (F) |
| MX15 | Preserve applicable historical wear after source changes (E/F) |
| MX16 | Distinguish repeated wear from duplicate submissions (F) |
| MX17 | Independent completion and satisfaction (A/F) |
| MX18 | Authoritative Home/Me progress consistency (A) |
| MX19 | Reconcile naming/placement (U) |
| MX20 | Preserve independent operations during provider failure (F) |

## 4. Systems and subsystem relationships

| ID | Requirement |
| --- | --- |
| S01 | Identity & Account: customer scope, authentication, account/session, ownership, isolation, lifecycle |
| S02 | Customer Profile: preferences, lifestyle, constraints, corrections, metadata |
| S03 | Appearance: attributes, hair, beard, body/fit, media, correction |
| S04 | Intention & Context: objective, occasion, constraints, lifecycle, restoration, handoff |
| S05 | Wardrobe: authoritative resources and availability |
| S06 | Fashion Knowledge: taxonomy, identity, attributes, principles, relationships, context, evidence, validation, lifecycle, access |
| S07 | Visual Catalogue: identity, classification, metadata, knowledge links, quality, rights, retrieval |
| S08 | Discovery: retrieval, details, related references, handoff |
| S09 | M2 Customer Understanding: retrieval, preferences, behavior, readiness, reliability, conflicts, context, learning |
| S10 | M3 Fashion Intelligence: concepts, attributes, retrieval, applicability, relationships, grounding, uncertainty |
| S11 | M4 Decision Engine: retrieval, generation, constraints, compatibility, suitability, ranking, selection, explanation, trace |
| S12 | M5 Quality & Improvement: input/knowledge quality, constraints, recommendation validation, consistency, uncertainty, outcomes, improvement |
| S13 | Workflow Orchestration: routing, requirements, readiness, context, coordination, state, recovery, completion |
| S14 | AI Stylist: guidance, delegation, response, explanation, handoff, continuity |
| S15 | Home Experience: context, Today, intentions, quick assistance, progress |
| S16 | Looks Management: saved, selected, tried relationships |
| S17 | Action & Maintenance: practical lifecycle |
| S18 | Style Progress: goals, habits, overview, journey, calculation, sync |
| S19 | Feedback & Outcomes: acquisition, decision feedback, execution, satisfaction, classification, history, intelligence integration |
| S20 | Data & Persistence: customer/domain data, media, retrieval, integrity, relationships, versioning, retention, deletion |
| S21 | Integration & Providers: communication, APIs, AI, adapters, recovery, compatibility |
| S22 | Application Runtime: initialization, navigation, state, sync, session, network, cache, lifecycle, recovery |
| S23 | Security & Privacy: authentication, authorization, isolation, sensitive information, consent, media, credentials, provider privacy, retention, audit |
| S24 | Operations & Reliability: environments, deployment, configuration, monitoring, observability, analytics, backup, performance, scalability, cost, incidents, release governance |

### S05 primary responsibilities

| ID | Requirement |
| --- | --- |
| S05-R01 | Item management: add/edit/retrieve/remove |
| S05-R02 | Classification: supported categories |
| S05-R03 | Attributes: supported characteristics |
| S05-R04 | Images: authorized acquisition/relationships |
| S05-R05 | Availability: current usability |
| S05-R06 | Retrieval: relevant resources |
| S05-R07 | Relationships: outfit/wear |
| S05-R08 | Consistency: resource integrity |

### S16 primary responsibilities

| ID | Requirement |
| --- | --- |
| S16-R01 | Look representation: inspiration/decisions |
| S16-R02 | Saved inspiration: ML01 |
| S16-R03 | Selection: ML02 |
| S16-R04 | Tried looks: ML05 |
| S16-R05 | Lifecycle: distinct meanings |
| S16-R06 | Relationships: source/decision/resource |
| S16-R07 | Retrieval: authorized history |
| S16-R08 | Consistency: no contradictions |

### S17 primary responsibilities

| ID | Requirement |
| --- | --- |
| S17-R01 | Action plans: ML04 |
| S17-R02 | Barber guidance: ML04.03 |
| S17-R03 | Beard and grooming: ML04.04/ML06.03 |
| S17-R04 | Outfit execution: ML04.05 |
| S17-R05 | Maintenance: ML06 |
| S17-R06 | Completion: ML04.07/ML06.05 |
| S17-R07 | Lifecycle: state/continuity |

## 5. Intelligence, readiness and data authority
M2 interprets saved interest, selected choice, owned resource context, actual wear behavior, repeated usage patterns, discomfort, satisfaction and maintenance difficulty without equating ownership with liking. M3 applies eligible taxonomy, attributes, relationships and guidance; model labels not automatically approved. M4 evaluates feasibility, recreation, optimization and recommendations using actual resources. M5 validates classification, decisions, uncertainty and evidence. Preserve knowledge eligibility, publication and usage authorization; draft-only knowledge not customer-facing. No new intelligence for ordinary save, retrieve, select, availability edit, wear or maintenance completion, or existing valid guidance. Manual item addition conditional M3/M5; AI classification M3/M5; personalized feasibility/recreation/new action guidance M2–M5; eligible outcome interpretation M2/M5. Authorization and integrity always required.

Readiness is task-specific: ready, conditionally ready, fallback available, not ready. Save needs eligible source/authorization; retrieve authorized scope; select identifiable decision and explicit choice; add item ownership and information; image classification usable authorized image/capability; edit authorized resource/correction; owned-only creation relevant available resources; plan eligible decision/practical requirements; wear supported actual event; satisfaction actual experience/permitted evidence; maintenance valid requirements/context. Example authorized customer with eligible reference but no wardrobe or actual event can save, cannot establish owned-only feasibility or wear; adding resources enables resource readiness, actual event enables evidence assessment. Other requirements still apply.

Data authority: S01 identity; S02 confirmed preferences; S03 appearance; S04 objective; S05 item identity, attributes, availability, media relationship with S20, wear association coordinated with S16/S19; S06 taxonomy/knowledge; S07 reference; S08 discovery state; M2 derived understanding; M3 applied knowledge; M4 generated decision; M5 quality consequence; S13 workflow; S14 conversation; S15 Home presentation; S16 saved/selected/tried relationships; S17 action/maintenance; S18 progress; S19 actual outcomes; S20 physical persistence; S21 provider capability; S22 runtime; S23 privacy; S24 telemetry. Canonical physical wear-event owner unresolved D06; single consistent meaning required. Scopes persistent (item), situational (interview), task (classification review), historical (wear). Reliability confirmed, inferred, uncertain, missing, outdated, conflicting: use within scope, preserve provenance, limit claims, acquire necessary facts, refresh, resolve by authoritative correction.

## 6. Cross-tab communication
Home consumes resources for Today and S18 progress; no duplicate wardrobe/history. Discover supplies eligible reference identity; recreation uses actual resources and shared intelligence; product saving not ownership or commerce. Stylist retrieves resources and decisions, delegates saving/selection/action/outcome, reuses valid results. Me consumes customer information and authoritative progress, applies S23/S20 controls; no independent wardrobe/history. No new navigation paths.

| ID | Requirement |
| --- | --- |
| MC01 | S01 → S05/S16/S17: authorized scope |
| MC02 | S02 → M2/S13: confirmed preferences |
| MC03 | S03 → S17/S13: appearance context |
| MC04 | S04 → S16/S17: objective/context |
| MC05 | S06 → S05/M3: eligible taxonomy/attributes |
| MC06 | S07 → S16: reference identity |
| MC07 | S08 → S16: save inspiration |
| MC08 | S16 → S08/S13: reference continuation |
| MC09 | S14/M4 → S16: eligible result |
| MC10 | S16 → S14/S13: saved/selected context |
| MC11 | S14 → S16: customer selection |
| MC12 | S05 → S13/M4: available resources |
| MC13 | S15/S13 → S05: Home retrieval |
| MC14 | S14/S13 → S05: Stylist retrieval |
| MC15 | S21 → S05: supported extraction/classification |
| MC16 | M3/M5 → S05/S13: interpretation/validation |
| MC17 | S05 → M2: resource context |
| MC18 | S05 → S16: resource relationship changes |
| MC19 | S16 → S05: saved outfit associations |
| MC20 | S16/S13 → S17: selected decision continuation |
| MC21 | S17 → S16: action state/relationship |
| MC22 | S05/S16 → S19: actual wear/trial |
| MC23 | S17 → S19: actual completion |
| MC24 | S16/S17 → S19: satisfaction/correction |
| MC25 | S19 → M2/M5: eligible learning |
| MC26 | S19/S17 → S18: progress evidence |
| MC27 | S18 → S15/Me: authoritative progress |
| MC28 | S02/S03 → S13/S17: correction/applicability |
| MC29 | S20 ↔ S05/S16/S17: persistence/integrity |
| MC30 | S22 ↔ S05/S16/S17: runtime/sync/recovery |
| MC31 | S23 ↔ S05/S16/S17: privacy/authorization/deletion |
| MC32 | S24 ↔ S05/S16/S17: monitoring/reliability/recovery |

All contracts respect customer scope, ownership, eligibility, version validity, privacy and recovery; not API or event bus designs. Execution stages: activation, objective, requirements, readiness, resources, knowledge, execution, validation, communication, persistence, actual action/outcome, learning. Simple operations use only necessary stages.

## 7. Customer scenarios
New Arjun: empty history and wardrobe; explore hairstyle/outfit; save eligible reference; add actual clothes; classify/correct; Stylist retrieves resources and M2–M5 evaluates; explicit selection; practical preparation; actual wear; reports comfort; S19 classifies, M2/M5 learn, S18 interprets progress. No invented history or full profile prerequisite.
Returning Arjun: 24 owned, 19 available, 12 saved, 8 actual wear events (hypothetical). Interview objective; prior selected outfit but formal shoes unavailable; previous comfort positive. S01/S22/S23 restore scope, S04/S15 objective, S16 selection, S05 resources, S19 outcomes, M2 context, M3 knowledge, M4 feasibility, M5 validation, S14 alternatives, S16 choice, S17 preparation, S05/S16/S19 wear, S19 satisfaction, S18 progress, M2/M5 learning. Preserve choice and identify missing component; do not require reentry or regeneration of valid data.
Discover recreation: reference → save → request owned-only recreation → retrieve actual resources → M2–M5 evaluate → select → prepare → actual wear/outcome. Hairstyle: eligible recommendation → choice → barber guidance → actual haircut → tried history → maintenance → eligible Me/Home update → future assistance. Selection alone does not update actual hair; S03 authority required.

## 8. Learning, progress and efficiency
S19 acquisition/classification → M5 evidence quality → M2 relevant understanding → authorized correction or derived understanding → future assistance. Saved interest not ownership/satisfaction; choice not wear; owned item not liked; repeated wear potential usage; positive experience not universal success; negative experience not hard exclusion; correction not unrelated profile change; maintenance completion not satisfaction; absent feedback unknown. Example wear counts navy 8, white 4, blue 3, grey 2, black 1: navy highest recorded frequency, potentially useful resource, not proof favorite color or permanent rank boost; availability/work/laundry/convenience/incomplete reporting may explain. No new weights or thresholds. M5/S24 identify unavailable-resource recommendations, classification errors, broken relationships, duplicates, impractical plans; improvements need evidence, regression, versioning, authorization. S06 governs knowledge gaps; no private image dataset or automatic publication.
S18 alone determines progress from resource organization, exploration, decision, actual completion, execution, experience and maintenance evidence. No arbitrary points or claims of appearance improvement from saves; Home/Me consistent.
Deterministic save/retrieve/select/manual item/edit/availability/history/wear/completion; reuse valid guidance and evaluations, filter before deeper evaluation, process necessary authorized images only. Example 100 owned ×80% available =80; ×40% relevant=32; ×75% constraints=24; floor at each stage. Hypothetical not performance; filtering does not replace composition, compatibility, suitability or quality. Concurrent availability changes invalidate stale feasibility; older classification cannot overwrite correction. Cache lifetimes, concurrency mechanisms, new indexes and thresholds unresolved.

## 9. Security, privacy and production
Correct customer scope, private wardrobe/garment/appearance images, saved/selected decisions, personal plans, wear history, maintenance routines, feedback permitted use, minimal authorized provider transfer, derived media protected, logs without unnecessary sensitive content, credentials protected, retention/deletion, account switching invalidation, approved analytics and learning. Garment photo not public catalogue; person/home interior protected; extraction not unrelated inference, biometric recognition or profiling. Remove saved relationship versus item lifecycle versus image deletion versus wear deletion versus account deletion distinct. Nullable FK not indefinite retention permission; privacy/deletion take precedence.
Production: monitor resource/media/relationship/action failures; trace without unnecessary sensitive content; analytics distinguish lifecycle meanings; integrity, sync, responsive retrieval, growing histories, minimize provider cost, media reliability, provider compatibility, compatible deployment, backup/recovery, isolation, native Android/iOS permissions and interactions, verification/release authorization. No new vendor, infrastructure, redesign or numerical threshold.

## 10. Failure recovery

| ID | Requirement |
| --- | --- |
| MF01 | Saved reference unavailable: accurate limitation and eligible history |
| MF02 | Duplicate save: reconcile without unintended duplication |
| MF03 | Interrupted save: determine persistence outcome |
| MF04 | Ineligible result: reject unsupported save/continuation |
| MF05 | Selected decision unavailable: accurate limitation |
| MF06 | Selection changes: prevent stale overwrite |
| MF07 | Outfit infeasible: reevaluate affected resources |
| MF08 | Image permission denied: approved alternatives |
| MF09 | Upload interrupted: recover or request valid input |
| MF10 | Invalid image: reject |
| MF11 | Extraction unavailable: preserve independent operations |
| MF12 | Uncertain classification: preserve uncertainty/correction |
| MF13 | Unsupported attribute: no fabricated fact |
| MF14 | Duplicate add: reconcile identity |
| MF15 | Edit conflicts with older result: preserve correction |
| MF16 | Item unavailable: exclude/reevaluate |
| MF17 | Removal affects outfit: preserve integrity/history |
| MF18 | Retrieval fails: no fabricated empty/available inventory |
| MF19 | No relevant owned resources: feasibility limitation |
| MF20 | Outdated guidance: refresh/limit |
| MF21 | Interrupted completion: reconcile state |
| MF22 | Invalid plan relationship: reject/recover |
| MF23 | Duplicate wear: prevent false event |
| MF24 | Saved look removed after wear: preserve applicable history |
| MF25 | Missing wear evidence: no execution |
| MF26 | Missing satisfaction: unknown |
| MF27 | Maintenance context changes: reevaluate |
| MF28 | Network interruption: preserve valid state |
| MF29 | Account switch: reject previous-account response |
| MF30 | Restart: restore authorized valid state |
| MF31 | Deleted information: respect deletion/relationships |
| MF32 | Provider unavailable: preserve independent deterministic operations |

Example provider outage: existing wardrobe, saved looks, wear recording, availability update and existing maintenance guidance potentially available; new extraction/classification limited. Depends on independent dependencies; no outage acceptance claimed.

## 11. Acceptance scenarios (future verification, not passed tests)

| ID | Requirement |
| --- | --- |
| MA01 | Save eligible visual inspiration |
| MA02 | Save generated looks without regeneration |
| MA03 | Retrieve authorized saved looks |
| MA04 | Correct saved details |
| MA05 | Preserve source/decision relationships |
| MA06 | Distinguish inspiration from ownership |
| MA07 | Remove save without source deletion |
| MA08 | Handle withdrawn references |
| MA09 | Prevent duplicate saved relationships |
| MA10 | Continue with correct saved context |
| MA11 | Record explicit choice |
| MA12 | Retrieve authorized selections |
| MA13 | Preserve objective/source |
| MA14 | Distinguish recommendation and selection |
| MA15 | Evaluate current feasibility |
| MA16 | Preserve choice when feasibility changes |
| MA17 | Continue practical actions |
| MA18 | Update selection without execution |
| MA19 | Add actual owned resource |
| MA20 | Approved image acquisition |
| MA21 | Respect permissions/privacy |
| MA22 | Reject unusable images |
| MA23 | Preserve extraction responsibility |
| MA24 | Eligible taxonomy |
| MA25 | Distinguish observations and confirmed attributes |
| MA26 | Preserve corrections |
| MA27 | Retrieve authorized items |
| MA28 | Retrieve relevant available resources |
| MA29 | Distinguish ownership/availability |
| MA30 | Prevent fabricated ownership |
| MA31 | Edit without duplicate identity |
| MA32 | Remove per lifecycle |
| MA33 | Preserve outfit relationships |
| MA34 | Preserve history after availability changes |
| MA35 | Record wear relationships |
| MA36 | Prevent stale classification overwrite |
| MA37 | Create eligible plans |
| MA38 | Retrieve requirements |
| MA39 | Supported barber guidance |
| MA40 | Eligible grooming guidance |
| MA41 | Outfit preparation |
| MA42 | Accurate action state |
| MA43 | Actual completion |
| MA44 | Restore interrupted actions |
| MA45 | Distinguish preparation/execution |
| MA46 | Handle outdated guidance |
| MA47 | Record actual trial |
| MA48 | Record actual wear |
| MA49 | Preserve wear-group relationships |
| MA50 | Allow optional saved-look association |
| MA51 | Preserve saved-outfit wear |
| MA52 | Retrieve authorized history |
| MA53 | Distinguish genuine repeat and duplicate |
| MA54 | Preserve history after save removal |
| MA55 | Acquire permitted satisfaction |
| MA56 | Unknown absent feedback |
| MA57 | Retrieve ongoing requirements |
| MA58 | Hair maintenance |
| MA59 | Grooming maintenance |
| MA60 | Continue valid actions |
| MA61 | Actual maintenance completion |
| MA62 | Reevaluate changed context |
| MA63 | Supply progress evidence |
| MA64 | No unauthorized automatic maintenance |
| MA65 | Authoritative Today resources |
| MA66 | Owned resources for Build Outfit |
| MA67 | Discover identity in save/recreation |
| MA68 | Stylist result/selection context |
| MA69 | Applicable M2–M5 only |
| MA70 | S19 and M2/M5 outcome routing |
| MA71 | Consistent Home/Me progress |
| MA72 | Knowledge eligibility/validation |
| MA73 | Prevent cross-customer access |
| MA74 | Protect private images |
| MA75 | Reject previous-account responses |
| MA76 | Reconcile interrupted operations |
| MA77 | Independent operations during provider failure |
| MA78 | Retention/deletion/account lifecycle |
| MA79 | Verify Android/iOS |
| MA80 | Require production evidence and release authorization |

## 12. Safeguards

| ID | Requirement |
| --- | --- |
| MR01 | Preserve approved UI/UX |
| MR02 | Preserve existing functionality |
| MR03 | No silent rename/relocation |
| MR04 | Authoritative customer information |
| MR05 | S05 owns resources |
| MR06 | S16 owns saved/selected |
| MR07 | S17 owns action/maintenance |
| MR08 | S18 owns progress |
| MR09 | S19 owns classified outcomes |
| MR10 | Saved inspiration distinct from ownership |
| MR11 | Ownership distinct from availability |
| MR12 | Recommendation distinct from choice |
| MR13 | Selection distinct from execution |
| MR14 | Preparation distinct from wear |
| MR15 | Wear distinct from satisfaction |
| MR16 | Unknown absent feedback |
| MR17 | No fabricated resources |
| MR18 | No invented attributes |
| MR19 | Observation distinct from confirmed |
| MR20 | Preserve corrections |
| MR21 | Eligible taxonomy/knowledge |
| MR22 | Protect private media |
| MR23 | No unauthorized media repurpose |
| MR24 | Source/decision integrity |
| MR25 | Saved-outfit wear relationships |
| MR26 | Genuine repeat distinct from duplicate |
| MR27 | Historical meaning after changes |
| MR28 | Retention/deletion |
| MR29 | Task-specific readiness |
| MR30 | No unnecessary profile/wardrobe completion |
| MR31 | Approved handoffs |
| MR32 | Minimal authorized information |
| MR33 | Prevent stale overwrite |
| MR34 | Customer isolation |
| MR35 | Avoid unnecessary AI |
| MR36 | Independent capabilities during failures |
| MR37 | Governed actual-evidence learning |
| MR38 | No autonomous policy changes |
| MR39 | Evidence before completion claim |
| MR40 | No release authorization by specification |

## 13. Unresolved areas

| ID | Requirement |
| --- | --- |
| MU01 | Exact approved screen/section inventory — D05-R1.8 |
| MU02 | Visible naming/placement — D05-R1.8 |
| MU03 | Saved types/organization — D05 |
| MU04 | Save/duplicate semantics — D05/D06 |
| MU05 | Snapshots/withdrawn source — D06 |
| MU06 | Selection controls/lifecycle — D05 |
| MU07 | Acquisition/edit interactions — D05 |
| MU08 | Extraction/cropping/review — D05 |
| MU09 | Category taxonomy — D05/D06 |
| MU10 | Attributes/allowed values — D06 |
| MU11 | Reliability/correction contracts — D06 |
| MU12 | Availability states/interactions — D05/D06 |
| MU13 | Removal/history/media deletion — D06 |
| MU14 | Outfit relationships/versioning — D06 |
| MU15 | Current migration 0049 status — audit |
| MU16 | Canonical wear ownership/duplicates — D06 |
| MU17 | Tried/satisfaction interactions — D05/D07 |
| MU18 | Barber/grooming/outfit plan presentation — D05-R1.7 |
| MU19 | Maintenance scope/controls/continuity — D05 |
| MU20 | Guest/account conversion — D07 |
| MU21 | Cross-tab handoffs — D05-R1.7/D06 |
| MU22 | Progress/learning policies — D04/D06 |
| MU23 | Numerical performance/reliability/media/retention — D08/governance |
| MU24 | Current implementation/native readiness — audit |

## 14. Reconciliation and coverage
Existing evidence: Wardrobe tab and UI, Discover/Looks saving, saved-outfit work, UX-P03 extraction design, OUT-03V migration/wear work, Discover/Stylist barber guidance, production isolation work. Approved architecture: selection, classification/attributes/availability, action plans, grooming, maintenance, learning, progress. Expected complete responsibilities are the detailed requirements above, not claims of missing or finished implementation. Current native acceptance outstanding. No repository audit performed. Preserve original D03 registry reconciliation and independent DEC-054/FD-P04D-01 decision history conflict. No commerce expansion, new screens, new provider or implementation authorized.

Coverage: six families, 44 inherited entries, 144 dimension mappings, 24 systems, 23 primary subsystem areas (8+8+7), 20 supplementary requirements, 32 communication contracts, 80 acceptance scenarios, 40 safeguards, 32 recovery scenarios, 24 unresolved areas, M2–M5. Approved inherited coverage 176/227 (77.5%); Me 51 pending; then cross-feature integration and complete reconciliation. This is functional documentation, not implementation completion. Interactive examples represented textually. Wording consolidated; exact full prose equivalence not independently certified.


---

## Annex — 06_ME_FUNCTIONAL_ARCHITECTURE.md

# D05-R1.6 — Complete Me Functional Architecture

FANSIVIBE — Expected Product Definition. Founder approved; documentation only. Preserve D01–D04, D05-R1.1–R1.5, existing functionality and approved UI/UX. E = historical implementation evidence; A = inherited approval; F = founder-approved functional elaboration; U = unresolved. No implementation, migration, new screens, providers or release authorization. Me versus Profile naming remains unresolved.

## 1. Purpose and preservation
Me is the customer-facing access, understanding, correction and control experience, not the entire customer model or an independent intelligence engine. Home acquires needs and intentions; Discover interests; Stylist requirements and decisions; My Looks resources and actual experiences; Me confirmed information and privacy choices. Authoritative domain systems retain facts; M2 assembles relevant derived understanding; M3 supplies eligible knowledge; M4 makes supported decisions; M5 validates and governs improvement. S20 persists; S23 enforces privacy. No five separate customer models. Preserve approved layouts, placement, navigation and interactions; eight families are logical responsibilities, not eight new screens. D02 governs acquisition, reliability and readiness; D03 authority; D04 intelligence and learning. Home and Me share S18 progress; Discover uses relevant preferences; Stylist uses customer context; My Looks supplies actual resources and outcomes. Historical Build Outfit profile-option mapping and Discover personalization work must be preserved and audited, not assumed complete. IA-P01 uses Profile while D01 uses Me. DQR-01 reported bounded soft dislike penalty, missing distinct hard aesthetic exclusion field and blocked request-scoped override; no migration or scoring change authorized. DEC-054 bounded descriptive face knowledge remains draft-only, no new inference, suitability, symmetry, attractiveness or unsupported proportion analysis. DEC-032/033 knowledge eligibility and FD-P04D-01 backup policy evidence remain intact; historical decision-register conflict and original D03 registry reconciliation remain open.

## 2. Families and dimensions

### ME01 — Profile

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME01.01 | Retrieve customer profile | Retrieve authorized current information |
| ME01.02 | Present confirmed information | Present established facts without misrepresenting inference |
| ME01.03 | Edit approved profile information | Apply authorized changes to supported fields |
| ME01.04 | Validate customer updates | Validate values permissions meaning and constraints |
| ME01.05 | Maintain relevant information freshness | Identify information requiring updating |
| ME01.06 | Propagate authorized corrections | Make accepted corrections available to dependent systems |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME01 Profile |
| DIM02 Customer problem | Fragmented inaccurate or outdated information |
| DIM03 Benefit | Reliable controllable information |
| DIM04 Entry and interactions | Approved Profile viewing and editing |
| DIM05 Functions | ME01.01–ME01.06 |
| DIM06 New customer | Partial information and progressive acquisition |
| DIM07 Returning customer | Retrieve established current information |
| DIM08 Readiness | Authorization and operation-specific requirements |
| DIM09 Inputs | Confirmed information edits and reliability metadata |
| DIM10 Ownership | S01–S04 and applicable domain owners |
| DIM11 Systems | S01–S04 S09 S12 S13 S20–S24 |
| DIM12 Subsystems | Profile correction reliability context integrity authorization |
| DIM13 Intelligence | M2/M5 conditional, no new decision for retrieval/editing |
| DIM14 Processing | Retrieve validate update propagate refresh affected context |
| DIM15 Rules | No fabricated facts duplicate authority or unauthorized changes |
| DIM16 Validation | Identity values authority freshness conflicts |
| DIM17 Outputs | Accurate authorized Profile |
| DIM18 Persistence | Authoritative records and correction history |
| DIM19 Communication | Relevant information across five tabs |
| DIM20 Outcomes | Useful correct customer information |
| DIM21 Learning | Explicit corrections improve understanding |
| DIM22 Efficiency | Refresh affected dependencies only |
| DIM23 Security and recovery | Isolation protected updates stale-write prevention |
| DIM24 Acceptance | Correct retrieval editing validation propagation |

### ME02 — Style DNA

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME02.01 | Retrieve relevant style understanding | Retrieve eligible derived understanding |
| ME02.02 | Present established style characteristics | Present supported characteristics and limitations |
| ME02.03 | Distinguish confirmed and inferred information | Preserve evidence meaning and reliability |
| ME02.04 | Reflect eligible preference evidence | Incorporate relevant permitted evidence |
| ME02.05 | Update understanding after relevant corrections | Reconcile understanding after authoritative changes |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME02 Style DNA |
| DIM02 Customer problem | Difficulty understanding evolving style |
| DIM03 Benefit | Transparent useful understanding |
| DIM04 Entry and interactions | Approved Style DNA presentation and correction |
| DIM05 Functions | ME02.01–ME02.05 |
| DIM06 New customer | Limited understanding without fabrication |
| DIM07 Returning customer | Current eligible derived understanding |
| DIM08 Readiness | Sufficient eligible evidence per characteristic |
| DIM09 Inputs | Preferences behavior decisions resources corrections outcomes |
| DIM10 Ownership | M2 derived, domain owners retain facts |
| DIM11 Systems | S02–S06 S08–S12 S16 S19–S24 |
| DIM12 Subsystems | Preference behavior reliability conflicts learning validation |
| DIM13 Intelligence | M2 primary M3/M5 conditional M4 separate decisions only |
| DIM14 Processing | Retrieve interpret reconcile present |
| DIM15 Rules | No unsupported labels or inference promoted to fact |
| DIM16 Validation | Provenance reliability consistency permitted use |
| DIM17 Outputs | Eligible style understanding |
| DIM18 Persistence | Authorized derived information provenance freshness |
| DIM19 Communication | Home Discover Stylist consume relevant understanding |
| DIM20 Outcomes | Understand and correct style information |
| DIM21 Learning | Governed eligible evidence updates |
| DIM22 Efficiency | Reuse valid understanding recompute affected characteristics |
| DIM23 Security and recovery | Prevent unauthorized profiling and stale representations |
| DIM24 Acceptance | Evidence distinctions corrections evolving understanding |

### ME03 — Preferences

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME03.01 | Preferred aesthetics | Maintain supported aesthetics |
| ME03.02 | Appearance and clothing preferences | Maintain supported appearance preferences |
| ME03.03 | Colour preferences | Maintain supported colours |
| ME03.04 | Occasion preferences | Maintain preferred occasion contexts |
| ME03.05 | Comfort and practical preferences | Maintain practical and comfort requirements |
| ME03.06 | Dislikes and applicable exclusions | Distinguish dislikes and authorized hard exclusions |
| ME03.07 | Preference correction | Apply explicit corrections |
| ME03.08 | Preference update propagation | Propagate current preferences |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME03 Preferences |
| DIM02 Customer problem | Misunderstood preferences cause irrelevant decisions |
| DIM03 Benefit | Relevant assistance respecting requirements |
| DIM04 Entry and interactions | Approved preference controls |
| DIM05 Functions | ME03.01–ME03.08 |
| DIM06 New customer | Optional progressive acquisition |
| DIM07 Returning customer | Retrieve established preferences |
| DIM08 Readiness | Missing preferences need not block general help |
| DIM09 Inputs | Explicit preferences dislikes exclusions corrections eligible evidence |
| DIM10 Ownership | S02 confirmed M2 inferred S04 situational |
| DIM11 Systems | S02 S04 S06 S08–S15 S19–S24 |
| DIM12 Subsystems | Preferences constraints correction interpretation ranking validation |
| DIM13 Intelligence | M2 interprets M3/M4 apply M5 validates |
| DIM14 Processing | Validate classify persist propagate apply |
| DIM15 Rules | Distinguish ordinary preferences hard constraints temporary requirements |
| DIM16 Validation | Values scope conflicts policy |
| DIM17 Outputs | Current authorized preference context |
| DIM18 Persistence | Confirmed preferences separate from derived evidence |
| DIM19 Communication | Home Discover Stylist |
| DIM20 Outcomes | Better relevant recommendations |
| DIM21 Learning | Feedback without silently rewriting explicit preferences |
| DIM22 Efficiency | Normalize supported values reuse context |
| DIM23 Security and recovery | Prevent unauthorized changes stale application |
| DIM24 Acceptance | Preference meaning propagation ranking exclusion |

### ME04 — Appearance Information

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME04.01 | Hair information | Maintain supported hair characteristics |
| ME04.02 | Beard information | Maintain supported beard characteristics |
| ME04.03 | Face information | Maintain authorized bounded face information |
| ME04.04 | Body and fit information | Maintain supported body and fit information |
| ME04.05 | Approved appearance photograph management | Manage authorized media through approved interactions |
| ME04.06 | Appearance observations | Preserve supported observations and reliability |
| ME04.07 | Customer corrections | Apply authorized corrections |
| ME04.08 | Information freshness | Maintain applicable current context |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME04 Appearance Information |
| DIM02 Customer problem | Inaccurate outdated appearance context |
| DIM03 Benefit | Reliable appearance-specific help |
| DIM04 Entry and interactions | Approved appearance and media interactions |
| DIM05 Functions | ME04.01–ME04.08 |
| DIM06 New customer | Acquire only necessary authorized information |
| DIM07 Returning customer | Reuse valid information refresh affected characteristics |
| DIM08 Readiness | Task-specific appearance evidence |
| DIM09 Inputs | Confirmed information images observations corrections |
| DIM10 Ownership | S03 appearance S20 media S23 privacy |
| DIM11 Systems | S01–S04 S06–S07 S09–S14 S17 S19–S24 |
| DIM12 Subsystems | Hair beard face body fit media observation correction freshness |
| DIM13 Intelligence | M2 interpretation M3 knowledge M5 validation M4 decisions |
| DIM14 Processing | Acquire validate observe where authorized classify correct retrieve |
| DIM15 Rules | No unsupported inference or desired appearance as fact |
| DIM16 Validation | Media quality provenance reliability consent applicability |
| DIM17 Outputs | Authorized current appearance |
| DIM18 Persistence | Facts observations media relationships |
| DIM19 Communication | Hair grooming outfit maintenance discovery |
| DIM20 Outcomes | Grounded appearance assistance |
| DIM21 Learning | Corrections and actual changes improve understanding |
| DIM22 Efficiency | Reuse observations avoid repeated image processing |
| DIM23 Security and recovery | Private media authorized use interrupted acquisition |
| DIM24 Acceptance | Information reliability corrections media protection |

### ME05 — Style Progress

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME05.01 | Retrieve authoritative progress | Retrieve current eligible S18 progress |
| ME05.02 | Relevant goals and milestones | Present established goals and milestones |
| ME05.03 | Action-based progress | Reflect eligible actual activities |
| ME05.04 | Outcome-based progress | Reflect supported actual outcomes |
| ME05.05 | Progress history where approved | Retrieve authorized historical progress |
| ME05.06 | Consistency with Home | Maintain Home consistency |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME05 Style Progress |
| DIM02 Customer problem | Difficulty understanding actual development |
| DIM03 Benefit | Truthful progress visibility |
| DIM04 Entry and interactions | Approved progress interactions |
| DIM05 Functions | ME05.01–ME05.06 |
| DIM06 New customer | Accurate initial state without fabricated history |
| DIM07 Returning customer | Established progress and history |
| DIM08 Readiness | Applicable goals and evidence |
| DIM09 Inputs | Goals milestones activities decisions outcomes |
| DIM10 Ownership | S18 progress S19 outcomes S16/S17 decisions actions |
| DIM11 Systems | S02–S05 S09 S12 S15–S20 S22–S24 |
| DIM12 Subsystems | Goals habits overview calculation journey synchronization |
| DIM13 Intelligence | M2/M5 conditional no new decision for retrieval |
| DIM14 Processing | Retrieve authoritative progress and evidence |
| DIM15 Rules | No fabricated progress attractiveness scoring duplicate engine |
| DIM16 Validation | Evidence meaning consistency freshness |
| DIM17 Outputs | Accurate progress milestones |
| DIM18 Persistence | S18 representation and history |
| DIM19 Communication | Home and Me consistency |
| DIM20 Outcomes | Understand journey and remaining activities |
| DIM21 Learning | Eligible outcomes inform governed improvement |
| DIM22 Efficiency | Reuse authoritative calculation update affected evidence |
| DIM23 Security and recovery | Protect history avoid misleading stale progress |
| DIM24 Acceptance | Evidence-based progress Home consistency |

### ME06 — Goals and Lifestyle

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME06.01 | Relevant lifestyle information | Maintain supported lifestyle context |
| ME06.02 | Appearance goals | Establish authorized appearance objectives |
| ME06.03 | Persistent practical requirements | Maintain ongoing practical requirements |
| ME06.04 | Current improvement objectives | Establish current improvement context |
| ME06.05 | Goal updates | Apply authorized goal changes |
| ME06.06 | Relevant context correction | Correct inaccurate or outdated context |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME06 Goals and Lifestyle |
| DIM02 Customer problem | Recommendations fail practical circumstances |
| DIM03 Benefit | Achievable improvement |
| DIM04 Entry and interactions | Approved goal and lifestyle interactions |
| DIM05 Functions | ME06.01–ME06.06 |
| DIM06 New customer | Acquire relevant information only |
| DIM07 Returning customer | Reuse goals update circumstances |
| DIM08 Readiness | Sufficient objective and practical context |
| DIM09 Inputs | Lifestyle goals constraints intentions corrections |
| DIM10 Ownership | S02 persistent S04 current S18 progress goals |
| DIM11 Systems | S02–S05 S09–S24 |
| DIM12 Subsystems | Lifestyle constraints intention context assembly goals progress |
| DIM13 Intelligence | M2 interprets M3/M4/M5 relevant assistance |
| DIM14 Processing | Validate scope persist propagate |
| DIM15 Rules | Do not confuse temporary requests with permanent goals |
| DIM16 Validation | Relevance scope consistency requirements |
| DIM17 Outputs | Authorized goal lifestyle context |
| DIM18 Persistence | Persistent situational historical representations |
| DIM19 Communication | All five tabs |
| DIM20 Outcomes | Achievable relevant decisions |
| DIM21 Learning | Practical outcomes inform future help |
| DIM22 Efficiency | Reuse goals avoid repeated acquisition |
| DIM23 Security and recovery | Protect circumstances prevent stale objective use |
| DIM24 Acceptance | Goal scope updates corrections application |

### ME07 — Account and Settings

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME07.01 | Account information | Retrieve authorized account information |
| ME07.02 | Authentication and session management | Maintain supported authentication and sessions |
| ME07.03 | Approved account settings | Manage approved account settings |
| ME07.04 | Approved application settings | Manage approved application settings |
| ME07.05 | Sign-out behavior | End authorized session safely |
| ME07.06 | Account lifecycle | Support approved account lifecycle |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME07 Account and Settings |
| DIM02 Customer problem | Difficulty controlling account and application |
| DIM03 Benefit | Secure reliable management |
| DIM04 Entry and interactions | Approved account and settings interactions |
| DIM05 Functions | ME07.01–ME07.06 |
| DIM06 New customer | Approved guest and account entry |
| DIM07 Returning customer | Restore valid authorized state |
| DIM08 Readiness | Identity authentication authorization |
| DIM09 Inputs | Account session approved settings changes |
| DIM10 Ownership | S01 account S22 runtime S23 security applicable owners |
| DIM11 Systems | S01 S13 S20–S24 |
| DIM12 Subsystems | Identity authentication session lifecycle configuration isolation |
| DIM13 Intelligence | No ordinary M2–M5 |
| DIM14 Processing | Authenticate authorize retrieve update manage transitions |
| DIM15 Rules | No cross-account leakage unsupported settings |
| DIM16 Validation | Identity permissions values session validity |
| DIM17 Outputs | Accurate account settings state |
| DIM18 Persistence | Approved settings |
| DIM19 Communication | All protected features |
| DIM20 Outcomes | Safe access and settings control |
| DIM21 Learning | No unrelated fashion inference from settings |
| DIM22 Efficiency | Deterministic no AI |
| DIM23 Security and recovery | Credential protection invalidation restoration |
| DIM24 Acceptance | Account settings sign-out isolation |

### ME08 — Privacy and Customer Control

| ID | Exact inherited label | Expected responsibility |
|---|---|---|
| ME08.01 | Relevant privacy information | Present accurate applicable privacy information |
| ME08.02 | Applicable consent and permitted-use choices | Manage approved consent and usage choices |
| ME08.03 | Sensitive information management | Apply authorized sensitive information controls |
| ME08.04 | Customer media protection | Protect private customer media |
| ME08.05 | Applicable information deletion | Execute supported information deletion |
| ME08.06 | Account deletion lifecycle | Coordinate authorized account deletion |

| Dimension | Functional specification |
|---|---|
| DIM01 Identity | ME08 Privacy and Customer Control |
| DIM02 Customer problem | Lack of reliable information control |
| DIM03 Benefit | Meaningful privacy protection |
| DIM04 Entry and interactions | Approved privacy and deletion interactions |
| DIM05 Functions | ME08.01–ME08.06 |
| DIM06 New customer | Applicable privacy information choices |
| DIM07 Returning customer | Retrieve enforce current choices |
| DIM08 Readiness | Verified authorization operation requirements |
| DIM09 Inputs | Choices deletion requests identity affected information |
| DIM10 Ownership | S23 privacy S01 account domain owners S20 persistence |
| DIM11 Systems | S01–S24 wherever affected |
| DIM12 Subsystems | Consent isolation sensitive media provider privacy retention deletion audit |
| DIM13 Intelligence | No new recommendation M2–M5 respect restrictions |
| DIM14 Processing | Validate authority scope enforce reconcile dependencies |
| DIM15 Rules | No unauthorized use misleading deletion claims bypass |
| DIM16 Validation | Authorization permitted use affected records actual completion |
| DIM17 Outputs | Accurate privacy state status |
| DIM18 Persistence | Choices necessary lifecycle evidence |
| DIM19 Communication | All relevant features providers |
| DIM20 Outcomes | Meaningful control |
| DIM21 Learning | Only permitted evidence eligible |
| DIM22 Efficiency | Scope processing minimize exposure |
| DIM23 Security and recovery | Protect operations reconcile incomplete deletion |
| DIM24 Acceptance | Consent isolation media deletion lifecycle |

## 3. Detailed functional rules and structured examples
Profile retrieves authorized information from domain owners. Validate explicit edits, accept through the owner, identify affected dependencies, refresh M2 and subsequent assistance. Do not regenerate every saved look or rewrite historical decisions. Style DNA is not a fixed personality classification or independent database. Confirmed minimalist preference is a fact; saved classic outfits suggest interest; formal shirts establish resources; formal wear establishes context-dependent behavior; reported slim-fit discomfort is practical feedback; no streetwear exploration is insufficient evidence, not dislike. No numerical DNA formula, archetype taxonomy or visible percentage authorized.

Preference example: unknown bold-pattern preference means no adjustment; ordinary like means relevant positive consideration; ordinary dislike means approved soft penalty, not exclusion; authorized hard exclusion means exclude matching candidates within scope before ranking. Explicit correction outranks unsupported inference; current request can differ from ordinary persistent preference without rewriting it; hard exclusions cannot silently be bypassed. Persistent practical requirements follow approved meaning. No new fields or override controls.

Appearance examples: hair texture/length, beard style/growth, bounded face information, supported body measurements/fit, authorized photographs and observations are logical examples not new fields. Customer-confirmed medium-length hair is actual; selecting a short haircut is desired, not actual execution. Actual haircut evidence may support an authorized S03 update. Visible supported observation differs from confirmed fact; poor image means uncertain; unobservable means missing; old photo after reported change may be outdated. No facial identity recognition or unrelated profiling.

Progress: Profile completion is acquisition; saving is interest; wardrobe addition is resource organization; selection is decision; haircut or wear is execution; satisfaction is outcome; maintenance is activity. Hypothetical professional goal: preferences established, wardrobe organized, outfit selected, actual wear and feedback not yet established. Three preparation/decision milestones do not mean 60% appearance improvement. No arbitrary points or attractiveness score. Home and Me consume S18.

Goals: professional style is longer-term goal (S18 coordinated with S02/S04); comfort is persistent preference (S02); low maintenance is practical requirement (S02); Friday interview is situational (S04); build interview outfit is task (S04/S13); actual wear is historical (S16/S19). Elaborate hairstyle interest does not remove low-maintenance requirement; formal preference does not preclude a casual request. Canonical goal ownership remains D06.

Account: S01 identity/account, S01/S23 authentication and authorization, S22 runtime and approved app settings, S20 persistence, S01/S20/S23 deletion. Account A to B: invalidate protected A context, clear/isolate cache, retrieve B, reject late A responses, prevent media/recommendation exposure. Sign-out is not deletion. No new providers, subscription, notifications or settings screens.

Privacy: Me presents controls; S23 enforces permitted use; S20/domain owners coordinate lifecycle; S24 verifies recovery. Distinguish hiding, correction, consent withdrawal, retention restriction and actual deletion. Original and derived media, understanding, saved/history records, provider-held data, runtime caches and recoverable copies require applicable handling. Do not claim completion before verified requirements; exact deadlines, backup expiry, legal retention and provider guarantees remain unresolved.

## 4. Customer model, acquisition and readiness
Six information classes: attributes S02/S03; resources S05; objectives S02/S04/S18; activities relevant domain owners; decisions S16/M4/M5; outcomes S19. Identity, provenance, authorization and privacy apply throughout. Four scopes: persistent (comfort), situational (interview), session/task (today's owned outfit), historical (actual wear and discomfort). Six reliability states: confirmed authoritative; inferred eligible evidence with limitations; uncertain insufficient evidence; missing acquire only if necessary; outdated refresh or limit; conflicting reconcile by authority. Reliability per fact, not per person. Lifecycle: authorized acquisition, validation, interpretation, classification, persistence, relevant retrieval, task use, correction, freshness, deletion.

Progressive acquisition through Home intentions, Discover eligible interests, Stylist task constraints/corrections, My Looks resources/actions/outcomes, Me confirmed information and privacy. No forced full Profile or repeated questions. Before asking, determine necessity, availability, reliability, permission, approved acquisition and fallback. Illustrative states: new general help; initial preferences basic personalization; task-ready sufficient context; established resources/history; evolving corrections/outcomes. Not mandatory onboarding or maturity score.

Readiness: ready execute; conditionally ready limit; fallback available offer eligible alternative; not ready acquire necessary information or stop. General Discover needs no personal appearance necessarily; Profile retrieval needs authorization; preference edit supported authorized update; DNA sufficient evidence per characteristic; personalized outfit objective and relevant context; owned-only available resources; hairstyle supported appearance; general hairstyle knowledge eligible knowledge; progress authoritative evidence; account authentication; deletion authorization and scope. Example authorization and preferences present, hair/wardrobe/outcomes absent: general browse potentially available, Profile authorized, preference context available, hairstyle may need evidence, owned-only missing resources, outcome learning lacks evidence. Toggle each condition independently; all other applicable quality/privacy/knowledge requirements remain necessary. Profile completeness is not readiness.

## 5. System relationships and subsystem responsibilities

| System | Relationship |
|---|---|
| S01 Identity & Account | account identity session lifecycle |
| S02 Customer Profile | confirmed information preferences lifestyle |
| S03 Appearance | authoritative appearance |
| S04 Intention & Context | current objectives situational requirements |
| S05 Wardrobe | actual owned resources |
| S06 Fashion Knowledge | eligible taxonomy and knowledge |
| S07 Visual Catalogue | reference sources |
| S08 Discovery | exploration evidence and personalization |
| S09 Customer Understanding M2 | derived understanding readiness learning |
| S10 Fashion Intelligence M3 | applicable interpretation |
| S11 Decision Engine M4 | customer-specific decisions |
| S12 Quality & Improvement M5 | evidence quality validation improvement |
| S13 Workflow Orchestration | acquisition correction readiness continuity |
| S14 AI Stylist | context and eligible task evidence |
| S15 Home Experience | personalization progress consistency |
| S16 Looks Management | saved selected tried evidence |
| S17 Action & Maintenance | activity completion |
| S18 Style Progress | authoritative milestones |
| S19 Feedback & Outcomes | classified evidence |
| S20 Data & Persistence | storage relationships lifecycle |
| S21 Integration & Providers | authorized capabilities |
| S22 Application Runtime | settings navigation synchronization session |
| S23 Security & Privacy | choices isolation protection |
| S24 Operations & Reliability | monitoring recovery release |

### S01 responsibility areas

| ID | Responsibility | Application |
|---|---|---|
| S01.01 | Identity | correct customer identity |
| S01.02 | Authentication | approved authentication |
| S01.03 | Account | authorized account information |
| S01.04 | Session | valid lifecycle |
| S01.05 | Ownership | correct customer scope |
| S01.06 | Isolation | prevent cross-account exposure |
| S01.07 | Lifecycle | entry sign-out deletion |

### S02 responsibility areas

| ID | Responsibility | Application |
|---|---|---|
| S02.01 | Profile | confirmed information |
| S02.02 | Preferences | confirmed style and practical preferences |
| S02.03 | Lifestyle | persistent circumstances |
| S02.04 | Persistent constraints | ongoing requirements |
| S02.05 | Correction | authoritative updates |
| S02.06 | Metadata | reliability provenance freshness |

### S03 responsibility areas

| ID | Responsibility | Application |
|---|---|---|
| S03.01 | Appearance attributes | supported characteristics |
| S03.02 | Hair | relevant hair information |
| S03.03 | Beard | relevant beard information |
| S03.04 | Face | bounded authorized information |
| S03.05 | Body and fit | supported context |
| S03.06 | Photo acquisition | private media |
| S03.07 | Analysis | authorized observations |
| S03.08 | Correction | updates and freshness |

### S18 responsibility areas

| ID | Responsibility | Application |
|---|---|---|
| S18.01 | Goals | progress objectives |
| S18.02 | Habits | actual recurring activities |
| S18.03 | Progress overview | authoritative representation |
| S18.04 | Journey | history |
| S18.05 | Calculation | approved evidence interpretation |
| S18.06 | Synchronization | Home and Me consistency |

### S19 responsibility areas

| ID | Responsibility | Application |
|---|---|---|
| S19.01 | Acquisition | permitted evidence |
| S19.02 | Decision feedback | feedback on decisions |
| S19.03 | Execution outcome | actual experience |
| S19.04 | Satisfaction | reported satisfaction |
| S19.05 | Classification | evidence meaning |
| S19.06 | History | authorized history |
| S19.07 | Intelligence integration | eligible M2/M5 evidence |

### S09 responsibility areas

| ID | Responsibility | Application |
|---|---|---|
| S09.01 | Customer retrieval | authoritative information |
| S09.02 | Attribute interpretation | supported characteristics |
| S09.03 | Preference understanding | confirmed versus inferred |
| S09.04 | Behavior understanding | exploration and activity |
| S09.05 | Situational understanding | current objectives |
| S09.06 | Readiness | task sufficiency |
| S09.07 | Reliability | quality freshness |
| S09.08 | Conflict handling | authority |
| S09.09 | Context assembly | unified relevant context |
| S09.10 | Learning | eligible evidence |

Supporting subsystems: S04 intentions occasions constraints lifecycle restoration handoff; S05 resources attributes availability retrieval consistency; S06 taxonomy applicability evidence validation lifecycle access; S07 identity metadata rights retrieval; S08 personalized discovery category retrieval ranking handoff; S13 routing requirements readiness context coordination state recovery; S14 conversation interpretation guidance delegation continuity; S15 Home context intentions personalization Today progress; S16 saved selected tried relationships consistency; S17 plans execution maintenance completion lifecycle; S20 customer data media retrieval integrity relationships versioning deletion; S21 communication APIs providers adapters recovery; S22 initialization navigation state synchronization session cache recovery; S23 authentication authorization isolation sensitive information consent media credentials provider privacy retention/deletion audit; S24 environments deployment configuration monitoring observability analytics backup/recovery performance scalability cost incidents release governance. Not all systems activate on every operation. Local responsibility identifiers in the tables are document references, not renumbering of D03.

## 6. Intelligence and knowledge
M2 interprets relevant authorized facts, not their independent owner. M3 concepts, attributes, retrieval, rule applicability, relationships, context, comparison, grounding, uncertainty; never invent customer characteristics. M4 formulation, retrieval, generation, constraints, compatibility, personal/contextual suitability, preferences, ranking/comparison, selection, explanation and trace. M5 input/knowledge quality, constraint/recommendation validation, consistency, uncertainty, completeness, outcomes, measurement and controlled improvement. Customer photos and feedback do not automatically become published fashion knowledge or training data. DEC-032/033/054: eligible evidence, review and release authorization; no draft leakage.

| Operation | M2 | M3 | M4 | M5 |
|---|---|---|---|---|
| Retrieve confirmed Profile | 0 | 0 | 0 | 0 |
| Edit confirmed information | 1 | 0 | 0 | 1 |
| Retrieve existing DNA | 0 | 0 | 0 | 0 |
| Refresh DNA | 2 | 1 | 0 | 1 |
| Update explicit preference | 1 | 0 | 0 | 1 |
| Apply preference in new decision | 2 | 1 | 2 | 2 |
| Acquire confirmed appearance | 1 | 0 | 0 | 1 |
| Interpret authorized observations | 1 | 1 | 0 | 2 |
| Retrieve progress | 0 | 0 | 0 | 0 |
| Update lifestyle | 1 | 0 | 0 | 1 |
| Interpret actual outcome | 2 | 0 | 0 | 2 |
| Retrieve account | 0 | 0 | 0 | 0 |
| Sign out | 0 | 0 | 0 | 0 |
| Change privacy choice | 0 | 0 | 0 | 0 |
| Reconcile derived information | 1 | 0 | 0 | 1 |

0 = no new execution ordinarily; 1 = conditional; 2 = required logical responsibility. Ordinary authorization, integrity and validation always apply.

## 7. Data ownership and cross-tab communication

S01 identity/account; S01/S23 authentication; S02 confirmed Profile/preferences/persistent requirements; S03 appearance facts/observations; S04 current intention; S05 owned wardrobe; S06 taxonomy; S07 visual references; S08 exploration state; M2 derived understanding; M3 applied interpretation; M4 decisions; M5 quality consequences; S13 workflow; S14 conversation; S15 Home presentation; S16 saved/selected/tried history; S17 actions/maintenance; S18 progress; S19 outcomes; S20 physical persistence; S21 provider execution; S22 and applicable owner settings; S23 consent; S24 operational evidence. Me presents, corrects or manages only approved information. D06 reconciles precise ownership contracts, no conflicting writable copies.
Home consumes preferences/objectives/readiness and shares S18 progress; Discover consumes authorized preferences/understanding and supplies eligible interest evidence, popularity not suitability; Stylist consumes relevant appearance/preferences/lifestyle/resources/objectives and routes explicit corrections to owners, temporary context stays scoped; My Looks supplies actual resources/decisions/actions/wear/outcomes to M2 and S18. Me is not a central runtime service.

| ID | Source → destination | Responsibility |
|---|---|---|
| PC01 | S01 → Me | authorized identity |
| PC02 | Me → S01 | account operation |
| PC03 | S02 → Me | confirmed Profile |
| PC04 | Me → S02 | Profile correction |
| PC05 | S02 → M2 | confirmed context |
| PC06 | Me → S02 | explicit preference update |
| PC07 | S02 → S13 | preferences and constraints |
| PC08 | S03 → Me | appearance information |
| PC09 | Me → S03 | appearance correction |
| PC10 | S03 → M2 | appearance context |
| PC11 | S21 → S03 | authorized observation |
| PC12 | M5 → S03/S13 | observation quality |
| PC13 | S04 → M2 | objective context |
| PC14 | Me → S02/S04 | lifestyle or objective update |
| PC15 | S05 → M2 | owned resources |
| PC16 | S06 → M3 | eligible knowledge taxonomy |
| PC17 | S07/S08 → S19 | exploration evidence |
| PC18 | S08 → S13/M2 | personalization request |
| PC19 | M2 → S08 | authorized discovery context |
| PC20 | M2 → Me | Style DNA |
| PC21 | M2 → S13 | readiness |
| PC22 | M3 → M4 | fashion interpretation |
| PC23 | M2 → M4 | decision context |
| PC24 | M4 → M5 | candidate and validation |
| PC25 | M5 → S13/S14 | quality consequence |
| PC26 | S14 → S02/S03/S04 | authorized acquisition/correction |
| PC27 | S15 → S04 | Home intention |
| PC28 | S16 → S19 | saved selected tried evidence |
| PC29 | S17 → S19 | actual actions maintenance |
| PC30 | S19 → M2 | eligible learning |
| PC31 | S19 → M5 | outcome quality evidence |
| PC32 | S19/S17 → S18 | progress evidence |
| PC33 | S18 → Me/S15 | progress |
| PC34 | S02/S03/S04 → S13 | context invalidation |
| PC35 | Me → S23 | privacy operation |
| PC36 | S23 → relevant systems | usage restrictions |
| PC37 | S01/S23 → S20 | lifecycle |
| PC38 | S20 ↔ domain owners | persistence integrity |
| PC39 | S22 ↔ S01/S23 | session switching |
| PC40 | S24 ↔ relevant systems | monitoring recovery |

All contracts preserve scope, authority, purpose, relevance, reliability, version, permission and recovery; not API endpoints or event bus approval.

## 8. Supplementary requirements

| ID | Requirement |
|---|---|
| PX01 | Preserve approved Profile UI/UX and controls (A) |
| PX02 | Preserve eight families (A) |
| PX03 | Me distinct from customer model (A) |
| PX04 | Authoritative ownership (A) |
| PX05 | DNA derived (A) |
| PX06 | Confirmed versus inferred (A) |
| PX07 | Task readiness (A) |
| PX08 | Progressive acquisition (A) |
| PX09 | Preserve reported Build Outfit personalization (E) |
| PX10 | Preserve Discover personalization (E) |
| PX11 | Dislike versus hard exclusion (A/F) |
| PX12 | Reconcile missing exclusion and override support (U) |
| PX13 | Temporary requests not persistent (F) |
| PX14 | Authoritative corrections over inference (A) |
| PX15 | Propagate affected corrections (F) |
| PX16 | DEC-054 boundaries (A) |
| PX17 | Desired versus actual appearance (A/F) |
| PX18 | Home and Me progress consistency (A) |
| PX19 | Completeness versus progress (F) |
| PX20 | My Looks outcome semantics (A) |
| PX21 | No unauthorized learning reuse (A) |
| PX22 | Invalidate previous account runtime (F) |
| PX23 | Privacy deletion across dependencies (A/F) |
| PX24 | Me/Profile naming and placement (U) |

## 9. Execution and customer scenarios
CE01 activation; CE02 objective retrieve/edit/understand/correct/control; CE03 requirements; CE04 readiness; CE05 authoritative resources; CE06 eligible knowledge where needed; CE07 deterministic or shared intelligence execution; CE08 validation; CE09 accurate communication; CE10 persistence; CE11 actual action/outcome; CE12 governed learning. Execute only relevant stages.
New Arjun: S01/S22 guest/account; general exploration without full Profile; confirms minimalist and comfortable fit in S02; workplace objective S04; M2/S13 assess readiness; M2–M5 applicable assistance; S16/S17 select and wear; reports comfort S19; M2 updates eligible understanding and Me reflects DNA. No fabricated resources, DNA, progress or satisfaction.
Returning Arjun hypothetical 24 owned items, 12 saves, 8 wear events, 5 outcomes; minimalist confirmed, classic inferred, comfort confirmed, hair potentially outdated, interview current, prior positive feedback. S01/S22/S23 restore scope; S02 preferences; S03 relevant appearance; S04 interview; S05 available resources; S19 experience; M2 context; M3 knowledge; M4 feasible options; M5 validate; S14 present; S16/S17/S19 choice/execution/outcome; S18 progress; M2/M5 learning. Outdated hair need not block unrelated outfit task, may require refresh for hairstyle.

## 10. Learning, corrections and freshness
Explicit preference confirmed not universal; saved reference interest not satisfaction; repeated exploration potential interest not permanent identity; ownership resource not liking; selection choice not wear; wear usage not satisfaction; positive feedback scoped satisfaction not universal suitability; negative feedback practical issue not universal dislike; correction authoritative scoped update; no feedback unknown. Pipeline: activity → authoritative evidence → S19 classification → M5 quality → M2 interpretation → governed derived update or authorized confirmed correction → relevant future context → M3–M5 decision → actual outcome. Three loops: individual M2 learning; M5/M4/S24 decision improvement with evidence/version/regression/approval; S06/M3 knowledge improvement with review/eligibility/release. No direct policy rewrite. Example minimalist confirmed, classic saves, formal wear, uncomfortable trousers, relaxed fit confirmed: preserve minimalist, consider classic interest, apply relaxed fit, do not infer dislike of all formal clothes.
Correction S02/S03 accepts, identify affected dependencies, refresh M2/Discover/Stylist/Profile; preserve historical decision meaning. Explicit over inference; current task versus ordinary preference scoped; hard exclusion enforced; current correction over old observation; desired separate actual; late provider result reject/reconcile; progress reconcile S18; deleted cache invalidate; privacy governs learning. Freshness differs for identity, hair, occasion, availability; no universal expiry.

## 11. Efficiency
Retrieve authorized facts deterministically; edit affected fields; reuse valid DNA, observations and S18 calculations; recompute affected understanding only; propagate preference changes; new photo only necessary authorized processing; account/settings/sign-out deterministic; privacy and deletion coordinate affected dependencies. Hypothetical 100 information units × 35% relevant = 35; × 80% current = 28; × 90% permitted = 25 (floor). This is not measured performance or readiness; authorization precedes access/transfer. Avoid entire history provider transfer. Cache lifetime, algorithms, concurrency, latency and cost targets deferred.

## 12. Security and production
Correct identity and scope, authorized Profile/preferences, protected DNA, appearance and private original/derived photos, sensitive purpose limitation, lifestyle and progress history protection, secure account/session and switching, consent, minimal provider transfer/logs/analytics, eligible learning, retention/deletion, backup restoration restrictions, credentials and audit. No public catalogue conversion, facial recognition, unrelated profiling or unauthorized training. Changed permissions restrict future processing and reconcile affected derived evidence; previously used evidence is not exempt. Production monitoring account/profile/media/lifecycle failures; observability without unnecessary personal data; analytics distinguish acquisition/behavior/choice/outcome; integrity and synchronization; responsiveness, scale, cost; provider reliability; authentication/authorization/isolation; privacy and deletion verification; compatible deployments; backup/recovery; native Android and iOS permissions/lifecycle; incident response; release evidence/authorization. FD-P04D-01 inherited subject to reconciliation; no new numerical targets, vendors or release approval.

## 13. Failure recovery

| ID | Requirement |
|---|---|
| PF01 | Profile retrieval fails: accurate failure not fabrication |
| PF02 | Partial Profile: preserve valid information and limitations |
| PF03 | Unsupported update: reject without corruption |
| PF04 | Interrupted update: reconcile persistence |
| PF05 | Concurrent corrections: authoritative accepted state |
| PF06 | Late response: reject/reconcile stale |
| PF07 | DNA unavailable: independent Profile |
| PF08 | Insufficient DNA evidence: limited understanding |
| PF09 | Inference conflicts: authoritative correction |
| PF10 | Unsupported preference: reject/reconcile taxonomy |
| PF11 | Dislike treated as exclusion: correct policy |
| PF12 | Hard exclusion unenforceable: no falsely compliant decision |
| PF13 | Propagation interrupted: reconcile dependencies |
| PF14 | Photo permission denied: approved alternatives |
| PF15 | Upload interrupted: recover or request valid input |
| PF16 | Unusable image: reject observation |
| PF17 | Provider unavailable: preserve valid information and independent operations |
| PF18 | Uncertain observation: preserve uncertainty |
| PF19 | Outdated appearance: refresh/limit |
| PF20 | Desired mistaken for actual: restore distinction |
| PF21 | Progress failure: no fabricated zero/completion |
| PF22 | Home/Me mismatch: S18 |
| PF23 | Goal/task conflict: scope |
| PF24 | Authentication expires: approved recovery |
| PF25 | Account switch: reject previous response |
| PF26 | Sign-out interrupted: reconcile session |
| PF27 | Unsupported settings: preserve valid state |
| PF28 | Consent interrupted: reconcile permission prevent unauthorized use |
| PF29 | Restricted derived evidence: restrict/reconcile |
| PF30 | Partial deletion: accurate status/recovery |
| PF31 | Account deletion interrupted: authorized recovery no false completion |
| PF32 | Restart/network: restore valid authorized state |

Provider outage example: confirmed Profile, explicit preferences, valid DNA, progress, settings and privacy controls potentially independent; new provider-dependent analysis and derived understanding requiring it limited. Not verified outage test.

## 14. Acceptance scenarios — future verification, not passed tests

### ME01

| ID | Acceptance requirement |
|---|---|
| PA001 | Retrieve authorized Profile |
| PA002 | Present confirmed information accurately |
| PA003 | Support partial new-customer information |
| PA004 | Retrieve returning-customer information |
| PA005 | Apply approved edits |
| PA006 | Validate values and permissions |
| PA007 | Preserve authoritative corrections |
| PA008 | Maintain freshness |
| PA009 | Propagate affected corrections |
| PA010 | Prevent stale overwrites |

### ME02

| ID | Acceptance requirement |
|---|---|
| PA011 | Retrieve eligible derived understanding |
| PA012 | Present supported characteristics |
| PA013 | Distinguish confirmed and inferred |
| PA014 | Preserve uncertainty and missing evidence |
| PA015 | Reflect explicit preference evidence |
| PA016 | Interpret exploration without satisfaction assumption |
| PA017 | Interpret behavior without permanent classifications |
| PA018 | Reconcile after corrections |
| PA019 | Preserve provenance and freshness |
| PA020 | Prevent independent authority |

### ME03

| ID | Acceptance requirement |
|---|---|
| PA021 | Maintain aesthetics |
| PA022 | Maintain appearance and clothing preferences |
| PA023 | Maintain colours |
| PA024 | Maintain occasions |
| PA025 | Maintain comfort |
| PA026 | Maintain practical requirements |
| PA027 | Distinguish dislikes and exclusions |
| PA028 | Enforce authorized exclusions before ranking |
| PA029 | Explicit preference over inference |
| PA030 | Temporary versus persistent |
| PA031 | Apply corrections |
| PA032 | Propagate Home Discover Stylist updates |

### ME04

| ID | Acceptance requirement |
|---|---|
| PA033 | Maintain hair |
| PA034 | Maintain beard |
| PA035 | Preserve face boundaries |
| PA036 | Maintain body and fit |
| PA037 | Acquire photos through approved interactions |
| PA038 | Enforce media permissions privacy |
| PA039 | Reject unusable media |
| PA040 | Preserve observation provenance reliability |
| PA041 | Distinguish facts and observations |
| PA042 | Apply corrections |
| PA043 | Maintain freshness |
| PA044 | Desired versus actual |

### ME05

| ID | Acceptance requirement |
|---|---|
| PA045 | Retrieve S18 progress |
| PA046 | Present goals milestones |
| PA047 | Reflect actual activities |
| PA048 | Reflect actual outcomes |
| PA049 | Retrieve approved history |
| PA050 | Home consistency |
| PA051 | Completeness versus progress |
| PA052 | Prevent fabricated progress and attractiveness scoring |

### ME06

| ID | Acceptance requirement |
|---|---|
| PA053 | Maintain lifestyle |
| PA054 | Establish goals |
| PA055 | Maintain persistent requirements |
| PA056 | Establish current objectives |
| PA057 | Apply goal updates |
| PA058 | Correct inaccurate context |
| PA059 | Persistent versus temporary |
| PA060 | Apply lifestyle in future assistance |

### ME07

| ID | Acceptance requirement |
|---|---|
| PA061 | Retrieve account |
| PA062 | Approved authentication |
| PA063 | Restore valid session |
| PA064 | Manage account settings |
| PA065 | Manage app settings |
| PA066 | Sign out |
| PA067 | Prevent previous-account access |
| PA068 | Reject late other-account responses |
| PA069 | Guest/account transitions |
| PA070 | Accurate lifecycle |

### ME08

| ID | Acceptance requirement |
|---|---|
| PA071 | Accurate privacy information |
| PA072 | Retrieve consent |
| PA073 | Apply permitted-use updates |
| PA074 | Enforce changed permissions |
| PA075 | Protect sensitive information |
| PA076 | Protect original and derived media |
| PA077 | Prevent unauthorized provider use |
| PA078 | Information deletion |
| PA079 | Reconcile derived understanding after restriction/deletion |
| PA080 | Sign-out versus deletion |
| PA081 | Account deletion lifecycle |
| PA082 | No false completion |

### Integration

| ID | Acceptance requirement |
|---|---|
| PA083 | One logical model |
| PA084 | Authoritative ownership |
| PA085 | Progressive acquisition |
| PA086 | Avoid repeated questions |
| PA087 | Task readiness |
| PA088 | Four scopes |
| PA089 | Six reliability states |
| PA090 | Applicable M2–M5 |
| PA091 | Knowledge eligibility |
| PA092 | Governed outcome learning |

### Production

| ID | Acceptance requirement |
|---|---|
| PA093 | Prevent cross-customer access |
| PA094 | Protect provider communication |
| PA095 | Reconcile interrupted updates |
| PA096 | Independent operations during AI outage |
| PA097 | Invalidate stale context |
| PA098 | Privacy restrictions in derived understanding |
| PA099 | Verify retention/deletion |
| PA100 | Native Android |
| PA101 | Native iOS |
| PA102 | Production evidence and release authorization |

## 15. Functional safeguards

| ID | Requirement |
|---|---|
| PR01 | Preserve approved UI/UX |
| PR02 | Preserve existing approved functionality |
| PR03 | No silent rename or relocation |
| PR04 | One logical model |
| PR05 | Me distinct from domain owners |
| PR06 | S01 account authority |
| PR07 | S02 confirmed Profile authority |
| PR08 | S03 appearance authority |
| PR09 | S04 situational authority |
| PR10 | S05 resource authority |
| PR11 | M2 derived understanding |
| PR12 | S18 progress |
| PR13 | S19 classified outcomes |
| PR14 | Confirmed versus inferred |
| PR15 | Uncertainty and missing information |
| PR16 | Provenance freshness |
| PR17 | No fabricated characteristics |
| PR18 | No unsupported permanent style identities |
| PR19 | Explicit corrections |
| PR20 | Ordinary preferences versus hard constraints |
| PR21 | No silent hard-exclusion bypass |
| PR22 | Separate temporary task context |
| PR23 | No unnecessary Profile completion |
| PR24 | Task-specific readiness |
| PR25 | Progressive acquisition |
| PR26 | Avoid repeated questions |
| PR27 | Actual versus desired appearance |
| PR28 | DEC-054 boundaries |
| PR29 | No unsupported sensitive inference |
| PR30 | Private photos |
| PR31 | Saved interest versus experience |
| PR32 | Behavior versus satisfaction |
| PR33 | Unknown outcomes absent feedback |
| PR34 | Completeness versus progress |
| PR35 | No duplicate progress engine |
| PR36 | Knowledge eligibility |
| PR37 | Intelligence only where needed |
| PR38 | Avoid unnecessary provider transfer |
| PR39 | No stale overwrite |
| PR40 | Customer isolation |
| PR41 | Account/session protection |
| PR42 | Consent permitted use |
| PR43 | No unauthorized repurposing |
| PR44 | Retention deletion |
| PR45 | Independent operations during provider failures |
| PR46 | No autonomous policy rewrite |
| PR47 | Evidence before implementation claims |
| PR48 | No release authorization |

## 16. Existing versus expected and unresolved differences

Existing Profile design/implementation and broad eight-family capability evidence are not exact field/control verification. Style DNA design and derived architecture require reliable evidence representation; preference work requires correct semantics and propagation; DQR-01 soft dislike reported, hard exclusion and override blocked; appearance/media architecture requires current reliable authorized facts and lifecycle; DEC-054 remains bounded draft; Home/Profile progress design requires S18 consistency; goals/lifestyle approved context requires scoped ownership; Build Outfit mapping and Discover personalization reported require audit; D02/D04 learning requires governed evidence; account/runtime and privacy architecture require actual enforcement; native production acceptance unverified. Expected responsibility is not automatically a gap; later audit classifies implemented, partial, missing, inconsistent or deferred.

| ID | Requirement |
|---|---|
| PU01 | Me versus Profile naming — D05-R1.8 |
| PU02 | Exact approved screen/section inventory — D05-R1.8 |
| PU03 | Exact Profile fields/placements — D05 |
| PU04 | DNA presentation and characteristics — D05 |
| PU05 | DNA taxonomy/representation — D06 |
| PU06 | Reliability/inference thresholds — D04/D06 |
| PU07 | Preference controls/values — D05/D06 |
| PU08 | Dislike scoring and implementation — policy/audit |
| PU09 | Hard aesthetic exclusions — policy/D06 |
| PU10 | Request-scoped overrides — policy/D06 |
| PU11 | Hair/beard fields — D05/D06 |
| PU12 | Face scope — governance |
| PU13 | Body/fit fields — D05/D06 |
| PU14 | Photo acquisition/review — D05 |
| PU15 | Observation reliability correction freshness — D06 |
| PU16 | Progress calculation/milestones — S18/D06 |
| PU17 | Progress history/presentation — D05 |
| PU18 | Long-term goal ownership — D06 |
| PU19 | Lifestyle fields/practical constraints — D05/D06 |
| PU20 | Guest onboarding conversion — D07 |
| PU21 | Account/app settings inventory — D05 |
| PU22 | Privacy/consent controls — D05/D06 |
| PU23 | Information/account deletion — D06/D08 |
| PU24 | Derived invalidation after correction/deletion — D06 |
| PU25 | Learning weights/thresholds — D04 governance |
| PU26 | Cross-tab context/correction contracts — D05-R1.7/D06 |
| PU27 | Numerical production/privacy requirements — D08 |
| PU28 | Current implementation/native readiness — audit |

## 17. Coverage and next stages
Eight families, 51 entries, 192 mappings, 24 systems, 34 primary responsibility areas (S01 7, S02 6, S03 8, S18 6, S19 7), M2 10, 24 supplementary requirements, 40 contracts, 102 acceptance scenarios (review heading stated 100, but enumerated 102; all retained), 48 safeguards, 32 recovery scenarios, 28 unresolved areas. All five tab specifications approved: Home 5 families/27 functions/120 mappings; Discover 8/47/192; Stylist 8/58/192; My Looks 6/44/144; Me 8/51/192. Total 35/227/840. Not implementation completion. Three layers: customer experience; shared M2–M5 (41 reconstructed responsibilities); supporting systems (163 reconstructed responsibilities), total 204 across 24, original registry reconciliation pending. Customer need → M2 context → S06/M3 knowledge → Discover/Stylist/M4 possibilities → M5 validation → S16 choice → S17 actual action → S19 outcome → S18/M2/M5 progress and learning → better future assistance. D05-R1.7 cross-feature integration and R1.8 consolidation pending; D06 data/communication, D07 journeys, D08 production precede implementation comparison.

Verification scope: original inventory identifiers/labels checked directly; structural counts checked. This document reconstructs the approved conversation in consolidated Markdown with textual examples, not a certified verbatim transcript. No fresh repository audit or implementation tests. No repository, database, infrastructure or approved UI/UX changes.


---

## Annex — 07_CROSS_FEATURE_INTEGRATION.md

# D05-R1.7 — Complete Cross-Feature Integration Architecture

Founder approved; documentation only. Preserve D01–D04 and D05-R1.1–R1.6, all approved UI/UX, navigation, placement and interactions. No implementation, new screens, routes, schemas, vendors or release authorization. A = inherited approval; E = historical implementation evidence; F = approved functional elaboration; U = unresolved. One connected appearance intelligence application, not five independent engines. Three layers: customer experiences, shared intelligence S09–S12 (M2–M5), supporting systems. S13 coordinates without introducing a fourth layer. Support seven jobs: Understand, Discover, Evaluate, Choose, Create, Execute, Maintain.

## 1. Inherited traceability register
The following exact inventory labels are retained. Each family inherits its full approved individual specification and 24 dimension mappings; this register supplements rather than replaces those definitions.

### H01 — Personalized Home

Integration: Retrieve relevant authoritative customer context and current information. Inherited dimensions DIM01–DIM24: [02_HOME_FUNCTIONAL_ARCHITECTURE.md](02_HOME_FUNCTIONAL_ARCHITECTURE.md), family H01.

- H01.01 — Relevant customer context
- H01.02 — New and returning customer presentation
- H01.03 — Current objective awareness
- H01.04 — Relevant information refresh
- H01.05 — Contextual content selection

### H02 — Today's Look

Integration: Activate shared appearance decisions and preserve result continuity. Inherited dimensions DIM01–DIM24: [02_HOME_FUNCTIONAL_ARCHITECTURE.md](02_HOME_FUNCTIONAL_ARCHITECTURE.md), family H02.

- H02.01 — Current appearance requirements
- H02.02 — Relevant customer preferences
- H02.03 — Available resource consideration
- H02.04 — Suitable look retrieval or generation
- H02.05 — Recommendation validation
- H02.06 — Relevant look continuation

### H03 — Intentions

Integration: Establish current objectives through S04. Inherited dimensions DIM01–DIM24: [02_HOME_FUNCTIONAL_ARCHITECTURE.md](02_HOME_FUNCTIONAL_ARCHITECTURE.md), family H03.

- H03.01 — Establish customer intention
- H03.02 — Identify occasion or objective
- H03.03 — Capture relevant requirements
- H03.04 — Continue an existing intention
- H03.05 — Update changed circumstances
- H03.06 — Maintain intention lifecycle

### H04 — Quick Assistance

Integration: Activate approved destination workflows with context. Inherited dimensions DIM01–DIM24: [02_HOME_FUNCTIONAL_ARCHITECTURE.md](02_HOME_FUNCTIONAL_ARCHITECTURE.md), family H04.

- H04.01 — Identify requested assistance
- H04.02 — Route to approved functionality
- H04.03 — Transfer relevant customer context
- H04.04 — Activate appropriate workflow
- H04.05 — Continue eligible assistance

### H05 — Style Progress

Integration: Retrieve S18 progress consistently with Me. Inherited dimensions DIM01–DIM24: [02_HOME_FUNCTIONAL_ARCHITECTURE.md](02_HOME_FUNCTIONAL_ARCHITECTURE.md), family H05.

- H05.01 — Retrieve authoritative progress
- H05.02 — Present relevant milestones
- H05.03 — Reflect eligible customer actions
- H05.04 — Present meaningful outcome information
- H05.05 — Maintain consistency with Me

### D01 — For You

Integration: Consume M2 understanding and eligible references. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D01.

- D01.01 — Customer-context retrieval
- D01.02 — Preference-based exploration
- D01.03 — Relevant category selection
- D01.04 — Personalized content ranking
- D01.05 — Suitability-aware prioritization
- D01.06 — New-customer fallback
- D01.07 — Refresh after relevant corrections

### D02 — Trending

Integration: Preserve popularity separately from personal suitability. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D02.

- D02.01 — Trending content retrieval
- D02.02 — Category-specific trends
- D02.03 — Relevant trend metadata
- D02.04 — Trending result presentation
- D02.05 — Distinguish popularity from personal suitability

### D03 — Explore by Category

Integration: Consume shared taxonomy catalogue and category context. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D03.

- D03.01 — Clothing
- D03.02 — Sneakers
- D03.03 — Hairstyles
- D03.04 — Beards
- D03.05 — Accessories
- D03.06 — Outfits
- D03.07 — Grooming
- D03.08 — Category-specific content retrieval

### D04 — Collections and Complete Looks

Integration: Preserve reference relationships and recreation context. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D04.

- D04.01 — Collection retrieval
- D04.02 — Collection exploration
- D04.03 — Complete-look representation
- D04.04 — Individual look components
- D04.05 — Related appearance possibilities

### D05 — Search

Integration: Use shared semantics and eligible retrieval. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D05.

- D05.01 — Search request interpretation
- D05.02 — Relevant content retrieval
- D05.03 — Category-aware search
- D05.04 — Search result presentation
- D05.05 — Empty and unavailable result handling

### D06 — Filters

Integration: Maintain scoped exploration requirements and approved filters. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D06.

- D06.01 — Available filter options
- D06.02 — Category-specific filtering
- D06.03 — Combined filter application
- D06.04 — Filtered result retrieval
- D06.05 — Filter state continuity

### D07 — Visual Reference Details

Integration: Preserve reference identity saves and handoffs. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D07.

- D07.01 — Reference identity and visual presentation
- D07.02 — Relevant appearance attributes
- D07.03 — Reference description
- D07.04 — Related references
- D07.05 — Save inspiration
- D07.06 — Personalized evaluation handoff
- D07.07 — Outfit recreation handoff where approved

### D08 — Professional Knowledge

Integration: Consume eligible S06/M3 knowledge. Inherited dimensions DIM01–DIM24: [03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md](03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md), family D08.

- D08.01 — Relevant fashion concepts
- D08.02 — Appearance principles
- D08.03 — Professional guidance
- D08.04 — Contextual knowledge presentation
- D08.05 — Knowledge eligibility validation

### AS01 — Conversational Assistance

Integration: Establish objectives acquire context and activate workflows. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS01.

- AS01.01 — Customer request interpretation
- AS01.02 — Conversation context
- AS01.03 — Objective recognition
- AS01.04 — Relevant clarification
- AS01.05 — Task-specific assistance activation
- AS01.06 — Grounded response
- AS01.07 — Conversation continuity

### AS02 — Build Outfit

Integration: Coordinate context resources knowledge generation evaluation. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS02.

- AS02.01 — Occasion selection
- AS02.02 — Style or mood requirements
- AS02.03 — Customer preference consideration
- AS02.04 — Owned wardrobe resource selection
- AS02.05 — Mandatory constraint identification
- AS02.06 — Outfit generation
- AS02.07 — Candidate evaluation
- AS02.08 — Suitable outfit selection
- AS02.09 — Explanation
- AS02.10 — Save or continue result

### AS03 — Scan My Outfit

Integration: Coordinate authorized media observations evaluation improvements. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS03.

- AS03.01 — Approved camera or image acquisition
- AS03.02 — Image validation
- AS03.03 — Garment and appearance observation
- AS03.04 — Outfit composition understanding
- AS03.05 — Compatibility evaluation
- AS03.06 — Contextual suitability evaluation
- AS03.07 — Improvement guidance
- AS03.08 — Uncertainty and limitation handling

### AS04 — Hairstyle Assistance

Integration: Use supported appearance information knowledge and practical guidance. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS04.

- AS04.01 — Relevant appearance information acquisition
- AS04.02 — Hair and face information interpretation
- AS04.03 — Hairstyle reference understanding
- AS04.04 — Personalized suitability evaluation
- AS04.05 — Suitable hairstyle recommendation
- AS04.06 — Recommendation explanation
- AS04.07 — Practical barber guidance where approved
- AS04.08 — Save or continue hairstyle decision

### AS05 — Beard and Grooming Assistance

Integration: Coordinate appearance requirements grooming and maintenance. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS05.

- AS05.01 — Relevant beard and grooming context
- AS05.02 — Appearance compatibility
- AS05.03 — Suitable beard or grooming options
- AS05.04 — Practical grooming guidance
- AS05.05 — Maintenance requirements
- AS05.06 — Recommendation explanation

### AS06 — Appearance Comparison

Integration: Compare alternatives using consistent criteria. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS06.

- AS06.01 — Alternative selection
- AS06.02 — Comparison objective
- AS06.03 — Relevant comparison criteria
- AS06.04 — Personal suitability comparison
- AS06.05 — Trade-off explanation
- AS06.06 — Supported decision guidance

### AS07 — Personalized Recommendations

Integration: Consume M2–M5 rather than independent intelligence. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS07.

- AS07.01 — Customer objective recognition
- AS07.02 — Relevant context assembly
- AS07.03 — Knowledge and resource retrieval
- AS07.04 — Recommendation generation or retrieval
- AS07.05 — Suitability evaluation
- AS07.06 — Quality validation
- AS07.07 — Recommendation explanation

### AS08 — Result and Action Continuity

Integration: Preserve validated results selections plans feedback. Inherited dimensions DIM01–DIM24: [04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md](04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md), family AS08.

- AS08.01 — Result presentation
- AS08.02 — Save eligible recommendation
- AS08.03 — Select appearance decision
- AS08.04 — Continue applicable action plan
- AS08.05 — Preserve relevant context
- AS08.06 — Acquire eligible feedback

### ML01 — Saved Looks

Integration: Preserve inspiration and generated-result relationships. Inherited dimensions DIM01–DIM24: [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md), family ML01.

- ML01.01 — Save visual inspiration
- ML01.02 — Save generated looks
- ML01.03 — Retrieve saved looks
- ML01.04 — View saved-look details
- ML01.05 — Preserve source relationships
- ML01.06 — Remove saved representation
- ML01.07 — Continue relevant assistance

### ML02 — Selected Looks

Integration: Maintain choices and feasibility context. Inherited dimensions DIM01–DIM24: [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md), family ML02.

- ML02.01 — Select appearance decision
- ML02.02 — Retrieve selected looks
- ML02.03 — Maintain decision context
- ML02.04 — Evaluate current feasibility
- ML02.05 — Continue selected decision
- ML02.06 — Update selection state

### ML03 — Wardrobe

Integration: Supply authoritative owned resources attributes availability. Inherited dimensions DIM01–DIM24: [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md), family ML03.

- ML03.01 — Add owned item
- ML03.02 — Approved item image acquisition
- ML03.03 — Item classification
- ML03.04 — Item attribute management
- ML03.05 — View wardrobe items
- ML03.06 — Retrieve relevant wardrobe resources
- ML03.07 — Edit item information
- ML03.08 — Manage availability
- ML03.09 — Remove item
- ML03.10 — Maintain outfit relationships
- ML03.11 — Record applicable wear information

### ML04 — Action Plans

Integration: Convert selected decisions into practical requirements. Inherited dimensions DIM01–DIM24: [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md), family ML04.

- ML04.01 — Create applicable action plan
- ML04.02 — Retrieve action requirements
- ML04.03 — Barber guidance
- ML04.04 — Grooming guidance
- ML04.05 — Outfit execution guidance
- ML04.06 — Maintain action state
- ML04.07 — Record completion
- ML04.08 — Continue interrupted action

### ML05 — Tried Looks

Integration: Preserve actual wear trial and outcomes. Inherited dimensions DIM01–DIM24: [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md), family ML05.

- ML05.01 — Record actual trial
- ML05.02 — Record outfit wear
- ML05.03 — Retrieve tried-look history
- ML05.04 — Maintain relevant look relationships
- ML05.05 — Acquire satisfaction evidence
- ML05.06 — Preserve actual outcome context

### ML06 — Maintenance

Integration: Maintain practical activities and progress evidence. Inherited dimensions DIM01–DIM24: [05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md](05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md), family ML06.

- ML06.01 — Retrieve maintenance requirements
- ML06.02 — Relevant hair maintenance
- ML06.03 — Relevant grooming maintenance
- ML06.04 — Maintain approved action continuity
- ML06.05 — Record maintenance completion
- ML06.06 — Provide eligible progress evidence

### ME01 — Profile

Integration: Manage authoritative information and corrections. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME01.

- ME01.01 — Retrieve customer profile
- ME01.02 — Present confirmed information
- ME01.03 — Edit approved profile information
- ME01.04 — Validate customer updates
- ME01.05 — Maintain relevant information freshness
- ME01.06 — Propagate authorized corrections

### ME02 — Style DNA

Integration: Present eligible M2-derived understanding. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME02.

- ME02.01 — Retrieve relevant style understanding
- ME02.02 — Present established style characteristics
- ME02.03 — Distinguish confirmed and inferred information
- ME02.04 — Reflect eligible preference evidence
- ME02.05 — Update understanding after relevant corrections

### ME03 — Preferences

Integration: Maintain explicit preferences and constraints. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME03.

- ME03.01 — Preferred aesthetics
- ME03.02 — Appearance and clothing preferences
- ME03.03 — Colour preferences
- ME03.04 — Occasion preferences
- ME03.05 — Comfort and practical preferences
- ME03.06 — Dislikes and applicable exclusions
- ME03.07 — Preference correction
- ME03.08 — Preference update propagation

### ME04 — Appearance Information

Integration: Manage supported appearance facts observations private media. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME04.

- ME04.01 — Hair information
- ME04.02 — Beard information
- ME04.03 — Face information
- ME04.04 — Body and fit information
- ME04.05 — Approved appearance photograph management
- ME04.06 — Appearance observations
- ME04.07 — Customer corrections
- ME04.08 — Information freshness

### ME05 — Style Progress

Integration: Consume S18 progress. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME05.

- ME05.01 — Retrieve authoritative progress
- ME05.02 — Relevant goals and milestones
- ME05.03 — Action-based progress
- ME05.04 — Outcome-based progress
- ME05.05 — Progress history where approved
- ME05.06 — Consistency with Home

### ME06 — Goals and Lifestyle

Integration: Maintain objectives and practical circumstances. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME06.

- ME06.01 — Relevant lifestyle information
- ME06.02 — Appearance goals
- ME06.03 — Persistent practical requirements
- ME06.04 — Current improvement objectives
- ME06.05 — Goal updates
- ME06.06 — Relevant context correction

### ME07 — Account and Settings

Integration: Manage authorized account and runtime settings. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME07.

- ME07.01 — Account information
- ME07.02 — Authentication and session management
- ME07.03 — Approved account settings
- ME07.04 — Approved application settings
- ME07.05 — Sign-out behavior
- ME07.06 — Account lifecycle

### ME08 — Privacy and Customer Control

Integration: Exercise privacy controls through enforcement systems. Inherited dimensions DIM01–DIM24: [06_ME_FUNCTIONAL_ARCHITECTURE.md](06_ME_FUNCTIONAL_ARCHITECTURE.md), family ME08.

- ME08.01 — Relevant privacy information
- ME08.02 — Applicable consent and permitted-use choices
- ME08.03 — Sensitive information management
- ME08.04 — Customer media protection
- ME08.05 — Applicable information deletion
- ME08.06 — Account deletion lifecycle

## 2. Shared capabilities
All capabilities are logical reusable responsibilities, not necessarily separate services. Core relationships do not imply repeated execution on every tab entry.

### CF01 — Application initialization

Authority: S22.

- Purpose: Establish valid runtime state
- Inputs: Entry configuration session destination
- Processing: Initialize necessary dependencies restore valid state
- Outputs: Ready or limited state
- Consumers/dependencies: All tabs; S01 S20–24
- Rules/recovery: No stale protected state; independent fallback
- Acceptance: Verify entry restart isolation

### CF02 — Account and guest context

Authority: S01/S23.

- Purpose: Establish identity authorization guest boundaries
- Inputs: Authentication or guest context
- Processing: Resolve scope permissions validity
- Outputs: Authorized context
- Consumers/dependencies: All protected features; S20 S22 S23
- Rules/recovery: Never associate guest data with unrelated account; recover session
- Acceptance: Verify guest signout switching

### CF03 — Customer information retrieval

Authority: S01–S05/M2.

- Purpose: Retrieve relevant authoritative facts
- Inputs: Scope objective requirements
- Processing: Retrieve permitted facts assess reliability assemble
- Outputs: Task context
- Consumers/dependencies: All tabs; S16–20 S23
- Rules/recovery: No unnecessary history transfer; partial context
- Acceptance: Verify consistency scope no repeated acquisition

### CF04 — Customer information acquisition

Authority: S02–S04.

- Purpose: Acquire facts preferences objectives
- Inputs: Explicit input corrections authorized observations
- Processing: Validate authority meaning scope reliability
- Outputs: Accepted update or consequence
- Consumers/dependencies: Approved acquisition; M2 M5 S13 S20 S23
- Rules/recovery: Confirmed versus inferred versus temporary; reconcile interrupted updates
- Acceptance: Verify persistence propagation; wardrobe outcomes account remain domain-owned

### CF05 — Approved navigation and handoff

Authority: S13/S22.

- Purpose: Continue approved workflow
- Inputs: Source destination objective references state
- Processing: Validate destination permissions context readiness
- Outputs: Context-preserving continuation
- Consumers/dependencies: All tabs; S01 S04 S07 S16 S20 S23
- Rules/recovery: Preserve back behavior canonical routes; restore source
- Acceptance: Verify no lost context or unauthorized navigation

### CF06 — Task readiness

Authority: S13/M2.

- Purpose: Determine supportability
- Inputs: Objective requirements resources permissions dependencies
- Processing: Assess sufficiency reliability eligibility alternatives
- Outputs: Ready conditional fallback not ready
- Consumers/dependencies: All workflows; M3–5 domain systems
- Rules/recovery: No universal profile completeness; acquire only necessary
- Acceptance: Verify no unsupported personalized decisions

### CF07 — Knowledge retrieval

Authority: S06/M3.

- Purpose: Retrieve eligible knowledge
- Inputs: Concepts category context requirements
- Processing: Resolve semantics retrieve assess applicability
- Outputs: Supported knowledge limits
- Consumers/dependencies: Discover Stylist Home; M5 S20 S23
- Rules/recovery: No draft unauthorized evidence; eligible alternatives
- Acceptance: Verify grounded explanations

### CF08 — Decision processing

Authority: M4.

- Purpose: Process decisions
- Inputs: Objective M2 M3 resources constraints
- Processing: Formulate candidates enforce constraints assess suitability
- Outputs: Candidates evidence limitations
- Consumers/dependencies: Today Stylist personalized workflows; S05–07 S13 M5
- Rules/recovery: Mandatory before ranking; eligible alternatives or inability
- Acceptance: Verify feasible relevant traceable decisions

### CF09 — Quality validation

Authority: M5.

- Purpose: Validate quality
- Inputs: Candidates requirements evidence policies
- Processing: Validate consistency eligibility constraints completeness uncertainty
- Outputs: Eligible limited correction rejection
- Consumers/dependencies: Intelligence workflows; M2–4 S06 S19 S24
- Rules/recovery: Generation not validity; selectively correct or withhold
- Acceptance: Verify no bypass

### CF10 — Media acquisition and processing

Authority: S03/S05/S07/S21.

- Purpose: Process authorized media
- Inputs: Customer garment catalogue images permissions
- Processing: Validate purpose processing provenance
- Outputs: Media relationships observations
- Consumers/dependencies: Scan hair Wardrobe Discover Me; S20 S22 S23 M5
- Rules/recovery: Private not public; recover denial invalid upload provider
- Acceptance: Verify ownership quality lifecycle

### CF11 — Persistence and retrieval

Authority: S20.

- Purpose: Maintain reliable information
- Inputs: Authorized domain operations
- Processing: Validate persist retrieve
- Outputs: Actual status and records
- Consumers/dependencies: Stateful systems; domain owners S21–24
- Rules/recovery: Persistence not business authority; reconcile uncertain writes
- Acceptance: Verify integrity no duplicates

### CF12 — Synchronization and refresh

Authority: S20–S22.

- Purpose: Synchronize relevant information
- Inputs: Accepted updates dependencies runtime
- Processing: Identify affected representations refresh invalidate
- Outputs: Valid current state
- Consumers/dependencies: All tabs; domain owners S13 S23
- Rules/recovery: No late overwrite; reconcile interruption
- Acceptance: Verify corrections and lifecycle consistency

### CF13 — Feedback and outcome acquisition

Authority: S19.

- Purpose: Acquire evidence
- Inputs: Feedback choices activities outcomes
- Processing: Preserve meaning classify assess reliability
- Outputs: Eligible progress learning evidence
- Consumers/dependencies: M2 M5 S18; S16 S17 S20 S23
- Rules/recovery: Save select wear satisfaction distinct; reconcile duplicates
- Acceptance: Verify no fabricated execution

### CF14 — Customer learning

Authority: M2/M5.

- Purpose: Improve understanding
- Inputs: Authorized classified evidence corrections
- Processing: Assess relevance reliability conflicts scope
- Outputs: Derived understanding improvement evidence
- Consumers/dependencies: Home Discover Stylist Style DNA; S02–05 S19 S20 S23 S24
- Rules/recovery: No silent confirmed preference or policy rewrite; invalidate restricted evidence
- Acceptance: Verify customer control

### CF15 — Security and privacy

Authority: S23.

- Purpose: Enforce permitted behavior
- Inputs: Identity permissions scope policies
- Processing: Authenticate authorize isolate enforce
- Outputs: Permit or deny
- Consumers/dependencies: All systems; S01 S20–22 S24
- Rules/recovery: Not UI-only; contain unauthorized access
- Acceptance: Verify isolation media protection permitted use

### CF16 — Error handling and recovery

Authority: S13/S20–S24.

- Purpose: Recover failures
- Inputs: Failure state dependencies
- Processing: Classify actual outcome recover
- Outputs: Recovered alternative or failure
- Consumers/dependencies: All workflows domain providers
- Rules/recovery: No false success; safe retry
- Acceptance: Verify no corruption exposure false outcomes

### CF17 — Production reliability

Authority: S24.

- Purpose: Maintain production reliability
- Inputs: Evidence incidents configuration releases
- Processing: Monitor assess recover govern
- Outputs: Status release evidence
- Consumers/dependencies: All systems; S20–23 domain systems
- Rules/recovery: Approval not release; incident backup DR
- Acceptance: Verify production readiness

### CF18 — Accessibility and platform behavior

Authority: S22/S24.

- Purpose: Preserve usable platform behavior
- Inputs: Platform permissions lifecycle accessibility
- Processing: Apply approved behavior validate
- Outputs: Usable experience
- Consumers/dependencies: All tabs; S21 S23
- Rules/recovery: Preserve UI document limitations; handle denial interruption
- Acceptance: Verify Android iOS accessibility

## 3. Shared activation
Tab order H/D/AS/ML/ME; C core, T conditional. CF01,02,05,12,15,16,17,18: CCCCC. CF03: CTCTC; CF04: TTCTC; CF06: CTCCC; CF07: TCCTT; CF08/09: TTCTT; CF10: TCCCC; CF11: CTCCC; CF13: TTTCT; CF14: TTTTC. No core relationship requires repeated execution.
## 4. Systems and subsystems

## 4.1 System relationships and inherited responsibility areas

- S01 — Identity & Account — Identity authentication account session ownership isolation lifecycle
- S02 — Customer Profile — Profile preferences lifestyle persistent constraints correction metadata
- S03 — Appearance — Appearance attributes hair beard face body/fit photo acquisition analysis correction
- S04 — Intention & Context — Intentions occasions situational constraints lifecycle restoration handoff
- S05 — Wardrobe — Item management classification attributes images availability retrieval relationships consistency
- S06 — Fashion Knowledge — Taxonomy concept identity attributes principles relationships context evidence validation lifecycle access
- S07 — Visual Catalogue — Acquisition reference identity classification metadata knowledge linking quality rights retrieval
- S08 — Discovery — Category retrieval collections search filters Trending personalization details related references handoff
- S09 — M2 Customer Understanding — Customer retrieval attribute interpretation preference understanding behavior situational understanding readiness reliability conflict handling context assembly learning
- S10 — M3 Fashion Intelligence — Concepts attributes retrieval rule applicability relationships context comparison grounding uncertainty
- S11 — M4 Decision Engine — Formulation candidate retrieval generation constraints compatibility personal suitability contextual suitability preferences ranking/comparison selection explanation traceability
- S12 — M5 Quality & Improvement — Input quality knowledge quality constraint validation recommendation validation consistency uncertainty completeness outcome assessment measurement improvement
- S13 — Workflow Orchestration — Routing workflow definition requirements readiness context coordination conditional execution state recovery completion
- S14 — AI Stylist — Conversation interpretation mode guidance delegation response explanation handoff continuity
- S15 — Home Experience — Home context Today's Look intentions quick assistance personalization progress refresh
- S16 — Looks Management — Look representation saved looks selection tried looks lifecycle relationships retrieval consistency
- S17 — Action & Maintenance — Action plans barber guidance beard/grooming guidance outfit execution maintenance completion lifecycle
- S18 — Style Progress — Goals habits overview journey calculation synchronization
- S19 — Feedback & Outcomes — Acquisition decision feedback execution outcomes satisfaction classification history intelligence integration
- S20 — Data & Persistence — Customer data appearance-domain data knowledge media retrieval integrity relationships version/history retention/deletion
- S21 — Integration & Providers — Internal communication application APIs AI capabilities visual capabilities trend/context capabilities adapters dependency recovery compatibility
- S22 — Application Runtime — Initialization navigation state hydration/synchronization session network cache background execution runtime recovery/platform
- S23 — Security & Privacy — Authentication authorization isolation sensitive information consent media privacy credentials provider privacy retention/deletion auditing
- S24 — Operations & Reliability — Environments deployment configuration monitoring observability analytics backup/disaster recovery performance scalability/cost incidents release governance

Original D03 subsystem names and reconstructed registry require reconciliation. Domain authority remains with each system: S01 identity; S02 confirmed preferences; S03 appearance; S04 intention; S05 owned resources; S06 knowledge; S07 reference identity; S08 exploration; M2 derived context; M3 applied interpretation; M4 candidates; M5 quality; S13 workflow; S14 conversation; S15 Home presentation; S16 saved/selected/tried looks; S17 actual actions; S18 progress; S19 evidence; S20 persistence; S21 providers; S22 runtime; S23 privacy; S24 operational evidence. Consumers do not become owners.
## 5. Duplication prevention
Today and Build Outfit share decisions but differ in entry context; For You explores relevance versus personalized task decisions; Trending popularity differs from suitability; catalogue identity differs from saved representation; wardrobe ownership differs from inspiration; scan evaluation differs from actual wear; selection differs from action plan; Home and Me share S18; Profile confirmed facts differ from Style DNA; conversation differs from current intention; feedback differs from progress; privacy UI differs from enforcement; garment and appearance images differ in purpose; decision explanation differs from general knowledge. Repeated labels alone do not justify consolidation.
## 6. Ten cross-tab pairs
- Home ↔ Discover: objective/exploration context; eligible references and continuity.
- Home ↔ Stylist: intention/request; eligible result/status.
- Home ↔ My Looks: look/resource/action context; actual action/progress.
- Home ↔ Me: requirements/acquisition; confirmed facts/corrections/progress.
- Discover ↔ Stylist: reference/objective/constraints; evaluation/recreation.
- Discover ↔ My Looks: save/continue reference; saved state/resources.
- Discover ↔ Me: eligible interest; confirmed preferences/derived relevance.
- Stylist ↔ My Looks: validated result/selection/practical requirements; resources/actions/outcomes.
- Stylist ↔ Me: contextual acquisition/correction; relevant facts/understanding.
- My Looks ↔ Me: resources/decisions/experience; goals/preferences/progress.
No new direct routes; communication may occur through authoritative updates without navigation.

## 7. Communication contracts

- XC01 — S22 → S01/S23: runtime scope
- XC02 — S01/S23 → relevant systems: authorization
- XC03 — S02 → M2: confirmed information
- XC04 — S03 → M2: appearance
- XC05 — S04 → M2: objective requirements
- XC06 — S05 → M2: actual resources
- XC07 — S16/S17 → M2: eligible decision/activity
- XC08 — S19 → M2: classified outcomes
- XC09 — Experience → S13: workflow objective
- XC10 — S13 → M2: context/readiness request
- XC11 — M2 → S13: understanding/readiness
- XC12 — S13 → S02–04: acquisition/correction
- XC13 — S02–04 → dependencies: accepted change
- XC14 — S06 → M3: eligible knowledge
- XC15 — S06 → S07/S08: taxonomy semantics
- XC16 — S07 → S08: references metadata
- XC17 — S08 → M2: personalization request
- XC18 — M2 → S08: authorized relevance
- XC19 — S21 → S08: approved trend/product information
- XC20 — S08 → S13: continuation
- XC21 — S13 → S14: assistance activation
- XC22 — M2 → M4: customer understanding
- XC23 — M3 → M4: fashion interpretation
- XC24 — S05 → M4: resources feasibility
- XC25 — S13 → M4: objective requirements
- XC26 — M4 → M5: candidates evidence
- XC27 — M5 → M4/S13: validation consequence
- XC28 — S13 → S14/S15: eligible result limitations
- XC29 — S14/S15/S08 → S16: save/selection
- XC30 — S16 → experiences: saved/selected state
- XC31 — S16 → S17: selected decision requirements
- XC32 — S17 → S16: execution relationship
- XC33 — S16/S17 → S19: source activity evidence
- XC34 — S19 → S18: progress evidence
- XC35 — S18 → S15/Me: progress
- XC36 — S19 → M5: actual quality evidence
- XC37 — M2 → Me: Style DNA
- XC38 — M5 → S24: improvement evidence
- XC39 — M3/M5 → S06: knowledge gaps
- XC40 — S03/S05/S07 → S21: media request
- XC41 — S21 → domain owner: supported result limits
- XC42 — Domain owners ↔ S20: persistence retrieval
- XC43 — S20–22 → dependencies: synchronization invalidation
- XC44 — Me → S23: privacy control
- XC45 — S23 → affected systems: restrictions
- XC46 — S01/S23 → S20–22: account lifecycle protected state
- XC47 — S13/S20–24 ↔ affected systems: recovery
- XC48 — S24 ↔ relevant systems: monitoring release governance

Every contract preserves authority, scope, purpose, identity, reliability, freshness, version validity, privacy, actual outcome and recovery. Supplement existing tab contracts. D06 defines schemas and transport; no event bus or microservice selected.
## 8. Execution and customer model
CE01 activation; CE02 objective; CE03 requirements; CE04 readiness; CE05 resources; CE06 knowledge; CE07 execution; CE08 validation; CE09 communication; CE10 persistence; CE11 action/outcome; CE12 learning. Conditional stages, not mandatory sequence. Save/retrieve/edit need no unnecessary reasoning; actual actions may occur days later. One distributed logical model: S01 identity, S02 confirmed preferences, S03 appearance, S04 objective, S05 resources, S16 decisions, S16/17 activity, S18 progress, S19 outcomes, M2 derived understanding, S23 permissions. Four scopes persistent/situational/session-task/historical; six reliability states confirmed/inferred/uncertain/missing/outdated/conflicting. Bold party request does not replace minimalist preference. Preserve historical context and use current facts for future tasks.
## 9. Readiness and progressive acquisition
Acquire only necessary information; no universal onboarding gate. Textual example: general browsing may proceed without preferences; authorized preferences improve relevance. Owned-only requires authorization actual available resources and eligible knowledge; missing prerequisites require acquisition or fallback, not invented ownership. Personal hairstyle requires supported hair information and eligible knowledge, subject to permitted use and validation; otherwise general guidance. Private Profile requires authorization; general knowledge requires eligibility not unnecessary personal data. Other dependencies assumed available. Ready/conditional/fallback/not ready.
## 10. Intelligence and knowledge
M2 assembles relevant facts, preferences, resources, constraints and readiness; M3 applicable eligible concepts principles relationships; M4 retrieval generation feasibility suitability comparison ranking; M5 input/knowledge/result quality, consistency uncertainty completeness correction. M5 checks before and during generation too. Logical activation not provider calls. R required, C conditional, – inactive; deterministic auth/integrity always apply.
| Operation | M2 | M3 | M4 | M5 |
|---|---|---|---|---|
| Home retrieval | C | - | - | C |
| Today's Look | R | R | R | R |
| General category browsing | - | - | - | - |
| For You | R | C | C | C |
| Trending | C | C | - | C |
| Semantic search | C | C | - | C |
| General knowledge | - | R | - | R |
| Build Outfit | R | R | R | R |
| Scan evaluation | C | R | R | R |
| Personal hairstyle | R | R | R | R |
| Personal grooming | R | R | R | R |
| Comparison | C | R | R | R |
| Save reference | - | - | - | - |
| Select validated result | C | - | C | C |
| Wardrobe retrieval | - | - | - | - |
| Garment classification | C | C | - | C |
| Personal action guidance | C | R | C | R |
| Record wear | - | - | - | - |
| Profile retrieval | - | - | - | - |
| Style DNA refresh | R | C | - | C |
| Edit preference | C | - | - | C |
| Progress retrieval | - | - | - | - |
| Interpret outcomes | R | C | - | R |
| Account/privacy | - | - | - | - |

DEC-032/033/054 remain applicable: evidence review usage assessment release authorization; draft-only never customer-facing; private observations not public knowledge. Strategies: deterministic retrieval, rule filtering, semantic retrieval, contextual ranking, generation, compatibility, personal/contextual suitability, comparison, explanation, validation/correction. Precedence: authorization, eligibility, mandatory constraints, actual feasibility, suitability, ordinary preferences/dislikes, quality/uncertainty/completeness, ranking/presentation. No new weights or exclusion schemas; quality checks throughout.
## 11. Decision lifecycle and synchronization
Reference/generated possibility → evaluated result → saved → selected → plan → actual execution → actual outcome → progress/learning; not mandatory sequence. View is exposure not preference; save interest not ownership; generation not validity; validation not acceptance; selection not wear; plan not completion; wear not satisfaction; haircut not automatically confirmed appearance; positive feedback not universal suitability; absent feedback unknown. Saved outfit wear preserves actual relationship, no duplicate ownership or assumed components. Migration 0049 historical evidence only.
Correction example: relaxed-fit preference accepted by S02; M2/S13/S20–22 identify affected contexts; Home personalization, Discover ranking, Stylist context, Me representation refresh; unrelated wardrobe/history unchanged. Appearance update affects appearance tasks; objective change active workflow; unavailable item feasibility; save/remove saved state; completion lifecycle/progress; outcome correction learning/progress; permission restriction processing; account switch protected state; withdrawn reference continuation. No universal regeneration; reject late stale results.
## 12. Learning, media and commerce
Three loops: S19 classified evidence → reliability → M2 derived understanding → future context; M5/M4/S24 quality issue → proposed improvement → regression verification → authorized change; S06/M3/M5 gap → evidence → review → eligibility → authorized publication. No autonomous training or policy rewrite. Explicit preference confirmed within scope; browsing potential interest; save preserved interest; ownership resource; selection choice; wear usage; difficulty negative practical experience; positive reported satisfaction; correction authoritative; missing unknown. Inference never silently replaces confirmed facts.
Media: S03 appearance photos; relevant appearance/workflow owner outfit scans; S05 garment photos/extracted images; S07 public references; result owner generated representations. CF10 validates purpose provenance quality lifecycle. Multiple authorized relationships possible; scan not automatic wardrobe extraction/publication/unrelated inference. Garment extraction and virtual try-on preserve approved scope, exact controls unresolved.
IA-P08/QC-03: generic reference not verified product; verified identity/attributes; offer source validity conditions price; budget supported price/currency only; complete-look components/cost limits; owned vs acquisition; no invented availability/affordability; action plan missing resources. Unknown price not zero; expired offer not current. No live pricing/inventory checkout payment affiliate ranking autonomous purchasing expansion.

## 13. Combined workflows

- CW01 — General exploration: S22 entry S01/S23 guest/account S07 references S06 taxonomy S08 search/filter state approved continuation eligible evidence only. Accept useful general exploration without fabricated preferences or forced Profile.
- CW02 — Today's Look: Home objective S02–05/M2 context S13 readiness M3 knowledge M4 options M5 validation S15 presentation S16/17 continuation. Accept shared engine.
- CW03 — Reference recreation: S08 complete look S07 identity/components S13 handoff S05 resources M2–4 recreation M5 validation S14 result S16 choice. Accept no fabricated ownership.
- CW04 — Owned outfit: objective M2 context S05 available garments M3 compatibility M4 combinations M5 constraints S14 options S16 selection. Accept no invented garments.
- CW05 — Scan improvement: CF10 authorized media supported visible observations M2 context M3 principles M4 evaluation M5 validation approved continuation. Accept no unsupported facts or fabricated wear.
- CW06 — Haircut: Discover reference S13 handoff S03 hair M2–5 guidance S16 choice S17 barber actual completion S19 outcome M2/M5 learning. Accept selection not current hair.
- CW07 — Grooming: supported context eligible knowledge suitable guidance quality S17 maintenance actual completion S18 progress learning. Accept planned versus completed.
- CW08 — Comparison: alternatives identity objective criteria M2–4 evaluation M5 consistency customer choice S16 persistence. Accept consistent criteria no universal superiority.
- CW09 — Saved wear: S16 retrieval S05 availability intended use actual wear relationship S19 feedback S18 progress M2/M5 learning. Accept no duplicate ownership/progress/outcomes.
- CW10 — Correction: explicit input S02 acceptance M2 reconciliation CF12 refresh future Home Discover Stylist historical integrity. Accept no stale reversal.
- CW11 — Privacy/deletion: approved request S01/S23 authorization scope enforcement S20–22 reconciliation M2/M5 derived evidence S23/S24 verification. Accept no false deletion.
- CW12 — Interrupted workflow: detect classify actual status protect valid information retry/reconcile/alternative restore valid state communicate status operational evidence. Accept no false success/corruption.

## 14. New and returning customer scenarios
New Arjun wants everyday improvement: Home need; Discover minimalist outfits S07/S08; confirms comfort/minimalism through Me or contextual acquisition S02; Stylist work outfit S04/S13; adds actual garments S05; M2–5 create/validate; My Looks save/select; actual wear; S19 feedback S18 progress; M2 future Home Discover Stylist Style DNA. No fabricated history, no need to complete in one session; support interruption/return.
Returning hypothetical: 24 items, 12 saves, 8 wear events, 5 outcomes; minimalist, relaxed comfort, inferred classic interest, interview, hair potentially outdated, positive/negative experience. Restore account; Home interview; Discover professional references; Stylist handoff; M2 preferences/resources/outcomes; M3 knowledge; M4 feasible options; M5 validation; My Looks selection/plan; actual wear feedback; S18 consistent Home/Me; learning. Hair freshness need not block outfit but may affect hair task.
Outfit example: office/relaxed/owned-only/navy trousers available. Navy shirt + beige trousers owned relaxed eligible; white shirt + navy trousers owned regular eligible only when available; black shirt + tailored trousers office unowned excluded under owned-only; neutral T-shirt + relaxed jeans casual owned and classic polo + chinos casual unowned outside office. Casual objective changes eligible set; relaxing owned-only permits acquisition candidates without claiming ownership or purchase feasibility. Fit ranks only after mandatory constraints. Other knowledge/compatibility/quality assumed; not scoring formula.
## 15. Dependencies and efficiency
Generation outage: Profile/browsing/saves/wardrobe potentially independent; new generation affected. Appearance provider outage: existing facts/account independent, new observations affected. Trend outage: general references/saves independent, current popularity affected. Offer outage: generic/owned assistance independent, current price affected. Knowledge outage: deterministic operations independent, knowledge decisions limited. M2 refresh outage: valid confirmed facts independent, new personalization limited. Progress outage: wardrobe/exploration independent; progress unavailable. Auth outage: approved public/guest independent, protected affected. Persistence outage: eligible nonpersistent operations independent, reliable writes affected. Expected not verified.
Initialize necessary dependencies; reuse valid tab context; deterministic Profile, filters, saves, wardrobe, wear, progress, signout; indexed categories where appropriate; new outfit applicable M2–5; reopen valid result revalidate as needed; correction affected only; deletion scoped. Example 100 operations, 55 deterministic, 40% of remaining 45 reused =18, 27 new intelligence-dependent; hypothetical not calls or measured savings. No bypass auth eligibility feasibility quality. Cache/index/concurrency/infrastructure/latency/cost D06/D08.

## 16. Security and privacy

- XS01 — Identity correct scope
- XS02 — Authentication session validity
- XS03 — Authorization each protected operation
- XS04 — Isolation prevent cross-customer access
- XS05 — Protect authoritative and derived model
- XS06 — Appearance sensitive purpose limitation
- XS07 — Protect original and derived private media
- XS08 — Protect wardrobe resources/images
- XS09 — Protect conversation context
- XS10 — Provider minimum authorized transfer
- XS11 — No unauthorized draft exposure
- XS12 — Enforce current consent
- XS13 — Learning permitted evidence only
- XS14 — Cache no stale/cross-account exposure
- XS15 — Logs no unnecessary personal data/credentials
- XS16 — Analytics approved meaning/privacy
- XS17 — Authoritative retention
- XS18 — Deletion affected records/derived representations
- XS19 — Recovery no unauthorized restoration
- XS20 — Authorized audit evidence

Account A late response after B login must be rejected, including images, profile, saves, progress, conversation, derived context. Changed permissions restrict cached and derived evidence. Legal retention, provider guarantees and deadlines unresolved.

## 17. Failure recovery

- XF01 — Initialization fails: accurate limited/unavailable state
- XF02 — Session restoration fails: approved auth recovery
- XF03 — Guest invalid: valid guest scope
- XF04 — Account switch: reject previous-account response
- XF05 — Missing facts: necessary acquisition/fallback
- XF06 — Outdated facts: refresh/limit
- XF07 — Conflicting facts: authoritative reconciliation
- XF08 — Retrieval fails: valid partial context no fabrication
- XF09 — Interrupted update: reconcile actual persistence
- XF10 — Concurrent corrections: authoritative accepted state
- XF11 — Invalid handoff reference: reject/recover source
- XF12 — Destination unavailable: source state/alternative
- XF13 — Insufficient readiness: limit/stop
- XF14 — Missing owned resource: no invented ownership
- XF15 — Availability changes: reassess feasibility
- XF16 — Knowledge unavailable: limit claims
- XF17 — Ineligible knowledge: exclude
- XF18 — Withdrawn reference: reconcile continuation
- XF19 — Stale trend: no current claim
- XF20 — Unknown price: no verified budget claim
- XF21 — Expired offer: not valid
- XF22 — Generation fails: valid context/alternatives
- XF23 — Hard constraint violation: reject/correct
- XF24 — Quality insufficient: limit/correct/withhold
- XF25 — Media permission denied: approved alternatives
- XF26 — Upload interrupted: reconcile safely
- XF27 — Media insufficient: reject unsupported observations
- XF28 — Provider unavailable: independent functionality
- XF29 — Save interrupted: reconcile saved state
- XF30 — Duplicate save/wear: prevent duplicates
- XF31 — Selection/plan inconsistent: S16/S17 reconcile
- XF32 — Outcome missing: unknown
- XF33 — Outcome corrected: progress/learning reconcile
- XF34 — Home/Me progress differs: S18
- XF35 — Sync interrupted: refresh valid state
- XF36 — Late response: reject obsolete/unauthorized
- XF37 — Permission changes mid-task: enforce current use
- XF38 — Deletion partial: accurate status/recover
- XF39 — Network/restart: restore valid authorized state
- XF40 — Incident/incompatible release: containment recovery governance

## 18. Production requirements
Environment isolation; compatible deployment; approved configuration; critical workflow monitoring; privacy-preserving observability; analytics distinguishes exploration/decision/action/outcome; authorized backup; disaster recovery respecting privacy; responsive performance; growing customer/resource/evidence scalability; avoid unnecessary providers; incident containment; evidence-based release; Android/iOS native permissions/lifecycle; accessibility. FD-P04D-01 inherited evidence subject to reconciliation. No new vendor topology numerical targets retention or release authorization.

## 19. Acceptance scenarios (future verification, not passed tests)

- XA01 — Initialize valid context
- XA02 — Restore authorized returning state
- XA03 — Preserve guest behavior
- XA04 — Prevent unauthorized operations
- XA05 — Correct scope across tabs
- XA06 — Handle auth expiration
- XA07 — Approved signout
- XA08 — Invalidate previous account
- XA09 — Reject late previous-account responses
- XA10 — Restore valid restart state
- XA11 — Retrieve confirmed facts
- XA12 — Separate inference
- XA13 — Four scopes
- XA14 — Six reliability states
- XA15 — Progressive acquisition
- XA16 — Avoid repeated questions
- XA17 — Task readiness
- XA18 — General assistance without personal facts
- XA19 — Acquire only necessary
- XA20 — Privacy during assembly
- XA21 — Home intention continuation
- XA22 — Relevant Home context
- XA23 — Shared Today decisions
- XA24 — Eligible general Discover
- XA25 — For You versus Trending
- XA26 — Category and footwear breadth
- XA27 — Search/filter context
- XA28 — Reference identity provenance
- XA29 — Complete look handoff
- XA30 — Return navigation/source state
- XA31 — Eligible knowledge
- XA32 — No draft exposure
- XA33 — DEC-054
- XA34 — M2 context
- XA35 — M3 interpretation
- XA36 — M4 eligible candidates
- XA37 — Mandatory before ranking
- XA38 — M5 validation
- XA39 — Uncertainty limits
- XA40 — Avoid unnecessary intelligence
- XA41 — Conversation objective
- XA42 — Build relevant context
- XA43 — Owned-only
- XA44 — Authorized scan media
- XA45 — Observation versus fact
- XA46 — Hair reference context
- XA47 — Grooming requirements
- XA48 — Consistent comparison
- XA49 — Result/explanation continuity
- XA50 — Protect original/derived media
- XA51 — Canonical saved identity
- XA52 — Save versus selection
- XA53 — Actual ownership
- XA54 — Availability
- XA55 — Garment classification
- XA56 — Garment image relationships
- XA57 — Selection/plan relationships
- XA58 — Actual wear
- XA59 — Saved outfit wear relationship
- XA60 — No duplicate lifecycle
- XA61 — Authoritative Profile
- XA62 — Eligible Style DNA
- XA63 — Dislike versus exclusion
- XA64 — Explicit corrections
- XA65 — Discover refresh
- XA66 — Stylist refresh
- XA67 — Temporary scope
- XA68 — Current appearance
- XA69 — Reject stale updates
- XA70 — Historical meaning
- XA71 — Exposure versus interest
- XA72 — Choice versus execution
- XA73 — Execution versus satisfaction
- XA74 — Unknown outcomes
- XA75 — Classify actual feedback
- XA76 — S18 progress
- XA77 — Home/Me consistency
- XA78 — M2 update
- XA79 — Governed M5 improvement
- XA80 — No automatic knowledge rewrite
- XA81 — Generic versus verified product
- XA82 — Product identity
- XA83 — Price provenance
- XA84 — QC-03 currency
- XA85 — Expired offers excluded
- XA86 — Unknown price
- XA87 — No unsupported budget compliance
- XA88 — Complete-look components
- XA89 — Owned versus acquisition
- XA90 — No commerce expansion
- XA91 — Protected authorization
- XA92 — Cross-customer isolation
- XA93 — Private photos
- XA94 — Wardrobe/conversation privacy
- XA95 — Provider transfer restriction
- XA96 — Permitted use
- XA97 — No unauthorized learning
- XA98 — Derived reconciliation
- XA99 — Deletion lifecycle
- XA100 — No false deletion completion
- XA101 — Reuse authorized context
- XA102 — No unnecessary AI for deterministic operations
- XA103 — Affected refresh only
- XA104 — Independent provider failure behavior
- XA105 — Media recovery
- XA106 — Uncertain persistence reconciliation
- XA107 — Duplicate prevention
- XA108 — Source state after handoff failure
- XA109 — Reject obsolete responses
- XA110 — Accurate recovery status
- XA111 — New journey
- XA112 — Returning journey
- XA113 — Discover–Stylist–Looks continuity
- XA114 — Wear–progress–learning
- XA115 — Correction propagation
- XA116 — Privacy changes across systems
- XA117 — Android native
- XA118 — iOS native
- XA119 — Accessibility and operational recovery
- XA120 — Evidence-based release

## 20. Safeguards

- XR01 — Preserve approved UI/UX
- XR02 — Preserve navigation placements
- XR03 — Preserve 35 families
- XR04 — Preserve 227 entries
- XR05 — Preserve 18 shared capabilities
- XR06 — Preserve 24 systems
- XR07 — Preserve three layers
- XR08 — No duplicate customer model
- XR09 — Domain ownership
- XR10 — Me not central runtime
- XR11 — Stylist not exclusive intelligence owner
- XR12 — S13 coordination
- XR13 — M2 understanding
- XR14 — M3 eligible interpretation
- XR15 — M4 decisions
- XR16 — M5 quality improvement
- XR17 — Confirmed versus inferred
- XR18 — Scope reliability
- XR19 — No unnecessary acquisition
- XR20 — Task readiness
- XR21 — Authoritative corrections
- XR22 — Temporary context
- XR23 — Mandatory constraints
- XR24 — Dislike versus hard exclusion
- XR25 — Actual feasibility
- XR26 — No fabricated ownership
- XR27 — Popularity versus suitability
- XR28 — Reference relevance versus personal suitability
- XR29 — Knowledge eligibility
- XR30 — DEC-054
- XR31 — Private media
- XR32 — Reference identity provenance
- XR33 — Generic versus verified products
- XR34 — Price currency offer limits
- XR35 — No commerce expansion
- XR36 — Saved selected owned executed distinct
- XR37 — Behavior versus satisfaction
- XR38 — Unknown outcomes
- XR39 — S18 progress
- XR40 — S19 evidence
- XR41 — No autonomous policy rewrite
- XR42 — Avoid unnecessary AI/provider calls
- XR43 — Valid continuation context
- XR44 — No stale overwrite
- XR45 — Isolation
- XR46 — Consent permitted use
- XR47 — Retention deletion
- XR48 — Recovery no false success
- XR49 — Evidence before completion
- XR50 — No release through approval

## 21. Existing evidence versus expected integration
Historical evidence: Flutter navigation/design, Home Today, Discover For You Trending categories, Build Outfit Profile mapping, Scan browser E2E (native pending), hairstyle/grooming architecture, wardrobe management/classification, migration 0049 saved wear, Profile design, personalization decision engine, Module 4 knowledge/decisions, Home/Profile progress, D02/D04 learning. Hard aesthetic exclusions distinct support missing and request overrides blocked in prior reports; backend CI verification blockers; production partial historical evidence. Audit current status rather than assume complete or missing. Expected integration: canonical routes/context, shared decisions, reliable exploration/handoff, customer/knowledge/resource coordination, native scan, actual action continuity, authoritative availability, saved wear relationships, correction propagation, consistent preference semantics, eligible knowledge, one progress representation, governed learning, passing CI and production acceptance.

## 22. Supplementary requirements

- XX01 — Preserve five approved tab architectures (A)
- XX02 — Preserve inherited identifiers (A)
- XX03 — Preserve exact CF identities (A)
- XX04 — Preserve S01–24 authority (A)
- XX05 — One logical customer model (A)
- XX06 — Reusable shared contracts (F)
- XX07 — Ten cross-tab relationships (F)
- XX08 — Contextual handoff approved navigation (A/F)
- XX09 — Task readiness (A/F)
- XX10 — Progressive acquisition (A)
- XX11 — Correction propagation (F)
- XX12 — Prevent duplicate intelligence (F)
- XX13 — Knowledge eligibility (A)
- XX14 — Actual resource feasibility (A)
- XX15 — Decision action outcome distinctions (A)
- XX16 — Progress consistency (A)
- XX17 — Three improvement loops (A/F)
- XX18 — Purpose-specific media relationships (F)
- XX19 — Product offer budget boundaries (A)
- XX20 — Independent capabilities during failures (F)
- XX21 — Preserve reported personalization (E)
- XX22 — Preserve reported saved wear (E)
- XX23 — Historical UI/function reconciliation (U)
- XX24 — Actual combined readiness (U)

## 23. Unresolved areas

- XU01 — Me/Profile My Looks/Wardrobe naming — D05-R1.8
- XU02 — Historical UI approval — D05-R1.8
- XU03 — Exact cross-tab routes — D05-R1.8
- XU04 — Repeated labels overlaps — D05-R1.8
- XU05 — Original D03 registry — D05-R1.8/D03
- XU06 — Shared implementation boundaries — implementation architecture
- XU07 — Canonical customer schemas — D06
- XU08 — Goal ownership — D06
- XU09 — Context contracts — D06
- XU10 — Reliability freshness metadata — D06
- XU11 — Handoff payloads references — D06
- XU12 — Workflow state — D06
- XU13 — Correction mechanism — D06
- XU14 — Synchronization invalidation — D06
- XU15 — Duplicate operation prevention — D06
- XU16 — Media ownership lifecycle — D06
- XU17 — Extraction virtual try-on scope — D05 reconciliation
- XU18 — Product offer source ownership — D06
- XU19 — Budget QC-03 contracts — D06
- XU20 — Hard aesthetic exclusion — policy/D06
- XU21 — Request override — policy/D06
- XU22 — Numerical ranking — D04 governance
- XU23 — Learning weights thresholds — D04 governance
- XU24 — Progress milestones — S18/D06
- XU25 — Guest conversion — D07
- XU26 — Journey branches — D07
- XU27 — Provider guarantees — D08
- XU28 — Performance cost targets — D08
- XU29 — Retention deletion recovery — D06/D08
- XU30 — Decision-register conflicts — authorized reconciliation
- XU31 — Current repository CI — audit
- XU32 — Native and production readiness — verification

## 24. Verification and next gate
All 35 families and 227 exact entries copied from inventory; 840 dimension mappings inherited by reference, not independently certified for substantive equivalence. 18 CF exact labels and authority copied. Structural counts verified below. Interactive examples converted to text. This document consolidates reviewed content rather than verbatim transcription; full substantive equivalence not independently certified. No current Windows audit or repository changes. D05-R1.8 must reconcile historical UI, overlaps, exact registry and expected baseline before D06 data/communication, D07 journeys, D08 production and implementation audit. Seven of eight packages approved (87.5%); not implementation completion.
