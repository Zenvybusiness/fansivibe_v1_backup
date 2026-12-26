# D03 — Complete Systems and Subsystems

**DOC-01.3 | Reconciliation revision 2 | 2026-12-26**

Original architecture: founder approved. Documentation status: reconstructed from recovered discussion summary; original full response unavailable. This document is not a certified 100% transcription and must not supersede missing original requirements. No implementation or UI/UX changes authorized.

## 1. Purpose and boundaries

Define the internal anatomy of Fansivibe underneath the approved Home, Discover, AI Stylist, My Looks and Me experiences. Preserve screen layouts, navigation, interactions and feature scope. The 24 systems are logical responsibility boundaries, not a requirement for 24 microservices. D01 defines the product; D02-R1 defines the customer; D04-R1 defines intelligence; D05 will finalize feature dependencies; D06 will define technical data and communication contracts.

## 2. Recovered system registry and subsystem responsibilities

The following responsibility lists are recovered summaries, not verified verbatim subsystem names or IDs. No missing subsystem IDs are invented.

### Family A — Customer foundation

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S01 Identity & Account | Identity; authentication; session; account management; isolation; deletion coordination | Identity and authentication records |
| S02 Customer Profile | Profile; preferences; lifestyle; constraints; correction; metadata | Explicit profile and preferences |
| S03 Appearance | Structured attributes; hair; beard; facial attributes; body and fit; photo acquisition; analysis; correction | Appearance information |
| S04 Intention & Context | Intention; occasion; situational constraints; lifecycle; restoration; handoff | Active task context |

### Family B — Appearance domain

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S05 Wardrobe | Item management; classification; attributes; images; availability; retrieval; relationships; consistency | Owned items |
| S06 Fashion Knowledge | Taxonomy; identities; attributes; rules; relationships; context; evidence; validation; lifecycle; access | Fashion knowledge records |
| S07 Visual Catalogue | Acquisition; reference identity; classification; metadata; knowledge linking; quality; rights and attribution; retrieval | Visual references |
| S08 Discovery | Category; collection; search; filtering; trending; personalized discovery; detail assembly; related references; inspiration handoff | Discovery experience coordination; consumes catalogue and knowledge |

### Family C — Shared intelligence

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S09 M2 User Intelligence | Customer retrieval; attribute interpretation; preference understanding; behavioral understanding; situational understanding; readiness; reliability; conflict resolution; context assembly; learning | Derived customer understanding, not all customer source data |
| S10 M3 Fashion Intelligence | Concept interpretation; attributes; retrieval; rule applicability; relationships; context; comparison; grounding; uncertainty | Interpreted fashion knowledge; S06 owns source knowledge |
| S11 M4 Decision Intelligence | Formulation; retrieval; generation; constraints; compatibility; personal suitability; context; preferences; ranking and comparison; selection; explanation; traceability | Evaluated decision results |
| S12 M5 Quality Intelligence | Input quality; knowledge quality; constraint validation; recommendation validation; consistency; uncertainty; completeness; outcome; measurement; improvement | Quality evaluation |

The intelligence responsibility lists reflect the subsequently approved D04/D04-R1 elaboration. Consult that specification for strategy selection, confidence, quality gates and cold-start behavior.

### Family D — Application execution

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S13 Workflow Orchestration | Routing; workflow definitions; requirements; readiness; context; service coordination; conditional execution; workflow state; recovery and retry; completion | Workflow state and coordination, not domain records or decision algorithms |
| S14 AI Stylist | Conversation; request interpretation; assistance mode; guided interaction; delegation; response; explanation; handoff; continuity | Stylist experience coordination |
| S15 Home Experience Coordination | Home context; Today's Look; intention; quick routing; personalized content; progress summary; refresh and continuity | Home experience coordination, not duplicate intelligence |

### Family E — Customer outcomes

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S16 Looks Management | Look representation; saved inspiration; selected looks; tried looks; status; relationships; retrieval; consistency | Look records |
| S17 Action & Maintenance | Action plan; barber instructions; grooming; outfit execution; maintenance; completion; lifecycle | Action and maintenance records |
| S18 Style Progress | Goals; habits; overview; journey; progress calculation; synchronization | Progress based on evidence, not arbitrary scores |
| S19 Feedback & Outcomes | Acquisition; decision feedback; execution outcomes; satisfaction; classification; history; intelligence feedback | Feedback and outcome evidence |

### Family F — Shared technical foundation

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S20 Data & Persistence | Customer, domain, knowledge and media storage; retrieval; validation; consistency; versioning; retention and deletion | Persistence infrastructure, not ownership of every domain |
| S21 Integration & Providers | API; internal communication; AI, visual and trend providers; adapters; failures; contracts | Integration boundaries |
| S22 Application Runtime | Initialization; navigation; state; hydration; session; network; cache; background and foreground; recovery; Android and iOS | Application runtime and lifecycle |

### Family G — Production foundation

| System | Recovered subsystem responsibilities | Authoritative responsibility |
|---|---|---|
| S23 Security & Privacy | Authorization; isolation; protection; consent; photo privacy; credentials; deletion; audit; provider privacy | Security and privacy enforcement |
| S24 Production Operations | Environments; deployment; configuration; monitoring; observability; analytics; backup and recovery; performance; cost; incidents and releases | Production operation |

## 3. Combined architecture

Logical relationship, not a mandatory call sequence:

```text
Approved five-tab UI/UX
  -> Experience coordination and workflow orchestration (S08, S13–S15)
  -> Customer and appearance domains (S01–S07)
  -> Applicable shared intelligence (S09–S12)
  -> Validated customer solution
  -> Looks, actions, progress and outcomes (S16–S19)
  -> Authorized feedback and future understanding

S20–S22 support data, communication and runtime throughout.
S23–S24 support protection and production operations throughout.
```

M2 assembles relevant customer context from authoritative owners. M3 interprets fashion knowledge. M4 makes evaluated decisions. M5 checks applicable stages. S13 coordinates them without duplicating their responsibilities. Not every feature needs every module. A new customer with no data must be handled through task readiness and supported alternatives, not invented personal facts. See D02-R1 and D04-R1 for detailed approved refinements.

## 4. Recovered dependency examples

The following are illustrative logical dependencies reconstructed from recovered examples; the original complete preliminary matrix is unavailable. D05 owns final per-feature mapping.

| Feature | Recovered dependency relationship |
|---|---|
| Outfit Builder | Wardrobe, customer context, fashion knowledge, workflow, M2–M5 as applicable; looks and actions when selected |
| Find My Hairstyle | Appearance, context, fashion knowledge and visual references; workflow and applicable M2–M5; looks and barber guidance when applicable |
| Today's Look | Home coordination, context, wardrobe where relevant, shared intelligence, look lifecycle |
| Discover For You | Discovery, catalogue, knowledge, relevant M2 context and M3 interpretation; applicable ranking and quality checks |
| Style Progress | Progress, goals, relevant actions and outcome evidence; applicable M2/M5 learning |
| AI Stylist | Stylist coordination and orchestration; task-specific domain systems and intelligence; authorized handoffs |

## 5. Cross-system continuity examples

- Outfit Builder: retrieve owned items and current task context; apply fashion knowledge and decision evaluation; validate ownership and feasibility; preserve selected result through the looks system when requested.
- Hairstyle: acquire relevant appearance information through the approved experience; validate and persist authorized attributes; reuse relevant attributes for future tasks; distinguish selected hairstyle from confirmed haircut.
- Wardrobe removal: if the navy shirt is removed, exclude it from new owned-item decisions; revalidate materially affected current recommendations; retain historical saved looks with appropriate availability semantics.
- Style Progress: derive progress from recorded goals, actions and outcomes rather than inventing progress from recommendations alone.
- Future Wedding Look Planner: illustrative reuse of existing context, appearance, wardrobe, knowledge, orchestration and intelligence; not an approved new launch feature.

## 6. Recovered architectural rules

These are paraphrases of the 14 recovered rule topics, not the original verbatim rule text.

1. Clear system responsibility.
2. Authoritative information ownership.
3. Reuse shared capabilities.
4. Communicate through authorized contracts.
5. Avoid duplicate sources of truth.
6. Ground decisions in evidence.
7. Keep orchestration separate from domain ownership and decision logic.
8. Control external provider access through integration boundaries.
9. Handle failures and recovery.
10. Maintain decision and execution traceability.
11. Enforce security and privacy.
12. Support future extensibility without duplicating foundations.
13. Justify complexity; logical systems need not be separate deployments.
14. Preserve approved UI/UX; obtain separate approval for genuine changes.

## 7. Relationship to the 14-layer framework

D03 primarily defines L05 domain systems and L06 workflow orchestration, connecting to L01 product experience, L02 functionality, L03 customer model, L04 customer journey, L07 intelligence, L08 decision execution, L09 communication, L10 data and knowledge, L11 technical architecture, L12 runtime lifecycle, L13 production quality and L14 operations. This is a recovered conceptual mapping, not the exact original mapping matrix.

## 8. Reconciliation ledger and remaining blocker

| Area | Status |
|---|---|
| Seven families and 24 system names | Recovered from prior discussion summary |
| Subsystem responsibility topics | Recovered summaries; exact original labels and counts unverified |
| Ownership boundaries | Recovered logical boundaries |
| Combined architecture | Reconstructed from recovered relationships |
| Feature dependencies | Illustrative examples recovered; full original matrix missing |
| Fourteen rules | Recovered topics; exact wording missing |
| Iceberg mapping | Conceptual relationship recovered; exact matrix missing |
| Original complete D03 response | Not recovered |
| Implementation status | Not investigated in DOC-01.3 |

Source record: prior approved D03 discussion summary; earlier partial D03_SYSTEMS_AND_SUBSYSTEMS.md; related approved D02-R1 and D04-R1 context. Original D03 response was sought in conversation and library retrieval but not returned in full. To close DOC-01.3 at 100% source fidelity, obtain the original D03 response or exported text, compare every system and subsystem row, restore exact matrices and rule wording, and verify no omissions. Do not mark reconciliation complete until that check succeeds.
