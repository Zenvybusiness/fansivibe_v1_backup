# D06-R1.6 — Complete Decisions, Actions and Outcomes Data Architecture

Founder approved. Logical architecture only. Inherited requirements remain binding; new logical entities and contracts are approved elaborations, not physical designs. Historical reports are not current verification. This is a reconstructed consolidation, not a certified verbatim transcript. Preserve D01–D05 and D06-R1.1–R1.5, all approved UI/UX, one shared customer model, mandatory constraints, actual resource feasibility, DEC-032, DEC-033 and DEC-054. No implementation, schema, API, scoring weights, learning thresholds, infrastructure or vendor decisions authorized.

The improvement cycle is understand → decide → validate → choose → execute → experience → measure → learn. It is not mandatory or linear. Exposure is not interest; view is not approval; save is not ownership or selection; selection is not execution; ownership is not availability; availability is not suitability; generation is not validation; validation is not acceptance; plan is not completion; attempt is not success; wear is not satisfaction; satisfaction is not universal suitability; engagement is not improvement. Missing evidence is unknown, not zero.

S16 owns look representation, S17 action coordination, S18 progress calculation, S19 evidence. S02 owns persistent goals and confirmed preferences. S05 owns actual wardrobe resources. M2 owns derived understanding, M3 interpretation, M4 decisions, M5 quality, S06 canonical knowledge. Canonical physical wear and product/offer ownership remain unresolved. No new authority is assigned by this document.


## Foundation rules

| ID | Requirement |
|---|---|
| OAR01 | Preserve one shared customer model |
| OAR02 | Preserve authoritative domain ownership |
| OAR03 | Distinguish recommendations from customer decisions |
| OAR04 | Distinguish saved references from owned resources |
| OAR05 | Never automatically select a recommendation |
| OAR06 | Never infer execution from selection |
| OAR07 | Never infer satisfaction from execution |
| OAR08 | Never infer improvement from engagement alone |
| OAR09 | Preserve actual look components and revisions |
| OAR10 | Preserve historical meaning without silent rewriting |
| OAR11 | Maintain actual resource feasibility |
| OAR12 | Preserve mandatory constraints |
| OAR13 | Preserve applicable knowledge eligibility |
| OAR14 | Distinguish action plans from actual activities |
| OAR15 | Distinguish self-reported from independently verified evidence |
| OAR16 | Preserve partial and unsuccessful outcomes |
| OAR17 | Preserve contextual feedback meaning |
| OAR18 | Prevent duplicate activity and learning effects |
| OAR19 | Calculate progress using approved definitions |
| OAR20 | Distinguish missing progress evidence from zero progress |
| OAR21 | Maintain consistent Home and Me progress |
| OAR22 | Make customer learning evidence-supported and correctable |
| OAR23 | Preserve separate quality and knowledge improvement governance |
| OAR24 | Preserve privacy approved UI/UX and unresolved ownership decisions |

## DD19 — Saved, Selected and Tried Looks

Authority: S16.

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| LK01 | Look identity | stable identifier scope appearance domain |
| LK02 | Look type | inspiration generated selected tried |
| LK03 | Look revision | version changed components provenance |
| LK04 | Look component | role identity attributes requirements |
| LK05 | Visual reference relationship | source version permitted use |
| LK06 | Fashion concept relationship | canonical concept interpretation |
| LK07 | Wardrobe item relationship | actual item identity purpose |
| LK08 | Decision relationship | M4 identity revision |
| LK09 | Quality relationship | M5 disposition target |
| LK10 | Saved association | customer target state provenance |
| LK11 | Collection association | organization membership |
| LK12 | Selection record | explicit choice intention revision |
| LK13 | Selection requirement | objective constraints dependencies |
| LK14 | Trial relationship | actual evidence context |
| LK15 | Look status | current lifecycle |
| LK16 | Lifecycle transition | previous state change source reason |
| LK17 | Look eligibility assessment | usability authorization limitations |
| LK18 | Component substitution | original alternative basis |
| LK19 | Resource feasibility reference | assessment version |
| LK20 | Look history entry | identity event context |
| LK21 | Look correction | revised representation affected links |
| LK22 | Withdrawal or removal record | removed association restricted source retired look |

| Dimension | Assessment |
|---|---|
| DA01 — Identity and purpose | Preserve stable looks and actual choices |
| DA02 — Requirement traceability | S16.01–08 and D05 look functions |
| DA03 — Authoritative ownership | S16 representation source owners retain facts |
| DA04 — Producers | Customer save select M4 S07 trial evidence |
| DA05 — Consumers | All tabs S17–19 M2–5 |
| DA06 — Logical entities | LK01–22 |
| DA07 — Attributes and semantics | Identity type components revisions choices validity |
| DA08 — Identity and references | Distinguish look reference decision selection trial |
| DA09 — Relationships | Link components resources intentions execution |
| DA10 — Information scope | Separate private associations shared catalogue |
| DA11 — Acquisition | Authorized save selection trial correction |
| DA12 — Provenance | Source decision revision customer action |
| DA13 — Reliability | Explicit choice versus generated possibility versus trial |
| DA14 — Freshness | Reassess eligibility and feasibility without rewriting history |
| DA15 — Validation | Validate scope relationships eligibility |
| DA16 — Constraints | No automatic ownership selection wear satisfaction |
| DA17 — Lifecycle | Establish revise save select try restrict remove |
| DA18 — Persistence | Retain justified identities revisions associations |
| DA19 — Retrieval | Authorized collections details history |
| DA20 — Processing | Represent associate validate retrieve reconcile |
| DA21 — Communication | Exchange decisions choices trials corrections |
| DA22 — Context assembly | Relevant look context to S13 M2–5 |
| DA23 — Synchronization | Reconcile source changes |
| DA24 — Versioning and concurrency | Prevent obsolete revisions prevailing |
| DA25 — Duplication prevention | Prevent duplicate saves and trials |
| DA26 — Corrections | Correct links preserve permitted history |
| DA27 — Security and authorization | Customer ownership access |
| DA28 — Privacy and permitted use | Protect private media choices |
| DA29 — Retention and deletion | Reconcile unsave removal deletion history |
| DA30 — Failure recovery | Recover uncertain persistence |
| DA31 — Efficiency and observability | Reuse identities refresh affected links |
| DA32 — Acceptance criteria | Verify semantics choices trials isolation history |

## DD20 — Actions, Wear and Maintenance

Authority: S17.

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| AC01 | Action identity | stable identity scope type |
| AC02 | Action objective | intended result intention |
| AC03 | Action plan | steps decision conditions |
| AC04 | Plan revision | changed requirements steps provenance |
| AC05 | Action step | purpose instructions completion conditions |
| AC06 | Step dependency | prerequisite satisfaction |
| AC07 | Resource requirement | actual item product service information |
| AC08 | Action feasibility assessment | availability constraints unresolved requirements |
| AC09 | Professional guidance | grounded communication knowledge limitations |
| AC10 | Preparation record | confirmed preparation context |
| AC11 | Execution attempt | identity time context |
| AC12 | Execution evidence | source subject reliability permitted use |
| AC13 | Physical wear occurrence | actual usage identity time context provenance ownership unresolved |
| AC14 | Worn component relationship | actual item or component |
| AC15 | Execution deviation | planned versus actual |
| AC16 | Completion assessment | not completed partial completed unresolved |
| AC17 | Maintenance requirement | care need |
| AC18 | Maintenance plan | activity conditions dependencies |
| AC19 | Maintenance occurrence | actual activity evidence |
| AC20 | Maintenance result | result limitations |
| AC21 | Action lifecycle transition | state reason provenance |
| AC22 | Action interruption | reason continuation conditions |
| AC23 | Action cancellation | scope actual effects |
| AC24 | Action correction | revised execution completion |

| Dimension | Assessment |
|---|---|
| DA01 — Identity and purpose | Represent practical actions and actual execution |
| DA02 — Requirement traceability | S17.01–07 wardrobe plans tried looks maintenance |
| DA03 — Authoritative ownership | S17 coordination wear owner unresolved |
| DA04 — Producers | Customer reports S16 M4 M3 evidence |
| DA05 — Consumers | S05 S16 S18 S19 M2 M4 M5 experiences |
| DA06 — Logical entities | AC01–24 |
| DA07 — Attributes and semantics | Plans steps prerequisites attempts components completion maintenance |
| DA08 — Identity and references | Distinguish plan action attempt wear outcome |
| DA09 — Relationships | Link objectives resources revisions evidence |
| DA10 — Information scope | Separate plans actual events summaries |
| DA11 — Acquisition | Explicit reports authorized evidence |
| DA12 — Provenance | Actual source context knowledge |
| DA13 — Reliability | Self-report verified inference unresolved |
| DA14 — Freshness | Reassess future feasibility |
| DA15 — Validation | Validate prerequisites occurrence evidence completion |
| DA16 — Constraints | No invented wear unsafe guidance false completion |
| DA17 — Lifecycle | Plan assess prepare attempt complete interrupt cancel revise |
| DA18 — Persistence | Justified action occurrence history |
| DA19 — Retrieval | Applicable plans actual actions history |
| DA20 — Processing | Coordinate preparation feasibility execution maintenance |
| DA21 — Communication | Exchange plans requirements evidence completion |
| DA22 — Context assembly | Actual activity context |
| DA23 — Synchronization | Reconcile resources decisions intentions evidence |
| DA24 — Versioning and concurrency | Distinguish plan changes actual history |
| DA25 — Duplication prevention | Retries do not multiply occurrences |
| DA26 — Corrections | Correct wear components timing completion |
| DA27 — Security and authorization | Protect activity information |
| DA28 — Privacy and permitted use | Minimize location appearance provider data |
| DA29 — Retention and deletion | Reconcile removal evidence calculations |
| DA30 — Failure recovery | Recover uncertain persistence interruption |
| DA31 — Efficiency and observability | Reuse eligible plans count distinct events |
| DA32 — Acceptance criteria | Verify feasibility execution completion correction isolation |

## DD21 — Style Progress

Authority: S18.

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| PR01 | Goal reference | S02 identity version |
| PR02 | Goal progress criteria | success conditions scope |
| PR03 | Progress definition | approved measure semantics version |
| PR04 | Progress evidence requirement | type applicability |
| PR05 | Qualifying activity | distinct actual activity evidence |
| PR06 | Habit definition | approved semantics conditions |
| PR07 | Habit occurrence | distinct qualifying occurrence |
| PR08 | Milestone definition | approved conditions |
| PR09 | Milestone achievement | criteria satisfaction evidence |
| PR10 | Baseline assessment | starting information limitations |
| PR11 | Measurement period | temporal scope |
| PR12 | Progress calculation | definition inputs method revision |
| PR13 | Progress measure | result meaning availability limitations |
| PR14 | Evidence contribution | eligible evidence calculation link |
| PR15 | Progress journey entry | chronological activity milestone outcome |
| PR16 | Progress summary | authoritative overview source versions |
| PR17 | Progress correction | affected evidence calculation reason |
| PR18 | Progress synchronization record | changed dependencies refreshed consumers |

| Dimension | Assessment |
|---|---|
| DA01 — Identity and purpose | Evidence-supported development |
| DA02 — Requirement traceability | S18.01–06 H05 ME05 goals activities |
| DA03 — Authoritative ownership | S18 progress S02 goals |
| DA04 — Producers | Goal owners qualifying actions outcomes calculations |
| DA05 — Consumers | Home Me M2 M5 workflows |
| DA06 — Logical entities | PR01–18 |
| DA07 — Attributes and semantics | Goals criteria milestones activities periods measures evidence |
| DA08 — Identity and references | Distinguish goal measure calculation occurrence milestone |
| DA09 — Relationships | Link approved definitions evidence summaries |
| DA10 — Information scope | Separate readiness activity outcome improvement |
| DA11 — Acquisition | Retrieve authoritative goals eligible evidence |
| DA12 — Provenance | Preserve evidence and definitions |
| DA13 — Reliability | Supported limited unknown |
| DA14 — Freshness | Recalculate affected measures |
| DA15 — Validation | Validate criteria eligibility basis scope |
| DA16 — Constraints | No arbitrary scores duplicate counts engagement claims |
| DA17 — Lifecycle | Establish measure update correct retire |
| DA18 — Persistence | Justified definitions calculations achievements links |
| DA19 — Retrieval | Current and historical progress |
| DA20 — Processing | Classify calculate summarize |
| DA21 — Communication | Exchange goals evidence measures corrections refresh |
| DA22 — Context assembly | Relevant progress not replacement customer model |
| DA23 — Synchronization | Consistent Home Me |
| DA24 — Versioning and concurrency | Bind definitions evidence revisions |
| DA25 — Duplication prevention | Count distinct occurrences |
| DA26 — Corrections | Recalculate after corrections |
| DA27 — Security and authorization | Protect goals habits progress |
| DA28 — Privacy and permitted use | Prevent unauthorized profiling |
| DA29 — Retention and deletion | Reconcile removed evidence retired goals |
| DA30 — Failure recovery | Recover without fabricated results |
| DA31 — Efficiency and observability | Recalculate affected measures only |
| DA32 — Acceptance criteria | Verify evidence consistency corrections isolation |

## DD22 — Behavior, Feedback and Outcomes

Authority: S19.

| ID | Logical entity | Attributes and semantics |
|---|---|---|
| FB01 | Behavioral event | identity type subject scope provenance |
| FB02 | Exposure evidence | content context |
| FB03 | Interaction evidence | authorized action meaning |
| FB04 | Explicit feedback | statement subject context |
| FB05 | Decision feedback | decision revision response |
| FB06 | Acceptance evidence | explicit acceptance scope |
| FB07 | Rejection evidence | subject reason context |
| FB08 | Execution outcome | actual result action completion evidence |
| FB09 | Outcome evidence | source reliability permitted use |
| FB10 | Satisfaction assessment | explicit subjective experience |
| FB11 | Comfort assessment | reported comfort circumstances |
| FB12 | Fit experience | actual garment fit context |
| FB13 | Practicality assessment | reported usability convenience |
| FB14 | Expected outcome reference | intended predicted result |
| FB15 | Outcome deviation | expected versus actual |
| FB16 | Outcome attribution | supported decision component action context link |
| FB17 | Feedback classification | type polarity scope explicitness reliability |
| FB18 | Learning eligibility assessment | permitted use relevance limitations |
| FB19 | Learning evidence contribution | applicable M2 responsibility |
| FB20 | Quality issue referral | M5 investigation evidence |
| FB21 | Knowledge gap referral | S06 governed review |
| FB22 | Feedback correction | revision withdrawal corrected meaning |
| FB23 | Evidence lifecycle record | acquisition classification restriction retirement |
| FB24 | Learning reconciliation record | affected understanding correction propagation |

| Dimension | Assessment |
|---|---|
| DA01 — Identity and purpose | Actual experience eligible learning |
| DA02 — Requirement traceability | S19.01–07 D04 learning outcomes |
| DA03 — Authoritative ownership | S19 evidence M2 M5 S06 interpretation governance |
| DA04 — Producers | Authorized feedback interaction actual actions |
| DA05 — Consumers | M2 M5 S18 governed S06 experiences |
| DA06 — Logical entities | FB01–24 |
| DA07 — Attributes and semantics | Events feedback outcomes satisfaction comfort attribution eligibility |
| DA08 — Identity and references | Distinguish event subject decision action outcome evidence |
| DA09 — Relationships | Link experience decisions components contexts learning |
| DA10 — Information scope | Separate raw classification derived public knowledge |
| DA11 — Acquisition | Authorized relevant acquisition |
| DA12 — Provenance | Source subject context evidence |
| DA13 — Reliability | Explicit self-report inference verified |
| DA14 — Freshness | Reassess relevance corrections permission |
| DA15 — Validation | Validate subject attribution identity eligibility |
| DA16 — Constraints | No fabricated feedback universal inference unauthorized learning |
| DA17 — Lifecycle | Acquire classify assess contribute correct restrict retire |
| DA18 — Persistence | Justified evidence classifications traceability |
| DA19 — Retrieval | Relevant authorized evidence |
| DA20 — Processing | Classify attribute assess refer |
| DA21 — Communication | Exchange outcomes learning quality corrections |
| DA22 — Context assembly | Scoped M2 M5 evidence no duplicate model |
| DA23 — Synchronization | Reconcile corrected withdrawn new evidence |
| DA24 — Versioning and concurrency | Bind contributions to accepted versions |
| DA25 — Duplication prevention | Prevent repeated learning effects |
| DA26 — Corrections | Reverse revise affected contributions |
| DA27 — Security and authorization | Isolation permitted access |
| DA28 — Privacy and permitted use | Restrict collection profiling provider exposure |
| DA29 — Retention and deletion | Reconcile removal derived understanding history |
| DA30 — Failure recovery | Recover without duplicate unauthorized effects |
| DA31 — Efficiency and observability | Reuse classifications minimize telemetry |
| DA32 — Acceptance criteria | Verify contextual attribution learning correction |

## Relationships and cardinalities

DD19: customer 0..* associations; look 1..* revisions; revision 1..* components where applicable; look 0..* visual and decision references; component 0..* actual items by role; customer/target/scope 0..1 active save; look 0..* selections and trials; selection exactly one revision; trial 1..* qualifying evidence; look 0..* eligibility assessments and corrections. Classifications overlap, not mutually exclusive states.

DD20: customer 0..* actions; action one coherent objective, 0..* plan revisions, requirements, attempts and completion assessments; plan 1..* steps where applicable; step 0..* dependencies; attempt 0..* evidence and outcomes; wear 1..* actual components where identifiable; look and item 0..* wears; wear 0..1 saved look relationship in reviewed example, final representation unresolved; maintenance plan 0..* occurrences. Actual wear needs no prior save or recommendation.

DD21: customer 0..* goals; goal 0..* criteria and definitions; definition 1..* versions; calculation 0..* eligible evidence with sufficiency required; evidence 0..* legitimate calculations; habit 0..* occurrences; milestone 0..* achievements by scope; measure one calculation basis and 1..* revisions where corrected; customer 0..* journey entries; summary 0..* measures. No duplicate contribution within a measure.

DD22: customer 0..* events; event 1..* applicable subjects; decision 0..* feedback; feedback 0..1 applicable decision revision; action 0..* outcomes; established outcome 1..* evidence, 0..1 expectation, 0..* attributions; feedback 1..* classification revisions; evidence 0..* eligibility assessments by purpose, contributions, referrals and corrections.

## Structured examples and operational semantics

Navy shirt, beige trousers, brown shoes: view establishes exposure; save establishes preservation; select establishes choice; wear establishes actual use; feedback establishes contextual experience. Independent events, not mandatory sequence. Recreation: navy blazer not owned, white shirt owned available, beige trousers owned unavailable, similar brown shoes owned. M4 evaluates acquisition/substitution subject to constraints, M5 validates; preserve original, recreated and actually worn components. Removing a shirt later changes future feasibility, not permitted historical wear. S05 correction → affected look links → reassessment → M2/M4 context → M5 validation.

Action lifecycle: planned, prerequisites assessed, ready, attempted, partial/completed, outcome established separately; blocked, interrupted, cancelled, expired, superseded, unsuccessful also representable. S13 completion is not real-world completion. Barber guidance must preserve selected reference, supported appearance context, eligible professional knowledge, desired characteristics, uncertainty and actual result; no invented measurements or expanded facial inference. DEC-054 bounded descriptive face draft development only; no new suitability, proportions, symmetry, attractiveness or biometric analysis. Maintenance uses actual resources and eligible knowledge; no new reminders or automatic schedules authorized.

Progress categories: readiness, decision development, action development, outcome development are conceptual, not new UI or scores. Illustrative target five prepared work outfits, three distinct confirmed preparations, two duplicate submissions, four saved but unprepared: 3/5 = 60%, duplicates and saves excluded. No goal means no goal-specific claim; missing criteria means measurement not established; confirmed zero differs from unavailable; partial evidence supports limited result; correction recalculates; changed goal establishes new context; retired goal retains justified history. Home and Me retrieve S18, never conflicting calculations.

Feedback: “I liked the outfit, but the shoes became uncomfortable after standing for four hours.” Positive appearance, negative footwear comfort, prolonged standing context; no universal dislike or conclusion about short activities. Explicit dislike routes to authoritative preference process; skip is weak contextual evidence; save is interest; repeated neutral choices potentially contextual preference; formal interview wear is actual usage; silence is unknown satisfaction. Expected office suitability versus too formal, expected comfort versus discomfort, expected haircut versus actual deviation, maintenance without reported result, expected liking versus dislike: preserve actual experience separately. Evidence retains source purpose subject context explicitness reliability uncertainty validity corrections permission attribution and prior contribution. No automatic hard exclusion or overwrite of explicit preferences. Preserve ordinary dislikes versus hard exclusions and temporary overrides as distinct; unresolved representation remains open.

Three cycles: S19 eligible evidence → M2 correctable contextual understanding → future M3–5 assistance; actual defects → M5 outcome evaluation and trace → governed improvement → authorized regression verification; M3/M5 knowledge gap → S06 evidence review → eligibility usage release → authorized knowledge. No autonomous retraining, ranking changes or publication. DEC-032/033 eligibility remains binding; draft/fixture not production; ranked evidence requires applicable published status essential support current review content-bound usage and release. DEC-054 restrictions unchanged.

Unsave removes association, not independently justified wear, ownership, satisfaction or progress; reassess selection and learning only where affected. Historical C1/K1/L1/R1/Q1 decision remains distinct from current C2/R2 after preference and item changes; old validation does not validate modified look. Retention and deletion override historical preservation where required.

Correction propagation: saved removal → S16 consumers; selection → S13/S17; component → M4/M5; wardrobe → feasibility; wear → S16/S18/S19 learning; worn component → attribution; completion withdrawal → S17/S18/S19; goal → S02/S18; feedback → S19/M2/M5/progress; permission → S23 and consumers; knowledge restriction → S06/M3–5; offer expiry → unresolved offer owner and plans. No global reset. Concurrent save/unsave reconcile accepted state; distinct occasions preserve selections; same wear across devices deduplicate, distinct wears preserve; changed plan preserves actual execution; corrected evidence invalidates obsolete progress; withdrawn feedback reconciles learning; account switch isolates; late result cannot override correction. No transaction technology chosen.

Illustrative wear counting: four actual wears, three duplicate submissions, three items each: seven attempts, four outfit wears, twelve item-wear relationships, three duplicates excluded. Same item three distinct wears counts three, not views or retries. Distinguish repeated delivery from distinct choices, revisions, maintenance, feedback and independent evidence. Quality referrals do not multiply independent evidence.


## Communication contracts

| ID | Requirement |
|---|---|
| OC01 | S07 → S16: eligible visual reference identity |
| OC02 | M4 → S16: decision revision components |
| OC03 | M5 → S16: quality disposition |
| OC04 | Customer → S16: save unsave |
| OC05 | Customer → S16: selection objective |
| OC06 | S05 → S16: actual item availability |
| OC07 | S04 → S16: intention requirements |
| OC08 | S16 → S13/S14: continuation context |
| OC09 | S16 → S17: selected look requirements |
| OC10 | Wear authority/S19 → S16: trial evidence |
| OC11 | Source owners → S16: corrections |
| OC12 | S16 → experiences: state details history |
| OC13 | S04/S16 → S17: objective selection |
| OC14 | S05 → S17: resources |
| OC15 | S06/M3 → S17: eligible guidance |
| OC16 | M4/M5 → S17: decision validation |
| OC17 | S17 → S13: action coordination |
| OC18 | S17 → experience: plan limitations |
| OC19 | Customer → S17: preparation attempt completion |
| OC20 | Customer → unresolved wear authority: actual wear components |
| OC21 | Wear authority → S05/S16/S17: wear links |
| OC22 | S17 → S19: execution evidence |
| OC23 | S17/wear authority → S18: qualifying activity |
| OC24 | Owners → S17: changed dependencies |
| OC25 | S02 → S18: goals |
| OC26 | S04 → S18: situational objective |
| OC27 | Approved definition authority → S18: definitions |
| OC28 | S16 → S18: eligible selection evidence |
| OC29 | S17/wear authority → S18: distinct activity |
| OC30 | S19 → S18: outcome evidence |
| OC31 | S18 → S15: summary |
| OC32 | S18 → Me: details |
| OC33 | S18 → M2: progress context |
| OC34 | S18 → M5: limitations defects |
| OC35 | Evidence owners → S18: corrections withdrawal |
| OC36 | S18 → consumers: recalculation refresh |
| OC37 | Experience → S19: eligible event |
| OC38 | Customer → S19: explicit feedback |
| OC39 | S16/M4 → S19: decision revision |
| OC40 | S17/wear authority → S19: execution evidence |
| OC41 | S19 → S02/S03: correction confirmation |
| OC42 | S19 → M2: eligible learning |
| OC43 | S19 → M5: outcome quality issue |
| OC44 | M3/M5 → S06: knowledge gap |
| OC45 | M2/M5 → S19: interpretation reconciliation |
| OC46 | S19 → S18: eligible progress evidence |
| OC47 | S23/owners → S19: restriction deletion correction |
| OC48 | S19 → consumers: corrected evidence invalidation |

Every contract preserves identity, purpose, trigger, producer, consumer, authority, preconditions, inputs, input validity, processing, outputs, state changes, dependencies, ordering, duplication handling, privacy, failure behavior, traceability and acceptance. Full envelopes deferred to R1.8. OC20: authorized actual report, valid scope, actual components/context; reconcile existing occurrence before effect, preserve uncertain persistence, return authoritative occurrence reference, minimize private activity, trace accepted revision; one actual occurrence. OC42: eligible evidence from S19 to M2, validate relevance reliability permission and source version, interpret or no change, reconcile corrections, prevent duplicate contribution, no unsupported update, trace affected assertion; supported correctable learning. No transport technology chosen.

## Combined customer scenarios

| ID | Requirement |
|---|---|
| OAJ01 | New Arjun establishes comfortable professional goal S02, explores S08, saves S16, adds actual resources S05, M2–4 evaluate, M5 validates, selects S16, prepares wears S17/wear authority, reports uncomfortable shoes S19, S18 measures qualifying evidence, M2 learns |
| OAJ02 | Returning Arjun requests office outfit: retrieve neutral preference previous choice actual wear prolonged standing discomfort available shirt, reassess new occasion, acquire new comfort outcome |
| OAJ03 | Guest exploration save respects boundaries |
| OAJ04 | Save without selection |
| OAJ05 | Select without wear |
| OAJ06 | Wear never-saved outfit |
| OAJ07 | Recreate reference preserve original actual components |
| OAJ08 | Remove previously worn garment preserve history reassess |
| OAJ09 | Change selection reconcile plans |
| OAJ10 | Barber instructions distinct from haircut satisfaction |
| OAJ11 | Haircut deviation actual feedback |
| OAJ12 | Maintenance activity not improvement |
| OAJ13 | Partial completion preserved |
| OAJ14 | Negative comfort scoped |
| OAJ15 | Explicit preference change reconciled |
| OAJ16 | Correct wear recalculate progress learning |
| OAJ17 | Duplicate activity no duplicate effects |
| OAJ18 | Withdraw feedback reconcile learning |
| OAJ19 | Change goal reassess criteria |
| OAJ20 | Home Me consistent progress |
| OAJ21 | Knowledge withdrawal restrict future guidance |
| OAJ22 | Offer expiry reassess feasibility |
| OAJ23 | Repeated defects governed M5 investigation |
| OAJ24 | Account deletion permission withdrawal reconcile |

## Security and privacy

| ID | Requirement |
|---|---|
| OAP01 | Authorized customer scope |
| OAP02 | Protect private saved selected looks |
| OAP03 | Protect wear activity history |
| OAP04 | Protect appearance grooming |
| OAP05 | Protect goals progress |
| OAP06 | Protect feedback subjective experience |
| OAP07 | Permitted behavioral acquisition |
| OAP08 | Guest account separation |
| OAP09 | No cross-account links |
| OAP10 | Purpose-specific media |
| OAP11 | Minimize provider payloads |
| OAP12 | No public use of private evidence |
| OAP13 | Learning permissions |
| OAP14 | Provenance authorized access |
| OAP15 | Prevent unauthorized profiling |
| OAP16 | Protect quality investigation |
| OAP17 | Customer correction rights |
| OAP18 | Permission withdrawal reconciliation |
| OAP19 | Account evidence deletion |
| OAP20 | Recovery cannot restore prohibited information |
| OAP21 | Minimize telemetry |
| OAP22 | Knowledge governance |
| OAP23 | Justified historical retention |
| OAP24 | Auditability without excessive duplication |

## Efficiency

| ID | Requirement |
|---|---|
| OAE01 | Reuse stable look identities |
| OAE02 | Avoid duplicate representations |
| OAE03 | Reuse eligible decisions |
| OAE04 | No AI for ordinary save unsave |
| OAE05 | No AI for simple confirmed activity recording |
| OAE06 | Reuse authoritative resource links |
| OAE07 | Reuse eligible guidance |
| OAE08 | Avoid repeated unchanged media processing |
| OAE09 | Count distinct occurrences |
| OAE10 | Recalculate affected measures only |
| OAE11 | Reuse valid summaries |
| OAE12 | Reuse eligible classifications |
| OAE13 | Prevent duplicate learning |
| OAE14 | Retrieve relevant history only |
| OAE15 | Independent functionality during failures |
| OAE16 | Observe acquisition persistence failures |
| OAE17 | Observe progress consistency |
| OAE18 | Observe learning correction failures |
| OAE19 | Minimize sensitive telemetry provider processing |
| OAE20 | Never sacrifice authorization eligibility correctness |

## Acceptance scenarios

| ID | Requirement |
|---|---|
| OAA01 | Identifiable look |
| OAA02 | Type source distinguishable |
| OAA03 | Revision provenance |
| OAA04 | Save not ownership |
| OAA05 | Save not selection |
| OAA06 | Explicit choice |
| OAA07 | Selection not wear |
| OAA08 | Generated validated distinct |
| OAA09 | Correct component identities |
| OAA10 | Original recreated distinct |
| OAA11 | Actual availability |
| OAA12 | Source authorization |
| OAA13 | Trial evidence |
| OAA14 | Multiple wears one look |
| OAA15 | Unsave not erase wear |
| OAA16 | Removal not rewrite history |
| OAA17 | Duplicate saves prevented |
| OAA18 | Obsolete revisions rejected |
| OAA19 | Scoped retrieval |
| OAA20 | Correction propagation |
| OAA21 | Identifiable action objective |
| OAA22 | Explicit prerequisites |
| OAA23 | Actual resource feasibility |
| OAA24 | Mandatory constraints |
| OAA25 | Eligible barber guidance |
| OAA26 | Approved grooming scope |
| OAA27 | Maintenance applicability |
| OAA28 | Plan not execution |
| OAA29 | Attempt not completion |
| OAA30 | Partial completion |
| OAA31 | Wear without save |
| OAA32 | Actual components |
| OAA33 | Duplicate wear prevented |
| OAA34 | Distinct wears preserved |
| OAA35 | Planned actual distinct |
| OAA36 | Completion not satisfaction |
| OAA37 | Cancellation preserves actual effects |
| OAA38 | Action corrections |
| OAA39 | Wear ownership unresolved |
| OAA40 | Private activity protected |
| OAA41 | S02 goal authority |
| OAA42 | S18 measurement authority |
| OAA43 | Approved definitions |
| OAA44 | Traceable calculation |
| OAA45 | Engagement not improvement |
| OAA46 | Readiness distinct |
| OAA47 | Qualifying evidence |
| OAA48 | No duplicate progress |
| OAA49 | Unknown not zero |
| OAA50 | Milestone criteria |
| OAA51 | Distinct habits |
| OAA52 | Measurement periods |
| OAA53 | Goal reassessment |
| OAA54 | Evidence recalculation |
| OAA55 | Historical meaning |
| OAA56 | Home authoritative |
| OAA57 | Me consistent |
| OAA58 | Obsolete calculations rejected |
| OAA59 | No fabricated results |
| OAA60 | Private progress |
| OAA61 | Permitted behavioral acquisition |
| OAA62 | Exposure not interest |
| OAA63 | Explicit versus inferred |
| OAA64 | Subject context |
| OAA65 | Decision revision |
| OAA66 | Actual versus predicted |
| OAA67 | Supported satisfaction |
| OAA68 | Contextual comfort |
| OAA69 | Attribution uncertainty |
| OAA70 | No universalized rejection |
| OAA71 | Eligible learning |
| OAA72 | No duplicate learning |
| OAA73 | Corrections reach owners |
| OAA74 | Reversible derived learning |
| OAA75 | One model |
| OAA76 | Governed quality |
| OAA77 | No direct knowledge publication |
| OAA78 | DEC-032/033/054 enforced |
| OAA79 | Withdrawal reconciled |
| OAA80 | UI/UX and isolation preserved |

## Failure recovery

| ID | Requirement |
|---|---|
| OAF01 | Missing look: accurate limitation |
| OAF02 | Restricted reference: stop prohibited use |
| OAF03 | Duplicate save: reconcile |
| OAF04 | Uncertain save: verify committed state |
| OAF05 | Obsolete selection: reassess |
| OAF06 | Invalid component: correct restrict |
| OAF07 | Unavailable resource: reassess |
| OAF08 | Missing trial evidence: no trial |
| OAF09 | Unsave conflict: preserve justified history |
| OAF10 | Scope change: isolate |
| OAF11 | Obsolete quality: revalidate |
| OAF12 | Interrupted correction: reconcile revision |
| OAF13 | Unresolved objective: clarify |
| OAF14 | Unavailable resource: reassess |
| OAF15 | Unsupported guidance: limit reject |
| OAF16 | Obsolete plan: revise retire |
| OAF17 | Interrupted execution: partial state |
| OAF18 | Missing completion: unresolved |
| OAF19 | Duplicate wear: prevent |
| OAF20 | Incorrect component: correct |
| OAF21 | Uncertain wear: reconcile commit |
| OAF22 | Cancellation after partial: preserve actual |
| OAF23 | Unknown maintenance: no invented success |
| OAF24 | Deviation: record outcome |
| OAF25 | Goal retrieval failure: unavailable |
| OAF26 | Missing definition: no arbitrary score |
| OAF27 | Missing evidence: unknown limited |
| OAF28 | Duplicate contribution: remove effect |
| OAF29 | Corrected evidence: recalculate |
| OAF30 | Changed goal: reassess |
| OAF31 | Obsolete definition: recalculate |
| OAF32 | Home Me conflict: retrieve S18 |
| OAF33 | Interrupted calculation: recover accurately |
| OAF34 | Historical measure: preserve meaning |
| OAF35 | Permission withdrawal: reconcile |
| OAF36 | No progress established: accurate availability |
| OAF37 | Ambiguous feedback: clarify or unresolved |
| OAF38 | Duplicate event: prevent effect |
| OAF39 | Misclassification: correct |
| OAF40 | Insufficient outcome: uncertainty |
| OAF41 | Silence satisfaction: reject |
| OAF42 | Generalized rejection: restore scope |
| OAF43 | Missing learning permission: prevent |
| OAF44 | Incorrect learning: reverse revise |
| OAF45 | Withdrawal during processing: reconcile |
| OAF46 | Unsupported quality issue: investigate uncertainty |
| OAF47 | Unauthorized publication: reject |
| OAF48 | Account switch: isolate discard |

## Unresolved areas

| ID | Requirement |
|---|---|
| OAU01 | Canonical physical wear ownership |
| OAU02 | Existing look type inventory |
| OAU03 | Look identity revision representation |
| OAU04 | Collection membership semantics |
| OAU05 | Selection lifecycle by domain |
| OAU06 | Qualifying tried evidence |
| OAU07 | Substitution policy |
| OAU08 | Historical look media retention |
| OAU09 | Action definition inventory |
| OAU10 | Action lifecycle transitions |
| OAU11 | Wear occurrence identity |
| OAU12 | Wear deduplication mechanism |
| OAU13 | Actual component evidence |
| OAU14 | Partial completion criteria |
| OAU15 | Barber scope verification |
| OAU16 | Maintenance timing conditions |
| OAU17 | Product offer ownership |
| OAU18 | Acquisition feasibility representation |
| OAU19 | Approved progress definitions |
| OAU20 | Goal-specific criteria |
| OAU21 | Progress weights thresholds |
| OAU22 | Habit qualification |
| OAU23 | Milestone qualification |
| OAU24 | Periods baselines |
| OAU25 | Recalculation mechanisms |
| OAU26 | Behavioral eligibility by interaction |
| OAU27 | Feedback classification |
| OAU28 | Outcome attribution |
| OAU29 | Evidence reliability representation |
| OAU30 | Learning weights thresholds |
| OAU31 | Learning reversal |
| OAU32 | Quality measurement |
| OAU33 | Improvement approval workflow |
| OAU34 | Retention deletion periods |
| OAU35 | Guest account reconciliation |
| OAU36 | Provider privacy guarantees |
| OAU37 | Communication ordering delivery |
| OAU38 | Individual feature contract traceability |
| OAU39 | Current implementation regression verification |
| OAU40 | Production performance reliability cost |

## Historical evidence and future work
OUT-03V reported migration 0049 nullable saved_look_id on wardrobe_wear_groups, FK ON DELETE SET NULL and index; not fresh verification or wear ownership decision. Ordinary dislikes bounded soft penalty reported; hard exclusions and temporary overrides previously blocked. Build Outfit conservative Profile personalization, Scan My Outfit browser acceptance (physical device unverified), I11-A isolation blocked, Discover CI failures, internal knowledge verification and progress authority all require current audit. Preserve historical DEC-054/backup decision conflict separately, no silent resolution. R1.7 media technical foundation; R1.8 contracts; R1.9 lifecycle; R1.10 governance; R1.11 combined acceptance; R1.12 consolidation. D07 journeys and D08 production criteria later. No implementation or executed tests.


## Feature family dependencies

- H01 — Personalized Home: Relevant actual experience
- H02 — Today's Look: Current decisions feasibility
- H03 — Intentions: Objective selection
- H04 — Quick Assistance: Action continuation
- H05 — Style Progress: Authoritative progress
- D01 — For You: Eligible preference experience
- D02 — Trending: Exposure not suitability
- D03 — Explore by Category: Scoped exploration
- D04 — Collections and Complete Looks: Saved recreated looks
- D05 — Search: Contextual evidence
- D06 — Filters: Task-scoped choices
- D07 — Visual Reference Details: Reference save
- D08 — Professional Knowledge: Eligible guidance
- AS01 — Conversational Assistance: Feedback acquisition
- AS02 — Build Outfit: Generated decisions actual components
- AS03 — Scan My Outfit: Evaluation not wear
- AS04 — Hairstyle Assistance: Haircut outcomes
- AS05 — Beard and Grooming Assistance: Grooming outcomes
- AS06 — Appearance Comparison: Comparison feedback
- AS07 — Personalized Recommendations: Outcome-informed recommendations
- AS08 — Result and Action Continuity: Selection preparation execution
- ML01 — Saved Looks: Saved lifecycle
- ML02 — Selected Looks: Explicit choice
- ML03 — Wardrobe: Actual resources wear
- ML04 — Action Plans: Practical plans
- ML05 — Tried Looks: Trial evidence
- ML06 — Maintenance: Maintenance occurrences
- ME01 — Profile: Confirmed information
- ME02 — Style DNA: M2 derived understanding
- ME03 — Preferences: Explicit corrections
- ME04 — Appearance Information: Appearance changes
- ME05 — Style Progress: Progress journey
- ME06 — Goals and Lifestyle: Goals criteria
- ME07 — Account and Settings: Account isolation
- ME08 — Privacy and Customer Control: Evidence access deletion

## All 24 system relationships

- S01: Identity scope
- S02: Confirmed preferences goals
- S03: Appearance corrections
- S04: Objectives constraints budget
- S05: Actual resources
- S06: Eligible knowledge
- S07: Reference rights
- S08: Exploration context
- S09: M2 understanding
- S10: M3 interpretation
- S11: M4 decisions
- S12: M5 quality
- S13: Workflow recovery
- S14: Assistance feedback
- S15: Home summaries
- S16: Look representations
- S17: Actions
- S18: Progress
- S19: Evidence
- S20: Persistence
- S21: Providers
- S22: Runtime
- S23: Privacy
- S24: Reliability

## All five tabs
Home retrieves current decisions and S18 progress; Discover explores and saves references; AI Stylist evaluates and explains with eligible experience; My Looks maintains actual resources and look/action relationships; Me maintains confirmed preferences goals and progress. All approved layouts navigation interactions unchanged.

## Source manifest and verification limitations
28 exact subsystem labels checked in appended source. 35 family labels and 227 functions counted in inventory; 840 dimension rows counted across tab files. All inherited requirements preserved by reference; 204 working subsystem responsibilities remain subject to original reconciliation. Full semantic equivalence and individual feature-to-contract traceability not independently verified. Some review wording condensed.

- DOC-01/D01_EXPECTED_PRODUCT.md: SHA-256 `8ad674317d7af2ce0548732a1abcae439f128cf1486db99e79cde95836cd63e7`
- DOC-01/D02_R1_CUSTOMER_ARCHITECTURE.md: SHA-256 `a70274b042cfda4f26b5d0f2f2778d4ebdd238525ba962b35439a3903f87d463`
- DOC-01/D03_SYSTEMS_AND_SUBSYSTEMS.md: SHA-256 `4bfd865a9e8530739203409ed220900a58342ca3775fc754f2a0790e2397cb3d`
- DOC-01/data/01_DATA_ARCHITECTURE_MASTER_PLAN.md: SHA-256 `08720c4d4fac775ed044f7567a429c9c9c1efa88cb4016791101ac47e5e58f47`
- DOC-01/data/02_CUSTOMER_FOUNDATION_DATA.md: SHA-256 `58bd1068f7c007b368951b279501db711d0b431bbcb18fef1c5ea9ca2d5c3f67`
- DOC-01/data/03_FASHION_AND_RESOURCE_DATA.md: SHA-256 `f44bdc25fe5d8ba40626b6e563efa741a390db1af13dc8c6c9877b5f0b66d160`
- DOC-01/data/04_SHARED_INTELLIGENCE_DATA.md: SHA-256 `8c15cff65c25b2535779ed55cece046e4b3683d1980c80bca7d341cc7e37c0f7`
- DOC-01/data/05_WORKFLOW_AND_ASSISTANCE_DATA.md: SHA-256 `db2cfeb516752ecb1435aa2d06fc73b8e80626ea7b2b97b6a4d946d1368b52eb`
- DOC-01/features/01_FEATURE_INVENTORY.md: SHA-256 `57275c545536dd41fe095ba87f38b443a7511facdbfa139e97df0476c5e40569`
- DOC-01/features/02_HOME_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `2b26696a14721b7a13a6226707c5b9cf075fa1f9f6efa343f696fe39c8bd89b9`
- DOC-01/features/03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `4dd39636d3259f1afa1bc6071fb9d39a28999e23950634ec83b0a8e8755d434b`
- DOC-01/features/04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `0e24573dd9e7db9c73f75fcb94923f668b17924dfb0e3a106c9f4cc66025042d`
- DOC-01/features/05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `b41ef980471bd2b9f5db2ab925f2e482f7dd01f4ae9604324ff7050a8855a94e`
- DOC-01/features/06_ME_FUNCTIONAL_ARCHITECTURE.md: SHA-256 `a3e19ec0c2369d0cf1d43f5c5216abe858e2046c7a0b01c13446d4fc45da463c`
- DOC-01/features/07_CROSS_FEATURE_INTEGRATION.md: SHA-256 `1d1adbfe5fa66f99ac58be192120da2c7f4dbfdecb7c2c7776e18228ec3ed91d`
- DOC-01/features/08_COMPLETE_FEATURE_ARCHITECTURE.md: SHA-256 `f9f5c124588e8deeaa90c1785e0ecf87a37a0c1531bc91514b3ffe8d7892fda1`
- DOC-01/systems/01_CUSTOMER_FOUNDATION.md: SHA-256 `dc98a68c53b4616396640a8cf1abd201bfad88a852643345a66a380ea5b968ea`
- DOC-01/systems/02_APPEARANCE_DOMAIN.md: SHA-256 `7326d6c4ff8398e12f1c7307aad223e51ae8d00d7a6534a93a8a79d7354f25ef`
- DOC-01/systems/03_SHARED_INTELLIGENCE.md: SHA-256 `9c5bc67a36b5a452caa3b54f2daa05ec90be51982eba6fb19fe675d75ce8d885`
- DOC-01/systems/04_APPLICATION_EXECUTION.md: SHA-256 `8fd9d3d47928914874b522b07fdd308f27c2e1d5e4c152c2dc8b4623ef116880`
- DOC-01/systems/05_CUSTOMER_OUTCOMES.md: SHA-256 `19cea8720554e8e4c0187bfa2b65e216154ed683c553bf2139cceaedf940c761`
- DOC-01/systems/06_TECHNICAL_FOUNDATION.md: SHA-256 `d1b6b6beb588569b6648e9029aef53059314da1f541ae78cc5229466890b1cf0`
- DOC-01/systems/07_PRODUCTION_FOUNDATION.md: SHA-256 `8f323c4b0ce8d0874928ab6aa251cbfa0b3c95794394255f3da700386b757a87`
- DOC-01/systems/08_COMBINED_SYSTEM_ARCHITECTURE.md: SHA-256 `606928c96dbdfd61ef762508208784559aa934aa4200230d57aec63a1ad5f9dc`
- expected_product/D04_R1_INTELLIGENCE_ARCHITECTURE.md: SHA-256 `5c9e8fd9c65a100c519c6665c4ea7afe48b8a956d5c378c005a693123466daa1`

## Inherited source appendix — 05_CUSTOMER_OUTCOMES.md

# D03-R1.5 — Complete Customer Outcomes Functional Architecture

Status: Founder approved for expected-product definition. No implementation authorization.

Preserves D02-R1, D04-R1, D03-R1.1–R1.4 and all approved UI/UX, placement, navigation and interactions. The four system boundaries are established; detailed subsystem identifiers, contracts, lifecycle dimensions and acceptance criteria are approved functional elaborations, not a verified reproduction of the original D03 registry. Physical schemas and APIs remain D06 work; exact operational targets remain D08 work. Numerical examples are illustrative, not approved production scoring formulas.

## 1. Customer improvement cycle

Understand (M2/M3) → decide (M4/M5) → select (S16) → execute (S17) → evaluate (S18/S19) → learn (M2/M5). This is conditional, not a mandatory sequence or tab journey. Recommendation means a potential solution; selection means customer choice; execution means actual action; outcome means evidence of what happened; improvement means evidence toward a defined goal. Saving a haircut is not selecting it; selecting it is not receiving it; receiving it is not satisfaction.

## 2. S16 — Looks Management

### 01. Identity and purpose
Maintain appearance inspiration, selected solutions, tried looks and lifecycle information across Discover, Stylist, Outfit Builder, Today's Look, Wardrobe and My Looks. Supported appearance types include hair, beard, clothing combinations and complete outfits.
### 02. Customer problem and contribution
Preserve useful inspiration, reasons for selection and actual trial history so customers can revisit and act on decisions without confusing inspiration with ownership.
### 03. Responsibilities and boundaries
Own customer look records, saved associations, selection, tried representation, lifecycle, relationships, retrieval and consistency. S05 owns wardrobe, S06 knowledge, S07 external visuals, M4 decisions, S17 actions, S19 outcome evidence and S18 progress. Never fabricate execution evidence.
### 04. Inventory
Eight responsibilities S16.01–08, defined below.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S16.01 Look representation | Authorized reference, solution, visual or validated decision | Establish stable identity, type, sources and components | Structured look | Distinguish inspiration, generated solution and actual appearance; e.g. navy shirt, beige chinos, brown loafers. |
| S16.02 Saved inspiration | Explicit save/unsave, eligible reference | Validate authorization and eligibility; maintain association | Confirmed saved state | Save does not establish ownership, selection or execution; e.g. save Discover hairstyle. |
| S16.03 Selected look | Explicit choice, eligible look, intention | Maintain selection and decision relationship | Selected look | Never auto-select a recommendation; e.g. choose one of three haircuts. |
| S16.04 Tried look | Explicit trial or qualifying S17/S19 evidence | Associate trial and provenance | Tried representation | View/save/select is not trial; e.g. reported outfit wear. |
| S16.05 Status and lifecycle | Actions, references, events, evidence | Maintain valid states and current/history distinction | Coherent lifecycle | Preserve historical wear even if component removed. |
| S16.06 Relationships | Look, wardrobe, visual, concept, decision, action IDs | Validate relationships and account isolation | Traceable links | No external-to-owned conversion without authorized acquisition; e.g. link three owned items and inspiration. |
| S16.07 Retrieval and history | Authorized customer, scope, category/status | Retrieve relevant records and availability | Collection/detail | Historical records do not imply current usability. |
| S16.08 Consistency | Resource changes, rights withdrawal, corrections, lifecycle | Identify affected links and refresh eligibility | Consistency/revalidation | No silent historical rewrite or component substitution. |
### 06. Inputs
S01 identity; S04 intention; S05 owned items; S06 concepts; S07 visuals; S08 discovery context; M4 decision/explanation; M5 quality; explicit customer actions; S17/S19 trial evidence. Not all are required for each operation.
### 07. Processing and rules
Illustrative lifecycle: possibility → saved → selected → action preparation → tried → outcome → history/ongoing use. Stages can be skipped. Independent logical dimensions: saved/not saved; selected/not selected/superseded; trial absent/tried; feasibility feasible/conditional/unavailable/unknown; outcome absent/available; lifecycle active/historical/removed. Not a single mandatory status field or physical schema.
### 08. Outputs
Look records, associations, selection, trial, components, history and feasibility. Example L001/U001 complete outfit, validated Outfit Builder decision D001, W001/W014/W022, saved and selected, one confirmed wear, feasibility requires revalidation, outcome O001.
### 09. Ownership and lifecycle
Unsave, deselect, remove and delete are distinct. Removing a saved association does not automatically erase independent execution history. S16 owns representation, not underlying resources or outcomes. D06 defines retention/deletion.
### 10. Internal coordination
.01+.06 identity and links; .02–03 inspiration and selection; .04–05 trial/lifecycle; .07 retrieval; .08 consistency.
### 11. Dependencies
S01/S23 authorization; S04–08 domain references; M4/M5 decisions; S13/S14 assistance; S17/S19 evidence; S20–22 persistence/runtime.
### 12. Shared intelligence
Basic save/retrieval needs no AI. Suitability and recreation use applicable M2–M5 and S05. Revalidation uses M2/M4/M5 and M3 as needed. M2 may interpret repeated selections as evidence, not confirmed permanent preferences.
### 13. New and returning customers
New: approved empty state; first save/selection independently recorded; trial only with evidence. Returning: retrieve relevant history, refresh feasibility after resource change, preserve history after preference change, apply approved removal semantics.
### 14. Failure and recovery
Failed save: no false confirmation; duplicate: prevent duplicate association; missing visual: permitted metadata/unavailable state; rights withdrawn: stop unauthorized display; item removed: revalidate; invalid links: reject/repair; missing trial: no tried state; unauthorized: block; incomplete history: preserve uncertainty.
### 15. Acceptance
Distinguish inspiration/recommendation/selection/trial; authorized relationships; no false ownership; accurate history and provenance; resource-change handling; duplicate prevention; frozen My Looks UX.
### 16. Extensibility
Additional approved appearance types and richer retrieval without duplicate wardrobe/catalogue/decision engine. No public sharing, social feeds, shopping or new sections authorized.

## 3. S17 — Action & Maintenance
### 01. Identity and purpose
Turn decisions into practical actions and ongoing appearance maintenance.
### 02. Customer problem and contribution
Bridge professional terminology, garment preparation, styling and maintenance gaps so recommendations become actionable.
### 03. Responsibilities and boundaries
Own action plans, barber/grooming guidance representation, outfit preparation, maintenance, completion and lifecycle. Do not own original decisions, professional execution, medical diagnosis, wardrobe, knowledge, satisfaction or progress. No guarantee of professional results.
### 04. Inventory
Seven responsibilities S17.01–07.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S17.01 Action plan | Objective, eligible decision, requirements, knowledge | Establish steps, prerequisites, dependencies, completion conditions | Action plan | No infeasible action presented as ready; haircut plan. |
| S17.02 Hairstyle/barber guidance | Selected hair, verified reference, appearance, eligible professional knowledge | Translate characteristics into grounded communication and preparation | Barber guidance | No invented precise measurements or guarantees; textured top and shorter sides. |
| S17.03 Beard/grooming guidance | Objective, appearance, eligible knowledge | Determine supported steps and limitations | Practical guidance | No unsupported treatment or unsafe procedures; short beard care. |
| S17.04 Outfit execution | Selected outfit, owned resources, occasion | Verify feasibility and preparation | Execution information | Generated is not worn; prepare tomorrow's garments. |
| S17.05 Maintenance | Current/selected appearance, knowledge, preferences, constraints | Determine activities and conditional timing | Maintenance guidance/approved plan | No universal invented schedule or unapproved notifications; hair growth affects upkeep. |
| S17.06 Completion | Explicit confirmation or qualifying evidence | Validate action, record full/partial completion, communicate to S19 | Completion state | Completion is not satisfaction; haircut differs from reference. |
| S17.07 Lifecycle | Action state, changed intention/resources/decision, completion | Maintain transitions, cancellation, supersession, interruption, history | Current/historical action | Never auto-complete cancelled/expired actions; replace plan after shirt unavailable. |
### 06. Inputs
S04 objective; S16 selection; S03/M2 appearance; S05 resources; S06/M3 practical knowledge; S07 visual; M4/M5 validated decision; S13 workflow; customer confirmation; S19 evidence. Action readiness is separate from recommendation readiness.
### 07. Processing and rules
Eligible decision → practical requirements → ready guidance or resolve prerequisites/communicate limitation → real-world action → completion/outcome → maintenance. Logical states: proposed, planned, ready, in progress, partially completed, completed, blocked, cancelled, superseded, expired. Completion requires evidence; states are internal, not new UI controls. Exact transitions deferred D06.
### 08. Outputs
Plans, instructions, maintenance guidance, readiness limitations, completion records and execution references. Textured crop example: selected reference, grounded textured top/shorter sides, validated suitability, discuss adaptation to actual hair and growth, reviewed maintenance; exact lengths and achievable result require professional assessment.
### 09. Ownership and lifecycle
S17 owns plans/state; S16 selection; S05 resources; S19 outcome evidence; S18 progress. Distinct recurring maintenance occurrences should not overwrite a single completion.
### 10. Internal coordination
.01 establish plan; .02–04 domain guidance; .05 maintenance; .06 completion; .07 continuity.
### 11. Dependencies
S03–07, M2–5, S13/S14, S16, S19, S18. Real-world professionals external; no booking/payments/provider marketplace.
### 12. Shared intelligence
Retrieve valid plan without unnecessary AI; M3 and applicable M2/M4/M5 generate guidance; M2/M4/M5 assess feasibility; applicable M2–5 adapt maintenance; explicit completion is domain operation; M2/M5 learn via S19. Preserve knowledge eligibility gates.
### 13. New and returning customers
New general guidance; selected hair enables preparation; incomplete information conditional/clarify; returning restore eligible unfinished actions; confirmation records completion; dissatisfaction separate; changed objective revalidate/supersede; ongoing maintenance retrieve applicable guidance.
### 14. Failure and recovery
Missing knowledge no invention; unavailable look resolve/re-evaluate; removed item revalidate; duplicate completion prevent; partial preserve; professional result differs capture actual; uncertain maintenance disclose; failed persistence no confirmation; expired no silent reactivation.
### 15. Acceptance
Grounded feasible guidance, selected-look relationships, maintenance, planned/actual distinction, accurate completion, no false success, prerequisite changes and qualifying S19 evidence.
### 16. Extensibility
Reusable action types and maintenance knowledge; no autonomous bookings, purchases, treatment, new reminders or marketplaces.

## 4. S18 — Style Progress
### 01. Identity and purpose
Represent meaningful development from defined goals, actual activities and qualifying outcomes; authoritative progress for Home and Me.
### 02. Customer problem and contribution
Help customers understand decision development, actual improvement and maintenance rather than reward app usage.
### 03. Responsibilities and boundaries
Own improvement goals, definitions, habit progress, journey, calculation and consistency. Not identity, recommendations, raw resources, action completion, feedback or attractiveness judgment. No arbitrary score of attractiveness or worth.
### 04. Inventory
Six responsibilities S18.01–06.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S18.01 Goals | Explicit objectives, profile, approved definitions | Establish goals, criteria, lifecycle | Customer goal | No invented goals or permanent goal from temporary occasion; everyday workwear. |
| S18.02 Habits/activities | Qualifying activities, completion, definitions | Identify eligible distinct occurrences and relevance | Habit/activity representation | App openings not automatically appearance habits; confirmed outfit preparation. |
| S18.03 Overview | Goals, calculated progress, activities, outcomes | Compose accurate approved summaries | Authoritative summary | Unknown not zero/failure. |
| S18.04 Journey | Chronological activities, decisions, milestones, corrections, outcomes | Maintain coherent development | Traceable journey | Historical decision not actual improvement; explore/select/haircut/report. |
| S18.05 Calculation | Approved definition, eligible evidence, criteria, period | Versioned explainable bounded calculation | Measure, basis, availability | No arbitrary weights or duplicates; three of five milestones. |
| S18.06 Synchronization | New/corrected evidence, goal changes, versions, consumer requests | Recalculate affected measures, invalidate stale summaries | Consistent progress | Home/Me must not calculate conflicting progress; withdrawn completion. |
### 06. Inputs
S18 goals with S02/S04 context; S16/M4 decisions; S17 completion; S19 outcomes; S05 relevant activities; owner corrections; approved definitions and measurement period.
### 07. Processing and rules
Logical dimensions: understanding, decision development, practical execution, maintenance consistency, outcome improvement. No universal score or new UI sections. App open establishes usage; view exposure; save possible interest; selection decision; haircut reported execution; satisfaction subjective outcome; maintenance qualifying only when evidenced; correction revised evidence. Activity may qualify for a specific goal without proving general improvement.

Illustrative workwear goal: establish objective; identify suitable owned resources; select feasible outfit; confirm wear; review outcome. First three complete = 3/5 × 100 = 60%. Equal weights illustrative only. Each measure requires definition, eligible evidence, denominator/target, period, version and correction behavior. Missing valid denominator/evidence means unavailable or limited.
### 08. Outputs
Goals, activities, habits, measures, milestones and summaries. Example: workwear 3/5 = 60%; weekly preparation 3/4 = 75%; haircut action 1/1 = 100%; haircut satisfaction not reported. Independent measures, not UI redesign.
### 09. Ownership and lifecycle
S18 owns definitions, goal relationships and derived progress. S17/S19 own evidence. Recalculate instead of changing evidence to fit previous result. Completion, cancellation, revision and expiry distinct.
### 10. Internal coordination
.01 goals; .02 activities; .04 chronology; .05 calculation; .03 summaries; .06 synchronization.
### 11. Dependencies
S02/S04 objectives, S05/S16 relationships, S17/S19 evidence, S15/Me consumers, M2/M5 intelligence, S20–24 infrastructure.
### 12. Shared intelligence
M2 uses relevant goals/evidence; M5 evaluates product contribution; M3/M4 support subsequent decisions. Approved explainable rules calculate progress, not invented LLM scores.
### 13. New and returning customers
No goals: initial/unavailable; first goal criteria; first action qualifying contribution; returning authoritative progress; changed goal revise/supersede; correction recalculate; absence not deterioration; completion preserve achievement/history.
### 14. Failure and recovery
Missing evidence unknown/limited; duplicate prevent; invalid denominator no percentage; changed definition versioned recalculation; withdrawn evidence recalculate; stale Home refresh; retrieval failure no invented zero; conflicts resolve/preserve uncertainty; unauthorized block.
### 15. Acceptance
Supported explainable measures, activity vs improvement, deduplication, corrections, Home/Me consistency, no unsupported appearance scoring.
### 16. Extensibility
Additional approved goals/habits/measures without redesign. No leaderboards, social comparison, attractiveness rankings or arbitrary gamification/scoring.

## 5. S19 — Feedback & Outcomes
### 01. Identity and purpose
Authoritative customer feedback and outcome evidence for understanding actual responses, actions and objective satisfaction.
### 02. Customer problem and contribution
Avoid repeated unsuitable recommendations and false assumptions that generation means success.
### 03. Responsibilities and boundaries
Own feedback, decision responses, execution outcomes, satisfaction, classification, history and evidence delivery. S02 owns persistent preferences; S03 appearance; M2 derived understanding; M4 algorithms; S06 knowledge publication; S18 progress. No autonomous training or unrestricted profiling.
### 04. Inventory
Seven responsibilities S19.01–07.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S19.01 Acquisition | Explicit feedback, authorized interaction, context | Capture event, subject, source, time, authorization | Traceable evidence | No fabricated/unrelated collection; outfit too formal. |
| S19.02 Decision feedback | Decision ID, response, task context | Associate acceptance/rejection/selection/correction | Decision-specific record | One rejected outfit not rejection of every component; comfort concern. |
| S19.03 Execution outcome | Action, reported execution, result, authorized evidence | Distinguish attempted/partial/completed/unsuccessful | Real-world outcome evidence | Self-report distinct from independent verification; haircut differs. |
| S19.04 Satisfaction | Explicit response, subject, explanation | Preserve subjective response and context | Satisfaction evidence | No inference from clicks/save/completion/silence; looks good but uncomfortable. |
| S19.05 Classification | Raw evidence, source, subject, rules | Classify type, polarity, scope, reliability, explicitness, learning relevance | Structured classification | Preserve uncertainty; too formal for party is situational. |
| S19.06 History | Feedback, outcomes, corrections, lifecycle, retrieval | Maintain history, correction links, validity | Authorized history | No silent rewrite or excessive retention; corrected satisfaction report. |
| S19.07 Intelligence integration | Eligible evidence, context, trace, learning requirements | Deliver to M2/M5 and authorized consumers | Learning input/quality issue | No direct publication, policy change or constraint override; repeated comfort feedback. |
### 06. Inputs
Authorized customer, unique event identity, subject, decision/action references, actual response, source/provenance, context, timing/version, consent/permitted use.
### 07. Processing and rules
| Evidence class | Example | Permitted interpretation |
|---|---|---|
| Exposure | View hairstyle | Encountered |
| Exploration | Open classic outfits | Possible interest |
| Save | Save textured crop | Possible preference signal |
| Selection | Choose hairstyle | Explicit decision |
| Rejection | Reject outfit | Negative response to that decision |
| Correction | Confirm hair type | Route to S03 |
| Execution | Report wear | Customer-reported action |
| Satisfaction | Comfortable outfit | Subjective contextual outcome |
| Maintenance | Confirm care activity | Relevant habit evidence |
| Goal outcome | Achieve defined objective | Potential progress contribution |
Scope: decision, occasion, item/style, category, persistent preference or product quality. Broader inference requires evidence. No new tracking or feedback UI authorized.

Interpretation scenarios: three classic saves → possible interest, not classic-only; too formal tonight → re-evaluate current formality, not permanent dislike; generally prefer loose comfortable clothing → authorized S02 update, not hard exclusion; wore yesterday → associate execution, not satisfaction; haircut looks good/easy care → contextual positive outcome, not universal suitability; hair wavy not straight → S03 correction, M2 refresh and revalidation, not stale truth.
### 08. Outputs
Feedback, classified evidence, execution, satisfaction, correction relationships, learning inputs and quality signals. Example O001/U001/D001/L001/A001: workplace outfit worn (self-report), positive appearance, negative comfort, no established general preference, active subject to correction. Preserve mixed outcomes separately.
### 09. Ownership and lifecycle
S19 owns evidence; S02/S03 confirmed information; M2 derived understanding. Acquire → validate → classify → persist → authorized retrieve/use → correct/expire/delete. Corrections invalidate affected conclusions.
### 10. Internal coordination
.01 acquisition; .02–04 meaning; .05 scope/reliability; .06 history; .07 learning inputs.
### 11. Dependencies
S01/S23 authorization; S02–04 context; M4/M5 trace; S16/S17 references; S18 consumption; S20–24 infrastructure/privacy.
### 12. Shared intelligence
S19 → M2 customer learning and M5 quality learning. M5 → controlled M4 improvements and reviewed S06/M3 knowledge improvements. Preserve all three D04-R1 cycles. No autonomous training/publication; review, evaluation and authorization required.
### 13. New and returning customers
No history no invented preference; first save weak signal; explicit preference route to owner; repeated consistent evidence assess contextual strength; conflicts preserve uncertainty; long absence assess freshness; correction update derived understanding; withdrawal apply privacy/deletion.
### 14. Failure and recovery
Failed submission no confirmation; duplicate prevent; missing decision resolve/limit attribution; ambiguity clarify/preserve; conflicts retain context; incorrect inference reverse; learning outage preserve eligible evidence for authorized processing; unauthorized block; unsupported knowledge review only.
### 15. Acceptance
Accurate authorized evidence, behavior vs explicit distinction, context/provenance, execution vs satisfaction, corrections, deduplication, appropriate learning and no unauthorized autonomous change.
### 16. Extensibility
Additional approved evidence and interpretation without duplicate customer model. No surveillance, hidden sensitive profiling, autonomous production training or automatic publication.

## 6. Combined functional sublayers
| ID | Layer | Participants and responsibility |
|---|---|---|
| CO01 | Appearance representation | S16 + S05–07: identity and references |
| CO02 | Inspiration retention | S16 + S08: exploration retention |
| CO03 | Decision continuity | S16 + M4/M5 + S04: selected solutions |
| CO04 | Action readiness | S17 + M2–5: practical feasibility |
| CO05 | Execution guidance | S17 + S06/M3 + S14: grounded assistance |
| CO06 | Action completion | S17 + S19: qualifying evidence |
| CO07 | Maintenance continuity | S17 + S16 + S19: ongoing care |
| CO08 | Outcome understanding | S19 + M2/M5: actual results |
| CO09 | Goal development | S18 + S02/S04: meaningful objectives |
| CO10 | Progress calculation | S18 + S17/S19: evidence-based measures |
| CO11 | Customer continuity | S13–19 + S20–22: cross-feature state |
| CO12 | Controlled improvement | S19 + M2–5 + S06: governed learning |

Architecture families: S01–04 customer foundation; S05–08 appearance; S09–12 intelligence; S13–15 execution; S16–19 outcomes; S20–24 technical and production foundation. Communication conditional and direct where authorized, not a mandatory pipeline.

## 7. Combined scenarios
### A. Hairstyle transformation
Professional, easy-maintenance hairstyle objective. S07/S08 retrieve eligible inspiration; S16 saves without suitability assumption; S13/S14 and M2–5 evaluate using relevant appearance and eligible knowledge; S16 records explicit selection; S17 prepares grounded barber guidance; customer receives haircut externally; S17/S19 capture self-reported completion and result; S19 captures appearance and maintenance satisfaction separately; S18 calculates qualifying goal contribution; M2/M5 interpret evidence without automatic preference/knowledge rewrite.
### B. Owned outfit lifecycle
Navy shirt, beige chinos, brown loafers: M4 generates using current owned resources; M5 validates; S16 saves and explicitly selects; S17 checks feasibility and prepares; customer wears; S17/S19 record wear; S19 satisfaction; S18 qualifying progress; M2/M5 learn. If shirt removed, S05 updates availability, S16 preserves historical look and revalidates current feasibility, S17 revalidates unfinished preparation, S15 refreshes affected Today, M4 evaluates alternatives when requested. Prior wear remains historical evidence.
### C. Dissatisfaction after execution
| Reason | S19 classification | M2 interpretation | M5 assessment |
|---|---|---|---|
| Uncomfortable | Contextual comfort dissatisfaction | Relevant comfort preferences without overgeneralization | Were comfort requirements considered? |
| Too formal | Occasion suitability issue | Applicable occasion requirements | Context and formality reasoning |
| Shirt fit poor | Reported fit issue | Coordinate owner correction | Attribute reliability and fit assumptions |
| Disliked style | Negative overall decision response | Possible preference, clarify ambiguity | Relevance and explanation grounding |
S18 preserves actual execution and counts it only toward qualifying execution goals, not automatic successful appearance outcome.

## 8. Learning and improvement
Initial customer has little evidence; exploration provides possible interests; explicit preferences provide confirmed information; selection/trial adds decision/execution evidence; outcomes can establish more relevant understanding. D04-R1 six understanding states remain governing; understanding can decrease after correction/staleness. No universal maturity score. Explicit preferences S02, appearance correction S03, current task S04, behavioral inference M2, historical selection decision evidence, execution practical evidence, satisfaction contextual outcome, product deficiencies M5. Mandatory constraints/current requirements override inferred historical preferences. Update only affected dependencies; correcting one shirt fit must not trigger unrelated hairstyle/knowledge/progress recomputation.

## 9. Customer lifecycle
| Stage | S16 | S17 | S18 | S19 |
|---|---|---|---|---|
| First opening | Initial | No invented plans | No invented progress | No invented history |
| Exploration | Save | General guidance | Goal support | Authorized interest |
| Decision | Selection | Preparation | Qualifying milestone | Decision response |
| Execution | Tried | Completion | Qualifying action | Actual outcome |
| Returning | History | Restore eligible actions | Current progress | Relevant evidence |
| Maintenance | Current looks | Guidance | Habit contribution | Maintenance outcomes |
| Correction | Update links | Revalidate | Recalculate | Correct evidence |
| Changed objective | Preserve history | Supersede | Revise goal | Contextual history |

## 10. Authority and continuity
S01 identity; S02 persistent preferences; S03 appearance; S04 intention; S05 owned garment; S06 knowledge; S07 external visual; S08 discovery context; M2 derived understanding; M3 applicable fashion intelligence; M4 decision/trace; M5 quality finding; S13 workflow; S14 conversation; S15 Home coordination; S16 saved/selected look; S17 plan/completion; S18 goal/progress; S19 feedback/outcome. S20 infrastructure not competing owner.

Discover retains inspiration; Stylist evaluates and supports selection; My Looks maintains looks/actions/history; Me represents customer/progress; Home coordinates daily assistance. Same authoritative S18 progress for Home and Me; same relevant selection for Stylist and My Looks. No new navigation.

Changes: unsave updates association; changed selection updates unfinished action; removed garment revalidates current looks/actions; corrected completion updates evidence/progress; withdrawn feedback applies privacy/correction/deletion and derived updates; changed goal recalculates/supersedes; knowledge change revalidates affected active guidance; rights withdrawal prevents unauthorized display while preserving permitted history.

## 11. Communication contracts
| ID | Producer → consumer | Information |
|---|---|---|
| CO-C01 | S08 → S16 | Authorized inspiration save |
| CO-C02 | M4/M5 → S16 | Validated decision reference |
| CO-C03 | Customer → S16 | Explicit selection |
| CO-C04 | S05 → S16 | Resource availability change |
| CO-C05 | S07 → S16 | Visual eligibility/availability |
| CO-C06 | S16 → S17 | Selected look/action context |
| CO-C07 | S04 → S17 | Objective/constraints |
| CO-C08 | M2 → S17 | Customer context/readiness |
| CO-C09 | M3 → S17 | Practical knowledge |
| CO-C10 | M4/M5 → S17 | Validated decision/limitations |
| CO-C11 | S17 → S19 | Execution/completion evidence |
| CO-C12 | S19 → S16 | Trial evidence |
| CO-C13 | S17 → S18 | Qualifying action contribution |
| CO-C14 | S19 → S18 | Outcome evidence |
| CO-C15 | S18 → S15 | Home progress |
| CO-C16 | S18 → Me | Progress representation |
| CO-C17 | S19 → M2 | Eligible learning evidence |
| CO-C18 | S19 → M5 | Outcome/quality evidence |
| CO-C19 | M5 → M4 improvement | Controlled quality findings |
| CO-C20 | M5 → S06/M3 review | Knowledge deficiencies |
| CO-C21 | S19 → S02/S03 | Authorized correction/confirmation |
| CO-C22 | Domain owners → S16–19 | Source changes/invalidation |
| CO-C23 | S13/S22 → S16–19 | Execution/restoration context |
| CO-C24 | S01/S23 → S16–19 | Authorization/privacy/account lifecycle |
All preserve authority, authorization, context, evidence identity, versions and operation status. Physical APIs/events/schemas/transactions deferred D06.

## 12. External providers
Language models compose grounded guidance, never invent instructions/outcomes; vision provides supported observations with uncertainty/consent/validation; visual providers require rights/availability; professional knowledge requires review/eligibility; storage requires isolation/retention/deletion; real-world professionals execute externally without unsupported verification or guarantees. S21 governs access. Draft retrieval does not establish rankability, customer-facing eligibility or recommendation permission. No new provider selection/integration.

## 13. Failure and recovery
Save failure accurate unsaved/uncertain status; missing look no fabricated replacement; removed component revalidate; missing prerequisite readiness limitation; missing knowledge no invention; partial execution preserve; duplicate completion prevent; network-lost feedback recover/check operation before safe retry; uncertain attribution preserve; unavailable progress no invented measure; correction recalculate; learning failure no false success; account switch isolate; privacy change stop unauthorized use; provider outage preserve independent operations. Progress failure must not block valid save; AI outage must not block independent history.

Correction scenarios: withdrawn completion → S17/S19 correct evidence, S16 trial and S18 progress update, M2/M5 reverse unsupported conclusions. Inferred preference correction → S02/M2 authoritative update and relevant re-evaluation. Removed garment → S05/S16/S17 and S15/M4/M5 as applicable; preserve valid wear history. Changed goal → S18/S04 and M2/S15 revise/supersede and preserve valid activities.

## 14. Efficiency and accuracy
Relevant look retrieval without full history; authoritative references instead of uncontrolled copies; reuse valid actions; deduplicate evidence; recalculate affected measures; update relevant learning; avoid AI for basic operations; refresh affected consumers only. Example: five distinct qualifying wear events plus three duplicate deliveries, target ten. Incorrect 8/10=80%; correct 5/10=50%. For count-based goal illustrative bounded percentage = min(100, distinct qualifying count/positive target × 100). Legitimate repeated wears are distinct; only duplicate delivery excluded. D08 exact latency/storage/throughput targets.

## 15. Preliminary feature integration
| Capability | S16 | S17 | S18 | S19 |
|---|---|---|---|---|
| Discover saves | Primary | — | Conditional | Interest |
| Find My Hairstyle | Selection | Guidance | Conditional | Feedback |
| Barber instructions | Reference | Primary | Conditional | Outcome |
| Beard guidance | Conditional | Primary | Conditional | Feedback |
| Outfit Builder | Retention | Preparation | Conditional | Decision feedback |
| Scan My Outfit | Conditional | Improvement guidance | Conditional | Evaluation feedback |
| Today's Look | Relationship | Execution | Summary | Wear evidence |
| Wardrobe | Resource links | Feasibility | Conditional | Relevant evidence |
| My Looks | Primary | Actions | Conditional | Outcomes |
| Action Plans | Selection | Primary | Qualifying progress | Execution |
| Maintenance | Relevant look | Primary | Habit | Outcomes |
| Style Progress | History | Action evidence | Primary | Outcome evidence |
| Me preferences | Signals | — | Goal context | Learning evidence |
D05 defines exact requirements and paths.

## 16. Quality and acceptance
S16 identity/relationships/lifecycle/retrieval/feasibility; S17 guidance/readiness/completion/maintenance; S18 eligibility/calculation/goals/synchronization; S19 integrity/classification/context/provenance/correction; combined continuity/usefulness/outcome/learning. Five evaluation levels: component, system, combined, feature, lifecycle.

| ID | Scenario | Expected result |
|---|---|---|
| CO-T01 | Save external hair | No false ownership/suitability |
| CO-T02 | Generate without selection | Not selected |
| CO-T03 | Explicit selection | Correct relationship |
| CO-T04 | Save without trial | No fabricated trial |
| CO-T05 | Confirm wear | Qualifying execution evidence |
| CO-T06 | Remove garment | Revalidate current feasibility |
| CO-T07 | Historical outfit unavailable | Preserve valid wear history |
| CO-T08 | Insufficient barber knowledge | Grounded limitation |
| CO-T09 | Missing prerequisite | Blocked/conditional |
| CO-T10 | Partial action | Preserve partial |
| CO-T11 | Complete but dislike | Distinguish completion/dissatisfaction |
| CO-T12 | Duplicate completion | No duplicate effects |
| CO-T13 | No progress evidence | No invented progress |
| CO-T14 | Valid milestones | Accurate calculation |
| CO-T15 | Correct evidence | Recalculate affected measures |
| CO-T16 | Home and Me | Same authoritative progress |
| CO-T17 | Repeated classic saves | Contextual interest only |
| CO-T18 | Too formal for party | Situational interpretation |
| CO-T19 | Correct preference | Authoritative path |
| CO-T20 | Correct appearance | S03/M2 update/revalidate |
| CO-T21 | Mixed satisfaction | Separate dimensions |
| CO-T22 | Learning unavailable | No fabricated success |
| CO-T23 | Rights withdrawn | Prevent unauthorized display |
| CO-T24 | Account switch | Isolate information |
| CO-T25 | Change goal | Lifecycle/recalculation |
| CO-T26 | Feedback persistence fails | No false confirmation |
| CO-T27 | Recurring decision issue | Controlled improvement |
| CO-T28 | Unsupported knowledge feedback | Review, no automatic publication |
Expected scenarios only; no tests executed.

## 17. Architectural safeguards
| ID | Rule |
|---|---|
| CO-R01 | Stable traceable look identity |
| CO-R02 | Inspiration distinct from ownership |
| CO-R03 | Recommendation distinct from selection |
| CO-R04 | Selection distinct from execution |
| CO-R05 | Execution distinct from satisfaction |
| CO-R06 | Satisfaction not automatic general improvement |
| CO-R07 | Authorized valid saved references |
| CO-R08 | Authoritative current resource feasibility |
| CO-R09 | No silent rewrite of valid history |
| CO-R10 | Preserve actual objective in plans |
| CO-R11 | Eligible grounded practical knowledge |
| CO-R12 | Evaluate action prerequisites |
| CO-R13 | Qualifying completion evidence |
| CO-R14 | Contextual maintenance applicability |
| CO-R15 | No guaranteed professional outcome |
| CO-R16 | Approved evidence and calculation definitions |
| CO-R17 | App usage not automatic improvement |
| CO-R18 | No duplicate progress inflation |
| CO-R19 | Unknown distinct from zero |
| CO-R20 | Authoritative Home/Me progress |
| CO-R21 | Propagate progress corrections |
| CO-R22 | Preserve feedback source/subject/context |
| CO-R23 | Explicit distinct from inferred |
| CO-R24 | Situational not automatic persistent preference |
| CO-R25 | Correctable reversible learning |
| CO-R26 | No bypass of publication gates |
| CO-R27 | Controlled evaluated decision improvement |
| CO-R28 | Authorized private evidence utilization |
| CO-R29 | No false success |
| CO-R30 | Isolate independent failures |
| CO-R31 | Efficiency preserves correctness/evidence/quality |
| CO-R32 | Frozen approved UI/UX |

## 18. Product contribution and status
Understand, explore, decide, execute, maintain, improve and learn from actual experience. Four systems, 28 elaborated responsibilities, 64 dimensions, 12 combined layers, 24 contracts, 32 safeguards, 28 acceptance scenarios. 19/24 systems defined (79.2%); five of eight packages approved; 157 elaborated responsibilities across R1.1–R1.5. Counts are definition coverage, not implementation or production readiness. Original D03 registry reconciliation remains unverified. No actual implementation investigation, repository change or UI change. This Markdown consolidates the approved review rather than reproducing its interactive presentation verbatim.

Next: D03-R1.6 S20 Data & Persistence, S21 Integration & Providers, S22 Application Runtime. Then R1.7 S23–24 production foundation and R1.8 combined architecture.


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

