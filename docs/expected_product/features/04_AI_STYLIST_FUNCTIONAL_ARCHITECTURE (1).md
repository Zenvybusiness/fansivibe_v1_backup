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
