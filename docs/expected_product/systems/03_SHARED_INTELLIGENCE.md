# D03-R1.3 — Complete Shared Intelligence Functional Architecture

**Status:** Founder approved, 2026-12-26. Expected product specification, not implementation evidence.

**Baseline:** D02-R1, D03 and D04-R1; frozen UI/UX. Four logical systems, 41 responsibilities, six understanding states, six execution modes, eight quality gates, twelve combined sublayers, eight original and sixteen refinement contracts, three learning cycles. Detailed functional definitions, severity classes, safeguards and acceptance criteria are approved by the current founder decision. Examples are illustrative, not production algorithms or measured results. Exact original D04-R1 wording has not been independently reconciled.

## 1. Architecture and authority

M2 understands the customer; M3 interprets applicable fashion knowledge; M4 generates, evaluates and selects solutions; M5 independently validates and supports improvement. These are logical systems, not necessarily separate services or model calls. Structured data, retrieval, deterministic constraints, rules, ranking, computer vision, grounded language generation and controlled learning cooperate. AI output cannot bypass authoritative controls.

S01–S04 own identity, explicit profile, appearance and intention; S05 owns wardrobe; S06 owns knowledge; S07 owns visual references; S08 coordinates discovery. S13–S15 orchestrate and communicate; S16–S19 own looks, actions, progress and feedback. S20–S24 support persistence, integration, runtime, security and operations. Shared intelligence is reused across all five tabs.

## 2. S09 / M2 User Intelligence

### 01–03 Purpose, customer contribution and boundaries

Transform authorized customer information into reliable task-specific understanding. Avoid repeated questions and irrelevant retrieval. M2 owns derived understanding, not authoritative customer facts or final decisions.

### 04–05 Subsystem registry and individual functionality

| ID / responsibility | Inputs | Processing | Outputs | Functional rule and example |
|---|---|---|---|---|
| M2.01 Customer information retrieval | Identity, objective, requirements | Retrieve relevant current authoritative records | Source-linked information | Retrieve wardrobe for outfit creation, not unrelated hair history; authorized scope only |
| M2.02 Attribute interpretation | Structured appearance, profile, resources | Interpret meaning, completeness and relationships | Usable attributes | Wavy hair may be relevant; uncertain observations are not confirmed facts |
| M2.03 Preference intelligence | Explicit preferences, strength, scope, behavior | Separate mandatory, ordinary, inferred and temporary preferences | Relevant preference context | Exploring streetwear does not erase explicit classic preference |
| M2.04 Behavioral intelligence | Views, saves, selections, actions, outcomes | Interpret patterns and distinguish interest from execution | Supported insights | Repeated classic saves do not establish dislike of other styles |
| M2.05 Situational intelligence | Intention, occasion, constraints, persistent context | Interpret objective and applicable context | Situational understanding | Interview requirements need not become everyday preferences |
| M2.06 Customer readiness | Requirements, attributes, resources, fallback | Classify mandatory, conditional, optional, missing and unreliable inputs | Readiness and acquisition needs | General hairstyle exploration needs less data than personal suitability |
| M2.07 Information reliability | Provenance, confidence, freshness, consistency | Assess sufficiency for task | Reliability-aware context | Clarify uncertain face estimate if consequential |
| M2.08 Conflict resolution | Conflicting facts, preferences and history | Resolve by authority, scope, recency and reliability or clarify | Resolved context or conflict | Formal requirement precedes ordinary casual preference; incompatible mandatory requirements need resolution |
| M2.09 Customer context assembly | Resolved attributes, preferences, intention, resources, readiness | Assemble coherent versioned task context | Unified customer intelligence context | Provide office occasion, owned items and relevant preferences |
| M2.10 Customer learning | Corrections, changes, decisions, outcomes | Controlled evidence-based reversible learning | Derived updates and authorized correction proposals | Confirmed comfort preference informs relevant future decisions; no silent authoritative rewrite |

### 06 Inputs

Identity, appearance, preferences, lifestyle, goals, resources, constraints, behavior, history and feedback; task requirements and source metadata. Retrieve only relevant authorized fields.

### 07 Processing

Requirements → M2.01 retrieval → M2.02–05 interpretation → M2.07–08 reliability/conflicts → M2.06 readiness → M2.09 assembly. Repeat when material information changes. M2.10 consumes later evidence. Hard constraints and current explicit requirements take precedence over ordinary persistent or inferred preferences; unresolved mandatory conflicts require clarification.

### 08 Outputs

Illustrative U001 office presentation context: classic preference, owned-only constraint, six available wardrobe items, comfortable footwear preference, exact dress code unknown, hair irrelevant, conditionally ready; clarify dress code if material. Include relevant source versions and limitations. Not a physical schema.

### 09 Ownership and lifecycle

Derived understanding and task-context assessments belong to M2. Confirmed, inferred, uncertain, missing, outdated and conflicting statuses remain distinct. Provenance, confidence, freshness and consistency are separate dimensions. Correct, invalidate and expire derived information when source facts change; protect account isolation.

### 10 Internal coordination

Retrieval, interpretation, reliability, conflict resolution and readiness feed context assembly; learning can trigger future context refresh. Do not require M4 to establish basic facts.

### 11 External dependencies

S01 identity; S02 profile; S03 appearance; S04 intention; S05 resources; S08 authorized discovery evidence; S13 requirements; S16–S19 decisions/actions/outcomes; S20–S23 authorized retrieval and protection.

### 12 Shared intelligence participation

M3 supplies knowledge-related information requirements; M4 requests relevant context; M5 identifies reliability deficiencies. Context is reused only when authorized and current.

### 13 New and returning customers

| State | Meaning | Expected behavior |
|---|---|---|
| U0 | Unknown | General value, no false personalization |
| U1 | Identified | Reuse confirmed facts, acquire necessary missing information |
| U2 | Task-ready | Proceed for this task despite incomplete overall profile |
| U3 | Partially understood | Combine relevant facts, preserve uncertainty |
| U4 | Established | Reuse reliable profile, resources and history |
| U5 | Continuously evolving | Adapt through correctable evidence-based learning |

States are conceptual, non-linear and task-dependent; understanding can decrease. General discovery is ready without personal attributes; personalized hair guidance may require reliable relevant hair information; owned-only outfit creation needs available resources and relevant occasion requirements. Empty wardrobe means not ready for owned-only generation; missing occasion may mean conditionally ready. Exact mandatory attributes belong to D05.

### 14 Failure and recovery

Missing information: assess necessity. Unreliable or outdated: clarify or limit. Conflict: resolve authority/scope. Empty wardrobe: readiness limitation. Retrieval failure: do not claim success. Correction: invalidate superseded understanding. Account switch: isolate context. Unsupported inference: reject or mark uncertain.

### 15 Acceptance

Verify authoritative retrieval, no fabricated facts, distinct reliability states, task-level readiness, efficient reuse, separation of current and persistent preferences, correction propagation, authorized traceable context and reversible learning.

### 16 Extensibility

Support approved additional attributes and deeper preference learning without separate feature customer models. No unrestricted profiling or automatic retraining requirement.

## 3. S10 / M3 Fashion Intelligence

### 01–03 Purpose, contribution and boundaries

Turn S06 knowledge into applicable fashion understanding. M3 interprets; S06 owns knowledge; M2 owns derived customer context; M4 decides; M5 validates. Fashion guidance is contextual, not universal mandatory law.

### 04–05 Subsystem registry and functionality

| ID / responsibility | Inputs | Processing | Outputs | Functional rule and example |
|---|---|---|---|---|
| M3.01 Concept interpretation | Identities, descriptions, aliases | Resolve canonical meaning/classification | Interpreted concepts | Oxford shirt is not automatically equivalent to generic casual shirt |
| M3.02 Attribute interpretation | Concept and actual-item attributes | Interpret construction, color, fit, pattern, material | Meaningful attributes | Typical material cannot override unknown or confirmed actual material |
| M3.03 Knowledge retrieval | Objective, concepts, context | Retrieve eligible relevant records and evidence | Structured knowledge set | Retrieve office formality and coordination guidance; respect versions and scope |
| M3.04 Rule applicability | Principles, conditions, context | Evaluate conditions, exceptions, conflicts | Applicable rules and limits | Loafers may suit business casual, not every formal dress code |
| M3.05 Relationship intelligence | Concepts, components, relationships | Interpret compatibility, similarity, alternatives, cross-domain links | Relevant relationships | Navy/beige coordination does not establish fit or personal suitability |
| M3.06 Context intelligence | Occasion, environment, region | Interpret contextual appropriateness | Contextual guidance | Office label alone does not establish exact dress code |
| M3.07 Fashion comparison | Alternatives | Compare meaningful characteristics and trade-offs | Structured comparison | Crop versus side part: maintenance and hair requirements, not universal superiority |
| M3.08 Knowledge grounding | Knowledge, principles, evidence | Preserve traceable supporting links | Grounded context | Generated explanation is not independent evidence |
| M3.09 Knowledge uncertainty | Missing, weak or conflicting knowledge | Identify gaps and applicability limitations | Uncertainty assessment | Lack of evidence does not prove a hairstyle unsuitable |

### 06 Inputs

Task requirements, fashion identities, classifications, attributes, principles, relationships, context, practical guidance, evidence, actual-item attributes and relevant customer context.

### 07 Processing

Requirements → retrieval → concept/attribute interpretation → rule/relationship applicability → contextual comparison → grounding and uncertainty. Preserve evidence, conditions, precedence, regional limitations and version eligibility.

### 08 Outputs

Applicable concepts, attributes, rules, relationships, evidence references, comparisons and limitations. Example navy shirt + beige chinos + brown loafers: potentially coordinated business casual; actual fit unknown; workplace requirements determine applicability; not a substitute for mandatory suit.

### 09 Ownership and lifecycle

S06 owns concepts and principles; M3 owns interpretation; S02/M2 preferences; S04 task requirements; S05 availability; M4 enforcement; M5 validation. Respect knowledge lifecycle and customer eligibility; preserve historical traceability.

### 10 Internal coordination and utilization

Five levels: existence → retrieval → interpretation → application → demonstrated contribution. Retrieval alone is not application. M3.01–09 cooperate to produce applicable evidence, not merely documents.

### 11 External dependencies

S06 knowledge, S05 actual item attributes, S07 visual links, S08 discovery, S13/S14 orchestration and communication, S20/S21 controlled retrieval/providers.

### 12 Shared intelligence

M2 supplies relevant context; M4 consumes applicable knowledge; M5 validates grounding, coverage and quality. No independent final personalized decision by M3.

### 13 New and returning behavior

No personal data: general knowledge. Occasion known: contextual knowledge. Appearance known: applicable personal considerations. Wardrobe known: resource-specific interpretation. Returning: current applicable knowledge with relevant context. Changed knowledge: use eligible versions, preserve historical evidence.

### 14 Failure and recovery

Missing knowledge: coverage limitation. Irrelevant retrieval: refine or reject. Conflicts: evaluate precedence and evidence. Unsupported concept: no invented identity. Missing attributes or regional context: preserve uncertainty. Version mismatch: resolve. Unsupported generated claim: reject authoritative use.

### 15 Acceptance

Correct concepts, applicable rules, meaningful relationships, preservation of actual-item facts, traceable grounding, communicated gaps, cross-domain coherence and demonstrable knowledge contribution.

### 16 Extensibility

Deeper relationships, regional coverage and improved retrieval without duplicate knowledge repositories.

## 4. S11 / M4 Decision Intelligence

### 01–03 Purpose, contribution and boundaries

Transform customer understanding and applicable knowledge into suitable, feasible, explainable and traceable decisions. Own decision execution/results, not customer facts or S16 saved/selected records. Support recommendation, generation, evaluation, comparison, improvement and planning.

### 04–05 Subsystem registry and functionality

| ID / responsibility | Inputs | Processing | Outputs | Functional rule and example |
|---|---|---|---|---|
| M4.01 Decision formulation | Objective, requirements, M2 context, mode | Define problem, constraints, strategy | Structured request | Owned-only outfit is not shopping advice |
| M4.02 Candidate retrieval | Requirements, knowledge, resources | Retrieve possible eligible concepts/items/looks | Initial candidates | Preserve source and ownership status |
| M4.03 Candidate generation | Resources, relationships, strategy | Construct combinations | Generated candidates | Generation is not validity; combine tops/bottoms/shoes |
| M4.04 Constraint enforcement | Candidates, mandatory requirements | Reject or revise violations | Compliant candidates | Unowned item cannot win owned-only task |
| M4.05 Compatibility evaluation | Components, M3 relationships | Evaluate relevant interactions | Compatibility assessment | Individual attractiveness does not prove combined coherence |
| M4.06 Personal suitability | Candidate, appearance, context | Evaluate relevant personal fit | Suitability and limitations | Hair feasibility depends on relevant hair characteristics |
| M4.07 Context suitability | Candidate, occasion, environment, knowledge | Evaluate established situation | Context assessment | Do not invent dress code |
| M4.08 Preference evaluation | Candidate, M2 preferences | Evaluate scope, strength, trade-offs | Preference alignment | Comfort can favor otherwise valid footwear |
| M4.09 Ranking and comparison | Valid candidates, evaluations | Compare by objective and strategy | Ranked or compared candidates | Scores are not calibrated probabilities |
| M4.10 Solution selection | Evaluated candidates, objective, quality requirements | Select or return no valid solution | Decision result | One valid result is better than forced three |
| M4.11 Decision explanation | Result, evidence, constraints, limitations | Communicate actual reasons and trade-offs | Grounded explanation | No invented rationale |
| M4.12 Decision traceability | Inputs, versions, strategy, assessments, result | Preserve necessary validation evidence | Traceable record | Link wardrobe/knowledge versions; minimize sensitive retention |

### 06 Inputs

Structured objective, M2 context, M3 knowledge, eligible resources, constraints, strategy and applicable quality requirements.

### 07 Processing

Formulate → retrieve/generate → enforce mandatory constraints → evaluate compatibility, personal/context suitability and preferences → rank/compare → select or no solution → explain/trace → applicable M5 validation. Branch, stop early or re-evaluate when needed. Strategies include retrieval, recommendation, generation, evaluation, comparison, improvement, planning and optimization (not new launch scope).

### 08 Outputs

Selected candidate references or no-solution result, objective, strategy, constraints, evaluation evidence, reasons, limitations and versions. Mandatory ownership, availability and established dress requirements cannot be offset by soft scores. Ordinary preferences and contextual coordination are distinct from hard constraints; missing fit information creates uncertainty.

### 09 Ownership and lifecycle

M4 owns decision representation; S16 owns saved and selected looks. Historical decisions remain distinguishable from current recommendations. Revalidate affected active results when authoritative information changes.

### 10 Internal coordination and worked example

Six owned items: navy shirt, white T-shirt, beige chinos, black jeans, white sneakers, brown loafers. Two tops × two bottoms × two shoes = eight candidates. Illustrative established business-casual requirement (collared shirt, chinos, loafers): one eligible, seven rejected. Smart-casual requirement (collared shirt, chinos): two eligible. Strict formal suit requirement: zero eligible. Remove loafers: four combinations remain, zero eligible under the illustrative business-casual requirement. Remove navy shirt or chinos: no eligible candidate under either specified collared-shirt/chinos scenario. These are scenario assumptions, not universal dress codes. Evaluate eligible candidates before selecting; obtain agreement before changing task.

### 11 External dependencies

S04 objective; S05 eligibility; S06/S07 knowledge and visuals through applicable interfaces; S13 orchestration; S14 communication; S16/S17 selection and execution; S19 outcomes.

### 12 Shared intelligence and ranking

M2 supplies context, M3 knowledge, M5 quality consequences. Keep suitability, evidence confidence, feasibility, constraint compliance and actual outcome distinct.

Illustrative ranking, assuming all candidates pass mandatory constraints:

| Candidate | Context | Compatibility | Preference | Practicality | Weighted score |
|---|---:|---:|---:|---:|---:|
| Navy + chinos + loafers | 94 | 93 | 80 | 85 | 89.55 |
| Navy + chinos + sneakers | 80 | 88 | 95 | 95 | 87.65 |
| Navy + jeans + loafers | 76 | 83 | 84 | 85 | 81.05 |

Weights 35/30/20/15 respectively; normalized weighted sum, undefined if all weights zero. Illustrative only; not approved production weights or calibrated confidence. Not every decision needs scoring.

### 13 New and returning behavior

No data: general/conditional assistance. Partial: clarify or limit. Task-ready: grounded personalized decision. Established: efficient reuse. Corrections: re-evaluate affected decisions. Outcome-informed: consume relevant evidence through M2/M5. Same engine for all states.

### 14 Failure and recovery

No valid candidate: explicit no-solution. Conflicting mandatory requirements: clarify or reject. Missing context: request necessary facts. Missing knowledge: approved grounded fallback or limit. Unavailable item: re-evaluate. Invalid AI: reject or bounded regeneration. Ranking failure: supported fallback or controlled failure. Quality failure: revise/clarify/reject. Interruption: restore eligible state and revalidate.

### 15 Acceptance

Actual objective solved; generation separate from validation; mandatory constraints enforced; appropriate suitability and ranking; no-solution supported; faithful explanations; traceable versions; re-evaluation after change.

### 16 Extensibility

Additional approved decision strategies, efficient search, cross-domain composition and optimization without feature-specific duplicate engines.

## 5. S12 / M5 Quality Intelligence

### 01–03 Purpose, contribution and boundaries

Validate inputs, execution, decisions, communication and outcomes. Meaningfully independent checks, not generation self-approval. Identify deficiencies and route corrections to owners; do not silently rewrite customer facts, knowledge or algorithms.

### 04–05 Subsystem registry and functionality

| ID / responsibility | Inputs | Processing | Outputs | Functional rule and example |
|---|---|---|---|---|
| M5.01 Input quality | Context, resources, requirements, reliability | Check authorization, validity, sufficiency | Input assessment | Missing hair attributes limit personalized claims |
| M5.02 Knowledge quality | Knowledge, evidence, versions, applicability | Validate grounding and coverage | Knowledge assessment | Retrieved guidance is not automatically applicable |
| M5.03 Constraint validation | Candidate/result, authoritative requirements | Independently verify ownership, availability and mandatory conditions | Compliance result | Reject removed item in owned-only outfit |
| M5.04 Recommendation validation | Result, context, knowledge, evidence | Evaluate suitability, feasibility and grounding | Recommendation quality | Check hairstyle feasibility rather than repeat recommendation |
| M5.05 Consistency validation | Current records, trace, versions | Detect contradictions and stale information | Consistency/revalidation result | Detect removed item in Today's Look |
| M5.06 Uncertainty management | Missing facts, weak/conflicting evidence | Assess significance and response limitations | Uncertainty handling | No uncalibrated confidence claims |
| M5.07 Completeness validation | Objective, required deliverables, solution | Check task coverage and necessary limitations | Completeness result | Complete outfit includes required components, not filler |
| M5.08 Outcome evaluation | Execution, satisfaction, corrections | Distinguish selection, execution, outcome | Outcome assessment | Choosing haircut differs from satisfaction after haircut |
| M5.09 Quality measurement | Reviewed scenarios, expected results, traces | Measure accuracy, defects, efficiency, outcomes | Evaluation metrics | Measure owned-only compliance using actual evidence |
| M5.10 Continuous improvement | Validated deficiencies, regressions, gaps | Classify causes, route and evaluate changes | Controlled improvement requirements | Repeated occasion errors routed to correct owner, no autonomous rewrite |

### 06 Inputs

Customer context, resources, knowledge/evidence, constraints, decision traces, explanations, versions, reviewed scenarios and outcome evidence.

### 07 Processing and gates

| Gate | Responsibility |
|---|---|
| QG01 | Input quality |
| QG02 | Knowledge grounding and applicability |
| QG03 | Mandatory constraint compliance |
| QG04 | Recommendation suitability |
| QG05 | Consistency |
| QG06 | Explanation faithfulness |
| QG07 | Completeness |
| QG08 | Uncertainty handling |

Apply task-dependent gates before, during and after execution and during improvement. Validate readiness and knowledge early; candidate validity during execution; selected result and explanation before delivery; stale changes and outcomes afterward.

### 08 Outputs

Five outcomes: pass (deliver); pass with limitations (minor uncertainty); re-evaluate (resource becomes unavailable); request information (essential input missing); reject (mandatory violation without valid alternative). Bounded recovery; required validation unavailable is not pass.

### 09 Ownership and lifecycle

M5 owns quality assessments, deficiencies, validation results and improvement evidence. Findings identify affected system, evidence, severity, decision/workflow, versions and required resolution. Authoritative facts remain with owners.

### 10 Internal coordination and severity

| Severity | Example | Consequence |
|---|---|---|
| Critical | Unauthorized data access | Block and coordinate security response |
| Blocking | Unowned item in owned-only decision | Reject/re-evaluate |
| Material | Insufficient suitability evidence | Clarify or limit |
| Minor | Optional detail unavailable | Continue if core valid |
| Improvement | Explanation clarity | Record and evaluate |

Severity depends on consequence. Input/knowledge/constraint checks feed recommendation, consistency, uncertainty and completeness assessments; outcomes feed measurement and controlled improvement.

### 11 External dependencies

S01–S05 authoritative facts; S06/S07 evidence; S13 recovery; S14 explanation; S16–S19 outcomes; S23 security; S24 monitoring and regression investigation.

### 12 Shared intelligence

Validate M2 reliability, M3 grounding and M4 decisions independently; communicate actionable consequences to orchestration and owners.

### 13 New and returning behavior

New: prevent false personalization. Partial: validate limitations. Task-ready: validate suitability and constraints. Established: detect stale/conflicting facts. Returning after changes: revalidate active decisions. Outcome-informed: assess evidence without overgeneralization.

### 14 Failure and recovery

Unavailable validation: no false pass. Mandatory violation: block/re-evaluate. Unsupported explanation: correct. Stale context: refresh. Conflicting evidence: resolve or limit. Repeated invalid generation: stop bounded retries. Regression: identify affected versions and coordinate correction. Weak outcomes: avoid unsupported learning.

### 15 Acceptance

Meaningful applicable gates; blocked mandatory violations; independent validation; uncertainty affects delivery; stale detection; faithful explanations; action/outcome distinction; traceable metrics; controlled regression-aware improvement.

### 16 Extensibility

Additional approved checks, evaluation datasets and monitoring without duplicating security or operations.

## 6. Combined intelligence execution

| ID | Sublayer | Coordination |
|---|---|---|
| CL01 | Intention/objective | Orchestration + M2 establish problem |
| CL02 | State/readiness | M2 + M5 assess sufficiency |
| CL03 | Resource/context assembly | M2 + authoritative domains |
| CL04 | Knowledge applicability | M3 + M5 |
| CL05 | Decision strategy | Orchestration + M4 |
| CL06 | Candidate/feasibility | M3 + M4 |
| CL07 | Evaluation/composition | M2 + M3 + M4 |
| CL08 | Quality/uncertainty | M5 + authoritative systems |
| CL09 | Communication | M4 + M5 + Stylist |
| CL10 | Persistence/continuity | Owning domains + data systems |
| CL11 | Outcome/learning | M2 + M5 |
| CL12 | Improvement/governance | M3 + M4 + M5 |

Logical sublayers, not new modules or rigid pipeline. Branch, skip and retry where justified; M5 participates throughout.

| Mode | Participation | Example |
|---|---|---|
| I01 General knowledge | M3 + applicable checks | Explain textured crop |
| I02 Personalized discovery | M2, M3, conditional ranking/quality | Discover For You |
| I03 Personalized recommendation | M2–M5 | Find My Hairstyle |
| I04 Combination generation | M2–M5 + resources | Owned outfit |
| I05 Evaluation/comparison | M2–M5 as applicable | Compare interview outfits |
| I06 Learning | M2, M5 + outcome evidence | Confirmed feedback |

Basic saving does not inherently require intelligence. Participation does not imply separate AI calls.

## 7. Communication contracts

| ID | Producer → consumer | Contract |
|---|---|---|
| IC01 | M2 → M4/workflows | Unified customer context |
| IC02 | M3 → M4/Discover/Stylist | Applicable fashion intelligence |
| IC03 | Orchestration → M4 | Structured decision request |
| IC04 | M4 → M5/workflows | Decision result and evidence |
| IC05 | M5 → orchestration/M4 | Quality result and consequence |
| IC06 | Feedback → M2/M5 | Outcome evidence |
| IC07 | M5 → knowledge management | Validated improvement requirements |
| IC08 | Customer domains → M2/consumers | Authoritative changes/corrections |

| ID | Refinement | Requirement |
|---|---|---|
| IC-R01 | Objective/strategy | Match approach to actual objective |
| IC-R02 | Authority | Respect authoritative owners |
| IC-R03 | Applicability/precedence | Preserve conditions, exceptions and conflicts |
| IC-R04 | Evaluation separation | Distinguish suitability, confidence, feasibility, compliance |
| IC-R05 | Orchestration | Coordinate modules and intermediate results |
| IC-R06 | Composition | Evaluate whole appearance coherence |
| IC-R07 | Independent quality | Validate beyond generation self-assessment |
| IC-R08 | Version/regression | Maintain consistency and detect affected changes |
| IC-R09 | Benchmark | Representative reviewed scenarios |
| IC-R10 | AI authority | No bypass of authoritative controls |
| IC-R11 | Cold start | No fabricated personalization |
| IC-R12 | Attribute readiness | Task-specific sufficiency |
| IC-R13 | Evolution | Learn through relevant interactions |
| IC-R14 | Reuse | Authorized cross-feature continuity |
| IC-R15 | Adaptation | Recompute affected decisions |
| IC-R16 | Correction/reversal/freshness | Invalidate stale or unsupported understanding |

D06 defines physical schemas, events, interfaces and synchronization. Illustrative DEC-001 trace: customer V03, wardrobe V07, knowledge V12; office presentation, owned-only generation, relevant rejected/eligible candidates, selected navy shirt/chinos/loafers, context/compatibility/preference evidence, applicable quality result, action and outcome unknown. Preserve sufficient evidence without unnecessary sensitive retention; customer explanation summarizes actual basis.

## 8. New-customer journey

| Stage | M2 | M3 | M4 | M5 | Outcome |
|---|---|---|---|---|---|
| First opening, no styling data | Preserve unknowns | General knowledge | No unsupported personalization | Prevent false claims | Useful general exploration |
| Find My Hairstyle intention | Identify missing attributes | Identify relevant knowledge | Choose strategy | Assess readiness | Approved acquisition or conditional guidance |
| Photos/manual attributes | Interpret reliability | Retrieve applicable principles | Evaluate candidates | Validate evidence/feasibility | Grounded recommendations |
| Select hairstyle | Appropriate preference evidence | Preserve references | Preserve decision | Selection is not execution | Authorized look/action record |
| Confirm haircut and feedback | Supported correction and derived update | No automatic knowledge rewrite | Use updated facts later | Evaluate reported outcome | Current understanding |
| Return for outfit | Reuse relevant facts; check wardrobe | Clothing knowledge | Feasible strategy | No invented ownership | Solution or readiness limitation |
| Continued use | Correctable learning | Current knowledge | Adapt to objectives/resources | Evaluate improvement | Evidence-supported relevance and efficiency |

No mandatory full-profile acquisition. More data does not automatically improve decisions.

## 9. Cross-domain composition

Interview objective → M2 shared context → hair, beard/grooming, clothing, footwear, accessories → M3 cross-domain applicability → M4 composition → M5 overall quality. Individually suitable components do not guarantee coherent whole. Not a new Interview Planner feature.

Illustrative hairstyle suitability/confidence pairs: textured crop 92/45, classic side part 85/90, tapered hairstyle 80/85. Higher suitability with weaker evidence may require clarification. These are uncalibrated hypothetical values, not measured probabilities.

## 10. Learning cycles

1. Individual: interaction/outcome → S19 evidence → M5 evidence assessment → M2 derived understanding → authoritative corrections → future decisions. Comfortable sneakers preference does not override formal requirements.
2. Decision: execution/outcome → M5 recurring validated deficiency → root cause → controlled M4 improvement → regression evaluation → approved activation/monitoring. Example: excessive preference weight relative to occasion.
3. Knowledge: deficiency → M5 evidence → S06 review/correction → M3 retrieval/applicability evaluation → approved version. Dislike of navy is not universal fashion error.

| Event | Evidence meaning |
|---|---|
| View | Exposure/possible interest |
| Save | Inspiration interest |
| Select | Decision preference/intention |
| Confirm wear | Execution |
| Report satisfaction | Reported outcome |
| Explicit correction | Authoritative update through owner |
| Reject | Context-dependent negative feedback |

Learning includes correcting facts, knowledge and decision logic; automatic model retraining is not required.

## 11. Accuracy and evaluation

| Module | Metrics |
|---|---|
| M2 | Attribute correctness, context relevance, missing detection, conflict resolution, preference interpretation, question efficiency |
| M3 | Coverage, retrieval precision/recall, applicability, relationships, grounding |
| M4 | Constraint compliance, candidate validity, personal/context suitability, ranking, consistency, explanation faithfulness |
| M5 | Defect detection, false acceptance/rejection, uncertainty, recovery, overhead |
| Combined | Relevance, confidence change, action, real outcome, time-to-solution, repeat usage |

E01 component; E02 module; E03 combined intelligence; E04 feature; E05 customer lifecycle. Component passes do not prove lifecycle quality. Representative independently reviewed scenarios: cold start, incomplete/conflicting data, returning customers, changed preferences, empty/large wardrobes, cross-domain cases, provider failures, rejected recommendations and confirmed outcomes.

Illustrative 100 reviewed scenarios: 94 compliant = 94%; 82 suitable = 82%; 12 of 15 known defective scenarios detected = 80% defect recall. Distinct metrics, not an overall accuracy score. D08 defines thresholds. No actual results claimed.

## 12. Efficiency and AI authority

Customer efficiency: avoid repeated questions. Retrieval: relevant records only. Processing: reuse valid intermediate results. Decision: justified early filtering. AI: avoid redundant calls and oversized prompts. Operations: bound latency, cost, retries and resources.

Illustrative search space: 30 tops × 20 bottoms × 10 shoes = 6,000; after justified eligibility filtering 8 × 5 × 3 = 120, 98% fewer combinations. Not measured latency/cost savings; do not eliminate valid solutions unjustifiably.

Ownership/availability: authoritative deterministic logic. Fashion concepts: structured retrieval. Hard constraints: deterministic or explicitly validated logic. Ambiguous language: supported language understanding. Photos: computer vision with uncertainty. Combinations: appropriate rules/algorithms. Explanation: grounded generation. Output: schema and semantic validation. Providers remain controlled through S21; no unrestricted authoritative updates.

## 13. Combined failure recovery

| Scenario | Coordination | Consequence |
|---|---|---|
| No customer data | M2/M5 | General or necessary acquisition |
| Conflicting facts | M2/owner | Resolve/clarify |
| Empty wardrobe | M2/M4 | Owned-only limitation |
| Missing knowledge | M3/M5 | Grounded fallback or limit |
| No candidate | M4 | No solution |
| Ownership violation | M4/M5 | Reject |
| Removed item | S05/M2/M4/M5 | Revalidate |
| Knowledge change | S06/M3/M5 | Re-evaluate affected decisions |
| Provider unavailable | S21/S13/modules | Approved fallback or controlled failure |
| Invalid generation | M4/M5 | Reject/bounded retry |
| Unsupported explanation | M4/M5/S14 | Correct before delivery |
| Rejection | S19/M2/M5 | Contextual feedback interpretation |
| Network interruption | S13/S22 | Restore eligible state, revalidate |
| Unauthorized request | S23/owners | Reject and protect |

## 14. Preliminary feature integration

| Feature | M2 | M3 | M4 | M5 |
|---|---|---|---|---|
| Today's Look | Context | Knowledge | Outfit decision | Validation |
| Outfit Builder | Resources/preferences | Compatibility | Generation/selection | Feasibility |
| Find My Hairstyle | Appearance/readiness | Hair knowledge | Suitability | Evidence |
| Beard guidance | Appearance | Grooming | Recommendation | Validation |
| Outfit evaluation | Context | Principles | Assessment | Grounding |
| Style comparison | Preferences | Comparison | Alternatives | Consistency |
| Discover general | Not inherent | Knowledge | Conditional | Applicable checks |
| Discover For You | Personalization | Relevance | Conditional ranking | Applicable checks |
| AI Stylist | Task context | Knowledge | Task-dependent | Applicable checks |
| Wardrobe management | Conditional interpretation | Classification | Not inherent | Data quality |
| Save inspiration | Not inherent | Not inherent | Not required | Basic applicable validation |
| Style Progress | Evolution | Conditional | Conditional | Outcome quality |
| Feedback/learning | Learning | Conditional improvement | Conditional improvement | Evidence |

D05 finalizes exact feature requirements and branches.

## 15. Architectural rules

| ID | Approved baseline rule |
|---|---|
| IR01 | Relevant authorized information |
| IR02 | Distinguish confirmed/inferred/uncertain |
| IR03 | Evidence and limitations |
| IR04 | Mandatory constraints |
| IR05 | Separate generation/evaluation |
| IR06 | Grounded reasons |
| IR07 | No-valid-solution support |
| IR08 | Quality consequences |
| IR09 | Task-dependent participation |
| IR10 | AI cannot bypass authority |
| IR11 | Traceability |
| IR12 | Action versus outcome |
| IR13 | Evidence-based correctable learning |
| IR14 | Version consistency |
| IR15 | Measure accuracy, efficiency, cost |
| IR16 | Frozen UI/UX |

| ID | Newly approved functional safeguard |
|---|---|
| SI-R01 | Task/attribute readiness |
| SI-R02 | Understanding can decrease |
| SI-R03 | Existence versus contribution |
| SI-R04 | Actual facts override typical attributes |
| SI-R05 | Appropriate strategy |
| SI-R06 | Hard constraints before selection |
| SI-R07 | Separate suitability/confidence/feasibility/outcome |
| SI-R08 | Whole-look coherence |
| SI-R09 | Meaningful independent validation |
| SI-R10 | Bounded recovery |
| SI-R11 | Invalidate stale understanding after corrections |
| SI-R12 | Respect ownership in learning |
| SI-R13 | Historical traceability |
| SI-R14 | Efficiency preserves quality |
| SI-R15 | Evidence-based metrics |
| SI-R16 | Definition separate from implementation evidence |

## 16. Acceptance and investigation

For each of 41 responsibilities verify existence, utilization, combined execution and effectiveness. Evidence must establish actual inputs, correct processing, outputs, authoritative ownership, failure handling and contribution to customer outcomes. Review all 16 dimensions per system, subsystem definitions, customer/appearance integration, six states, five knowledge utilization levels, decision strategies, eight gates/five outcomes, twelve combined sublayers, six modes, 24 contracts, cross-domain composition, three learning cycles, five evaluation levels, accuracy, efficiency, recovery and frozen UI/UX. System-specific acceptance criteria appear above. No implementation or production readiness claim.

## 17. Progress and downstream work

D03-R1.1 and R1.2 previously approved; R1.3 now approved. 12 of 24 systems functionally defined (50% definition coverage), 3 of 8 packages approved. Reported 103 elaborated responsibilities across packages includes proposed decompositions, not independently verified original D03 count. Next R1.4 Application Execution (S13 Workflow Orchestration, S14 AI Stylist, S15 Home Experience Coordination); then R1.5 Customer Outcomes, R1.6 Technical Foundation, R1.7 Production Foundation, R1.8 Combined Architecture. D05 feature dependencies, D06 technical contracts, D07 journeys, D08 production thresholds remain downstream. No repository changes.
