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
