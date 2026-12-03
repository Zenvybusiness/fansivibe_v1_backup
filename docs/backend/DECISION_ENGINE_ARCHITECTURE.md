# Fansivibe — Decision Engine Architecture

## G5 — Behavioral evidence reliability

Discovery Shop taps are recorded as product interactions. The owner suggestion reader uses the latest persisted favorite transition by observation time, then receipt time and row identity, for each current product. Explicitly unavailable products and unreliable observation times provide no suggestion support. Existing cutoff, query bounds and explicit preference protections apply. Product and offer clicks, impressions, saved looks, wear, Assistant actions and Journey activity supply no E7B suggestion support. G4 fields remain owner-authored. POL-20 remains partial for retention, permanent erasure, historical provenance and broader evidence policy.

## G4 — Profile availability

The owner profile exposes structured goal details (`desiredChanges`, `preserveCharacteristics`, `acceptableTradeoffs`), canonical preferred/disliked patterns, canonical preferred/excluded garment categories, and owner-written appearance boundaries and practical restrictions. These fields are available to profile readers and editors. Recommendation and Stylist projections continue to read their existing inputs. Pattern and garment category groups are outside the E7B suggestion and removal-suppression groups. Enforcement, recommendation precedence and new prompt or scoring use remain open under POL-15/17/18/19. Temporary activity, dress code, styling time and occasion budget lack compatible request contracts. Existing event, occasion, durable time and shopping-budget inputs retain their scope.

## G3 — Optional manual skin and body details

ProfileView now carries optional self-reported `skinSurfaceAppearance`, `skinVisibleTexture`, `skinToneEvenness`, `neckCircumferenceCm`, `upperArmCircumferenceCm`, `thighCircumferenceCm`, `inseamCm`, `armLengthCm`, `torsoLengthCm`, `torsoLegProportion`, `shoulderSlope` and `usualPostureAppearance`. They reuse the versioned style-profile write, evidence and clear lifecycle. Measurements are finite positive manual centimetres with no new upper bound or derived ratio. Skin and posture values are visible self-reports, not medical or clinical assessments. No current decision path reads them, and G3 adds no weights, filtering, prompt context, scoring, size conversion, shape classification or fit-rule change. POL-13/POL-14 local collection is implemented; APP-08, EXT-06/08 and EXT-07/V3C remain open.

## G2 — Optional manual hair and beard details

ProfileView now carries optional self-reported `hairCoveragePattern`, `hairGrowthDirection`, nullable `cowlickPresent`, `hairLengthCm`, `beardCoveragePattern`, `beardGrowthDirection` and `beardLengthCm`. They reuse the versioned style-profile write, evidence and clear lifecycle. Measurements are limited to finite positive manual centimetres with bounds of 300 and 150; boolean false and unknown remain distinct. A false beard report clears all current beard-specific fields and their evidence. These are descriptive visible self-reports, not extraction, overall-density judgement or medical inference. No current decision path reads them, and G2 adds no weights, filtering, prompt context or scoring. POL-11 and POL-12 local collection is implemented; APP-05/06/07, EXT-06/08 and EXT-07/V3C remain open.

## G1 — Optional manual facial descriptors

ProfileView now carries optional self-reported `foreheadHeightCategory`, `jawlineShape`, `chinShape` and `cheekboneProminence` alongside the existing `hairlineBoundaryShape`. They reuse the versioned style-profile write, evidence and clear lifecycle. They are descriptors, not measurements, and are independent of the experimental `facial_profile` geometry. No current decision path reads them, and G1 adds no weights, filtering, prompt context or scoring. APP-01/02 measurement gaps and APP-04 scoring stay open.

## E7C — Behavioral input controls

Existing owner policy gates E7B candidates and the behavioral inputs used by Discovery, Outfit, Today, event recommendations, Stylist, Hairstyle and Grooming. This includes the saved-look boost in `GET /v1/looks/for-you`. A cutoff filters timestamped evidence. Undated affinity inputs are suppressed after a cutoff because the app cannot establish when they became evidence. Explicit information and operational activity remain available. The [E7C consumer matrix](../validation/E7C_LEARNING_CONTROLS.md) documents legacy provenance limits, retained activity and external checks. E7C is locally implemented and tested; EXT-06/08 remain pending. POL-20 remains partial.

## E7B — Explicit review of preference suggestions

The E7B reader uses qualified, current catalog metadata and recent recorded active favorites to propose canonical E5A positive values. Explicit preference values, opposites and cleared groups control eligibility. Retrieval and dismissal do not update the six preference groups. Accepted values join the existing authoritative E5A groups through profile validation and owner locking. E5B scoring and E6C Stylist read those groups as before. Evidence counts and unaccepted suggestions are outside existing consumer inputs.

POL-20 remains partial. The [E7B lifecycle and verification report](../validation/E7B_PREFERENCE_SUGGESTIONS.md) records the pilot policy, completeness bounds and E7C control boundary.

## E7A — Behavioral evidence readiness

The internal evidence reader distinguishes observed interaction from explicit feedback. Identity and observation time come from source rows. Product attribution can include current structured canonical catalog fields. Missing or ambiguous links stay unknown, unavailable or unverified according to the source contract. Current attributes carry no claim about historical product data or the owner's preferences.

The existing Outfit feedback and wear terms and E5B explicit preference precedence retain their existing consumers. E7A evidence feeds no new scoring, prompt context or preference writes. Style Journey records activity. Authenticated Stylist context still comes from the E6C request-time owner projection. POL-20 remains partial pending owner review of any suggestion policy and subsequent reset, retention and deletion decisions.

The [E7A evidence matrix and external checks](../validation/E7A_BEHAVIORAL_EVIDENCE.md) document what each collection path supports.

## E6C — Shared context readiness

The authenticated Stylist projects the current owner's preferences once per request into a transient `OwnerContext`. The existing E5B explicit style groups, preferred occasions, appearance, notes, wardrobe and saved looks remain separate. The server-owned projection is excluded from the public request schema. An absent scalar stays unknown, an explicitly cleared collection stays empty, and zero amounts or minutes remain meaningful. Guest request context stays guest-scoped.

Codes below describe actual use. **A** display, **B** context, **C** existing deterministic eligibility/filtering, **D** existing deterministic ranking, **E** decision-ready, **F** inapplicable. New durable fields are A in Preferences and B in Stylist wording. Other consumers remain E where relevant to future policy, and F in appearance extraction.

| Field | Source and lifetime | Vocabulary or units | Actual use and outstanding policy |
|---|---|---|---|
| dailyRoutine | Owner lifestyle, durable explicit | E6A single routine ID | Stylist B; Home/Outfit E. Unknown after clear. |
| workEnvironment | Owner lifestyle, durable explicit | E6A environment IDs | Stylist B; Home/Outfit E. Empty once cleared. |
| regularActivities | Owner lifestyle, durable explicit | E6A activity IDs | Stylist B; Home/Outfit E. Empty once cleared. No current activity inference. |
| comfortRequirements | Owner lifestyle, durable explicit | E6A comfort IDs | Stylist B; Outfit/Discovery E. No fit or material mapping. |
| dressRequirements | Owner lifestyle, durable explicit | E6A dress IDs | Stylist B; Outfit/Discovery E. Empty after clear. Exclusion policy remains open. |
| lifestyleNote | Owner lifestyle, durable explicit | Trimmed user text | Stylist B as JSON data outside system instructions; no inference. |
| minBudget | Owner general budget, durable explicit | Same declared currency as other bound | Stylist B; Discovery E. No required minimum spend. |
| maxBudget | Owner general budget, durable explicit | Optional finite amount; zero valid | Existing Stylist B rendered once in range context. Discovery E. |
| budgetCurrency | Owner general budget, durable explicit | E6B supported currency codes | Stylist B; Discovery E. Legacy unknown stays unknown. |
| dailyStylingMinutes | Owner practical constraints, durable explicit | Integer minutes/day | Stylist B; Hairstyle/Beard/Grooming E. Requires compatible duration metadata before enforcement. |
| weeklyMaintenanceMinutes | Owner practical constraints, durable explicit | Integer minutes/week | Stylist B; Hairstyle/Beard/Grooming E. Separate from daily preparation. |
| maintenancePreference | Owner preferences, durable explicit | Low/medium/high | Existing Stylist B. Precedence with numeric time remains open. |
| Preferred occasions | Owner preferences; guest request | Existing occasion codes | Stylist B; existing Outfit/Today/Discovery context and D where supported. Explicit empty list suppresses the legacy client fallback. |
| Current occasion | Conversation or an existing request field, temporary explicit | Existing consumer occasion codes | Outfit/Today/Discovery existing B/D. The current request does not write lifestyle or general budget. |
| Dated event | Owner event, event lifetime, explicit | Existing event type, date and optional wall-clock time | Existing Today/Outfit occasion context and D. Existing event selection and eligibility determine freshness. |
| Request INR cap | Discovery search only, temporary explicit | INR catalog total | Existing Complete Looks C. Owned items keep existing cost treatment. |
| Weather location and timezone | Owner setting or supported request override | Existing coarse location and timezone contracts | Existing weather/calendar input B. A clear remains subject to existing resolver rules. |
| Current weather | Provider observation, temporary | Existing condition and units | Existing Outfit/Today B/D, Stylist B for outfit wording. Existing provider freshness and unavailable behavior. |
| Inferred/learned signals | Existing feedback or learning contract | Existing consumer codes | Existing behavior only. Signals never fill lifecycle, currency, amount or duration. |

Durable context is refreshed with the owner read on each authenticated turn. Temporary occasion, event and weather context enter through existing consumer seams and retain their prior precedence. The existing E5B preferred group scoring stays in Discovery/Home. Wardrobe inventory, category fit, legacy fit, saved looks and feedback keep their current behavior. Hairstyle and Beard/Grooming recommendation contracts lack time-based inputs and suitable catalog duration data. Skin/body, face geometry, hair and beard extraction are outside this context. Current activity, event-specific dress codes and request-specific time need approved inputs and a compatible collection path. POL-18 remains open for decision precedence and conflict enforcement.

> **STEP 5 (final) — BACKEND ARCHITECTURE.** Defines the architecture of the
> Fansivibe **Decision Engine** (module M6 `ai_engine`): the domain-layer
> component that sits **between application services and AI/knowledge
> capabilities**, producing every recommendation, analysis, and assistant
> reply in the system.
>
> The engine is designed as a **pipeline of small, single-responsibility
> stages** — **not a giant class**:
>
> ```
> INPUT
>   ↓
> Context Builder
>   ↓
> Candidate Generation
>   ↓
> Filtering
>   ↓
> Scoring
>   ↓
> Ranking
>   ↓
> Explanation
>   ↓
> Recommendation
>   ↓
> Feedback  ─────────────┐
>       ↑                │
>       └────────────────┘  (feedback flows back into context)
> ```
>
> **Status (updated 2026-10-04 — implemented, banner below is stale):**
> the pipeline stages exist as working code — deterministic scoring in
> `domain/services/analysis_rules.py` + `grooming_rules.py`, candidate
> generation + filtering + ranking + grounded explanations, knowledge via
> `CatalogKnowledgeSource`, AI via adapters with text-only enrichment.
> The `domain/services/engine|intent|tools|recommendations.py` file layout
> in §7 was never created (equivalents live under `app/ai/`); there is no
> `DecisionContext` value object or `business_rules.py` — weights are
> code constants. This doc remains the stage-responsibility reference.
>
> Original STEP-5 banner (stale, kept for history): architecture design
> only, engine NOT implemented, no code/files/directories created.
>
> **Source of truth:** the real Fansivibe repository — the working rules
> engine today (`backend/app/ai/engine.py`, `intent.py`, `tools.py`,
> `llm_backend.py`, `data/catalog.py`) is the seed this architecture
> generalizes, and the accepted STEP 5 docs (`BACKEND_ARCHITECTURE_RULES.md`
> BA-3/BA-6/BA-8, `BACKEND_FOLDER_STRUCTURE.md` §6.6, `BACKEND_MODULE_MAP.md`
> M6, `DEPENDENCY_RULES.md` DR-5/F-7, `APPLICATION_USE_CASES.md`) constrain
> the design.

---

## 1. Purpose and scope

This document defines:

1. **Where the Decision Engine sits** — between application services (callers)
   and AI/knowledge capabilities (sources), never in between or beyond them.
2. **The pipeline** — the canonical stage sequence every decision flows
   through (input → context → candidates → filter → score → rank → explain →
   recommend → feedback).
3. **What each stage does** — responsibility, input, output, and what it is
   forbidden from doing.
4. **The role catalogue** — how each input type (user profile, preferences,
   appearance profile, wardrobe, occasion, weather, knowledge, AI model
   output, business rules, user feedback) enters the pipeline and what it is
   allowed to influence.
5. **The decomposition** — how the engine is split into small modules/classes
   so it never becomes a monolith class.

It does **not** define code, function signatures, or the exact DTO shapes
(those are `api/schemas`, and the assistant DTOs are the frozen A3.1 mirror).

**Grounding facts (BAR-0):** the engine produces **AI/derived output that is
never a source of truth** — recommendations, analyses, and today's look are
regenerable; only user saves and history rows persist (TRX-2/TRX-4). The
engine is **pure domain** (BA-3): no I/O, no FastAPI, no SQLAlchemy, no
provider SDKs; it depends on ports (`ports/external.py`) that the
application/infrastructure layers inject.

---

## 2. Source of truth and inputs

| Input | Role |
| --- | --- |
| `backend/app/ai/engine.py`, `intent.py`, `tools.py` | The working rules engine — today's flow is `classify → tools → dialogue → optional LLM text enrichment`. This architecture generalizes it into stages. |
| `backend/app/ai/llm_backend.py`, `data/catalog.py` | The `AIProvider` (optional, degrades) and `KnowledgeSource` (K9.1) seeds. |
| `FANSIVIBE_DOMAIN_MODEL_V1.md` | Entities/value objects (StyleProfile, FaceProfile, WardrobeItem, UserEvent, Look, Today'sLook, AssistantUserContext) the engine consumes. |
| `BACKEND_ARCHITECTURE_RULES.md` | BA-3 (pure domain), BA-6 (external via ports), BA-8 (AI only via engine). |
| `BACKEND_MODULE_MAP.md` | M6 `ai_engine` — domain-only module, no API/router/repo; owns intent/tools/dialogue + generation + analysis rules + `AIProvider`/`KnowledgeSource` ports. |
| `BACKEND_FOLDER_STRUCTURE.md` | `domain/services/` files (engine, intent, tools, recommendations, analysis_rules) + `domain/ports/external.py`. |
| `DEPENDENCY_RULES.md` | DR-5 (AI adapters → AI interfaces), F-7 (provider-specific code never leaks), F-3 (domain has no HTTP). |
| `APPLICATION_USE_CASES.md` | The callers: UC-22 assistant, UC-16 daily outfit, UC-21/28/29 outfit generation, UC-24…27 analysis, UC-31 discover ordering. |
| `TRANSACTION_BOUNDARIES.md` | Engine output is computation (§5): never inside a transaction; only a persisted snapshot (save/show) is a write. |

---

## 3. Position of the engine

The Decision Engine is a **domain service** invoked by **application
services**; it reaches **AI and knowledge** only through **ports**. It does
not talk to the API layer, Flutter, or PostgreSQL directly.

```
┌──────────────┐   POST /v1/assistant/chat, /outfits/generate, /analysis/*, …
│  app/api     │  routers (validate, auth dep → user_id)
└──────┬───────┘
       │ calls exactly one use case (DR-1)
┌──────▼───────┐
│  application │  UC-22/16/21/24…/31  (loads state via ports, TRX boundary)
└──────┬───────┘
       │ injects ports (repositories, providers)
┌──────▼──────────────────────────────────────────────┐
│                DECISION ENGINE (M6)                 │
│   domain/services: pipeline of stages               │
│   INPUT ─ ContextBuilder ─ CandidateGen ─ Filter ─  │
│   Score ─ Rank ─ Explain ─ Recommend ─ Feedback     │
└──────┬─────────────────────────────┬────────────────┘
       │ depends on ports only       │ depends on ports only
┌──────▼─────────┐           ┌───────▼──────────────────┐
│ KnowledgeSource│           │ AIProvider (+ Weather,   │
│ (K9.1 catalog) │           │  storage via M16)        │
└────────────────┘           └──────────────────────────┘
   (infrastructure/external/knowledge.py)   (infrastructure/external/ai.py)
```

**Rules that pin the position:**

- **Callers are application services, never routers** (DR-1): a router calls
  `application/assistant.py`, which runs the engine; it never imports
  `domain/services/engine.py`.
- **The engine reaches AI only through `AIProvider`** (BA-8): the concrete
  adapter (`infrastructure/external/ai.py`) is injected; the engine sees only
  the interface. Swapping/disabling the LLM is a one-file change and the
  rules-only path always works (today's graceful degradation is preserved).
- **The engine reads knowledge only through `KnowledgeSource`** (K9.1, BA-11):
  no hardcoded vocabulary anywhere else.
- **The engine never persists** (TRX-4/TRX-7): output is regenerable; saving
  is the application layer's job (UC-15/UC-30).

---

## 4. The pipeline

Every decision (assistant reply, outfit, today's look, hairstyle/grooming/
outfit analysis, discover ordering) flows through the same stage sequence.
Stages are **pluggable and per-task**: a task may use only the stages it
needs (e.g. discover ordering uses filter→score→rank, no generation; analysis
uses generate→score→explain, no dialogue). The pipeline is a **composition
of small stages**, not a giant method.

```
 INPUT ──► ContextBuilder ──► CandidateGeneration ──► Filtering
            │                       │                     │
            │  (enriched context)    ▼                     ▼
            │                   Scoring ◄────── business rules
            │                       │
            │                       ▼
            │                   Ranking
            │                       │
            │                       ▼
            │                   Explanation
            │                       │
            │                       ▼
            └────────────────► Recommendation ──► OUTPUT
                                   │
                                   ▼
                              Feedback ─────────────► (into ContextBuilder)
```

| Stage | Question it answers | Typical task mapping |
| --- | --- | --- |
| 1. Context Builder | "What does the engine know?" | assistant, today's look, outfit, analysis, discover |
| 2. Candidate Generation | "What are the options?" | all except pure discover ordering |
| 3. Filtering | "What must be excluded?" | all |
| 4. Scoring | "How well does each fit?" | all |
| 5. Ranking | "What order?" | all |
| 6. Explanation | "Why this one?" | all |
| 7. Recommendation | "What is the deliverable?" | all |
| 8. Feedback | "Did it help?" | assistant, save, discover |

---

## 5. Stage definitions

For each stage: **responsibility**, **input**, **output**, **forbidden from**.

### 5.1 Stage 1 — Context Builder

- **Responsibility:** assemble the **typed decision context** from the input
  (the task's request + `user_id`) by reading domain state through ports. It
  decides *what is relevant* to this task and *what is stale/excluded*.
- **Input:** raw task input (message text, preferences, event id, image ref)
  + `user_id`.
- **Output:** an immutable **`DecisionContext`** value object — the single
  object all later stages read. It bundles: `user_profile` (identity/name),
  `preferences`, `appearance_profile` (StyleProfile/FaceProfile), `wardrobe`
  (owned items), `occasion`, `weather_hint`, `knowledge_snapshot` (relevant
  catalog subset), `history` (recent signals/looks).
- **Forbidden from:** decision logic, calling the AI provider, persisting,
  returning more than the task needs. It is the *only* stage that touches
  repositories (via ports).

**Mapping to today:** `_context_summary()` (`engine.py`) and the client-sent
`UserContext` are the seed; tomorrow the context is loaded from repositories
(UC-22 note: "today client-sent, unchanged; future repository-loaded").

### 5.2 Stage 2 — Candidate Generation

- **Responsibility:** produce the **candidate set** — the possible options for
  this decision (looks, outfits, hairstyles, grooming styles, analysis
  attributes). Uses knowledge (catalog) and, where appropriate, AI model
  output; always validated against the controlled vocabulary.
- **Input:** `DecisionContext`.
- **Output:** `List[Candidate]` — unranked options with their base
  attributes. A candidate for a look is grounded in `Look` catalog rows; for
  an outfit, a combination of owned items; for analysis, detected attributes.
- **Forbidden from:** filtering, scoring, ranking, dialogue policy. It must
  never narrow the set itself (filtering is its own stage).

**Mapping to today:** `tools.recommend_outfit/hairstyle/grooming` are the
seed — but today they *both generate and select*. This architecture splits
selection into the ranking stages.

### 5.3 Stage 3 — Filtering

- **Responsibility:** remove candidates that **must not** be shown: violates a
  business rule (e.g. item not owned for an outfit builder, occasion mismatch,
  season/weather conflict, size/color mismatch, deprecated content, privacy
  exclusion).
- **Input:** `List[Candidate]` + `DecisionContext`.
- **Output:** a reduced `List[Candidate]` (possibly empty).
- **Forbidden from:** assigning scores or reordering; it is binary
  (keep/drop) and deterministic (BA-3).

### 5.4 Stage 4 — Scoring

- **Responsibility:** assign a **match score** to each surviving candidate —
  how well it fits the user's profile, preferences, wardrobe, and occasion.
  Scoring is a **composition of weighted signals**; weights come from business
  rules (config-driven), never hardcoded per-feature.
- **Input:** filtered candidates + context + scoring weights.
- **Output:** candidates each with a numeric `score` (and per-signal
  breakdown for explanation).
- **Forbidden from:** deciding the final order (ranking does), generating
  candidates, calling the AI provider per-candidate (score computation is
  deterministic; AI enrichment is a separate, text-only stage).

**Mapping to today:** `recommend_outfit`'s "prefer the look with the most
owned items" and `recommend_hairstyle`'s face-shape switch are the first
scoring signals.

### 5.5 Stage 5 — Ranking

- **Responsibility:** order scored candidates into the **final list**
  (top pick first). May apply task-specific policies (variety/seed for
  regeneration, "don't repeat the last pick", personalization from learning
  signals).
- **Input:** scored candidates + context + ranking policy.
- **Output:** ordered `List[ScoredCandidate]`; the first is the primary
  recommendation.
- **Forbidden from:** re-scoring, changing scores, or filtering. It only
  orders.

### 5.6 Stage 6 — Explanation

- **Responsibility:** produce the **human reasons** for the top picks —
  "why this suits you", the `aiSelectionReason`/`matchScore` text the UI
  renders. Always grounded in the score signals (or a chosen reason from a
  validated reason catalog), so explanations are truthful and never invented.
- **Input:** ranked candidates + their score breakdown + context.
- **Output:** per-candidate `Explanation` (title + reasons + CTA text).
- **Forbidden from:** generating new candidates or claiming knowledge it
  doesn't have. If the LLM enriches wording, it enriches **only text**, never
  structure or scores (BA-8, today's `llm_backend.enrich_reply`).

### 5.7 Stage 7 — Recommendation

- **Responsibility:** assemble the **typed deliverable** — the DTO-shaped
  result the caller maps to the API response: `AssistantReply` (cards,
  clarifications, navigation), `OutfitRecommendation`, `TodayLook`,
  `AnalysisResult`, or ordered look feed. It maps domain candidates → the
  task's output contract. For the assistant this is the **frozen A3.1 shape**.
- **Input:** ranked + explained candidates + task output spec.
- **Output:** the typed recommendation/result value object.
- **Forbidden from:** re-running the pipeline, persisting, or constructing
  HTTP/flutter-specific content beyond the DTO contract.

### 5.8 Stage 8 — Feedback

- **Responsibility:** accept **user feedback** on a delivered recommendation —
  save, open, rate, dismiss — and feed it back into the engine's context so
  future decisions adapt (feedback is an input to Context Builder, closing
  the loop). It translates feedback into typed **learning signals** (via the
  application layer; the engine defines the signal shape, never writes rows).
- **Input:** feedback event (card interaction, save, rating, dismiss).
- **Output:** a validated `FeedbackEvent`/signal descriptor for the
  application layer to persist (UC-23, UC-32).
- **Forbidden from:** writing history itself (TRX-3 persists it in the
  application layer), over-correcting (single feedback never flips a hard
  rule), or storing raw user comments inside the engine.

---

## 6. Role catalogue — what each input may influence

| Input | Stage it enters | Role / influence | Never allowed to |
| --- | --- | --- | --- |
| **User profile** (E1 identity, name, style DNA) | Context Builder → used in Scoring/Explanation | Seed identity for personalization and display; style DNA informs base scores. | Override explicit user choices; be exposed raw in API output beyond DTO. |
| **Preferences** (E1.1 `UserPreferences` JSONB) | Context Builder → Filtering + Scoring | Hard constraints (Filtering) and soft weights (Scoring) — e.g. color palette preference filters or boosts candidates. | Be ignored once stated; be overridden by AI model output. |
| **Appearance profile** (`StyleProfile`/`FaceProfile`) | Context Builder → Scoring | Face shape/skin tone/body type drive hairstyle/grooming scores (today's face-shape switch); style type steers look choice. | Be fabricated by the engine if absent — absence means "neutral/default", never a guess. |
| **Wardrobe** (E2 owned items) | Context Builder → Filtering + Scoring | Outfit builder filters to owned items; match scores reward "uses items you own" (today's `_owned` signal). | Be treated as exhaustive knowledge; empty wardrobe → candidates from knowledge, not nothing. |
| **Occasion** (from message / event type / preference) | Context Builder → Filtering + Scoring | Hard constraint on look/outfit (event type, detected occasion) and a scoring signal (occasion-to-look map, today's `OCCASION_TO_LOOK`). | Be fabricated — if absent the engine asks (clarification policy), it does not guess. |
| **Weather** (external `WeatherProvider` hint) | Context Builder → Filtering (optional) | Advisory filter (e.g. "rain → recommend a jacket); **never authoritative** — a hint inside rules only. | Block a recommendation outright on its own; fail the pipeline if unavailable (degrades to no-hint). |
| **Knowledge** (E5 `Look` + vocabularies, K9.1) | Context Builder → Candidate Generation | The source of all candidates and controlled vocabulary; categories/colors/occasions are always validated against it. | Be bypassed by hardcoded per-feature lists (BA-11); be mutated by engine output. |
| **AI model output** (`AIProvider`) | Candidate Generation (optional) + Explanation (text only) | May enrich generation (new candidates from model, still validated against vocabulary) and **rewrite explanation wording** only. Structure, scores, and typed output are always the engine's (BA-8). | Decide final rank, set scores, change DTO shape, block the rules-only path when unavailable, leak provider names (F-7). |
| **Business rules** (config-driven weights, limits, policies) | Filtering + Scoring + Ranking | Enforce invariants (item-ownership, season, occasion match), supply scoring weights, apply ranking policy (variety/seed). Config-driven, not hardcoded in features. | Be overridden by AI output; be scattered across features (single rules source). |
| **User feedback** (signals: saved, opened, rated) | Feedback → Context Builder (next run) | Personalization: repeated "saved/dismissed" patterns adjust scores and ranking (via learning signals). | Flip a hard business rule instantly; be persisted by the engine itself. |

**Principle (DE-0):** *deterministic rules decide; AI enriches text and may
suggest candidates; user feedback tunes; business rules bound.* Each input
has an explicit, bounded influence (the table above) and none can hijack the
pipeline.

---

## 7. Decomposition — never a giant class

The engine is **one thin orchestrator + many small, stateless stages**. The
orchestrator (`Pipeline`) knows *the order* but implements *no* logic; every
stage is a small class/function with a single responsibility. This mirrors
and extends the accepted `domain/services/` layout:

```
app/domain/services/                     # M6 ai_engine (module map §5)
├── engine.py            # thin orchestrator: composes stages per task (moved from app/ai)
├── pipeline.py          # DECISION-ENGINE pipeline definition + stage registry
├── intent.py            # intent classification (moved from app/ai) — stage 0 filter
├── context.py           # ContextBuilder → DecisionContext          (stage 1)
├── tools.py             # candidate generation tools (moved from app/ai) (stage 2)
├── filters.py           # Filtering: hard rules (ownership, occasion, season) (stage 3)
├── scoring.py           # Scoring: weighted signal composition         (stage 4)
├── ranking.py           # Ranking: order + variety/seed policy         (stage 5)
├── explanation.py       # Explanation: truthful reasons from scores    (stage 6)
├── recommendations.py   # Recommendation: typed deliverable assembly   (stage 7, M6/M13)
├── feedback.py          # Feedback: feedback → typed signal shape      (stage 8)
├── analysis_rules.py    # outfit/hairstyle/grooming run rules (M12) — reuses stages
├── business_rules.py    # config-driven weights/limits/policies (single source)
└── ports/external.py    # AIProvider, KnowledgeSource, WeatherProvider (BA-6)
```

**Why this is not a giant class:**

- **The orchestrator has no logic.** `Pipeline.run(task, context)` only
  calls stages in order; adding a stage (e.g. a new filter) is adding a small
  file, not editing a god method.
- **Stages are pure and stateless.** Each takes typed input → typed output,
  no hidden state, no I/O → trivially unit-testable (like today's
  `test_engine.py`/`test_intent.py`, which keep passing because behavior
  doesn't change).
- **Per-task composition.** Assistant (UC-22), outfit (UC-28/29), today's look
  (UC-16), analysis (UC-24…27), and discover (UC-31) each define *which*
  stages they use, reusing the same small stages instead of each having its
  own code path.
- **Config-driven business rules** (`business_rules.py`) keep weights and
  limits out of both stages and features (single source, no hardcoding).

**Stage ↔ today's code mapping (M1 seed):** `engine.py` (dialogue policy →
stage 0 + orchestration), `intent.py` (→ intent stage), `tools.py`
(recommend_* → candidate generation + first scoring signals), `llm_backend.py`
(→ `AIProvider` port, text-only enrichment), `catalog.py` (→
`KnowledgeSource` port). No behavior changes in M1 — the pipeline is
introduced **after** the folder skeleton (M2+), stage by stage, keeping
`POST /v1/assistant/chat` and the 19 tests green.

---

## 8. Two operating modes (preserved from today)

The engine always runs **rules-first**; AI is additive:

| Mode | When | What AI contributes | Guarantee |
| --- | --- | --- | --- |
| **Rules-only** (default, deterministic) | Always works; no provider configured | Nothing — full pipeline in `domain/services` | Typed output, reproducible, offline-testable (BA-3). Today's behavior. |
| **LLM-enriched** | Provider available (`FANSIVIBE_OLLAMA_HOST` set) | New candidate *suggestions* (validated against vocabulary) + explanation **wording** only | Structure, scores, ranks, DTO shape never change (BA-8, F-13). Degrades to rules-only on failure. |

This preserves the current `llm_backend.is_available()` / `enrich_reply`
behavior and the offline fallback (ACTION_API #25).

---

## 9. Cross-cutting constraints

- **Pure domain (BA-3, F-1…F-4):** no FastAPI, SQLAlchemy, HTTP, env reads,
  or config imports in the engine. Settings/weights are injected via the
  `DecisionContext` or business rules.
- **Output is never truth (BAR-0):** nothing the engine computes is
  persisted as authoritative; the application layer persists only user saves
  and snapshots (TRX-2/TRX-4).
- **AI confined (BA-8, F-7):** the engine holds the *interface* to
  `AIProvider`; only `infrastructure/external/ai.py` knows a provider exists.
- **Validated structured output:** every stage's output is typed and
  validated against the controlled vocabulary before it reaches the next
  stage (A3.3 — invalid candidates are filtered, never surfaced).
- **No engine I/O:** all reads go through ports injected by the application
  layer; the engine never opens a session or calls out (F-3).

---

## 10. Report, assumptions, constraints

**What changed (this step):** added `DECISION_ENGINE_ARCHITECTURE.md` — the
pipeline-based architecture of the Decision Engine (M6). No implementation.

**Skills used:** repository analysis (current `app/ai/engine.py`, `intent.py`,
`tools.py`, `llm_backend.py`, `catalog.py`; domain model; STEP 5 module map,
folder structure, dependency rules, use cases) — architecture documentation
only.

**Files changed:** `docs/backend/DECISION_ENGINE_ARCHITECTURE.md` (new).

**Validation run:**
- Mapped every pipeline stage to today's working code (`engine.py`,
  `intent.py`, `tools.py`, `llm_backend.py`) and to the accepted
  `domain/services/` file list — no conflicts, M1-safe (no behavior change).
- Verified every role in §6 maps to a domain-model concept (E1/E1.1/E2/E3/E5)
  or an accepted port (AIProvider/KnowledgeSource/WeatherProvider).
- Verified the position diagram against BA-6/BA-8 and DR-1 (routers never
  call the engine directly).
- `git status --short`: only this new doc + `CURRENT_STATE.md` update; no
  code, directories, or files created.
- No `pytest` run needed: no code changed.

**Remaining issues / follow-ups:**
- Next implementation steps per `BACKEND_ARCHITECTURE_RULES.md` §9: M1 folder
  skeleton (engine/intent/tools/catalog/schemas move intact), M2 typed
  errors, then introduce the pipeline **stage by stage** (context first, then
  split filtering/scoring/ranking/explanation out of today's `tools.py`),
  always keeping `POST /v1/assistant/chat` and the 19 tests green.
- The `DecisionContext` and `business_rules` config shapes are design
  targets; exact fields/weights are decided at implementation, not now.
- No `DECISIONS.md` entry needed: no accepted architectural decision made
  (documentation only); open items remain in §8 of `BACKEND_ARCHITECTURE_RULES.md`.

**Assumptions recorded:**
- "Decision Engine" = module M6 `ai_engine` (`domain/services`), consistent
  with the module map and folder structure.
- The pipeline is a design generalization of the *working* rules engine — it
  does not invent new product behavior; it organizes existing behavior into
  stages.
- Stages are per-task composable; not every task uses all eight stages.
- Weather is always a non-authoritative hint (matches `WeatherProvider` port
  design); absence degrades gracefully.

**Constraints honored:** BAR-0 (AI output never truth; assistant DTOs frozen
A3.1), BA-3 (pure domain), BA-6/BA-8 (external via ports; AI only via the
engine), BA-11 (single knowledge source), DR-1/DR-5/F-7 (callers and AI
confinement), the UI Change Safety Rule (no UI touched), and the Scope rule
(this document only).
## M7 handoff — existing User Model input readiness

This is an implementation snapshot for owner review. `UserState.style_profile` owns the six optional scalars, per-scalar evidence and independent shared facial subjects. `UserState.preferences` owns explicit preferences and the goal note. Settings own coarse weather location and timezone. Events, wardrobe, saved results and feedback are owner-scoped records with separate lifecycles. Request overrides and guest-local context do not write those stores. Evidence confidence means source-specific uncertainty. Missing confidence remains unknown. Existing decision paths retain their weights and precedence.

| Input and representation | Source, evidence and freshness | Current decision use | Future use to evaluate and dependencies |
|---|---|---|---|
| `faceShape` canonical M1 label | Manual or vision estimate. Existing scalar evidence and shared face freshness gates. | Hairstyle and Grooming ranking and journey eligibility. Home/Profile display and Stylist context. | Validate model labels and catalog compatibility. Preserve user protection and unknown states. |
| Shared proportions, width-to-length, landmarks, forehead, jaw/chin, cheekbones and symmetry | Experimental MediaPipe proxies, independent quality and capture timestamps. Forehead insufficient. No anatomical cheekbone measurement. | Fresh core geometry gates Hairstyle reuse. No detailed geometry ranking. | APP-01–04. Validate proxies and candidate metadata before any compatibility rule. |
| `foreheadHeightCategory`, `jawlineShape`, `chinShape`, `cheekboneProminence` | G1 explicit self-report with user provenance and unknown confidence. Separate from facial geometry. | Stored and exposed in ProfileView only. No scoring, filtering or prompt use. | APP-01/02/04. Treat as descriptions, not measurements; require a separate decision before any consumer. |
| `hairType` and `hairDensity` canonical M1 labels | Explicit manual values with M2 provenance. No supported extraction. | Profile and Stylist context. No deterministic eligibility, filtering or ranking. | POL-11 local collection implemented; APP-05/07 and EXT-07 open. Validate haircut requirements and obtain catalog metadata first. |
| `hairCoveragePattern`, `hairGrowthDirection`, `cowlickPresent`, `hairLengthCm`, `beardCoveragePattern`, `beardGrowthDirection`, `beardLengthCm` | G2 explicit self-report with user provenance, unknown confidence and manual-centimetre evidence where applicable. No extraction. | Stored and exposed in ProfileView only. No scoring, filtering or prompt use. | POL-11/POL-12 local collection implemented; APP-05/06/07, EXT-06/08 and EXT-07/V3C open. Descriptive only; no medical inference. |
| Beard desired style, density and color | Explicit run-local inputs. Style alias resolves to catalog. Missing stays unknown. | Desired style uses existing preference weight. Density/color only affect legacy request eligibility. | POL-12 local current collection implemented; APP-06/07 and EXT-07 open. Distinguish desired style from physical state and verify grooming metadata. |
| `skinTone` code and `bodyType` category | Manual scalars; no production image extraction. Evidence and confirmation are independent. | Style DNA, Stylist context and Hairstyle/Grooming completeness. No deterministic ranking or filter. | POL-13/14 local collection implemented; APP-08 and EXT-07 open. Define relevance, privacy boundaries and candidate metadata before scoring. |
| `skinSurfaceAppearance`, `skinVisibleTexture`, `skinToneEvenness`, `neckCircumferenceCm`, `upperArmCircumferenceCm`, `thighCircumferenceCm`, `inseamCm`, `armLengthCm`, `torsoLengthCm`, `torsoLegProportion`, `shoulderSlope`, `usualPostureAppearance` | G3 explicit self-report or manual centimetre input with user provenance and unknown confidence. No extraction or new ratio. | Stored and exposed in ProfileView only. No scoring, filtering, prompt or fit use. | POL-13/POL-14 local collection implemented; APP-08, EXT-06/08 and EXT-07/V3C open. Descriptive only; no medical inference. |
| `styleType` archetype | Explicit optional trimmed text, owner profile and M2 lifecycle. Onboarding Vibe is an explicit local/request context. Image scans do not supply it. | Home Vibe/Style DNA, Discovery aesthetic match, Stylist context and appearance completeness. | Validate catalog aesthetic mapping before expanding taxonomy, inference or weights. |
| `appearanceGoals` note | Explicit trimmed text, max 500 code points. Absent after clear. | Stylist prompt context. | Independent of the E4 structured collection. |
| `structuredGoals` | E4 owner-authored goals, optional priority and date, explicit status, and user completion semantics. | Available in authoritative ProfileView. No prompt or scoring consumer. | POL-15 remains open for precedence, learning, revision history, and Decision Engine consumption. |
| Preferred occasions, colors, materials, fit and aesthetics | Owner occasion list and approved additive event sync. Discovery accepts existing supported preference inputs, including mapped legacy fields. | Occasion scoring and metadata-grounded scoring for supported Discovery fields. | Validate metadata coverage and scope of explicit request overrides before adding collection fields. |
| Dislikes and `maintenancePreference` | User-authored text and optional low/medium/high category. Unset stays unknown. | Stylist context. No general hard exclusion or maintenance-time rule. | POL-17/18. Define compatibility, measurable time and precedence. |
| `maxBudget` and request catalog cap | Explicit optional number, zero preserved. Discovery Complete Looks has a separate INR request cap. | Existing profile context and independent request catalog-total filter. | POL-09 affordability policy remains pending. |
| `minBudget`, `budgetCurrency` | E6B owner-authored general shopping bound and optional declared currency. | Profile display and existing Stylist context. | POL-07/08 collection implemented. Future eligibility needs approved currency comparability and offer metadata. |
| `dailyStylingMinutes`, `weeklyMaintenanceMinutes` | E6B explicit daily preparation and weekly upkeep limits, independent of qualitative maintenance preference. | Profile display and existing Stylist context. | POL-17 collection implemented. POL-18 precedence and any future compatibility rules remain open. |
| Lifestyle, occasion and dated event | E6A structured routine is durable. Current request and owned events retain separate lifetimes. Today uses the existing UTC date boundary. | Existing occasion-aware outfit context and scoring. | POL-16/18. Approve recurring context or duration semantics before expanding. |
| Weather location, forecast and timezone | Coarse user setting or explicit current request. Existing timestamped forecast and cache TTL. Missing weather stays absent. | Home and outfit weather compatibility; Stylist context. | Validate freshness, location scope and clothing metadata. No new collection or provider assumed. |
| Wardrobe availability, fit and exclusions | Owner wardrobe, item metadata and explicit request requirements. Fit confidence belongs to the item. | Eligibility, existing fit scoring and candidate filtering. | POL-17/18. Validate coverage and precedence before new constraints. |
| Saved looks, feedback and learning signals | Owner-scoped saved records and feedback events. Local learning signals remain separate from explicit preferences. | Saved looks supply existing soft preferences. Outfit feedback can influence existing scoring. A hydration read creates no style-selection signal. | Approve any promotion into profile preferences, evaluation windows, decay and reset policy before adding learning. |

Input role matters. Wardrobe availability and the explicit Discovery INR cap are current filters. Face shape and supported style/occasion or catalog preferences can supply compatibility weights. Core geometry gates Hairstyle reuse. Goals, maintenance and profile budget are context. No attribute is promoted into a new decision role by this handoff.

### G6 field lifecycle and consumer matrix

The field inventories below use the existing [Profile API](../api/PROFILE_ONBOARDING_API.md) and [Appearance contract](../implementation/APPEARANCE_SCAN_DATA_CONTRACT.md) for wire shapes, canonical options and per-field validators. **Implemented** means the local contract is wired. **Partial** means a narrower use is available. **External** means the relevant provider, PostgreSQL or browser acceptance remains in the [EXT register](../../CURRENT_STATE.md#consolidated-external-verification-register-module-2-g6).

**Shared write rules.** The durable owner profile is projected by GET, accepted PATCH and auth-embedded ProfileView. Omission preserves. Null removes a scalar and its active evidence. A collection can record an explicit empty value where its contract allows it. False is known absence and zero is a valid budget or time. Physical centimetres require positive finite numbers. Normalized repeats preserve version and evidence. Versioned edits reconcile on the owner row, and stale writes return 409. Structured goal operations use their separate versioned envelope. Manual edits record user provenance where applicable, with unknown confidence. An accepted image estimate keeps its run evidence and adds acceptance time. Correction uses user provenance. The six-scalar explicit action and gated history registry remain limited to the original fields.

| Subject and fields | Collection, authority and lifetime | Validation, update and evidence | Projection, Flutter and actual use |
|---|---|---|---|
| 1 · Baseline and six M1 scalars: `faceShape`, `hairType`, `hairDensity`, `skinTone`, `bodyType`, `styleType` | Manual owner baseline in durable `style_profile`. Initial/Hairstyle may reconcile supported face, skin and body observations; guest previews remain temporary. | M1 registry, including rectangular alias, canonical shade codes and body categories. Six-field confirmation, correction and clear are independently versioned; freshness and manual protection apply. | Profile, Style DNA and approved Stylist scalar context. Face shape drives existing Hairstyle/Grooming rules. Style archetype supplies existing Discovery matching. Skin/body and hair have no new ranking. External provider quality remains partial. |
| 1 · Face geometry and G1 `foreheadHeightCategory`, `jawlineShape`, `chinShape`, `cheekboneProminence` | MediaPipe geometry in shared `facial_profile` and run observations. The four G1 fields are separate durable manual scalars in `style_profile`. | Geometry carries per-subject capture, status and quality, with abstention and redacted raw snapshots. G1 uses independent server options and manual evidence. | Public facial endpoint and existing Hairstyle reuse gate use core geometry. G1 appears in Current appearance and ProfileView. Detailed geometry ranking, true forehead and anatomical cheekbone width remain unsupported. |
| 1 · E2A/G2 hair: `hairTexture`, `hairLengthCategory`, `hairColor`, `hairlineBoundaryShape`, `currentHairstyleId`, `hairCoveragePattern`, `hairGrowthDirection`, `cowlickPresent`, `hairLengthCm` | Manual durable `style_profile`, Current appearance. Supported E2B estimates stay in run observations until explicit E2C review. | Server choices/catalog IDs; nullable bool; 300 cm maximum. Length category and measurement are independent. Review accepts supported fields only. | ProfileView/current appearance selectors and evidence. G2 values are profile-only. No measured-length or coverage inference or styling rule. |
| 1 · E2A/G2 beard: `beardPresent`, `currentBeardStyleId`, `beardDensity`, `beardColor`, `beardLengthCategory`, `beardCoveragePattern`, `beardGrowthDirection`, `beardLengthCm` | Manual durable `style_profile`. Supported run estimates are separately reviewed. Desired Beard style, density and color belong to the existing journey request. | Server choices/catalog IDs; nullable presence; 150 cm maximum. False atomically clears the seven dependent fields and evidence. Image review requires acknowledgement when clearing existing details. | Current appearance and ProfileView expose current state. Legacy Beard uses request values with existing eligibility and style preference rules. G2 adds no decision input. |
| 1 · E3A/G3 skin: `skinUndertone`, `skinSurfaceAppearance`, `skinVisibleTexture`, `skinToneEvenness` | Manual durable `style_profile`. Separate from observed baseline `skinTone`. | Server-owned descriptive codes, manual evidence, sparse clear. These descriptors carry no clinical inference. | Skin and Body editor and ProfileView. G3 descriptors have no extraction or recommendation consumer. |
| 1 · E3A/G3 body: `bodyShape`, `heightCm`, `shoulderWidthCm`, `chestCircumferenceCm`, `waistCircumferenceCm`, `hipCircumferenceCm`, `neckCircumferenceCm`, `upperArmCircumferenceCm`, `thighCircumferenceCm`, `inseamCm`, `armLengthCm`, `torsoLengthCm`, `torsoLegProportion`, `shoulderSlope`, `usualPostureAppearance`, `bodyProportions` | Manual durable `style_profile`; ratios are derived on read. Supported body type/shape image estimates are separate run values. | Server codes and positive finite manual cm. Ratios require both valid operands and disappear after clearing either. E3C selective review applies only to supported observations. | Skin and Body editor and ProfileView. G3 measures, posture and proportions are profile-only. No size conversion, automatic shape inference or new fit rule. |
| 2 · `appearanceGoals`; `structuredGoals` including category, subject, outcome, priority, date, criteria, status and G4 `desiredChanges`, `preserveCharacteristics`, `acceptableTradeoffs` | Independent durable owner note and `structured_goals` list in preferences. The note also has an existing guest-local entry path. | Trimmed 500-character text; up to 20 structured goals; validated category/subject/date/status and server-owned IDs/timestamps. Explicit edit/remove and clear. Completion is authored. | Preferences note and Structured goals editor. Note enters existing Stylist context. Structured goals are profile-only. POL-15 remains open for precedence/history. |
| 3 · E5A preferences: `preferredAesthetics`, `dislikedAesthetics`, `preferredColors`, `dislikedColors`, `preferredMaterials`, `excludedMaterials`; G4 `preferredPatterns`, `dislikedPatterns`, `preferredGarmentCategories`, `excludedGarmentCategories` | Owner edits or approved E7B accept for the original positive groups only; durable `explicit_style_preferences`. | Published canonical options, normalized lists and opposite-group conflict validation. Null and empty list clear a group explicitly. Legacy fallback remains group-specific. No per-value review provenance. | Style identity editor and ProfileView options. Existing E5B positive preferences affect Discovery/Home. E5A six groups feed Stylist context. G4 groups are profile-only. POL-19 remains partial. |
| 3/4 · `clothingSizes`, `preferredFitsByCategory`, legacy fit and wardrobe items/wear | Manual sizes and preference fit live in durable preferences. Inventory/wear use separate owner rows; guest wardrobe follows its own local/conversion path. | Category/size system/label and optional brand, existing canonical fit codes, explicit clears, no cross-system conversion. Wear keeps original and recorded times. | Skin and Body editor projects contextual sizes/fits. Actual availability, item fit and approved legacy/request inputs retain existing Outfit behavior. New manual sizes and category fit supply no automatic eligibility rule. |
| 4 · `preferredOccasions`, `dislikes`, `maintenancePreference`, E6A `dailyRoutine`, `workEnvironment`, `regularActivities`, `comfortRequirements`, `dressRequirements`, `lifestyleNote` | Owner Preferences and existing occasion sync; durable preferences and nested lifestyle. Existing guest context lives separately. | Canonical lifestyle options, bounded text and explicit group clears. Occasions are normalized by the server and may be explicitly empty. No inference from environment or routine. | ProfileView and Preferences. Existing Stylist context reads lifestyle and notes; occasion-aware ranking keeps existing paths. No new dress or comfort enforcement. |
| 4 · `minBudget`, `maxBudget`, `budgetCurrency`, `dailyStylingMinutes`, `weeklyMaintenanceMinutes`, G4 `appearanceBoundaries`, `practicalRestrictions` | Owner Practical constraints; durable preferences. Shopping context stays separate from Discovery request caps. | Bounded amounts and minutes, declared supported currency, range and currency-change validation, zero retained. G4 notes are trimmed 500-character values with blank/null clear. | ProfileView and editor. E6B amounts/time feed existing Stylist context. G4 notes have no prompt or enforcement. POL-07/08 collection implemented; POL-09/17/18 remain open where applicable. |
| 4 · Current occasion, dated events, weather location/timezone and forecast, Discovery INR cap | Explicit request overrides, owner event rows, durable coarse settings and temporary provider results. | Existing event/time, coordinate and IANA rules; forecast TTL; separate request cap. Canonical location clear takes precedence over legacy location aliases. | Event/Today, Discovery Complete Looks, Weather settings and Stylist. Existing occasion/weather context and INR catalog total filtering. Temporary current activity, occasion dress code, available styling time and occasion budget have no compatible request contract. |
| 5 · `attributeEvidence`, independent facial subjects and image observations | User, image and derived provenance in `style_profile` or owner runs. Guest run results remain temporary. | Source/run/time/method, unknown confidence unless supported, subject-level abstention. Manual evidence and accepted estimate evidence are distinguishable. | Profile/E2C/E3C reviews, public facial projection, run detail. Current evidence supplies display and approved freshness/reuse. Raw coordinates stay internal. |
| 6 · Corrections, current clears, history and saved recommendations | Current effective fields in `style_profile`; run and saved snapshots remain owner-scoped records with separate lifetimes. | Versioned correction and selective acceptance, stale/foreign/expired checks, no read promotion. History remains separately gated at revision 0042. | Profile actions, scan reviews and Saved Looks. Historical snapshots can reflect an earlier state after current clears. No public audit history. |
| 7 · Discovery events, feedback, saved looks, wear, Stylist signals, Journey activity | Existing owner/guest ledgers and owner records. Device mirrors are session-scoped. | Replay identity and timestamp controls. Active favorite transitions require persisted owner attribution and current metadata. Unavailable/deleted targets and reversals remove support. | Internal evidence, current consumer gates and operational Journey display. Clicks, impressions, offers, saved looks, wear and activity are outside E7B suggestion eligibility. |
| 7 · `learningControls`, suggestion/dismissal/removal state | Durable owner control and private suppression keys in JSONB; candidates derived on read. | Versioned explicit actions, cutoff moves forward, three eligible targets in 90 days, bounded query, acceptance persists as explicit choice. | Profile learning controls and Style identity review. Existing behavioral consumers respect applicable gates. Explicit choices and G4 fields survive resets and expiry. Retention, erasure, accepted-value provenance and offline reconciliation remain partial. |

### G6 cross-feature access

| Feature | Existing reads, collection and overrides | Current decision use and limitation |
|---|---|---|
| Home and Style DNA | Profile baseline and effective values, existing saved-look and weather paths; profile values hydrate display. | Baseline display and existing For You inputs. G1–G4 additions have no Home rule. |
| Discovery and For You | Explicit E5B groups, inventory context, occasion and existing inferred affinity with E7C gates. Search/category filters and catalog cap are request-local. G5 captures Shop clicks. | Existing filters and ranking. G4 pattern/category groups remain available only in Profile. |
| AI Stylist | Fresh owner profile and E6C context, existing wardrobe/saved-look projection, conversation/guest context and temporary weather/occasion. | Existing prompt data only. Structured goals, G4 notes/selections, detailed geometry and G1–G3 additions do not enter the prompt. |
| Wardrobe, Outfit and Today | Owner item availability, wear and feedback, existing item/fit fields, saved/occasion/weather context. Outfit supports explicit request picks and overrides. | Existing eligibility, compatibility and gated behavior. Manual centimetres and contextual sizes have no conversion or fit rule. |
| Profile and Preferences | Owner ProfileView, versioned editors and review routes; cached fallback is display data. | Collection, display and explicit edit/review. G6 preserves normalized accepted occasions and rejects an acknowledgement below the submitted appearance version. |
| Initial Scan and Hairstyle | Supported scan observations, fresh accepted face/core geometry where eligible, request mode and desired style context. Guest scans stay ephemeral. | Existing classification and hairstyle rules; profile reuse creates no observation. G1/G2 manual fields do not drive ranking. |
| Beard and Grooming | Existing face/profile reuse, optional Beard-request desired style/density/color, saved recommendations. | Existing face/style rules. Current beard data and desired journey choices remain separate. |
| Skin and Body analysis | Body capture to typed run observations and optional owner selection/correction. Measurements and sizes enter through manual editor. | Current profile changes only through approved reconciliation/review. No extrapolation from silhouettes to measures or size. |
| Style Journey | Operational activity days and existing summary/signal paths, with auth ownership. | Summary/streak display, no goal completion, user personality or durable preference inference. |

## E5B — Explicit style preference consumers

One read view, `ExplicitStylePreferences` (`backend/app/domain/style_preferences.py`), projects the six stored groups into consumers. Each group is unknown (key absent), explicitly cleared (empty tuple), or a tuple of canonical IDs. A cleared group never falls back to a legacy alias, saved look, feedback or wardrobe-derived value.

| Consumer | preferredAesthetics | dislikedAesthetics | preferredColors | dislikedColors | preferredMaterials | excludedMaterials |
|---|---|---|---|---|---|---|
| Discovery/Home `/v1/discovery/for-you` | Existing aesthetic scoring term | Context only, no term | Existing color scoring term | Context only, no term | Existing material scoring term | Context only, no term |
| AI Stylist authenticated | Prompt context (labelled) | Prompt context | Prompt context | Prompt context | Prompt context | Prompt context |
| Profile / Preferences | Read/write (E5A) | Read/write | Read/write | Read/write | Read/write | Read/write |
| Outfit / Today | Not read | Not read | Not read | Not read | Not read | Not read |
| Hairstyle, Beard, Grooming, Skin/Body | Not applicable | Not applicable | Not applicable | Not applicable | Not applicable | Not applicable |
| Style Journey | Not read | Not read | Not read | Not read | Not read | Not read |

Precedence and invariants:

1. A present explicit group wins over the legacy same-field representation, including when it is empty. Clearing does not restore legacy values.
2. Request-level Discovery preferences keep their existing precedence over stored profile values for the fields they already supported. E5A adds no new request override.
3. Authenticated consumers use owner-scoped authoritative state. Guest contexts never query repositories and carry request/local-session values only.
4. Inferred signals (saved looks, feedback, learning, wardrobe ownership) are never promoted into explicit style preferences.
5. Contradictions (one value preferred and disliked/excluded) are rejected at write time; no read-time reconciliation is invented.
6. Absent groups stay neutral: they add no score, no reason and no penalty.

**Missing enforcement policy:** `dislikedAesthetics`, `dislikedColors` and `excludedMaterials` are context only. Discovery neither penalizes nor filters matching products, and no outfit, appearance or Journey path consumes them. Hard exclusion or negative scoring requires a separate approved decision with metadata coverage; E5B does not claim enforcement.

**Non-applicability:** clothing color, material and aesthetic preferences are not inputs to facial geometry, Hairstyle, Beard or General Grooming. Those paths keep their existing appearance evidence, suitability and catalog rules.

## E6A — Structured lifestyle and everyday requirements (stored only)

E6A introduces owner-authored lifestyle descriptors under `UserState.preferences.lifestyle` (`dailyRoutine`, `workEnvironment`, `regularActivities`, `comfortRequirements`, `dressRequirements`, `lifestyleNote`) and `ProfileView.lifestyleOptions` (`backend/app/domain/lifestyle.py`).

| Consumer | Status in E6A |
|---|---|
| Profile / Preferences | Read/write (owner-scoped, version-guarded sparse PATCH) |
| Discovery/Home `/v1/discovery/for-you` | Not read (no scoring, filtering or context projection in E6A) |
| AI Stylist authenticated | Not read (prompt context unchanged in E6A) |
| Outfit / Today | Not read |
| Hairstyle, Beard, Grooming, Skin/Body | Not read |
| Style Journey | Not read |

E6A does not infer lifestyle from calendar, location, weather, wardrobe or saved looks, and does not translate lifestyle descriptors into FFO, occasion, fit or material categories. Consumer wiring remains deferred until E6B/E6C are separately authorized.
