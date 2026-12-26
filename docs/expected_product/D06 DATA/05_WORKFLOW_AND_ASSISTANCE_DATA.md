# D06-R1.5 — Complete Workflow and Assistance Data Architecture

Founder approved; logical architecture only. Preserve D01–D05 and D06-R1.1–R1.4, all approved UI/UX, one shared customer model, canonical navigation and authority. No implementation, physical schemas, APIs, infrastructure or vendors authorized. A: inherited; F: approved logical elaboration; E: historical report; U: unresolved; V: source checked. Reconstructed consolidation; not certified verbatim.

DD17 belongs to S13, DD18 to S14; S15 owns derived Home experience only, not a new domain. Direct operations need no durable workflow or AI call; coordinated workflows manage dependencies; intelligent workflows invoke applicable M2–M5. S13 is not a fourth layer.

## Foundation rules (F)

| ID | Requirement |
|---|---|
| WAR01 | Maintain one shared customer model |
| WAR02 | Preserve authoritative domain ownership |
| WAR03 | Distinguish direct operations from coordinated workflows |
| WAR04 | Activate only approved workflow definitions |
| WAR05 | Preserve actual customer objective |
| WAR06 | Acquire only necessary task information |
| WAR07 | Distinguish mandatory, conditional and optional requirements |
| WAR08 | Preserve M2 readiness and M5 blocking findings |
| WAR09 | Activate only applicable intelligence responsibilities |
| WAR10 | Maintain task-specific authorized context |
| WAR11 | Preserve valid cross-tab continuity |
| WAR12 | Distinguish conversation from workflow execution |
| WAR13 | Distinguish customer messages from confirmed domain facts |
| WAR14 | Preserve grounded result explanations |
| WAR15 | Prevent duplicate operation effects |
| WAR16 | Revalidate material dependencies before continuation |
| WAR17 | Prevent obsolete results replacing current results |
| WAR18 | Preserve accurate cancellation and failure states |
| WAR19 | Distinguish computation, persistence and delivery |
| WAR20 | Distinguish task completion from real-world execution |
| WAR21 | Reuse eligible daily decisions and Home context |
| WAR22 | Preserve partial functionality during independent failures |
| WAR23 | Protect customer privacy and account isolation |
| WAR24 | Preserve approved UI/UX and unresolved implementation decisions |

## DD17 — Workflow and task context (F)

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| WF01 | Operation identity | Customer scope, operation reference, purpose |
| WF02 | Workflow definition | Approved identity, version, required capabilities |
| WF03 | Workflow instance | Definition reference, customer scope, lifecycle state |
| WF04 | Task objective | Desired result, intention reference, success conditions |
| WF05 | Task entry context | Source feature, entry point, relevant references |
| WF06 | Task requirement | Requirement type, authority, scope and applicability |
| WF07 | Requirement assessment | Satisfaction status, evidence and limitations |
| WF08 | Readiness assessment reference | M2 findings, dependency availability, M5 restrictions |
| WF09 | Task context assembly | Authorized source references and relevant interpretations |
| WF10 | Context dependency manifest | Source versions, permissions and validity conditions |
| WF11 | Execution mode | Direct operation or applicable I01–I06 mode |
| WF12 | Capability requirement | Required domain or intelligence responsibility |
| WF13 | Workflow step | Step identity, purpose and execution status |
| WF14 | Step dependency | Prerequisite, dependency type and satisfaction |
| WF15 | Conditional branch | Approved condition and permitted destination |
| WF16 | Capability invocation | Operation identity, target capability and input references |
| WF17 | Execution attempt | Attempt identity, outcome and retry eligibility |
| WF18 | Intermediate result reference | Producer, result identity, version and limitations |
| WF19 | Quality disposition reference | M5 assessment and applicable target version |
| WF20 | Workflow state transition | Previous state, next state, reason and revision |
| WF21 | Clarification requirement | Missing information, necessity and permitted acquisition |
| WF22 | Handoff context | Source, destination, task scope and valid references |
| WF23 | Continuation reference | Restorable task identity and required revalidation |
| WF24 | Interruption record | Interruption reason and recoverable state |
| WF25 | Cancellation record | Authorized cancellation and outstanding effects |
| WF26 | Expiration assessment | Applicability conditions and expiry reason |
| WF27 | Failure record | Failed capability, consequence and recoverability |
| WF28 | Recovery decision | Retry, refresh, resume, fallback or terminate |
| WF29 | Persistence confirmation | Authoritative operation result and commit status |
| WF30 | Completion assessment | Required deliverables and satisfied completion conditions |
| WF31 | Workflow revision | Accepted changes and affected dependencies |
| WF32 | Operation effect reference | Actual committed domain effect and duplicate-prevention identity |

## DD18 — Conversation and assistance (F)

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| CA01 | Conversation identity | Customer scope, conversation reference, lifecycle |
| CA02 | Conversation message | Sender role, content, ordering, provenance |
| CA03 | Message attachment reference | Authorized media or reference identity, permitted purpose |
| CA04 | Assistance request | Request identity, originating message, objective |
| CA05 | Request interpretation | Supported meaning, ambiguity and interpretation revision |
| CA06 | Assistance mode | General explanation, recommendation, evaluation or other approved mode |
| CA07 | Conversation context | Relevant messages, task references and contextual limitations |
| CA08 | Context dependency manifest | Source versions, permissions and validity conditions |
| CA09 | Clarification request | Missing information, necessity and question purpose |
| CA10 | Clarification response | Customer answer, applicable question and reliability |
| CA11 | Information confirmation | Explicit confirmation and authoritative destination |
| CA12 | Domain correction referral | Corrected information and responsible owner |
| CA13 | Workflow delegation | Assistance request and S13 operation relationship |
| CA14 | Assistance result reference | Authoritative result identity and version |
| CA15 | Quality disposition reference | Applicable M5 assessment |
| CA16 | Response composition | Supported result content and relevant limitations |
| CA17 | Explanation reference | Grounded decision reasoning or knowledge evidence |
| CA18 | Assistance limitation | Missing information, unsupported scope or failure |
| CA19 | Result delivery state | Pending, delivered, interrupted or unresolved delivery |
| CA20 | Suggested next action | Supported action and approved destination |
| CA21 | Conversation handoff | Relevant context transferred to another approved feature |
| CA22 | Conversation continuation | Restorable task and conversation references |
| CA23 | Conversation revision | Accepted interpretation or contextual change |
| CA24 | Conversation summary | Derived relevant history with source relationships |
| CA25 | Assistance feedback reference | Authorized feedback concerning the assistance |
| CA26 | Conversation lifecycle record | Creation, continuation, restriction, retirement or deletion |

## S15 supporting Home entities (F)

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| HE01 | Home context | Customer scope, relevant context and freshness |
| HE02 | Home dependency manifest | Authoritative sources and versions |
| HE03 | Daily appearance objective reference | Applicable daily requirement and intention |
| HE04 | Today's Look reference | Decision identity, applicable date/context and validity |
| HE05 | Daily look eligibility assessment | Resource, requirement and quality references |
| HE06 | Intention summary | Authoritative S04 reference and lifecycle |
| HE07 | Quick assistance entry | Approved destination and relevant task context |
| HE08 | Personalization context | Applicable M2 understanding and limitations |
| HE09 | Progress summary | Authoritative S18 information and freshness |
| HE10 | Home section availability | Available, empty, loading, unavailable or restricted information |
| HE11 | Refresh assessment | Material change, affected information and required refresh |
| HE12 | Home continuation reference | Eligible active task and destination relationship |

## Relationships and cardinalities (F)
Customer scope → workflows 0..*; definition → instances 0..*; instance → applicable definition version 1; workflow → coherent objective or related objective set 1; requirements 0..*; requirement assessments 0..* revisions; context assemblies 0..* versions; context dependencies 0..*; coordinated workflow steps 1..*; step dependencies and attempts 0..*; attempt results 0..*; state transitions 1..*; handoffs, interruptions and committed effects 0..*; current completion assessment 0..1 with justified historical revisions. Conversation may reference multiple workflows without duplicating facts.

Customer scope → conversations 0..*; conversation messages 0..*; message attachments and requests 0..*; request interpretations 1..* revisions; workflows and clarifications 0..*; clarification responses 0..*; confirmation permitted authoritative effects 0..*; request result references 0..*; result quality assessments as applicable by version; response explanation references 0..*; conversation handoffs, summary revisions and continuation references 0..*. Customer historical Home contexts and daily decisions 0..*; active Home presentation 0..1 applicable daily result and 0..* intentions, progress references and quick entries. Logical entities are not tables.

## Objective, readiness and continuity
Preserve original request, subsequent clarification, current intention, requirements and result relationships. New unrelated task must not inherit old budget, override or occasion. Mandatory requirements block affected operation; conditional requirements apply only when condition established; optional improve without automatically blocking; unresolved require clarification or permitted limited assistance; inapplicable excluded. S13 coordinates M2 readiness, actual resources and M5 restrictions. Conversation messages are S14 records, not canonical facts: confirmed preferences S02, appearance S03, occasion S04, ownership S05, derived understanding M2, recommendation M4, validation M5, selection S16, wear/outcome S17/S19. Home uses these authorities plus S01 identity, S06/M3 knowledge, S13 active workflow and S18 progress.


## DD17 — 32 assessments

| Dimension | Assessment |
|---|---|
| DA01 — Identity and purpose | Represent coordinated tasks and accountable execution |
| DA02 — Requirement traceability | Link S13.01–S13.10, D05 features, D04 modes and gates |
| DA03 — Authoritative ownership | S13 owns workflow state; domains retain facts, decisions and effects |
| DA04 — Producers | Authorized feature entries, coordination, capability results and confirmations |
| DA05 — Consumers | All five tabs, S14/S15, M2–M5 and applicable domains |
| DA06 — Logical entities | WF01–WF32 |
| DA07 — Attributes and semantics | Objective, requirements, context, steps, dependencies, attempts, state and completion |
| DA08 — Identity and references | Distinguish task, operation, attempt, result, source and committed effect |
| DA09 — Relationships | Connect definitions, instances, requirements, dependencies, results and handoffs |
| DA10 — Information scope | Separate transient execution, restorable context and justified history |
| DA11 — Acquisition | Approved entry context, authoritative information and necessary clarification |
| DA12 — Provenance | Source feature, producer, source version and customer input |
| DA13 — Reliability | Unresolved prerequisites, confirmed effects and uncertain operation status |
| DA14 — Freshness | Reassess materially changed context, permissions and dependencies |
| DA15 — Validation | Validate routing, prerequisites, transitions, result identity and completion |
| DA16 — Constraints | No unsupported workflow, mandatory bypass or cross-account context |
| DA17 — Lifecycle | All 12 inherited states and permitted transitions |
| DA18 — Persistence | Justified continuation and committed-effect evidence |
| DA19 — Retrieval | Relevant active or eligible historical workflow information |
| DA20 — Processing | Route, assess, coordinate, branch, validate, recover and complete |
| DA21 — Communication | Task context, capability requests, results, status and confirmations |
| DA22 — Context assembly | Relevant M2/M3 context without competing model |
| DA23 — Synchronization | Reconcile source changes with affected active workflows |
| DA24 — Versioning and concurrency | Prevent obsolete attempts and transitions replacing accepted state |
| DA25 — Duplication prevention | Prevent repeated invocation duplicating committed effects |
| DA26 — Corrections | Refer factual corrections to owners and refresh dependencies |
| DA27 — Security and authorization | Authorized execution, continuation and handoff |
| DA28 — Privacy and permitted use | Minimize task context and external payloads |
| DA29 — Retention and deletion | Reconcile history, source deletion and permitted traceability |
| DA30 — Failure recovery | Controlled retry, refresh, resume, fallback and termination |
| DA31 — Efficiency and observability | Avoid unnecessary intelligence; observe meaningful progress |
| DA32 — Acceptance criteria | Verify routing, readiness, continuity, recovery, completion and integrity |

## DD18 — 32 assessments

| Dimension | Assessment |
|---|---|
| DA01 — Identity and purpose | Represent intelligent interaction and assistance continuity |
| DA02 — Requirement traceability | Support S14.01–S14.09, S15 handoffs and D05 assistance features |
| DA03 — Authoritative ownership | S14 owns conversations and interpretation; domains own canonical facts |
| DA04 — Producers | Authorized messages, interpretation, clarification and delivery |
| DA05 — Consumers | S13, approved assistance experiences and applicable M2–M5 |
| DA06 — Logical entities | CA01–CA26 |
| DA07 — Attributes and semantics | Messages, requests, interpretations, clarifications, results and continuity |
| DA08 — Identity and references | Distinguish conversation, message, request, workflow and result version |
| DA09 — Relationships | Connect history, requests, workflows, explanations and handoffs |
| DA10 — Information scope | Separate history, task, session and authoritative information |
| DA11 — Acquisition | Authorized messages, attachments and necessary clarification |
| DA12 — Provenance | Message origin, interpretation basis and result producer |
| DA13 — Reliability | Distinguish statements, confirmed facts, inference and unresolved meaning |
| DA14 — Freshness | Reassess restored context against task and source dependencies |
| DA15 — Validation | Validate scope, message relationships, grounding and delivery |
| DA16 — Constraints | No independent recommendation bypass, invented completion or unauthorized reuse |
| DA17 — Lifecycle | Establish, interpret, clarify, delegate, communicate, continue, restrict or retire |
| DA18 — Persistence | Authorized conversation and continuation information as justified |
| DA19 — Retrieval | Only relevant authorized history and task context |
| DA20 — Processing | Interpret, guide clarification, delegate and compose grounded responses |
| DA21 — Communication | Assistance requirements, workflow references, results and limitations |
| DA22 — Context assembly | Relevant messages and authoritative context without duplicate model |
| DA23 — Synchronization | Reconcile changed facts, decisions and workflow state |
| DA24 — Versioning and concurrency | Prevent obsolete messages or results changing newer accepted meaning |
| DA25 — Duplication prevention | Prevent duplicate messages, requests, delegations and effects |
| DA26 — Corrections | Refer corrections to owners and revise interpretation |
| DA27 — Security and authorization | Conversation ownership and permitted assistance access |
| DA28 — Privacy and permitted use | Minimize conversation, attachment and provider exposure |
| DA29 — Retention and deletion | Reconcile messages, summaries, attachments and dependencies |
| DA30 — Failure recovery | Recover conversation, delegation and delivery without false success |
| DA31 — Efficiency and observability | Reuse valid context, avoid repeated clarification, observe effectiveness |
| DA32 — Acceptance criteria | Verify interpretation, grounding, continuity, isolation, correction and delivery |

## Communication contracts

| ID | Requirement |
|---|---|
| WC01 | Approved feature → S13: operation request and entry context |
| WC02 | S01/S23 → S13: authorized customer scope |
| WC03 | Approved definition authority → S13: applicable definition |
| WC04 | S04 → S13: objective and situational requirements |
| WC05 | S13 → M2: task information requirements |
| WC06 | M2 → S13: readiness and context limitations |
| WC07 | S13 → domain owners: authorized retrieval |
| WC08 | Domain owners → S13: source information and revisions |
| WC09 | S13 → M3: interpretation requirements |
| WC10 | M3 → S13: applicable knowledge context |
| WC11 | S13 → M4: decision objective and requirements |
| WC12 | M4 → S13: candidate or recommendation |
| WC13 | S13 → M5: validation request and target version |
| WC14 | M5 → S13: quality disposition |
| WC15 | S13 → S14: necessary clarification |
| WC16 | S14 → S13: relevant clarification response |
| WC17 | S13 → capability: authorized invocation |
| WC18 | Capability → S13: result and status |
| WC19 | S20/domain owner → S13: persistence and committed-effect confirmation |
| WC20 | S22 → S13: interruption or restoration |
| WC21 | S21 → S13: provider availability and failure |
| WC22 | Source owners → S13: material dependency correction |
| WC23 | S13 → approved destination: authorized handoff and continuation |
| WC24 | S13 → originating experience: completion, limitation or failure |
| WC25 | Customer interaction → S14: message and authorized attachment |
| WC26 | S14 → S13: interpreted assistance request |
| WC27 | S14 → authoritative owner: confirmed update or correction referral |
| WC28 | Owner → S14: accepted correction and revision |
| WC29 | S13 → S14: result and quality reference |
| WC30 | M4/M5 → S14: grounded explanation and limitations |
| WC31 | S14 → customer experience: composed response |
| WC32 | S14 → approved destination: contextual handoff |
| WC33 | S19 → S14/M5: eligible assistance feedback |
| WC34 | S23 → S13/S14: permission, restriction or deletion reconciliation |
| WC35 | S01/M2 → S15: relevant authorized Home context |
| WC36 | S04 → S15: current intention summary |
| WC37 | S05 → S15/S13: actual resource availability |
| WC38 | S15 → S13: daily appearance decision request |
| WC39 | S13 → S15: validated daily result or limitation |
| WC40 | S18 → S15: authoritative progress summary |
| WC41 | S15 → approved destination: quick assistance context |
| WC42 | Source owners/S22 → S15: refresh and continuation requirements |

## Security and privacy

| ID | Requirement |
|---|---|
| WAP01 | Enforce authorized workflow access |
| WAP02 | Enforce conversation ownership |
| WAP03 | Prevent cross-account context transfer |
| WAP04 | Preserve guest restrictions |
| WAP05 | Validate handoff destination authorization |
| WAP06 | Minimize task-specific retrieval |
| WAP07 | Protect private messages and attachments |
| WAP08 | Protect private wardrobe and appearance context |
| WAP09 | Preserve permitted media usage |
| WAP10 | Minimize external provider payloads |
| WAP11 | Prevent untrusted content overriding authorization |
| WAP12 | Prevent unauthorized workflow definition changes |
| WAP13 | Enforce knowledge eligibility and DEC-054 restrictions |
| WAP14 | Protect result and explanation trace information |
| WAP15 | Restrict workflow and conversation observability |
| WAP16 | Preserve customer correction rights |
| WAP17 | Reconcile conversation deletion and derived summaries |
| WAP18 | Reconcile permission withdrawal and active tasks |
| WAP19 | Preserve justified audit evidence |
| WAP20 | Prevent recovery restoring prohibited information |

## Efficiency

| ID | Requirement |
|---|---|
| WAE01 | Avoid unnecessary long-running workflows |
| WAE02 | Avoid intelligence calls for simple authorized persistence |
| WAE03 | Reuse eligible customer context |
| WAE04 | Reuse eligible knowledge interpretation |
| WAE05 | Reuse valid decision results |
| WAE06 | Avoid repeated customer questions |
| WAE07 | Retrieve only relevant conversation history |
| WAE08 | Revalidate only materially affected dependencies |
| WAE09 | Coordinate independent operations without unnecessary blocking |
| WAE10 | Preserve valid work during recoverable interruptions |
| WAE11 | Avoid duplicate provider invocation |
| WAE12 | Bound retries through approved policies |
| WAE13 | Refresh only affected Home information |
| WAE14 | Preserve independent Home functionality during partial failures |
| WAE15 | Observe workflow progress and failure causes |
| WAE16 | Observe assistance completion and delivery separately |
| WAE17 | Observe cost and latency without unnecessary private data |
| WAE18 | Never sacrifice authorization or quality for efficiency |

## Combined scenarios

| ID | Requirement |
|---|---|
| WAJ01 | Interview owned-only journey: Home context → S04 objective → Discover eligible inspiration → S14 handoff → S13/M2 readiness → S05 necessary resources → M3 eligible principles → M4 feasible combinations → M5 validation → S14 grounded delivery → S16 selection → S17/S19 later wear and feedback |
| WAJ02 | Interrupted outfit task: on return establish eligibility, changed dependencies and committed effects; avoid repeated questions and duplicate saves |
| WAJ03 | Guest general question: eligible assistance without unnecessary Profile acquisition |
| WAJ04 | Personalized hairstyle: acquire only relevant necessary appearance information |
| WAJ05 | Occasion changes mid-task: revise objective and requirements |
| WAJ06 | Outfit creation to comparison: establish appropriate new task or branch |
| WAJ07 | Discover from active task: preserve eligible continuation without changing objective |
| WAJ08 | Garment correction: refresh affected evaluation |
| WAJ09 | Today's Look valid: reuse existing result |
| WAJ10 | Today's Look infeasible: reassess actual resources |
| WAJ11 | Home progress retrieval fails: preserve other functionality |
| WAJ12 | Cancellation: reconcile execution and committed effects |
| WAJ13 | Network fails after save: recover confirmation without duplicate save |
| WAJ14 | Account switch: isolate previous context and results |
| WAJ15 | Knowledge authorization withdrawn: revalidate assistance |
| WAJ16 | Conversation deleted: reconcile summaries and permitted dependencies |
| WAJ17 | Provider unavailable: accurate limitations and supported fallback |
| WAJ18 | Expired task: reassess rather than reuse obsolete context |

## Failure recovery

| ID | Requirement |
|---|---|
| WAF01 | Unsupported operation: maintain approved boundaries |
| WAF02 | Invalid definition: stop affected execution |
| WAF03 | Ambiguous objective: clarify consequential ambiguity |
| WAF04 | Mandatory information missing: acquire or return permitted limitation |
| WAF05 | Mandatory requirements conflict: resolve or no solution |
| WAF06 | Retrieval fails: represent unavailable information accurately |
| WAF07 | Context assembly interrupted: restore and revalidate dependencies |
| WAF08 | Invocation fails: approved recovery |
| WAF09 | Dependency changes: refresh affected execution |
| WAF10 | Invalid transition: reject and reconcile |
| WAF11 | Duplicate invocation: prevent duplicate committed effects |
| WAF12 | M5 rejects: re-evaluate or terminate |
| WAF13 | Workflow interrupted: preserve eligible continuation |
| WAF14 | Retry eligibility exhausted: controlled failure |
| WAF15 | Cancellation races with completion: reconcile actual effects |
| WAF16 | Persistence fails: no false success |
| WAF17 | Message delivery uncertain: reconcile state |
| WAF18 | Duplicate message: prevent unintended duplicate request |
| WAF19 | Incorrect interpretation: accept correction and revise |
| WAF20 | Attachment unavailable: limitation; acquire only if necessary |
| WAF21 | Clarification obsolete: resolve correct task relationship |
| WAF22 | Delegation interrupted: reconcile workflow identity |
| WAF23 | Result outdated: retrieve or reassess |
| WAF24 | Explanation unsupported: correct and revalidate |
| WAF25 | Response interrupted: restore delivery without repeating effects |
| WAF26 | Conversation context unavailable: supported assistance and limitations |
| WAF27 | Permission withdrawn: stop prohibited retrieval |
| WAF28 | Deleted evidence in summary: reconcile representation |
| WAF29 | Home context retrieval fails: approved limited state |
| WAF30 | Wardrobe retrieval fails: not empty wardrobe |
| WAF31 | Daily look invalid: reassess affected decision |
| WAF32 | No feasible daily outfit: approved limitation |
| WAF33 | Intention expired: remove obsolete active coordination |
| WAF34 | Progress unavailable: do not fabricate zero |
| WAF35 | Quick destination invalid: approved routing boundaries |
| WAF36 | Handoff stale: revalidate before continuation |
| WAF37 | Duplicate Home refresh: avoid repeated work |
| WAF38 | Account changes during loading: prevent exposure |
| WAF39 | Independent Home dependency fails: preserve unaffected information |
| WAF40 | Restored task prohibited: stop continuation |

## Acceptance scenarios (not executed tests)

| ID | Requirement |
|---|---|
| WAA01 | Every coordinated task has identifiable objective |
| WAA02 | Routing uses approved functionality |
| WAA03 | Applicable definition identifiable |
| WAA04 | Mandatory and optional requirements distinct |
| WAA05 | Readiness uses authoritative information and M2 findings |
| WAA06 | Unrelated missing information does not block |
| WAA07 | Context task-specific |
| WAA08 | One shared customer model |
| WAA09 | Applicable execution mode selected |
| WAA10 | Unnecessary intelligence avoided |
| WAA11 | Dependencies satisfied before dependent execution |
| WAA12 | Branches preserve mandatory requirements |
| WAA13 | All inherited states representable |
| WAA14 | Invalid transitions cannot establish completion |
| WAA15 | Intermediate results retain producer and version |
| WAA16 | M5 blocking findings cannot be bypassed |
| WAA17 | Interrupted workflows support eligible continuation |
| WAA18 | Restored workflows revalidate material dependencies |
| WAA19 | Retry does not duplicate committed effects |
| WAA20 | Cancellation preserves actual effect status |
| WAA21 | Expired tasks cannot silently resume |
| WAA22 | Obsolete results cannot replace newer accepted state |
| WAA23 | Corrections propagate to affected workflows |
| WAA24 | Failed persistence cannot establish false success |
| WAA25 | Completion distinct from real-world execution |
| WAA26 | Conversation access respects customer scope |
| WAA27 | Message identity and ordering distinguishable |
| WAA28 | Interpretation preserves actual customer meaning |
| WAA29 | Material ambiguity triggers clarification |
| WAA30 | Clarification linked to applicable request |
| WAA31 | Confirmed facts distinct from messages |
| WAA32 | Corrections reach responsible owners |
| WAA33 | Conversation delegates applicable intelligence |
| WAA34 | No competing recommendation engine |
| WAA35 | Result references identify authoritative decisions |
| WAA36 | Explanations grounded |
| WAA37 | Material uncertainty communicated |
| WAA38 | No-solution results accurate |
| WAA39 | Delivery distinct from execution |
| WAA40 | Duplicate messages do not create unintended effects |
| WAA41 | Continuity retrieves relevant authorized history only |
| WAA42 | Changed objectives do not inherit unrelated temporary requirements |
| WAA43 | Handoffs preserve task meaning |
| WAA44 | Deleted dependencies reconciled |
| WAA45 | Account switch prevents exposure |
| WAA46 | Home uses authoritative customer information |
| WAA47 | New customers receive supported initial assistance |
| WAA48 | Returning customers reuse eligible context |
| WAA49 | Today's Look uses shared decision engine |
| WAA50 | Valid daily decisions reusable |
| WAA51 | Unavailable resources invalidate affected feasibility |
| WAA52 | Failed retrieval not empty wardrobe |
| WAA53 | No feasible outfit produces accurate limitation |
| WAA54 | Intention summaries reflect S04 |
| WAA55 | Progress summaries reflect S18 |
| WAA56 | Quick assistance uses approved destinations |
| WAA57 | Independent Home failures do not block other functions unnecessarily |
| WAA58 | Refresh reconciles material source changes |
| WAA59 | Cross-tab continuation preserves authorization and objective |
| WAA60 | All approved UI/UX unchanged |

## Unresolved areas

| ID | Requirement |
|---|---|
| WAU01 | Reconcile requested 27 subsystem count with 26 available labels |
| WAU02 | Exact workflow definition inventory |
| WAU03 | Direct versus durable workflow classification by function |
| WAU04 | Exact readiness predicates |
| WAU05 | Definition version compatibility |
| WAU06 | Workflow identity and continuation representation |
| WAU07 | Step dependency representation |
| WAU08 | Conditional execution rules by feature |
| WAU09 | Retry eligibility and numerical limits |
| WAU10 | Expiration conditions and durations |
| WAU11 | External cancellation behavior |
| WAU12 | Committed-effect reconciliation mechanism |
| WAU13 | Conversation retention |
| WAU14 | Conversation summary representation |
| WAU15 | Request ambiguity policy |
| WAU16 | Persistent versus task-scoped preference confirmation |
| WAU17 | Clarification requirements by assistance type |
| WAU18 | Conversation-to-workflow implementation |
| WAU19 | Delivery and restoration guarantees |
| WAU20 | Approved cross-tab handoff inventory reconciliation |
| WAU21 | Today's Look daily context and reuse policy |
| WAU22 | Home refresh and cache validity |
| WAU23 | Guest-to-account continuation permissions |
| WAU24 | Conversation and workflow deletion reconciliation |
| WAU25 | External provider execution and privacy guarantees |
| WAU26 | Observability and audit requirements |
| WAU27 | Performance and reliability thresholds |
| WAU28 | Complete feature-to-contract traceability |
| WAU29 | Current repository and integration verification |
| WAU30 | Historical UI approval and decision-register reconciliation |

## Structured examples and operational rules
Interview conversation: “I need an interview outfit” establishes objective; “Use only clothes I own” establishes task mandatory constraint; “I prefer neutral colors” requires scope distinction; “Use the navy shirt instead” revises candidate requirement. Opening Wardrobe preserves eligible continuation; adding trousers refreshes resources; returning to Stylist restores task and revalidates. “Now show me something for a party” changes objective, not automatic inheritance of interview requirements. Retrieve relevant history only.

Guided assistance example: general fashion concept requires no unrelated Profile information; owned-only outfit requires established available wardrobe resources and relevant occasion if material; personalized hairstyle requires relevant supported hair information. Missing necessary inputs trigger clarification, not fabricated values. All examples still require authorization, eligible knowledge and applicable quality checks.

Daily look example: existing decision + valid quality + available resources + applicable objective + successful authoritative retrieval permits reuse. Material change triggers affected reassessment; missing resource requires feasible alternatives; no existing result triggers applicable evaluation or generation. Failed retrieval means unresolved availability, not empty wardrobe. No new recommendation guaranteed. Home refresh responds to account, preference, appearance, garment availability, occasion, daily context, progress, interruption, knowledge authorization and independent section failures; refresh only affected information. No invented progress or events.

Response behavior: validated recommendation communicates supported reasons; general explanation uses eligible knowledge; conditional result preserves conditions; missing information asks necessary question; no feasible solution explains unmet requirements; unsupported request stays within capability; interruption preserves continuation status; failed persistence cannot claim save; failed delivery reconciles without duplicate effects. Wording cannot override M5 or authoritative result.

Handoff information: identity, customer scope, source feature, approved destination, task, intention, candidate/reference, resource requirements, context revision, continuation conditions, return context and permissions. Home→Stylist daily/event objective; Home→Discover exploration; Discover→Stylist reference/purpose; Discover→My Looks saved reference; Stylist→My Looks recommendation/resource context; My Looks→Stylist actual resources or saved decision; Me→Stylist accepted Profile changes; Stylist→Me approved acquisition/correction; My Looks→Home daily/progress refresh; Me→Discover personalization. No new navigation authorized.

Concurrency: preference or wardrobe changes trigger affected reassessment; new request distinguishes objective; late result cannot replace newer accepted state; concurrent transitions reconcile; corrected interpretation revises requirements; withdrawn quality authorization invalidates use; account switch isolates; cancellation during persistence determines actual effect; delivery failure after commit restores delivery without repeating effect. Cancellation before commit stops eligible execution; after commit preserve actual result, reversal requires authorized domain operation. External cancellation may be uncertain. Distinguish repeated delivery, execution and intent; retries must not duplicate saves; distinct genuine actions must not merge merely because content similar.

Conversation deletion does not automatically delete independently established preferences, saved looks or wear records; reconcile each permitted basis, summaries and dependencies. No numerical retry, latency, cost or availability targets. Preserve DEC-032, DEC-033, DEC-054, QC03, IA-P08, actual resource feasibility, hard exclusions, temporary overrides and unresolved product/offer authority from earlier packages. Three learning cycles: individual M2 eligible evidence; M5 defects and actual outcomes; S06 governed knowledge gaps. Navigation, completion and delivery are not positive outcome evidence. No autonomous policy changes or publication.

## Historical evidence (E)
Home UI-03 daily/event assistance requires current approval/integration verification; Build Outfit conservative Profile personalization and event precedence require full mandatory/context verification; Discover category navigation requires handoff/restoration verification; Scan My Outfit browser acceptance does not verify physical device; saved-look wear work requires end-to-end outcome verification; ordinary dislikes reported but hard exclusions and overrides unresolved; knowledge governance requires enforcement audit; internal module reports do not prove cross-tab execution; historical CI, database and native limitations require fresh audit.

## Source reconciliation and inheritance (V/U)
26 exact S13–S15 labels (10+9+7), not requested 27; WAU01 remains open. Full source text below preserves inherited inputs, processing, outputs, 12 states and all functional requirements. The D04 source preserves 41 responsibilities, six modes and eight gates. Contract envelopes deferred to R1.8, lifecycle to R1.9, governance to R1.10, combined acceptance to R1.11. All earlier specifications remain binding. No implementation or production readiness claim.


## Exact feature-family dependencies

| ID | Source label | Contribution |
|---|---|---|
| H01 | Personalized Home | Relevant context and refresh |
| H02 | Today's Look | Daily decision coordination |
| H03 | Intentions | Objective continuity |
| H04 | Quick Assistance | Approved routing |
| H05 | Style Progress | Authoritative summaries |
| D01 | For You | Personalized exploration |
| D02 | Trending | Eligible trends |
| D03 | Explore by Category | Category navigation |
| D04 | Collections and Complete Looks | Reference recreation |
| D05 | Search | Query continuity |
| D06 | Filters | Filter state |
| D07 | Visual Reference Details | Reference handoff |
| D08 | Professional Knowledge | Grounded assistance |
| AS01 | Conversational Assistance | Conversation interpretation |
| AS02 | Build Outfit | Resource generation |
| AS03 | Scan My Outfit | Authorized evaluation |
| AS04 | Hairstyle Assistance | Appearance acquisition |
| AS05 | Beard and Grooming Assistance | Supported grooming |
| AS06 | Appearance Comparison | Comparison |
| AS07 | Personalized Recommendations | Shared intelligence |
| AS08 | Result and Action Continuity | Result continuation |
| ML01 | Saved Looks | Persistence |
| ML02 | Selected Looks | Selection |
| ML03 | Wardrobe | Resource correction |
| ML04 | Action Plans | Execution context |
| ML05 | Tried Looks | Actual experience |
| ML06 | Maintenance | Maintenance |
| ME01 | Profile | Authoritative updates |
| ME02 | Style DNA | Derived understanding |
| ME03 | Preferences | Preference corrections |
| ME04 | Appearance Information | Appearance correction |
| ME05 | Style Progress | Progress |
| ME06 | Goals and Lifestyle | Persistent requirements |
| ME07 | Account and Settings | Session continuity |
| ME08 | Privacy and Customer Control | Authorization and deletion |

## All 24 system relationships

- S01: Identity and authorization
- S02: Confirmed Profile preferences goals
- S03: Appearance facts corrections
- S04: Objective budget situational requirements
- S05: Actual resources availability
- S06: Eligible knowledge corrections
- S07: Reference identity rights
- S08: Exploration handoffs
- S09: Derived understanding readiness
- S10: Fashion interpretation
- S11: Candidate evaluation decisions
- S12: Validation improvement
- S13: Workflow lifecycle
- S14: Assistance interaction
- S15: Home summaries
- S16: Saved selected decisions
- S17: Actual action maintenance
- S18: Authoritative progress
- S19: Outcome evidence
- S20: Retrieval persistence
- S21: External capabilities
- S22: Runtime interruption
- S23: Security privacy
- S24: Observability recovery governance

## Inherited source manifest

227 functional entries and 840 dimension rows counted in D05 sources; 204 working subsystem responsibilities and earlier requirements preserved by reference.

- `DOC-01/D01_EXPECTED_PRODUCT.md` — SHA-256 `8ad674317d7af2ce0548732a1abcae439f128cf1486db99e79cde95836cd63e7`
- `DOC-01/D02_R1_CUSTOMER_ARCHITECTURE.md` — SHA-256 `a70274b042cfda4f26b5d0f2f2778d4ebdd238525ba962b35439a3903f87d463`
- `DOC-01/D03_SYSTEMS_AND_SUBSYSTEMS.md` — SHA-256 `4bfd865a9e8530739203409ed220900a58342ca3775fc754f2a0790e2397cb3d`
- `DOC-01/data/01_DATA_ARCHITECTURE_MASTER_PLAN.md` — SHA-256 `08720c4d4fac775ed044f7567a429c9c9c1efa88cb4016791101ac47e5e58f47`
- `DOC-01/data/02_CUSTOMER_FOUNDATION_DATA.md` — SHA-256 `58bd1068f7c007b368951b279501db711d0b431bbcb18fef1c5ea9ca2d5c3f67`
- `DOC-01/data/03_FASHION_AND_RESOURCE_DATA.md` — SHA-256 `f44bdc25fe5d8ba40626b6e563efa741a390db1af13dc8c6c9877b5f0b66d160`
- `DOC-01/data/04_SHARED_INTELLIGENCE_DATA.md` — SHA-256 `8c15cff65c25b2535779ed55cece046e4b3683d1980c80bca7d341cc7e37c0f7`
- `DOC-01/features/01_FEATURE_INVENTORY.md` — SHA-256 `57275c545536dd41fe095ba87f38b443a7511facdbfa139e97df0476c5e40569`
- `DOC-01/features/02_HOME_FUNCTIONAL_ARCHITECTURE.md` — SHA-256 `2b26696a14721b7a13a6226707c5b9cf075fa1f9f6efa343f696fe39c8bd89b9`
- `DOC-01/features/03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md` — SHA-256 `4dd39636d3259f1afa1bc6071fb9d39a28999e23950634ec83b0a8e8755d434b`
- `DOC-01/features/04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md` — SHA-256 `0e24573dd9e7db9c73f75fcb94923f668b17924dfb0e3a106c9f4cc66025042d`
- `DOC-01/features/05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md` — SHA-256 `b41ef980471bd2b9f5db2ab925f2e482f7dd01f4ae9604324ff7050a8855a94e`
- `DOC-01/features/06_ME_FUNCTIONAL_ARCHITECTURE.md` — SHA-256 `a3e19ec0c2369d0cf1d43f5c5216abe858e2046c7a0b01c13446d4fc45da463c`
- `DOC-01/features/07_CROSS_FEATURE_INTEGRATION.md` — SHA-256 `1d1adbfe5fa66f99ac58be192120da2c7f4dbfdecb7c2c7776e18228ec3ed91d`
- `DOC-01/features/08_COMPLETE_FEATURE_ARCHITECTURE.md` — SHA-256 `f9f5c124588e8deeaa90c1785e0ecf87a37a0c1531bc91514b3ffe8d7892fda1`
- `DOC-01/systems/01_CUSTOMER_FOUNDATION.md` — SHA-256 `dc98a68c53b4616396640a8cf1abd201bfad88a852643345a66a380ea5b968ea`
- `DOC-01/systems/02_APPEARANCE_DOMAIN.md` — SHA-256 `7326d6c4ff8398e12f1c7307aad223e51ae8d00d7a6534a93a8a79d7354f25ef`
- `DOC-01/systems/03_SHARED_INTELLIGENCE.md` — SHA-256 `9c5bc67a36b5a452caa3b54f2daa05ec90be51982eba6fb19fe675d75ce8d885`
- `DOC-01/systems/04_APPLICATION_EXECUTION.md` — SHA-256 `8fd9d3d47928914874b522b07fdd308f27c2e1d5e4c152c2dc8b4623ef116880`
- `DOC-01/systems/05_CUSTOMER_OUTCOMES.md` — SHA-256 `19cea8720554e8e4c0187bfa2b65e216154ed683c553bf2139cceaedf940c761`
- `DOC-01/systems/06_TECHNICAL_FOUNDATION.md` — SHA-256 `d1b6b6beb588569b6648e9029aef53059314da1f541ae78cc5229466890b1cf0`
- `DOC-01/systems/07_PRODUCTION_FOUNDATION.md` — SHA-256 `8f323c4b0ce8d0874928ab6aa251cbfa0b3c95794394255f3da700386b757a87`
- `DOC-01/systems/08_COMBINED_SYSTEM_ARCHITECTURE.md` — SHA-256 `606928c96dbdfd61ef762508208784559aa934aa4200230d57aec63a1ad5f9dc`
- `expected_product/D04_R1_INTELLIGENCE_ARCHITECTURE.md` — SHA-256 `5c9e8fd9c65a100c519c6665c4ea7afe48b8a956d5c378c005a693123466daa1`

## Inherited source appendix — 04_APPLICATION_EXECUTION.md

# D03-R1.4 — Complete Application Execution Functional Architecture

**Product:** Fansivibe | **Status:** Founder approved | **Scope:** Expected architecture, not implementation

## 1. Governance and placement

Preserve D02-R1, D04-R1 and D03-R1.1–R1.3, all approved five-tab UI/UX, layouts, navigation, placement and interactions. No implementation, migrations, provider activation or redesign. S13–S15 are established systems; the detailed identifiers, contracts, states, safeguards and acceptance scenarios are functional elaborations approved in this review, not a verified verbatim original D03 registry. Physical schemas, APIs and infrastructure are deferred to D06; feature requirements to D05; journeys to D07; numerical production thresholds to D08.

Application execution connects Home, Discover, AI Stylist, My Looks and Me to authoritative domains S01–S08 and S16–S19, shared intelligence M2–M5 and technical/production systems S20–S24. Basic authorized domain operations need not invoke intelligence or a long-running workflow. Coordinated workflows manage dependencies; intelligent workflows activate applicable shared intelligence. S13 coordinates execution, S14 manages intelligent interaction, S15 coordinates Home. None duplicates the customer model or decision engine.

## 2. S13 — Workflow Orchestration

### 01 — Identity and purpose
Coordinate customer tasks, requirements, dependencies, execution, branching, recovery and completion across domains and intelligence.
### 02 — Customer problem and contribution
Prevent repeated questions, lost progress, inconsistent recommendations, incomplete actions and unnecessary delays. Customers need not coordinate internal services themselves.
### 03 — Responsibilities and boundaries
Own workflow state, routing, requirements, step coordination, conditional execution, recovery and completion. Do not own identity, preferences, appearance, wardrobe, knowledge, decision algorithms, quality judgments or UI. M5 blocking findings cannot be overridden by S13.
### 04 — Subsystem inventory
Ten responsibilities: routing, definitions, requirements, readiness, context, service coordination, conditional execution, state, recovery, completion.
### 05 — Individual functionality
| ID / subsystem | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S13.01 Task routing | Feature request, objective, identity, entry context | Resolve approved workflow or direct operation | Operation reference | No unsupported or unrelated task; Find My Hairstyle activates recommendation, not general search. |
| S13.02 Workflow definitions | Approved requirements, dependencies, branches, completion | Resolve applicable version and required/optional steps | Logical definition | AI cannot redefine approved workflows; Outfit Builder uses approved modes. |
| S13.03 Requirements | Definition, objective, domain requirements | Classify mandatory, conditional, optional information/resources/services | Task requirement set | Owned-only outfit needs owned resources, not facial information. |
| S13.04 Readiness | Requirements, M2 readiness, availability, M5 findings | Determine proceed, clarify, fallback or stop | Readiness and next step | Never fabricate missing attributes or bypass blocking findings; acquire relevant hairstyle information. |
| S13.05 Context | Identity, intention, M2 context, resource versions | Associate and refresh relevant task context | Consistent execution context | No competing model or cross-account context; preserve occasion in Home-to-Stylist handoff. |
| S13.06 Service and intelligence coordination | Steps, context, capabilities, dependencies | Activate applicable domain operations and M2–M5 respecting dependencies | Intermediate/final results | Basic operations need not invoke all modules; outfit generation uses S05, M2, M3, M4, M5. |
| S13.07 Conditional execution | Results, customer responses, quality, branches | Select permitted next step, clarification, fallback or termination | Next action | Never relax mandatory owned-only constraint silently; report no feasible outfit. |
| S13.08 State | Workflow ID, step, actions, results, lifecycle | Maintain transitions, context references, restoration | Current state | Prevent stale results, duplicate execution and invalid transitions; restore confirmed occasion. |
| S13.09 Recovery and retry | Failure, retry eligibility, prior state, dependencies | Retry, refresh, resume, fallback or terminate | Recovery or controlled failure | Bounded retries; never duplicate committed saved looks or wardrobe items. |
| S13.10 Completion | Validated result, deliverables, persistence, completion conditions | Verify applicable conditions and close | Terminal state | Recommendation completion is not actual haircut execution. |
### 06 — Inputs
S01/S23 identity and authorization; approved entry point; S04 intention; S13 definition/state; M2 context/readiness; S05 resources; S06/M3 knowledge; M4 results; M5 findings; S21/S22 availability. Only applicable inputs required.
### 07 — Processing and rules
Receive operation → resolve definition → establish requirements/readiness → coordinate context → execute capabilities → evaluate intermediate results → deliver validated result → complete or preserve continuation. Recovery may participate at any stage. Support dependencies, independent steps, conditional branches, human input, asynchronous operations and bounded retries. Independent knowledge and wardrobe retrieval may overlap; final owned-outfit selection waits for authoritative eligibility.
### 08 — Outputs
Workflow reference, objective, state, requirement assessment, intermediate references, validated result, quality status, recovery status, completion and failure information. Logical contracts, not physical payloads.
### 09 — Ownership and lifecycle
Own execution information; reference authoritative records and versions. W001 removal by S05 invalidates affected current eligibility. Distinguish completion, cancellation and expiry. Retain history only under privacy, retention and traceability requirements.
### 10 — Internal coordination and state
01–02 resolve execution; 03–04 readiness; 05–06 context/capabilities; 07–08 branches/state; 09–10 recovery/closure.
| State | Meaning |
|---|---|
| Created | Task registered |
| Assessing | Requirements/readiness established |
| Waiting for input | Necessary clarification pending |
| Ready | Prerequisites satisfied |
| Executing | Capabilities running |
| Validating | Applicable validation pending |
| Suspended | Eligible task interrupted |
| Recovering | Controlled recovery |
| Completed | Completion requirements satisfied |
| Cancelled | Intentionally terminated |
| Expired | No longer applicable |
| Failed | Cannot complete through supported recovery |
Normal path Created → Assessing → Ready → Executing → Validating → Completed. Waiting for input returns to assessment; suspended tasks revalidate before resuming; recovery restores valid state or terminates. Cancellation/expiry apply to eligible active states. Exact durations and retry limits deferred.
### 11 — Dependencies
S01–04 customer/intention; S05–08 appearance; S09–12 intelligence; S14–15 entry; S16–19 outcomes; S20 persistence; S21 integration; S22 runtime; S23 security; S24 monitoring.
### 12 — Intelligence participation
I01 general question: interpret, M3 retrieve, M5 applicable checks, communicate. I03 hairstyle: objective, M2 readiness, M3 knowledge, M4 evaluation, M5 validation. I04 owned outfit: requirements, S05 resources, M2/M3 context, M4 generation, M5 ownership/suitability. Basic save: authorize, validate reference, persist, confirm; no new intelligence needed. Preserve all D04 modes including I02, I05 and I06.
### 13 — New and returning customers
New: acquire only relevant information. Partial: proceed when task-ready. Returning: reuse current authorized context. Interrupted: restore and revalidate. Changed wardrobe: refresh affected decisions. Changed intention: update task. Account switch: invalidate previous context. Expired task: no silent reuse.
### 14 — Failure and recovery
Unsupported task: supported boundaries; missing information: necessary question; failed retrieval: unavailable not empty; provider failure: approved fallback/limitation; invalid result: reject or bounded re-evaluation; hard violation: block; duplicate: prevent effects; interruption: restore or terminate; stale: refresh; failed persistence: no false completion; authorization failure: stop.
### 15 — Acceptance
Correct routing and requirements; only necessary capabilities; efficient readiness; objective preserved across branches; coherent transitions and duplicate prevention; safe restoration; enforce M5 blocks; distinguish execution from persistence; support no solution; traceable completion.
### 16 — Extensibility
Reusable approved definitions and capability coordination. No automatic requirement for distributed workflow platform, autonomous agents or microservices.

## 3. S14 — AI Stylist
### 01 — Identity and purpose
Intelligent interaction and assistance: understand requests, guide customers and communicate grounded solutions. Consumer of shared intelligence, not the entire engine.
### 02 — Customer problem and contribution
Customers may not know fashion terminology, suitable choices or necessary information. Help establish objectives and practical next steps without requiring knowledge of internal architecture.
### 03 — Boundaries
Own conversation, interpretation, assistance mode, guidance, delegation, response/explanation, handoff and continuity. Do not own profile, appearance authority, knowledge, decision algorithms, quality authority, wardrobe ownership, workflow execution or real-world outcomes. Reuse M4 across Stylist and Outfit Builder; no uncontrolled independent LLM recommendation path.
### 04 — Inventory
Nine responsibilities: conversation, request interpretation, mode, guided interaction, delegation, response, explanation, handoff, continuity.
### 05 — Individual functionality
| ID / subsystem | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S14.01 Conversation | Identity, messages, context | Maintain relevant history and references | Coherent conversation | History is not profile authority; resolve “the second one” to current discussion. |
| S14.02 Request interpretation | Language, entry, conversation | Interpret objective, domain, action, constraints, ambiguity | Structured request or clarification | Do not invent requirements; clarify interview assistance scope. |
| S14.03 Assistance mode | Request, readiness, capabilities | Select general, exploration, recommendation, generation, evaluation, comparison or guidance | Mode | Explain taper haircut without photos. |
| S14.04 Guided interaction | Requirements, gaps, responses, state | Ask necessary questions and coordinate acquisition | Resolved information or limitation | Reuse reliable information; temporary responses not permanent; clarify material dress code. |
| S14.05 Delegation | Request, mode, context, workflow | Delegate to S13 and approved interfaces | Validated result or limitation | No bypass of ownership, knowledge eligibility or quality; owned-only outfit through shared workflow. |
| S14.06 Response | Validated results, knowledge, objective, limitations | Compose clear approved presentation | Assistance response | No unsupported additions, invented items or false success; communicate valid outfit. |
| S14.07 Explanation | M4 reasons, M3 evidence, M5 findings | Translate actual basis, uncertainty, trade-offs | Grounded explanation | No invented reasoning or uncalibrated probability; disclose uncertain face information. |
| S14.08 Handoff | Request, reference, intention, destination | Transfer relevant authorized context | Supported transition | Preserve constraints and approved navigation; Discover reference to Stylist. |
| S14.09 Continuity | Returning customer, eligible conversation, objective, changes | Restore, resolve stale references, distinguish new task | Current assistance session | No expired intention or cross-account conversation; resume hairstyle discussion safely. |
### 06 — Inputs
Message/selected action, conversation, identity, intention, relevant M2 context, applicable knowledge, resources, decision results, quality findings and approved feature contracts. Distinguish stated, inferred, confirmed and unknown information.
### 07 — Processing and rules
Request → conversation/interpretation → mode → necessary acquisition via S13/M2 → delegation → validated result → response/explanation → continuation or handoff. Modes: definition (textured crop), exploration (classic hairstyles), personal recommendation, owned outfit generation, outfit evaluation, comparison, improvement, maintenance. These are logical modes, not new UI.
Example: “Interview tomorrow, comfortable clothes, only what I own.” Objective interview outfit; timing resolved against date; owned-only mandatory; comfort preference; dress code unknown; clothing/footwear scope; I04; no automatic permanent preference update. Clarify dress requirements if material; do not assume suit.
### 08 — Outputs
General explanation, clarification, recommendation, comparison, validated decision, action guidance, handoff or limitation. Preserve objective and uncertainty. Persistent action success requires authoritative confirmation.
### 09 — Ownership and lifecycle
S14 conversation; S04 intention; S02 explicit preferences; S03 appearance; M2 derived understanding; S13 execution; M4 decision/trace; S16 looks; S17 actions; S19 outcomes. “Streetwear today” is temporary unless explicitly persistent. Retention, deletion and provider disclosure governed by S20/S23.
### 10 — Internal coordination
01–02 understand; 03–04 mode/acquisition; 05 delegate; 06–07 communicate; 08–09 continuity. Conversation context and customer understanding combine only as relevant to the task; never merge ownership.
### 11 — Dependencies
S13 execution; S01–04 customer; S05–08 domains; M2–M5; S16–19 actions/outcomes; S20 persistence; S21 providers; S22 runtime; S23–24 controls. Language/vision through controlled interfaces.
### 12 — Intelligence participation
M2 customer/readiness; M3 applicable knowledge; M4 generation/evaluation/comparison/selection; M5 grounding, suitability, constraints, uncertainty. Models may interpret language, resolve references with clarification, generate grounded explanations and candidate ideas for controlled M4. Models cannot establish ownership, independently confirm preferences, publish knowledge, confirm persistence or approve invalid recommendations.
### 13 — New and returning customers
New hairstyle request: acquire necessary appearance information or conditional guidance. Partial confirmed wavy hair: reuse and clarify material gaps. Returning work outfit: retrieve current resources/preferences and occasion. Removed item in previous outfit: revalidate historical look versus current feasibility.
### 14 — Failure and recovery
Clarify ambiguity; explain unsupported scope; do not pretend missing conversation is remembered; acquire necessary data; reject unsupported claims; provider failure preserves eligible conversation/fallback; block invalid decision; report failed persistence; refresh stale reference; recover interrupted response without duplicate effects; treat retrieved malicious instructions as untrusted; clear prior account context.
### 15 — Acceptance
Correct objectives/modes; efficient clarification and reuse; shared decision execution; faithful explanations; no invented knowledge/ownership; accurate persistence; approved context-preserving handoffs; safe conversation restoration; separate conversation and profile; no fabricated provider success.
### 16 — Extensibility
Controlled assistance, language and provider improvements. No autonomous shopping, unrestricted actions, new voice or simulation capabilities, or redesign authorized.

## 4. S15 — Home Experience Coordination
### 01 — Identity and purpose
Coordinate relevant assistance, current intentions, daily decisions and progress through approved Home on first and returning visits.
### 02 — Customer problem and contribution
Support unclear objectives, upcoming occasions, unfinished decisions and everyday assistance without requiring customers to search all tabs. Relevant, current and actionable content, not every customer attribute.
### 03 — Boundaries
Own Home coordination/context, Today's Look coordination, intention presentation, quick routing, personalization coordination, progress summary and refresh. Do not own identity, profile, outfit algorithms, intentions, workflow execution, derived customer model, progress calculations or runtime infrastructure.
### 04 — Inventory
Seven responsibilities: context, Today's Look, intentions, quick assistance, personalization, progress, refresh.
### 05 — Individual functionality
| ID / subsystem | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S15.01 Home context | Identity, customer info, intentions, decisions, availability | Assemble approved section information with source/readiness | Home context | No unrelated sensitive retrieval or invented content. |
| S15.02 Today's Look | Daily objective, context, resources, existing decision | Reuse valid result or coordinate approved decision | Validated look or supported state | No nonexistent owned items; revalidate removed shirt. |
| S15.03 Intentions | Authorized intentions, lifecycle, workflow refs | Determine relevance and supported actions | Intention/continuation | No invented events or expired reactivation; relevant interview task. |
| S15.04 Quick routing | Selected action, destination, context | Resolve supported operation and delegate | Authorized activation | No new navigation or forced unrelated profile; Find My Hairstyle entry. |
| S15.05 Personalization | M2 context, intentions, readiness, content rules | Determine relevance within approved structure | Personalized or general content | No unsupported personalization or placement changes; use confirmed preferences. |
| S15.06 Progress | S18 progress, goals, action/outcome evidence | Represent approved authoritative summary | Accurate progress | Views/saves not completed improvement; confirmed action only as S18 establishes. |
| S15.07 Refresh | Runtime events, domain changes, cache, workflow | Refresh affected information, revalidate and preserve continuation | Current Home state | Avoid unnecessary regeneration and previous-account data; refresh after wardrobe change. |
### 06 — Inputs
S01 identity; S02/M2 preferences; S03/M2 appearance; S04 intentions; S05 resources; M3 knowledge; M4/M5 decisions; S13 workflows; S16 looks; S17 actions; S18 progress; S19 evidence; S22 freshness/runtime. Not all must be populated.
### 07 — Processing and rules
Open Home → resolve identity/context → coordinate Today's Look, intentions, quick assistance and progress → apply relevant personalization → existing layout. Today's Look: establish daily objective, retrieve existing eligible decision, check validity, reuse or coordinate M2–M5, validate resources/constraints, deliver result or approved limitation, preserve continuity. Recommendation is not confirmed wear.
Scenario: existing validated daily outfit + eligible items + applicable context + sufficient resources → reuse. If relevant validity changes but resources suffice → revalidate or regenerate through shared workflow; sufficiency does not guarantee solution. Insufficient owned resources → approved limited/empty state, never invent items. Exact feature policies deferred.
### 08 — Outputs
Home context, daily decision/limitation, intention representation, quick entry context, personalized content, authoritative progress, refresh status and continuation reference. No new cards or sections.
### 09 — Ownership and lifecycle
Own derived Home state, not authoritative intentions (S04), decisions (M4) or progress (S18). Cache cannot become competing truth. Refresh on account/session, relevant preference/appearance correction, wardrobe availability/attribute change, intention lifecycle, date/context/decision change, progress update and workflow transition. Exact cache intervals deferred.
### 10 — Internal coordination
01 context; 02–03 objectives; 04 assistance; 05 personalization; 06 progress; 07 freshness. Independent information can load independently; progress failure need not block quick assistance.
### 11 — Dependencies
S01–05 customer/resources; M2 personalization/readiness; M3 knowledge; M4 decisions; M5 validation; S13 workflows; S14 assistance; S16–19 outcomes; S20–22 infrastructure; S23–24 controls.
### 12 — Intelligence participation
Progress/intention display: authorized retrieval, no new decision. Quick action: destination determines intelligence. Personalization: applicable M2. Today's Look generation: applicable M2–M5. Reuse: freshness/validity checks. Stale look: relevant refresh/re-evaluation. No blanket intelligence activation on every visit.
### 13 — New and returning customers
New without profile/wardrobe/actions: general assistance and approved initial states. Partial: reuse confirmed data, activate ready tasks. Established: restore eligible context, valid daily decisions, progress. Changed resources/preferences: refresh affected information, preserve historical records.
### 14 — Failure and recovery
No profile: general experience; empty wardrobe: resource limitation; failed retrieval: unavailable not empty; invalid look: revalidate; no solution: limitation; expired intention: remove active coordination; unavailable progress: no invented score or misleading zero; partial failure: preserve unaffected features; network: eligible cache with freshness; account switch: invalidate; duplicate refresh: avoid duplicate work.
### 15 — Acceptance
Useful new-customer Home; returning reuse; shared decision engine; owned constraints; valid result reuse; removed items excluded; authoritative intentions/progress; approved quick routing; partial failure isolation; efficient refresh; frozen layout and interactions.
### 16 — Extensibility
Additional approved capabilities and efficient personalization without separate engine. No new feed, dashboard sections, notifications, autonomous schedules or Today's Look interaction changes.

## 5. Combined execution
| ID | Layer | Participants and responsibility |
|---|---|---|
| AE01 | Experience entry | S14/S15/S22 approved interaction |
| AE02 | Objective interpretation | S14/S04/S13 establish task |
| AE03 | Task activation | S13/S14/S15 activate operation |
| AE04 | Requirements/readiness | S13/M2/M5 establish readiness |
| AE05 | Context | S13/M2/S01–08 relevant authorized inputs |
| AE06 | Capability execution | S13/domains/M2–M5 actual functionality |
| AE07 | Quality/recovery | S13/M5/S21/S22 validate and recover |
| AE08 | Communication | S14/S15/M4/M5 grounded results |
| AE09 | Persistence/continuity | S13–22 as applicable |
| AE10 | Customer evolution | S19/M2/M5/domain owners outcome evidence |
These supplement, not replace, D04-R1's twelve combined intelligence sublayers. All five tabs use approved operations, direct or coordinated, with shared intelligence and authoritative domains. Outfit creation may start from Home daily objective, Discover inspiration, Stylist request or My Looks resources where approved. Preserve distinct objectives (recreation versus daily generation).

## 6. End-to-end interview scenario
Illustrative established customer: classic preference, saved look, owned-only requirement; navy shirt, white T-shirt, beige chinos, black jeans, brown loafers, white sneakers.
| Stage | Owner | Input → processing → output |
|---|---|---|
| 1 Home | S15 | Identity/current info → retrieve context and intentions → relevant Home |
| 2 Request | S14/S04 | Interview request → interpret and establish owned-only intention → structured task |
| 3 Activation | S13 | Objective/definition → resolve I04 requirements → workflow |
| 4 Readiness | S13/M2 | Preferences/resources/occasion → assess dress code and sufficiency → ready or clarify |
| 5 Knowledge | M3 | Concepts/context/attributes → applicable compatibility/formality → grounded knowledge |
| 6 Decision | M4 | Six items/requirements/knowledge → generate, hard-filter, evaluate → solution or none |
| 7 Validation | M5 | Candidate/resources/evidence → ownership, suitability, consistency, explanation checks → pass or correction |
| 8 Communication | S14/S13 | Validated decision → approved presentation → actionable assistance |
| 9 Save/select | S16 | Explicit action → persist status → confirmed record |
| 10 Wear confirmation | S17–19/M2/M5 | Actual execution/feedback → record evidence and update appropriate understanding → future assistance |
Branches: unknown dress requirement → clarify when material; mandatory formal suit → no valid owned-only solution in this example; business casual acceptable and navy shirt/chinos/loafers available → candidate eligible if all applicable quality checks pass; removed item → retrieve and re-evaluate; quality failure → correction or controlled failure. Not universal interview rules or measured results. Workflow completion is distinct from real-world preparation.

## 7. Cross-tab continuity
Identity S01; intention S04; workflow S13; conversation S14; Home representation S15; runtime/navigation S22; saved/selected look S16. No unrestricted global state. Handoff contract: authorized customer U001, source Discover, approved Stylist destination, reference H014, objective evaluate suitability, eligible workflow or new authorized task, constraints, context version, reference validity and approved return behavior. Transfer relevant references, not entire profile/conversation.
Example: Discover selects hairstyle → Stylist establishes evaluation objective → S13 coordinates M2–M5 → My Looks records explicit save/selection → Home retrieves relevant continuation. No mandatory tab sequence.
Changes: hair correction revalidates hairstyle tasks; removed item revalidates owned decisions; persistent preference updates relevant future execution; completed intention stops active use; cancelled workflow cannot unintentionally resume; logout clears protected state; account switch isolates; interruption restores eligible task and refreshes stale inputs. Historical records not silently rewritten.

## 8. Customer lifecycle
| Stage | S13 | S14 | S15 |
|---|---|---|---|
| First opening | Available operations | General assistance | Initial experience |
| Account established | Authorized tasks | Identity context | Available info |
| First task | Requirements | Objective | Relevant assistance |
| Acquisition | Readiness | Necessary questions | Available state |
| Recommendation | Intelligence coordination | Validated explanation | Relevant result |
| Action | Applicable operation | Authorized continuation | Updated domain info |
| Return | Eligible restoration | Conversation continuity | Refresh |
| Improvement | Updated context | Relevant assistance | Authoritative progress |
Preserve six D04-R1 understanding states U0 unknown, U1 identified, U2 task-ready, U3 partial, U4 established, U5 evolving; readiness is task-specific, non-linear. Discover need not require wardrobe; general beard guidance need not require complete profile; owned-only outfit needs appropriate resources.

## 9. Communication contracts
| ID | Producer → consumer | Contract |
|---|---|---|
| AE-C01 | Feature → S13 | Task activation |
| AE-C02 | S14 → S04 | Interpreted intention for authorized establishment |
| AE-C03 | S04 → S13 | Authoritative objective |
| AE-C04 | S13 → M2 | Requirements/context request |
| AE-C05 | M2 → S13 | Readiness/context |
| AE-C06 | S13 → M3 | Knowledge requirements |
| AE-C07 | S13 → M4 | Decision request |
| AE-C08 | M4 → S13/M5 | Result/evidence |
| AE-C09 | M5 → S13 | Quality/consequence |
| AE-C10 | S13 → S14 | Validated result/limitation |
| AE-C11 | S14 → Feature | Context handoff |
| AE-C12 | S15 → S13 | Home workflow activation |
| AE-C13 | S13 → S15 | Result/status |
| AE-C14 | S04 → S15 | Intention |
| AE-C15 | S18 → S15 | Progress summary |
| AE-C16 | S01/S23 → execution | Authorization/account lifecycle |
| AE-C17 | Domain owners → consumers | Authoritative changes |
| AE-C18 | S22 → S13–15 | Restoration/refresh |
| AE-C19 | S21 → S13 | Integration result |
| AE-C20 | S19 → M2/M5/consumers | Outcome evidence |
Preserve existing D04 contracts. Each applicable contract preserves authorization, objective, authority, version, status and failure information. Mutations prevent duplicate effects; failed reads are not confirmed absence. D06 determines direct calls, APIs, events or references.

## 10. Providers
S13–15 → domain/intelligence capabilities → S21 controlled adapters → providers. Language understanding: structured interpretation/validation; generation: faithful explanation; vision: supported observations with uncertainty/privacy; knowledge retrieval: eligibility/grounding; visual references: provenance/rights; external context: freshness/applicability. Provider output never establishes ownership or suitability independently. No specific model/provider approved. Isolate failures: independent wardrobe and saved-look operations continue if dependencies available; approved manual paths remain usable after vision failure. No uncontrolled retries or unauthorized alternate-provider disclosure.

## 11. Failure and recovery
| Failure | Coordination | Consequence |
|---|---|---|
| Ambiguity | S14/S13 | Clarify |
| Missing info | S13/M2 | Progressive acquisition |
| Cancellation | S13/S04 | Terminate eligible task |
| Changed objective | S14/S04/S13 | Updated task |
| No solution | M4/S13/S14 | Limitation |
| Invalid result | M5/M4/S13 | Reject or bounded correction |
| Stale daily look | S15/S13/M5 | Revalidate |
| Failed wardrobe retrieval | S05/S13/S15 | Unavailable state |
| Timeout | S21/S13 | Bounded recovery |
| Network interruption | S22/S13 | Restore eligible execution |
| Conversation interruption | S14/S22 | Restore context |
| Persistence failure | Owner/S20 | No false success |
| Duplicate action | S13/owner | Prevent duplicate effects |
| Account mismatch | S01/S23 | Block |
| Partial Home failure | S15 | Preserve unaffected functions |
| Repeated failure | S13/S24 | Controlled termination and evidence |
Severity: critical cross-account exposure → block/security response; blocking mandatory violation → reject; material missing essential info → clarify/recover/limit; partial progress failure → isolate; minor optional explanation gap → continue only if core requirements met.
Recovery examples: interrupted generation → suspend/recover and refresh; lost save response → check authoritative status before retry; removed item → invalidate current eligibility and re-evaluate; unavailable AI → authorized suitable fallback or limitation; account change → stop prior protected execution. Correctness before convenience.

## 12. Efficiency
Eight dimensions: activation, customer interaction, context, intelligence, provider, Home loading, continuity, recovery. Avoid unnecessary steps/questions/data/model calls, reuse eligible results, coordinate independent operations, prevent duplicate work. Example independent retrieval times: customer context 350 ms, intention 200 ms, progress 450 ms, composition 100 ms. Sequential = 350+200+450+100 = 1100 ms. Concurrent = max(350,200,450)+100 = 550 ms. Illustrative saving 550 ms (50%); assumes independence, capacity and negligible overhead, not measured performance. Concurrency only when dependencies, resource limits and consistency permit. Avoid regenerating every Home visit, AI for basic save, entire historical dataset for Stylist, global recomputation for unrelated preference, workflow restart on tab switch, duplicate committed effects, independent S18 calculations. D08 defines budgets and limits.

## 13. Preliminary feature integration
| Feature | S13 | S14 | S15 |
|---|---|---|---|
| Home initialization | Conditional | Not inherent | Primary |
| Today's Look | Decision coordination | Conditional assistance | Primary |
| Intentions | Relevant execution | Interpretation | Presentation |
| Quick assistance | Activation | Destination-dependent | Entry |
| Discover Trending | Conditional | Handoff | Not inherent |
| Discover For You | Conditional personalization | Handoff | Not inherent |
| Find My Hairstyle | Recommendation | Guidance/explanation | Approved entry |
| Beard guidance | Applicable workflow | Guidance | Approved entry |
| Outfit Builder | Generation | Applicable assistance | Approved entry |
| Scan My Outfit | Evaluation | Communication | Conditional entry |
| Wardrobe | Conditional | Conditional | Resource changes |
| Saved Looks | Basic/coordinated | Handoff | Relevant summary |
| Selected Looks | Action coordination | Conditional guidance | Continuation |
| Action/maintenance | Coordination | Guidance | Intention/progress |
| Style Progress | Conditional | Conditional explanation | Summary |
| Profile/preferences | Conditional update | Authorized acquisition | Refresh |
D05 determines exact mandatory participation and approved entry points.

## 14. Evaluation and acceptance
S13: routing, requirements, completeness, state, recovery, duplicate prevention. S14: interpretation, clarification efficiency, context, explanation faithfulness, handoff. S15: relevance, freshness, daily consistency, progress accuracy, isolation. Combined: end-to-end success, continuity, responsiveness, authorization, customer effort, outcome support. Five levels: subsystem, system, combined execution, feature through approved UI, customer lifecycle.
| ID | Scenario | Expected |
|---|---|---|
| AE-T01 | New Home | Useful initial experience |
| AE-T02 | General fashion question | No unnecessary acquisition |
| AE-T03 | Personalized hairstyle | Correct readiness/workflow |
| AE-T04 | Empty owned wardrobe | Honest limitation |
| AE-T05 | Valid owned outfit | Grounded validated result |
| AE-T06 | No candidate | Explicit no solution |
| AE-T07 | Removed item | Revalidate current decision |
| AE-T08 | Preference correction | Relevant future update |
| AE-T09 | Interruption | Preserve eligible state |
| AE-T10 | Return to unfinished task | Restore/revalidate |
| AE-T11 | Double save | No unintended duplicate |
| AE-T12 | Provider failure | Controlled recovery/limitation |
| AE-T13 | Account change | Isolation |
| AE-T14 | Discover-to-Stylist | Reference/objective preserved |
| AE-T15 | Progress unavailable | No fabrication; isolate failure |
| AE-T16 | Valid daily look | Reuse |
| AE-T17 | Stale daily look | Revalidate/replace |
| AE-T18 | M5 blocks | Invalid result not delivered |
| AE-T19 | Persistence fails | No false confirmation |
| AE-T20 | Actual action confirmed | Distinct outcome evidence |
Expected tests, not executed results.

## 15. Architectural safeguards
| ID | Rule |
|---|---|
| AE-R01 | Preserve actual objective. |
| AE-R02 | S13 owns coordination, not domains or algorithms. |
| AE-R03 | S14 reuses shared decision intelligence. |
| AE-R04 | S15 has no separate customer model or engine. |
| AE-R05 | Basic operations avoid unnecessary intelligence. |
| AE-R06 | Requirements task-specific. |
| AE-R07 | Reuse relevant authorized reliable information. |
| AE-R08 | Never fabricate missing information. |
| AE-R09 | Temporary conversation not silently persistent. |
| AE-R10 | Mandatory constraints survive branches/handoffs. |
| AE-R11 | Enforce M5 blocking consequences. |
| AE-R12 | Coherent authorized state transitions. |
| AE-R13 | Bounded retries and duplicate-effect prevention. |
| AE-R14 | Safe eligible restoration. |
| AE-R15 | Revalidate stale customer/resource information. |
| AE-R16 | Providers cannot bypass authority. |
| AE-R17 | No false success. |
| AE-R18 | Delivery, selection and execution distinct. |
| AE-R19 | Home progress originates from S18. |
| AE-R20 | Isolate independent failures. |
| AE-R21 | Account change invalidates protected prior context. |
| AE-R22 | Traceability without unnecessary sensitive retention. |
| AE-R23 | Efficiency preserves correctness/quality. |
| AE-R24 | Approved UI/UX unchanged. |

## 16. Responsibility separation
S01 identity; S02 profile; S03 appearance; S04 intention; S05 wardrobe; S06 knowledge; S07 visual references; S08 discovery; S09/M2 customer understanding; S10/M3 fashion interpretation; S11/M4 decisions; S12/M5 quality; S13 execution; S14 conversation/assistance; S15 Home; S16 looks; S17 actions/maintenance; S18 progress; S19 outcomes. Hairstyle example: S14 interprets, S04 intention, S13 coordinates, S03 attributes, M2 context, M3 knowledge, M4 evaluation, M5 validation, S14 communicates. S16 selection, S17 barber plan, S19 confirmed haircut evidence, S18 progress, M2/M5 appropriate learning. No competing truth.

## 17. Approval and limitations
26 subsystem definitions (10+9+7), 16 dimensions each, 12 states, 10 combined layers, 20 contracts, 24 safeguards, 20 acceptance scenarios. Existing system responsibilities, D02-R1, D04-R1 and UI/UX preserved. Detailed definitions and scenarios approved by founder; original registry reconciliation remains unverified. Interactive examples converted into textual scenarios and calculations; this is a consolidated substantive specification rather than verbatim transcript. No repository edits, implementation or tests performed.

## 18. Progress and next stage
15/24 systems functionally defined (62.5%); 4/8 packages approved (50%); 129 elaborated responsibilities across R1.1–R1.4, not verified original registry count. These measure definition, not implementation. Repository destination: `docs/expected_product/systems/04_APPLICATION_EXECUTION.md`.
Next D03-R1.5: S16 Looks Management, S17 Action & Maintenance, S18 Style Progress, S19 Feedback & Outcomes. Then R1.6 technical foundation, R1.7 production foundation, R1.8 combined architecture.


## Inherited source appendix — D04_R1_INTELLIGENCE_ARCHITECTURE.md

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


## Inherited source appendix — 01_FEATURE_INVENTORY.md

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


## Inherited source appendix — 07_CROSS_FEATURE_INTEGRATION.md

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

