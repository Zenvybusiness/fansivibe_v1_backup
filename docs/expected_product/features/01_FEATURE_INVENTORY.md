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
