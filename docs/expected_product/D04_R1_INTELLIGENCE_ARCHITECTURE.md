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
