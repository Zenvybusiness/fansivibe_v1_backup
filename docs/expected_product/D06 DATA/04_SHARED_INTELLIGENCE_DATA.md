# D06-R1.4 — Complete Shared Intelligence Data Architecture

Founder approved. Logical specification only. A: inherited approved; F: approved elaboration; E: historical evidence; U: unresolved; V: source verified. Reconstructed consolidation, not certified verbatim. No implementation, physical schemas, APIs, models, weights, thresholds, vendors, infrastructure or UI/UX changes.

One shared customer model serves Home, Discover, AI Stylist, My Looks and Me. S13 coordinates task-specific execution. M2 interprets customer information, M3 interprets eligible knowledge, M4 evaluates decisions, M5 independently validates throughout applicable stages. Deterministic operations need no new AI call. DD01–DD12 supply customer and resource context; S20–S24 support execution. Preserve D01–D05 and R1.1–R1.3. Product and offer ownership RFU27/RFU28 remains unresolved.

| ID | Requirement |
| --- | --- |
| SIR01 | One logical shared customer model |
| SIR02 | Authoritative source ownership |
| SIR03 | Facts distinct from interpretations |
| SIR04 | Provenance reliability and freshness independent |
| SIR05 | Task relevant acquisition |
| SIR06 | Persistent versus situational preferences |
| SIR07 | Hard exclusions distinct from dislikes |
| SIR08 | Temporary override scope and expiry |
| SIR09 | Knowledge eligibility |
| SIR10 | Rule applicability and limitations |
| SIR11 | Retrieved versus generated candidates |
| SIR12 | Mandatory constraints before ranking |
| SIR13 | Actual resource feasibility |
| SIR14 | Unknown prices and availability preserved |
| SIR15 | Grounded explanations |
| SIR16 | Applicable quality gates |
| SIR17 | Recommendation selection execution outcome distinct |
| SIR18 | Correctable reversible learning |
| SIR19 | No autonomous publication or policy modification |
| SIR20 | Valid intelligence reuse |
| SIR21 | Material correction propagation |
| SIR22 | No stale or cross-customer usage |
| SIR23 | Preserve UI/UX |
| SIR24 | No premature implementation decisions |

## DD13 — Customer Understanding

### Logical entities (F)

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| CU01 | Shared customer model | customer scope, identity, revision |
| CU02 | Source information reference | owner, record, revision |
| CU03 | Interpreted attribute | meaning, value, source, limitations |
| CU04 | Derived customer assertion | inference, evidence, reliability, scope |
| CU05 | Preference interpretation | subject, direction, strength, origin, applicability |
| CU06 | Mandatory constraint reference | requirement, scope, validity |
| CU07 | Temporary override reference | permission, task, expiry |
| CU08 | Behavioral evidence reference | interaction, type, context, purpose |
| CU09 | Behavioral insight | interpretation, evidence, limits |
| CU10 | Situational understanding | objective, occasion, environment, constraints |
| CU11 | Resource understanding | ownership, availability, limits |
| CU12 | Reliability assessment | confirmation, provenance, freshness, consistency |
| CU13 | Information conflict | assertions, scope, status |
| CU14 | Conflict resolution | authority, interpretation, rationale |
| CU15 | Task information requirement | mandatory, conditional, optional |
| CU16 | Readiness assessment | readiness, gaps, limits |
| CU17 | Information acquisition requirement | clarification, authorized acquisition |
| CU18 | Customer context assembly | source references, interpretations, scope |
| CU19 | Context dependency manifest | versions, dependencies, invalidation |
| CU20 | Learning evidence | eligible behavior, correction, outcome |
| CU21 | Derived learning update | previous interpretation, update, evidence |
| CU22 | Learning correction or reversal | invalid evidence, affected inference, replacement |

| Dimension | Name | Assessment |
| --- | --- | --- |
| DA01 | Identity and purpose | Unified derived understanding |
| DA02 | Requirement traceability | M2.01–M2.10 and customer-dependent features |
| DA03 | Authoritative ownership | M2 derived only, source owners retain facts |
| DA04 | Producers | Authorized retrieval interpretation learning |
| DA05 | Consumers | S08 S13–S18 M3–M5 |
| DA06 | Logical entities | CU01–CU22 |
| DA07 | Attributes and semantics | Assertions preferences readiness learning |
| DA08 | Identity and references | Customer scope assertion and source identity |
| DA09 | Relationships | Model evidence context conflict learning |
| DA10 | Information scope | Persistent derived situational session historical |
| DA11 | Acquisition | Progressive authorized acquisition |
| DA12 | Provenance | Source ownership and derivation |
| DA13 | Reliability | Confirmed inferred uncertain missing outdated conflicting |
| DA14 | Freshness | Reassess material changes |
| DA15 | Validation | Authority relevance evidence scope consistency |
| DA16 | Constraints | No invented facts profiling or constraint bypass |
| DA17 | Lifecycle | Establish interpret use update invalidate retire |
| DA18 | Persistence | Justified reusable understanding and trace |
| DA19 | Retrieval | Relevant authorized subset |
| DA20 | Processing | Interpret attributes preferences behavior conflicts readiness |
| DA21 | Communication | Context limitations versions acquisition needs |
| DA22 | Context assembly | Coherent task-specific context |
| DA23 | Synchronization | Refresh affected assertions and workflows |
| DA24 | Versioning and concurrency | Obsolete context cannot override correction |
| DA25 | Duplication prevention | No duplicate evidence or feature models |
| DA26 | Corrections | Propagate corrections reverse invalid updates |
| DA27 | Security and authorization | Account isolation |
| DA28 | Privacy and permitted use | Permitted learning purposes |
| DA29 | Retention and deletion | Reconcile deleted source and derived evidence |
| DA30 | Failure recovery | Missing facts conflicts retrieval failure invalid learning |
| DA31 | Efficiency and observability | Reuse valid context avoid repeated questions |
| DA32 | Acceptance criteria | Verify authority relevance readiness learning correction isolation |

## DD14 — Fashion Intelligence

### Logical entities (F)

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| FI01 | Fashion interpretation request | task, concepts, requirements |
| FI02 | Concept interpretation | term, canonical concept, ambiguity |
| FI03 | Attribute interpretation | meaning, applicability, evidence |
| FI04 | Knowledge retrieval scope | domain, purpose, context, requirements |
| FI05 | Eligible knowledge set | records, versions, eligibility |
| FI06 | Knowledge eligibility reference | DD09 assessment, limits |
| FI07 | Principle interpretation | principle, conditions, meaning |
| FI08 | Applicability assessment | applicable, conditional, inapplicable, unresolved |
| FI09 | Rule exception | exception, basis |
| FI10 | Relationship interpretation | compatibility, similarity, components |
| FI11 | Compatibility criterion | concepts, conditions, limits |
| FI12 | Substitution criterion | alternatives, restrictions |
| FI13 | Contextual fashion interpretation | occasion, environment, principles |
| FI14 | Comparison criterion | attribute, meaning, scope |
| FI15 | Knowledge grounding reference | claim, evidence, version, purpose |
| FI16 | Knowledge conflict | contradictions |
| FI17 | Knowledge uncertainty assessment | gaps, limitations |
| FI18 | Fashion interpretation context | knowledge, criteria |
| FI19 | Interpretation dependency manifest | versions, scope, invalidation |
| FI20 | Knowledge gap or correction referral | issue, records, review |

| Dimension | Name | Assessment |
| --- | --- | --- |
| DA01 | Identity and purpose | Task-specific applicable fashion understanding |
| DA02 | Requirement traceability | M3.01–M3.09 and knowledge features |
| DA03 | Authoritative ownership | M3 interpretations S06 canonical governance |
| DA04 | Producers | Authorized retrieval interpretation |
| DA05 | Consumers | M2 M4 M5 S08 S13 S14 |
| DA06 | Logical entities | FI01–FI20 |
| DA07 | Attributes and semantics | Concepts criteria applicability grounding uncertainty |
| DA08 | Identity and references | Interpretation identity exact knowledge version |
| DA09 | Relationships | Concept principle evidence criterion context |
| DA10 | Information scope | Task-specific and reusable eligible components |
| DA11 | Acquisition | Retrieve through eligibility controls |
| DA12 | Provenance | Source claim version review authorization |
| DA13 | Reliability | Supported conditional conflicting unresolved |
| DA14 | Freshness | Reassess knowledge context eligibility changes |
| DA15 | Validation | Meaning evidence applicability permitted use |
| DA16 | Constraints | No draft bypass invented evidence universal rules |
| DA17 | Lifecycle | Request retrieve interpret validate reuse revise invalidate |
| DA18 | Persistence | Justified interpretations and grounding |
| DA19 | Retrieval | Relevant eligible interpretations |
| DA20 | Processing | Interpret concepts attributes rules relationships comparison |
| DA21 | Communication | Exchange eligibility applicability grounding limits |
| DA22 | Context assembly | Task fashion context with customer requirements |
| DA23 | Synchronization | Reconcile dependent criteria and decisions |
| DA24 | Versioning and concurrency | Prevent obsolete authorization reuse |
| DA25 | Duplication prevention | No alias duplication repeated evidence |
| DA26 | Corrections | Refer corrections S06 invalidate |
| DA27 | Security and authorization | Restrict knowledge access modification |
| DA28 | Privacy and permitted use | Source rights and purpose |
| DA29 | Retention and deletion | Retirement and permitted historical grounding |
| DA30 | Failure recovery | Missing contradictory ineligible knowledge no fabrication |
| DA31 | Efficiency and observability | Reuse valid retrieval and interpretation |
| DA32 | Acceptance criteria | Verify grounding applicability compatibility eligibility uncertainty |

## DD15 — Decision Engine

### Logical entities (F)

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| DE01 | Decision request | scope, task, purpose, operation |
| DE02 | Decision objective | desired result, success conditions |
| DE03 | Decision requirement | type, scope, authority, priority |
| DE04 | Mandatory constraint | requirement, source, applicability |
| DE05 | Soft evaluation preference | preference, relevance, importance |
| DE06 | Decision context reference | M2/M3 identities, versions |
| DE07 | Candidate retrieval requirement | scope, eligibility |
| DE08 | Candidate generation requirement | composition, resources |
| DE09 | Appearance candidate | identity, origin, state |
| DE10 | Candidate component | item, concept, reference, product |
| DE11 | Candidate source relationship | retrieved, generated, combined |
| DE12 | Constraint assessment | requirement, result, evidence, reason |
| DE13 | Compatibility assessment | relationship, criteria |
| DE14 | Personal suitability assessment | context, result |
| DE15 | Context suitability assessment | occasion, environment, practicality |
| DE16 | Preference assessment | preference, candidate |
| DE17 | Resource feasibility assessment | ownership, availability, gaps |
| DE18 | Acquisition feasibility assessment | products, offers, limits |
| DE19 | Budget assessment | costs, currency, scope, unknowns |
| DE20 | Candidate evaluation summary | assessments, limits |
| DE21 | Comparison set | candidates, criteria |
| DE22 | Ranking result | eligible order, basis |
| DE23 | Recommendation result | candidates, conditions |
| DE24 | Decision explanation | reasons, tradeoffs, limits |
| DE25 | Decision trace | sources, candidates, evaluations, selection |
| DE26 | Decision dependency manifest | context, knowledge, resources, policy revisions |
| DE27 | No-solution result | unsatisfied requirements, alternatives |
| DE28 | Decision revision | previous decision, change, reassessment |

| Dimension | Name | Assessment |
| --- | --- | --- |
| DA01 | Identity and purpose | Problems candidates evaluations recommendations |
| DA02 | Requirement traceability | M4.01–M4.12 personalized decisions |
| DA03 | Authoritative ownership | M4 recommendations S16 selection |
| DA04 | Producers | Authorized request retrieval generation evaluation |
| DA05 | Consumers | M5 S13–S17 |
| DA06 | Logical entities | DE01–DE28 |
| DA07 | Attributes and semantics | Objectives requirements candidates ranking explanation trace |
| DA08 | Identity and references | Stable decision candidate component evaluation identities |
| DA09 | Relationships | Objective context candidate assessment outcome |
| DA10 | Information scope | Situational reusable historical |
| DA11 | Acquisition | Acquire requirements retrieve authorized eligible inputs |
| DA12 | Provenance | Candidate origin sources evidence policy versions |
| DA13 | Reliability | Established conditional unresolved |
| DA14 | Freshness | Reassess customer resource knowledge commercial changes |
| DA15 | Validation | Identity requirements coverage consistency |
| DA16 | Constraints | No mandatory bypass by ranking |
| DA17 | Lifecycle | Formulate retrieve generate evaluate compare recommend revise retire |
| DA18 | Persistence | Justified decisions and historical meaning |
| DA19 | Retrieval | Eligible candidates previous decisions |
| DA20 | Processing | Constraints compatibility suitability preferences feasibility |
| DA21 | Communication | Candidates assessments explanations limitations |
| DA22 | Context assembly | Combine M2 M3 resources requirements |
| DA23 | Synchronization | Reconcile affected evaluations |
| DA24 | Versioning and concurrency | No stale evaluation replacing newer decisions |
| DA25 | Duplication prevention | No duplicate components or scoring |
| DA26 | Corrections | Re-evaluate accepted corrections |
| DA27 | Security and authorization | Customer-scoped access |
| DA28 | Privacy and permitted use | Minimize provider personal data |
| DA29 | Retention and deletion | Retention deletion historical relationships |
| DA30 | Failure recovery | Generation failure conflicts no solution |
| DA31 | Efficiency and observability | Reuse valid evaluations avoid unnecessary execution |
| DA32 | Acceptance criteria | Verify constraints suitability feasibility ranking explanation |

## DD16 — Quality and Improvement

### Logical entities (F)

| ID | Entity | Attributes and semantics |
| --- | --- | --- |
| QI01 | Quality assessment request | target, version, purpose, checks |
| QI02 | Quality requirement | validation, authority |
| QI03 | Quality gate definition reference | gate, policy |
| QI04 | Quality gate result | gate, target, result, evidence, limits |
| QI05 | Input quality assessment | sufficiency, reliability, validity |
| QI06 | Knowledge quality assessment | eligibility, grounding, evidence |
| QI07 | Constraint validation | requirement, independent result |
| QI08 | Recommendation validation | suitability, compatibility, feasibility |
| QI09 | Consistency assessment | contradictions, relationships |
| QI10 | Explanation validation | reasoning support, evidence |
| QI11 | Completeness assessment | coverage, missing components |
| QI12 | Uncertainty assessment | unknowns, limits, consequences |
| QI13 | Quality disposition | pass, limited pass, re-evaluate, request information, reject |
| QI14 | Quality defect | identity, target, category, severity |
| QI15 | Defect evidence | reproducible support |
| QI16 | Re-evaluation requirement | failed condition, responsibility, correction |
| QI17 | Quality dependency manifest | versions, invalidation |
| QI18 | Outcome evidence reference | authorized action, feedback, experience |
| QI19 | Outcome evaluation | result, context, limitations |
| QI20 | Quality measurement definition | meaning, scope, population, evidence |
| QI21 | Quality measurement observation | value, context, definition |
| QI22 | Improvement proposal | problem, evidence, change |
| QI23 | Improvement governance decision | authorization, review, disposition |
| QI24 | Improvement verification | corrected behavior, regression |

| Dimension | Name | Assessment |
| --- | --- | --- |
| DA01 | Identity and purpose | Quality defects outcomes governed improvement |
| DA02 | Requirement traceability | M5.01–M5.10 QG01–QG08 |
| DA03 | Authoritative ownership | M5 assessments source owners corrections |
| DA04 | Producers | Authorized validation outcome governance |
| DA05 | Consumers | M2–M4 S06 S13–S19 S23 S24 |
| DA06 | Logical entities | QI01–QI24 |
| DA07 | Attributes and semantics | Gates evidence dispositions defects uncertainty metrics |
| DA08 | Identity and references | Assessment target-version defect improvement identities |
| DA09 | Relationships | Target requirement gate evidence outcome improvement |
| DA10 | Information scope | Task historical governed evidence |
| DA11 | Acquisition | Authorized validation and actual outcomes |
| DA12 | Provenance | Target versions policy evidence |
| DA13 | Reliability | Verified limited unresolved |
| DA14 | Freshness | Reassess target evidence policy changes |
| DA15 | Validation | Applicability evidence completeness disposition |
| DA16 | Constraints | No gate bypass invented validation autonomous policy |
| DA17 | Lifecycle | Assess pass limit reject refer reassess outcomes improve |
| DA18 | Persistence | Justified evidence accountability |
| DA19 | Retrieval | Relevant authorized assessments |
| DA20 | Processing | Quality consistency uncertainty defects outcomes |
| DA21 | Communication | Dispositions defects correction proposals |
| DA22 | Context assembly | Exact evaluated versions |
| DA23 | Synchronization | Invalidate affected validation |
| DA24 | Versioning and concurrency | No stale pass authorizing changed result |
| DA25 | Duplication prevention | No duplicate defect outcome effects |
| DA26 | Corrections | Route corrections verify again |
| DA27 | Security and authorization | Restrict governance operations |
| DA28 | Privacy and permitted use | Minimize private measurement data |
| DA29 | Retention and deletion | Retention deletion accountability |
| DA30 | Failure recovery | Failed unavailable interrupted validation |
| DA31 | Efficiency and observability | Deterministic checks valid reuse observability |
| DA32 | Acceptance criteria | Verify gates dispositions recovery improvement |

## Communication contracts

| ID | Requirement |
| --- | --- |
| IC01 | S01 → M2: authorized scope |
| IC02 | S02 → M2: Profile preferences goals |
| IC03 | S03 → M2: appearance reliability |
| IC04 | S04 → M2: objective constraints overrides |
| IC05 | S05 → M2: resources availability |
| IC06 | S08/S16 → M2: eligible interactions |
| IC07 | S17/S19 → M2: activities outcomes |
| IC08 | S13 → M2: task requirements |
| IC09 | M2 → S13: readiness gaps acquisition |
| IC10 | M2 → M3: applicability context |
| IC11 | M2 → M4: customer resource context |
| IC12 | M2 → M5: dependencies reliability conflicts |
| IC13 | S13/M4 → M3: knowledge requirements |
| IC14 | S06 → M3: canonical eligible knowledge |
| IC15 | S06 → M3: evidence authorization restrictions |
| IC16 | S07 → M3: reference attributes |
| IC17 | M3 → M2: concepts information needs |
| IC18 | M3 → M4: principles criteria |
| IC19 | M3 → M4: comparison substitution |
| IC20 | M3 → M5: grounding versions applicability |
| IC21 | M3 → S06: gaps corrections |
| IC22 | S06 → M3/M4/M5: restriction reconciliation |
| IC23 | S13 → M4: objective scope |
| IC24 | S04 → M4: mandatory situational requirements |
| IC25 | S05 → M4: items availability |
| IC26 | S07/S08 → M4: references |
| IC27 | Unresolved commercial owner → M4: product offer cost validity |
| IC28 | M4 → M2: additional information |
| IC29 | M4 → M3: additional knowledge |
| IC30 | M4 → M5: candidates constraints |
| IC31 | M4 → M5: suitability compatibility feasibility |
| IC32 | M4 → M5: ranking recommendation explanation |
| IC33 | M4 → S13: result or no solution |
| IC34 | M4 → S16: decision reference |
| IC35 | M4 → S17: validated action requirements via coordination |
| IC36 | Source owners → M4: dependency changes |
| IC37 | S13 → M5: validation purpose target |
| IC38 | M5 → M2: customer defects |
| IC39 | M5 → M3/S06: knowledge defects |
| IC40 | M5 → M4: evaluation defects |
| IC41 | M5 → S13: disposition continuation |
| IC42 | M5 → experience: limitations status |
| IC43 | S19 → M5: outcomes |
| IC44 | M5 → M2: learning evidence |
| IC45 | M5 → S06: knowledge improvement |
| IC46 | M5 → owners: decision workflow improvement |
| IC47 | M5 → S24: quality evidence |
| IC48 | S23/owners → M2–M5: privacy deletion permission reconciliation |

## Security and privacy

| ID | Requirement |
| --- | --- |
| SIP01 | Customer scoped access |
| SIP02 | No cross-account reuse |
| SIP03 | Guest isolation |
| SIP04 | Relevant attributes only |
| SIP05 | Consent and purpose |
| SIP06 | Private appearance |
| SIP07 | Private wardrobe media |
| SIP08 | Private budget |
| SIP09 | Minimal provider payload |
| SIP10 | No unauthorized provider retention reuse |
| SIP11 | Protect credentials |
| SIP12 | Restrict knowledge release |
| SIP13 | No unauthorized drafts |
| SIP14 | DEC-054 restrictions |
| SIP15 | Permitted behavioral profiling |
| SIP16 | Correction deletion rights |
| SIP17 | Reconcile deleted evidence |
| SIP18 | Protect traces explanations |
| SIP19 | Minimal logs analytics |
| SIP20 | Restrict improvement evidence |
| SIP21 | No unrelated private output |
| SIP22 | Untrusted content cannot change policy |
| SIP23 | Backup recovery respects restrictions |
| SIP24 | Minimal audit evidence |

## Efficiency

| ID | Requirement |
| --- | --- |
| SIE01 | One reusable model |
| SIE02 | Avoid repeated questions |
| SIE03 | Relevant retrieval |
| SIE04 | Reuse valid customer context |
| SIE05 | Reuse eligible knowledge |
| SIE06 | Reuse applicable interpretations |
| SIE07 | Avoid unchanged media processing |
| SIE08 | Reuse eligible candidates |
| SIE09 | Reuse evaluations only with valid dependencies |
| SIE10 | Deterministic constraint checks |
| SIE11 | Deterministic quality checks |
| SIE12 | No AI for ordinary persistence |
| SIE13 | Refresh affected intelligence only |
| SIE14 | Reuse context across handoffs |
| SIE15 | Avoid unnecessary providers |
| SIE16 | No repeated evidence effects |
| SIE17 | Independent functionality during failure |
| SIE18 | Observe latency cost failures |
| SIE19 | Minimal telemetry personal data |
| SIE20 | Never sacrifice correctness security eligibility |

## Customer scenarios

| ID | Requirement |
| --- | --- |
| SIJ01 | New customer explores then confirms office objective preferences resources, M2 readiness M3 principles M4 evaluation M5 validation S16 selection S19 actual feedback |
| SIJ02 | Returning customer reports uncomfortable shoes during long workday, reuse contextual comfort evidence not universal dislike |
| SIJ03 | Guest general knowledge without personalization |
| SIJ04 | Explicit preference change reconciles derived results |
| SIJ05 | Temporary override scoped |
| SIJ06 | Conflicting mandatory requirements clarify or no solution |
| SIJ07 | Empty wardrobe no invented items |
| SIJ08 | Reference recreation evaluates actual resources |
| SIJ09 | Hairstyle comparison within approved scope |
| SIJ10 | Withdrawn knowledge invalidates interpretations |
| SIJ11 | Unknown price unresolved feasibility |
| SIJ12 | Budget change reassess |
| SIJ13 | Failed validation correct or reject |
| SIJ14 | Saved not worn no execution inference |
| SIJ15 | Incorrect inference reversed |
| SIJ16 | Deleted media reconciled |
| SIJ17 | Account switch isolates results |
| SIJ18 | Provider outage preserves independent functionality |
| SIJ19 | Repeated outcome no duplicate learning |
| SIJ20 | Recurring bad advice governed review |

## Acceptance scenarios

| ID | Requirement |
| --- | --- |
| SIA01 | One shared model across tabs |
| SIA02 | Authorized retrieval |
| SIA03 | Source ownership |
| SIA04 | Evidence for assertions |
| SIA05 | Confirmed inferred distinct |
| SIA06 | Six reliability states |
| SIA07 | Freshness separate |
| SIA08 | Dislikes distinct from exclusions |
| SIA09 | Scoped overrides |
| SIA10 | Explicit correction precedence |
| SIA11 | Exposure not confirmed preference |
| SIA12 | Save not ownership |
| SIA13 | Selection not execution |
| SIA14 | Applicable readiness |
| SIA15 | Unrelated missing profile not blocking |
| SIA16 | Relevant authorized context |
| SIA17 | Correction invalidates derived understanding |
| SIA18 | No duplicate evidence effects |
| SIA19 | Reversible learning |
| SIA20 | Guest isolation |
| SIA21 | Canonical concepts |
| SIA22 | Alias deduplication |
| SIA23 | Actual versus typical attributes |
| SIA24 | Eligible retrieval |
| SIA25 | DEC-032 enforceable |
| SIA26 | DEC-033 enforceable |
| SIA27 | DEC-054 enforceable |
| SIA28 | No draft bypass |
| SIA29 | No fixture production authorization |
| SIA30 | Trace knowledge versions |
| SIA31 | Conditions exceptions |
| SIA32 | No universal mandates |
| SIA33 | Compatibility distinct from similarity |
| SIA34 | Practical substitutions |
| SIA35 | Actual occasion |
| SIA36 | Consistent comparison |
| SIA37 | Evidence grounding |
| SIA38 | No fabricated knowledge |
| SIA39 | Restriction invalidation |
| SIA40 | Governed gap review |
| SIA41 | Actual objective |
| SIA42 | Mandatory soft distinct |
| SIA43 | No conflict bypass |
| SIA44 | Retrieved generated distinct |
| SIA45 | Actual component identities |
| SIA46 | Hard exclusions before ranking |
| SIA47 | Owned-only available resources |
| SIA48 | Unavailable not usable |
| SIA49 | Explicit missing resources |
| SIA50 | Unknown price not zero |
| SIA51 | Expired offer not current |
| SIA52 | Strict budget |
| SIA53 | Supported personal suitability |
| SIA54 | Practical context |
| SIA55 | Supported compatibility |
| SIA56 | No rejected ranking |
| SIA57 | Consistent comparison |
| SIA58 | Grounded explanations |
| SIA59 | Accurate no solution |
| SIA60 | Historical trace |
| SIA61 | QG01 enforced |
| SIA62 | QG02 enforced |
| SIA63 | QG03 enforced |
| SIA64 | QG04 enforced |
| SIA65 | QG05 enforced |
| SIA66 | QG06 enforced |
| SIA67 | QG07 enforced |
| SIA68 | QG08 enforced |
| SIA69 | No improper limited pass |
| SIA70 | Correct target version |
| SIA71 | Invalidate changed validation |
| SIA72 | Defect evidence |
| SIA73 | Reassessment |
| SIA74 | Actual outcomes distinct |
| SIA75 | Contextual outcome limits |
| SIA76 | Defined authorized metrics |
| SIA77 | Evidence-backed proposals |
| SIA78 | Authorized policy changes |
| SIA79 | Learning separate from publication |
| SIA80 | Regression verification |

## Failure recovery

| ID | Requirement |
| --- | --- |
| SIF01 | Retrieval unavailable → limit personalization |
| SIF02 | Invalid scope → reject |
| SIF03 | Missing attribute → acquire or fallback |
| SIF04 | Unreliable attribute → clarify |
| SIF05 | Conflicting facts → reconcile or preserve conflict |
| SIF06 | Unsupported inference → withdraw |
| SIF07 | Expired override → restore persistent requirements |
| SIF08 | Outdated resources → refresh |
| SIF09 | Interrupted assembly → reconcile versions |
| SIF10 | Duplicate behavior → deduplicate |
| SIF11 | Incorrect learning → reverse |
| SIF12 | Account switch → isolate |
| SIF13 | Ambiguous concept → clarify |
| SIF14 | Unsupported attribute → limit |
| SIF15 | Knowledge unavailable → limit claims |
| SIF16 | Missing eligibility → reject |
| SIF17 | Superseded version → reassess |
| SIF18 | Unresolved conditions → conditional |
| SIF19 | Contradictory principles → reconcile or limit |
| SIF20 | Unsupported compatibility → unresolved |
| SIF21 | Inconsistent comparison → restore scope |
| SIF22 | Invalid grounding → reject claim |
| SIF23 | Withdrawn authorization → invalidate |
| SIF24 | Interrupted correction → preserve state |
| SIF25 | Ambiguous objective → clarify |
| SIF26 | Conflicting requirements → resolve or no solution |
| SIF27 | No retrieved candidates → permitted generation or empty |
| SIF28 | Generation failure → eligible alternatives |
| SIF29 | Unowned resource → reassess acquisition |
| SIF30 | Hard exclusion → reject |
| SIF31 | Unavailable resource → reassess |
| SIF32 | Budget offer change → re-evaluate |
| SIF33 | Insufficient suitability → limit or reject |
| SIF34 | Rejected candidate ranked → remove |
| SIF35 | Contradictory explanation → correct validate |
| SIF36 | Changed dependency → revise |
| SIF37 | Unavailable mandatory check → no validated success |
| SIF38 | Input failure → correct acquire |
| SIF39 | Knowledge failure → block |
| SIF40 | Constraint failure → reject or re-evaluate |
| SIF41 | Suitability failure → correct reject |
| SIF42 | Consistency failure → reconcile |
| SIF43 | Explanation failure → correct |
| SIF44 | Incomplete output → complete limit or reject |
| SIF45 | Omitted uncertainty → restore |
| SIF46 | Obsolete pass → invalidate |
| SIF47 | Duplicate invalid outcome → prevent effects |
| SIF48 | Unauthorized improvement → reject audit |

## Safeguards

| ID | Requirement |
| --- | --- |
| SIS01 | One model |
| SIS02 | Authoritative facts |
| SIS03 | Assertion provenance |
| SIS04 | Confirmed inferred distinct |
| SIS05 | Reliability freshness distinct |
| SIS06 | Progressive acquisition |
| SIS07 | Task readiness |
| SIS08 | Explicit preference authority |
| SIS09 | Ordinary dislike semantics |
| SIS10 | Hard exclusions |
| SIS11 | Override scope |
| SIS12 | No unauthorized profiling |
| SIS13 | Canonical knowledge |
| SIS14 | Evidence relationships |
| SIS15 | Eligibility |
| SIS16 | DEC-032/033 |
| SIS17 | DEC-054 |
| SIS18 | No draft activation |
| SIS19 | Context applicability |
| SIS20 | Comparison criteria |
| SIS21 | No invented grounding |
| SIS22 | Knowledge uncertainty |
| SIS23 | Actual objective |
| SIS24 | Mandatory constraints |
| SIS25 | Resource feasibility |
| SIS26 | Budget currency |
| SIS27 | Unresolved product offer ownership |
| SIS28 | IA-P08 commerce boundaries |
| SIS29 | No fabricated availability affordability |
| SIS30 | Retrieved generated distinct |
| SIS31 | No ineligible recommendations |
| SIS32 | Grounded explanations |
| SIS33 | No solution |
| SIS34 | Eight gates |
| SIS35 | Accurate dispositions |
| SIS36 | No stale pass |
| SIS37 | Actual outcomes |
| SIS38 | No duplicate learning |
| SIS39 | Three learning cycles |
| SIS40 | No autonomous publication |
| SIS41 | No autonomous scoring policy |
| SIS42 | Isolation privacy |
| SIS43 | Correction deletion |
| SIS44 | Historical meaning |
| SIS45 | Avoid unnecessary execution |
| SIS46 | Frozen UI/UX |
| SIS47 | Preserve unresolved historical conflicts |
| SIS48 | No unsupported production claims |

## Unresolved areas

| ID | Requirement |
| --- | --- |
| SIU01 | Original D04 wording reconciliation |
| SIU02 | Customer attribute inventory |
| SIU03 | Assertion representation |
| SIU04 | Reliability confidence representation |
| SIU05 | Freshness rules |
| SIU06 | Preference strength evidence |
| SIU07 | Hard exclusion representation |
| SIU08 | Request override representation |
| SIU09 | Complex conflict precedence |
| SIU10 | Readiness predicates |
| SIU11 | Behavior evidence eligibility |
| SIU12 | Learning weights thresholds |
| SIU13 | Learning reversal mechanics |
| SIU14 | Guest transition |
| SIU15 | Knowledge inventory |
| SIU16 | Eligibility predicates by type |
| SIU17 | DEC-054 historical conflict |
| SIU18 | Interpretation representation |
| SIU19 | Compatibility substitution details |
| SIU20 | Knowledge contradictions |
| SIU21 | Candidate retrieval strategy |
| SIU22 | Candidate generation strategy |
| SIU23 | Suitability criteria |
| SIU24 | Scoring ranking weights |
| SIU25 | Comparison normalization |
| SIU26 | Resource feasibility implementation |
| SIU27 | Product offer ownership RFU27/28 |
| SIU28 | Budget currency QC03 |
| SIU29 | Explanation representation |
| SIU30 | Gate applicability |
| SIU31 | Severity thresholds |
| SIU32 | Outcome attribution |
| SIU33 | Metric populations |
| SIU34 | Improvement release workflow |
| SIU35 | Communication guarantees |
| SIU36 | Context invalidation |
| SIU37 | Retention deletion |
| SIU38 | Models providers infrastructure |
| SIU39 | Repository CI verification |
| SIU40 | Production performance cost thresholds |

## Relationships, lifecycle and examples

Customer → one logical model; model → zero or many assertions; assertion → one or more evidence references when inferred; assertion → one or more reliability revisions; preference → one or more source references; task → zero or many constraints and context revisions, one current readiness assessment; conflict → two or more assertions; learning update → one or more evidence and affected assertions. Guest context separate unless authorized transition.

Task → zero or many interpretation requests; concept → zero or one resolved canonical identity; eligible set → zero or many knowledge versions; version → one or more eligibility evidence as required; principle → zero or many conditions; compatibility → two or more concepts; grounded criterion → one or more knowledge references; context → one or more dependencies; gap → one or more requirements. Empty eligible set valid.

Decision → one coherent objective or related set, zero or many requirements and candidates, one or more applicable context references; candidate → one or more components where applicable, one assessment per applicable constraint/version, zero or many suitability/resource assessments, one or more evaluation revisions once evaluated; comparison → two or more candidates; ranking → zero or many eligible candidates; recommendation → one or more candidates and one coherent explanation; decision → one or more dependencies, zero or many selections/revisions.

Quality assessment → one target version or defined set, one or more gates, one current disposition; gate → zero or many versioned results; supported conclusion → one or more evidence references; assessment → zero or many defects; defect → one or more targets, zero or many correction requirements; outcome evaluation → one or more actual evidence; metric observation → one definition; proposal → one or more evidence and zero or many governance decisions; implemented change → one or more verification results.

Context envelope: authorized scope, task operation, objective, mandatory conditional optional requirements, relevant facts, M2 interpretations, DD07 resources, M3 eligible knowledge, commercial context if necessary, reliability, dependencies, permissions, freshness and limitations. General garment explanation does not require private profile; owned outfit needs actual resources; personalized hairstyle needs relevant supported hair information. No mandatory full onboarding.

Examples: classic confirmed preference plus streetwear browsing supports possible exploration interest, not a confirmed change. Owned-only office outfit: owned classic shirt/trousers eligible for evaluation; streetwear excluded if strict office requirement or hard exclusion; unowned blazer ₹2200 and premium outfit ₹4200 excluded under owned-only, and premium exceeds ₹2500 strict budget. Unknown price not zero; expired offer not current; currency preserved. All eight applicable mandatory gates must pass; seven passes cannot override failed constraints. Hypothetical 1000 operations, 60% deterministic = 600, 50% of remaining valid reuse = 200, new processing = 200; not production targets or mandatory AI calls.

Correction: removed jacket S05 → M2 refresh → M3 reassess only affected interpretation → M4 invalidate feasibility → M5 invalidate affected pass → refresh experiences, preserve actual historical wear. Preference changes during generation, intention changes, resource availability, knowledge withdrawal, changed candidate, late response, account switch, deleted evidence and concurrent learning must reconcile source and task versions; duplicate outcome must not count twice. Preserve distinct real experiences. Retention/deletion/restriction/expiration/history distinct; independent authorized basis required to retain derived information after evidence deletion. Exact retention and concurrency mechanisms unresolved.

DEC-032/033: preserve rule-only versus evidence-ranked paths, published status, essential claim support, current reviews, content-bound usage assessment and separate release authorization where applicable. Development fixtures not production authority. DEC-054 bounded descriptive draft face knowledge only, no new facial suitability, proportion, symmetry or attractiveness inference or production activation. Preserve historical DEC-054 backup-policy conflict separately. IA-P08 no new commerce system; QC03 budget/currency preserved.

Historical evidence (not current verification): M2 governance and D11 internal decision verification reported; DQR ordinary dislike bounded penalty, distinct hard aesthetic exclusion and override representation missing at report; Build Outfit conservative profile mapping; Discover CI issues; Scan browser acceptance not native camera; saved-look wear migration relationship; knowledge published/reviewed/draft counts historical. Current audit required.

Next dependencies: R1.5 task and handoffs; R1.6 decisions actions outcomes; R1.7 media technical; R1.8 contracts; R1.9 lifecycle; R1.10 governance; R1.11 acceptance; R1.12 consolidation; D07 journeys; D08 production thresholds.

## Inherited source registers and traceability

The following source extracts preserve exact labels. Proposed IC01–IC48 are package-local identifiers; inherited D04 IC01–IC08 are distinct and must not be overwritten. All 227 functions and 840 mappings, 204 working subsystem responsibilities and prior contracts remain by reference, not independently audited.

### Source: D04_R1_INTELLIGENCE_ARCHITECTURE.md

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


### Source: 03_SHARED_INTELLIGENCE.md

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


### D03_SYSTEMS_AND_SUBSYSTEMS.md — source label extracts

| S01 Identity & Account | Identity; authentication; session; account management; isolation; deletion coordination | Identity and authentication records |
| S02 Customer Profile | Profile; preferences; lifestyle; constraints; correction; metadata | Explicit profile and preferences |
| S03 Appearance | Structured attributes; hair; beard; facial attributes; body and fit; photo acquisition; analysis; correction | Appearance information |
| S04 Intention & Context | Intention; occasion; situational constraints; lifecycle; restoration; handoff | Active task context |
| S05 Wardrobe | Item management; classification; attributes; images; availability; retrieval; relationships; consistency | Owned items |
| S06 Fashion Knowledge | Taxonomy; identities; attributes; rules; relationships; context; evidence; validation; lifecycle; access | Fashion knowledge records |
| S07 Visual Catalogue | Acquisition; reference identity; classification; metadata; knowledge linking; quality; rights and attribution; retrieval | Visual references |
| S08 Discovery | Category; collection; search; filtering; trending; personalized discovery; detail assembly; related references; inspiration handoff | Discovery experience coordination; consumes catalogue and knowledge |
| S09 M2 User Intelligence | Customer retrieval; attribute interpretation; preference understanding; behavioral understanding; situational understanding; readiness; reliability; conflict resolution; context assembly; learning | Derived customer understanding, not all customer source data |
| S10 M3 Fashion Intelligence | Concept interpretation; attributes; retrieval; rule applicability; relationships; context; comparison; grounding; uncertainty | Interpreted fashion knowledge; S06 owns source knowledge |
| S11 M4 Decision Intelligence | Formulation; retrieval; generation; constraints; compatibility; personal suitability; context; preferences; ranking and comparison; selection; explanation; traceability | Evaluated decision results |
| S12 M5 Quality Intelligence | Input quality; knowledge quality; constraint validation; recommendation validation; consistency; uncertainty; completeness; outcome; measurement; improvement | Quality evaluation |
| S13 Workflow Orchestration | Routing; workflow definitions; requirements; readiness; context; service coordination; conditional execution; workflow state; recovery and retry; completion | Workflow state and coordination, not domain records or decision algorithms |
| S14 AI Stylist | Conversation; request interpretation; assistance mode; guided interaction; delegation; response; explanation; handoff; continuity | Stylist experience coordination |
| S15 Home Experience Coordination | Home context; Today's Look; intention; quick routing; personalized content; progress summary; refresh and continuity | Home experience coordination, not duplicate intelligence |
| S16 Looks Management | Look representation; saved inspiration; selected looks; tried looks; status; relationships; retrieval; consistency | Look records |
| S17 Action & Maintenance | Action plan; barber instructions; grooming; outfit execution; maintenance; completion; lifecycle | Action and maintenance records |
| S18 Style Progress | Goals; habits; overview; journey; progress calculation; synchronization | Progress based on evidence, not arbitrary scores |
| S19 Feedback & Outcomes | Acquisition; decision feedback; execution outcomes; satisfaction; classification; history; intelligence feedback | Feedback and outcome evidence |
| S20 Data & Persistence | Customer, domain, knowledge and media storage; retrieval; validation; consistency; versioning; retention and deletion | Persistence infrastructure, not ownership of every domain |
| S21 Integration & Providers | API; internal communication; AI, visual and trend providers; adapters; failures; contracts | Integration boundaries |
| S22 Application Runtime | Initialization; navigation; state; hydration; session; network; cache; background and foreground; recovery; Android and iOS | Application runtime and lifecycle |
| S23 Security & Privacy | Authorization; isolation; protection; consent; photo privacy; credentials; deletion; audit; provider privacy | Security and privacy enforcement |
| S24 Production Operations | Environments; deployment; configuration; monitoring; observability; analytics; backup and recovery; performance; cost; incidents and releases | Production operation |
  -> Experience coordination and workflow orchestration (S08, S13–S15)
  -> Customer and appearance domains (S01–S07)
  -> Applicable shared intelligence (S09–S12)
  -> Looks, actions, progress and outcomes (S16–S19)
S20–S22 support data, communication and runtime throughout.
S23–S24 support protection and production operations throughout.
M2 assembles relevant customer context from authoritative owners. M3 interprets fashion knowledge. M4 makes evaluated decisions. M5 checks applicable stages. S13 coordinates them without duplicating their responsibilities. Not every feature needs every module. A new customer with no data must be handled through task readiness and supported alternatives, not invented personal facts. See D02-R1 and D04-R1 for detailed approved refinements.

### 01_FEATURE_INVENTORY.md — source label extracts

# D05-R1.1 — Complete Feature and Subfeature Inventory
Preserve D01, D02-R1, D03-R1.1–R1.8, D04-R1, all 24 systems, 204 subsystem responsibilities, M2–M5 and all approved UI/UX, navigation, layouts, placements and interactions. This inventory defines functionality beneath the experience, not new screens. Exact master approved screen and interaction inventory is not verified.
Tab: primary area. Feature: capability solving a customer problem. Subfeature: capability within a feature. Individual functionality: operation supporting it. Supporting systems are not automatically features. Established means supported by prior architecture; functional elaboration means derived behavior; verification required means exact feature or placement unconfirmed; outside scope means not approved. All IDs below are provisional D05-local identifiers, not repository task IDs.
### H01 — Personalized Home
### H02 — Today's Look
### H03 — Intentions
### H04 — Quick Assistance
### H05 — Style Progress
### D01 — For You
### D02 — Trending
### D03 — Explore by Category
### D04 — Collections and Complete Looks
### D05 — Search
### D06 — Filters
### D07 — Visual Reference Details
### D08 — Professional Knowledge
S13/S14 principal; M2–M5 as applicable. Build creates; Scan evaluates; hair solves hair problems; comparison evaluates alternatives; recommendations propose possibilities; conversation interprets and communicates. Verify exact names, options and paths. AS IDs do not replace existing AS07-R4 or other task IDs.
### AS01 — Conversational Assistance
### AS02 — Build Outfit
### AS03 — Scan My Outfit
### AS04 — Hairstyle Assistance
### AS05 — Beard and Grooming Assistance
### AS06 — Appearance Comparison
### AS07 — Personalized Recommendations
### AS08 — Result and Action Continuity
### ML01 — Saved Looks
### ML02 — Selected Looks
### ML03 — Wardrobe
### ML04 — Action Plans
### ML05 — Tried Looks
### ML06 — Maintenance
### ME01 — Profile
### ME02 — Style DNA
### ME03 — Preferences
### ME04 — Appearance Information
### ME05 — Style Progress
### ME06 — Goals and Lifestyle
### ME07 — Account and Settings
### ME08 — Privacy and Customer Control
- Understand — ME01–ME04, D07–D08, AS01, AS04–AS05
- Discover — D01–D08, H02
- Evaluate — AS03–AS07, D07
- Choose — AS04–AS08, ML02
- Create — AS02, AS07, ML03
- Execute — ML04–ML05, AS08
- Maintain — ML06, H05, ME05–ME06
## 17. D05 roadmap
Working inventory defined; exact approved inventory reconciliation pending. D05-R1.1V must read approved design and feature documents, extract every feature, subfeature, screen, interaction, navigation path and operation, compare against this registry, and identify missing, duplicated, renamed, unapproved and unresolved entries. Do not modify source, design, configuration, database or repository. Do not certify exact coverage until evidence supports it.

### 07_CROSS_FEATURE_INTEGRATION.md — source label extracts

### CF01 — Application initialization
### CF02 — Account and guest context
### CF03 — Customer information retrieval
### CF04 — Customer information acquisition
### CF05 — Approved navigation and handoff
### CF06 — Task readiness
### CF07 — Knowledge retrieval
### CF08 — Decision processing
### CF09 — Quality validation
### CF10 — Media acquisition and processing
### CF11 — Persistence and retrieval
### CF12 — Synchronization and refresh
### CF13 — Feedback and outcome acquisition
### CF14 — Customer learning
### CF15 — Security and privacy
### CF16 — Error handling and recovery
### CF17 — Production reliability
### CF18 — Accessibility and platform behavior
Tab order H/D/AS/ML/ME; C core, T conditional. CF01,02,05,12,15,16,17,18: CCCCC. CF03: CTCTC; CF04: TTCTC; CF06: CTCCC; CF07: TCCTT; CF08/09: TTCTT; CF10: TCCCC; CF11: CTCCC; CF13: TTTCT; CF14: TTTTC. No core relationship requires repeated execution.
Media: S03 appearance photos; relevant appearance/workflow owner outfit scans; S05 garment photos/extracted images; S07 public references; result owner generated representations. CF10 validates purpose provenance quality lifecycle. Multiple authorized relationships possible; scan not automatic wardrobe extraction/publication/unrelated inference. Garment extraction and virtual try-on preserve approved scope, exact controls unresolved.
- CW05 — Scan improvement: CF10 authorized media supported visible observations M2 context M3 principles M4 evaluation M5 validation approved continuation. Accept no unsupported facts or fabricated wear.
- CW10 — Correction: explicit input S02 acceptance M2 reconciliation CF12 refresh future Home Discover Stylist historical integrity. Accept no stale reversal.

## Source manifest

- `D01_EXPECTED_PRODUCT.md` SHA256 `8ad674317d7af2ce0548732a1abcae439f128cf1486db99e79cde95836cd63e7`
- `D02_R1_CUSTOMER_ARCHITECTURE.md` SHA256 `a70274b042cfda4f26b5d0f2f2778d4ebdd238525ba962b35439a3903f87d463`
- `D03_SYSTEMS_AND_SUBSYSTEMS.md` SHA256 `4bfd865a9e8530739203409ed220900a58342ca3775fc754f2a0790e2397cb3d`
- `data/01_DATA_ARCHITECTURE_MASTER_PLAN.md` SHA256 `08720c4d4fac775ed044f7567a429c9c9c1efa88cb4016791101ac47e5e58f47`
- `data/02_CUSTOMER_FOUNDATION_DATA.md` SHA256 `58bd1068f7c007b368951b279501db711d0b431bbcb18fef1c5ea9ca2d5c3f67`
- `data/03_FASHION_AND_RESOURCE_DATA.md` SHA256 `f44bdc25fe5d8ba40626b6e563efa741a390db1af13dc8c6c9877b5f0b66d160`
- `features/01_FEATURE_INVENTORY.md` SHA256 `57275c545536dd41fe095ba87f38b443a7511facdbfa139e97df0476c5e40569`
- `features/02_HOME_FUNCTIONAL_ARCHITECTURE.md` SHA256 `2b26696a14721b7a13a6226707c5b9cf075fa1f9f6efa343f696fe39c8bd89b9`
- `features/03_DISCOVER_FUNCTIONAL_ARCHITECTURE.md` SHA256 `4dd39636d3259f1afa1bc6071fb9d39a28999e23950634ec83b0a8e8755d434b`
- `features/04_AI_STYLIST_FUNCTIONAL_ARCHITECTURE.md` SHA256 `0e24573dd9e7db9c73f75fcb94923f668b17924dfb0e3a106c9f4cc66025042d`
- `features/05_MY_LOOKS_FUNCTIONAL_ARCHITECTURE.md` SHA256 `b41ef980471bd2b9f5db2ab925f2e482f7dd01f4ae9604324ff7050a8855a94e`
- `features/06_ME_FUNCTIONAL_ARCHITECTURE.md` SHA256 `a3e19ec0c2369d0cf1d43f5c5216abe858e2046c7a0b01c13446d4fc45da463c`
- `features/07_CROSS_FEATURE_INTEGRATION.md` SHA256 `1d1adbfe5fa66f99ac58be192120da2c7f4dbfdecb7c2c7776e18228ec3ed91d`
- `features/08_COMPLETE_FEATURE_ARCHITECTURE.md` SHA256 `f9f5c124588e8deeaa90c1785e0ecf87a37a0c1531bc91514b3ffe8d7892fda1`
- `systems/01_CUSTOMER_FOUNDATION.md` SHA256 `dc98a68c53b4616396640a8cf1abd201bfad88a852643345a66a380ea5b968ea`
- `systems/02_APPEARANCE_DOMAIN.md` SHA256 `7326d6c4ff8398e12f1c7307aad223e51ae8d00d7a6534a93a8a79d7354f25ef`
- `systems/03_SHARED_INTELLIGENCE.md` SHA256 `9c5bc67a36b5a452caa3b54f2daa05ec90be51982eba6fb19fe675d75ce8d885`
- `systems/04_APPLICATION_EXECUTION.md` SHA256 `8fd9d3d47928914874b522b07fdd308f27c2e1d5e4c152c2dc8b4623ef116880`
- `systems/05_CUSTOMER_OUTCOMES.md` SHA256 `19cea8720554e8e4c0187bfa2b65e216154ed683c553bf2139cceaedf940c761`
- `systems/06_TECHNICAL_FOUNDATION.md` SHA256 `d1b6b6beb588569b6648e9029aef53059314da1f541ae78cc5229466890b1cf0`
- `systems/07_PRODUCTION_FOUNDATION.md` SHA256 `8f323c4b0ce8d0874928ab6aa251cbfa0b3c95794394255f3da700386b757a87`
- `systems/08_COMBINED_SYSTEM_ARCHITECTURE.md` SHA256 `606928c96dbdfd61ef762508208784559aa934aa4200230d57aec63a1ad5f9dc`

## Verification limitation

This is a condensed reconstruction of the reviewed specification, not a certified unshortened transcript. Structural counts and source extracts can be verified; full semantic equivalence and individual feature-to-entity traceability are not certified. No implementation or production acceptance performed.
