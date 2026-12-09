# D0 — Eight-Stage Architecture Reconciliation

**Status:** Read-only investigation output. No code changes.
**Purpose:** Distinguish actual current architecture from proposed target architecture for the eight decision stages (ContextBuilder → CandidateGeneration → Filtering → Scoring → Ranking → Explanation → Recommendation → Feedback).

---

## 1. Current actual architecture (what exists in code)

The eight stages exist as **task-split implementations**, not as a unified engine. Each task (hairstyle, grooming, outfit, product, assistant) implements its own version of the stages.

```
Stage           Hairstyle/Grooming              Outfit                Product/Discovery     Assistant
1. ContextBuilder  analysis_rules.build_context()   outfits.derive_canonical_  personalization._resolve_   engine._context_summary()
                   analysis_rules.Personalization       outfit_recommendation()    context()               (string summary, not typed)
                   Context + personalization_context_to_decision_context()
2. CandidateGen    analysis_rules.generate_candidates() analysis_rules.generate_outfit_candidates() candidate_retrieval.RetrieveProductCandidates tools.recommend_*() → catalog looks
3. Filtering       analysis_rules.filter_candidates()   candidate_filters.filter_candidate() (products) candidate_filters.validate_criteria() Preference exclusion (excludedLookIds)
4. Scoring         analysis_rules.score_candidates()    analysis_rules.score_outfit_candidate()     personalization.score_product_candidate() _BOOSTS / _GROOMING_BOOSTS (code constants)
5. Ranking         analysis_rules.rank_candidates()     analysis_rules.rank_outfit_candidates()     personalization.rank_personalized_candidates() rank_outfit_candidates()
6. Explanation     analysis_rules.build_explanations()  outfits._to_recommendation() reasons       personalization.PersonalizationScoreBreakdown.match_reasons Catalog reasons + LLM text enrichment
7. Recommendation  analysis_rules.recommend_hairstyle() outfits._to_recommendation() → OutfitRecommendation for_you.ForYouPersonalizationResult engine.handle() → AssistantReply
8. Feedback        analysis_rules.build_feedback_context() analysis_rules.build_feedback_context() None None
```

**Key characteristics of current architecture:**
- No shared `DecisionContext` value object across all tasks (exists only in `analysis_rules.py` for hairstyle/grooming)
- Each task assembles its own context from different sources
- Outfit scoring pipeline (generate→score→rank→select) is reused verbatim across UC-16/28/29/30 (today, generate, save, compose)
- Hairstyle/grooming pipeline is a clean 7-stage implementation (no feedback stage wired)
- Product personalization is a separate 0–100 scoring system (not connected to outfit pipeline)
- Assistant is a dialogue orchestrator that calls tools, not a pipeline stage orchestrator

---

## 2. Proposed target architecture (per DECISION_ENGINE_ARCHITECTURE.md)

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
                                         Feedback ─────────┐
                                                           │
                                                   (into ContextBuilder)
```

**Stage definitions (from DECISION_ENGINE_ARCHITECTURE.md §5):**

| Stage | Responsibility | Forbidden from |
|---|---|---|
| 1. ContextBuilder | Assemble typed `DecisionContext` from input + user_id; decide what is relevant/stale/excluded | Decision logic, calling AI provider, persisting, returning more than needed |
| 2. CandidateGeneration | Produce candidate set from knowledge + AI output; validated against controlled vocabulary | Filtering, scoring, ranking, dialogue |
| 3. Filtering | Remove candidates that must not be shown (binary keep/drop, deterministic) | Assigning scores or reordering |
| 4. Scoring | Assign match score per candidate (weighted signals, config-driven) | Deciding final order, generating candidates, calling AI per-candidate |
| 5. Ranking | Order scored candidates into final list | Re-scoring, changing scores, filtering |
| 6. Explanation | Produce human reasons grounded in score signals | Generating new candidates, claiming unknown knowledge |
| 7. Recommendation | Assemble typed deliverable (DTO-shaped result) | Re-running pipeline, persisting, constructing HTTP/Flutter content |
| 8. Feedback | Accept user feedback; translate to typed learning signals | Writing history itself, over-correcting, storing raw comments |

**Operating modes:** Rules-first (always works); LLM-enriched (AI suggests candidates + rewrites explanation text only; degrades to rules-only).

**Decomposition:** One thin orchestrator + small stateless stages. No giant class. Config-driven business rules (`business_rules.py`).

---

## 3. Reconciliation: current vs proposed

| Aspect | Current actual | Proposed target | Gap |
|---|---|---|---|
| Shared DecisionContext | Not shared (per-task context assembly) | Single immutable `DecisionContext` read by all stages | Build shared typed context (D1) |
| Pipeline orchestrator | Per-task handle()/derive_with_reason() | Thin `Pipeline` composing stages | Introduce pipeline orchestrator (after folder skeleton) |
| Business rules | Code constants (_BOOSTS, _CANDIDATE_*_MAX, etc.) | Config-driven `business_rules.py` | Extract weights to config (requires approval) |
| AI confinement | LLM text enrichment in engine.py | AIProvider port; text-only enrichment | Already partially satisfied (BA-8) |
| Knowledge access | CatalogKnowledgeSource (in-code) | KnowledgeSource port (replaceable) | Already satisfied |
| Weather | WeatherProvider port in today.py | WeatherProvider port (non-authoritative hint) | Already satisfied |
| Feedback | build_feedback_context() (read-only) | Feedback → typed signal → ContextBuilder (next run) | Already partially satisfied |
| Stages per task | All tasks use subsets | Per-task composition | Already partially satisfied |
| File layout | app/ai/ + app/domain/services/ + app/application/ | domain/services/ pipeline files (engine, pipeline, intent, context, tools, filters, scoring, ranking, explanation, recommendations, feedback, analysis_rules, business_rules, ports) | Folder skeleton not created (DECISION_ENGINE_ARCHITECTURE §7 banner stale per §1 which says implemented) |

---

## 4. Duplication analysis

**Outfit scoring duplicated across call sites** — same `score_outfit_candidate()` / `rank_outfit_candidates()` / `generate_outfit_candidates()` / `select_best_outfit_candidate()` used by:
- `engine.py` (assistant outfit path, inline scoring loop)
- `tools.py` (derive_canonical_outfit_recommendation)
- `outfits.py` (GenerateOutfit.derive_with_reason)
- `today.py` (_derive_today_look)
- `outfits.py` (SwapOutfitSlot, ComposeOutfits)

**This is acceptable duplication** — it's the same functions called from different use cases, not reimplemented logic. No second engine exists.

**Context assembly duplicated** — each task resolves occasion/vibe/fit/palette/profile independently:
- `tools.py` derive_canonical_outfit_recommendation() resolves profile/vibe/occasion/fit/palette
- `today.py` _derive_today_look() resolves event/occasion/vibe/fit/palette/weather
- `outfits.py` GenerateOutfit resolves occasion/fit/palette/preferred_item_ids
- `engine.py` _context_summary() builds string summary

**This is a real gap** — no shared typed context means inconsistent resolution across tasks.

---

## 5. Dependencies

Current dependencies flow:
```
API routers → application use cases → domain services + ports → infrastructure adapters
```

Proposed (per DECISION_ENGINE_ARCHITECTURE §3):
```
API routers → application use cases → Decision Engine (domain/services) → ports (KnowledgeSource, WeatherProvider, repositories)
```

Engine must remain pure domain (BA-3): no FastAPI, SQLAlchemy, HTTP, env reads, or config imports.

---

## 6. Required future work

1. **D1:** Define shared typed `DecisionContext` covering all seven User Model subjects + appearance + knowledge snapshot
2. **D2–D7:** Implement per-stage pure functions (context, candidates, filter, score, rank, explain, recommend) as reusable modules
3. **D8:** Shared contracts, eligibility enforcement, evidence traceability, failure behavior
4. **Folder skeleton:** Create `domain/services/{engine,pipeline,context,tools,filters,scoring,ranking,explanation,recommendations,feedback,business_rules,ports/external.py}`
5. **Stage-by-stage migration:** Keep existing tests green while introducing pipeline

---

## 7. Proposed package ownership

| Package | Stage(s) | Owner | Dependencies |
|---|---|---|---|
| D1 | ContextBuilder | Module 4 | Module 2 repositories, Module 3 KnowledgeSource |
| D2 | CandidateGeneration (appearance) + Filtering | Module 4 | Module 3 corpus access, Module 2 style_profile |
| D3 | Scoring (fashion) + Ranking | Module 4 | Module 3 FFO access, Module 2 wardrobe |
| D4 | Scoring (personalization) | Module 4 | Module 2 preferences, Module 3 FFO bridge |
| D5 | Filtering (context) + Scoring (weather/occasion) | Module 4 | WeatherProvider port, Module 2 events |
| D6 | Recommendation | Module 4 | All D1–D5 outputs |
| D7 | Explanation | Module 4 | Score breakdowns, catalog reasons |
| D8 | Feedback + shared contracts | Module 4 | Module 2 learning, Module 3 receipts |

**Recommendation:** Smallest coherent architecture = one `DecisionContext` (D1) + reuse existing stage implementations (D2–D7 are already implemented per-task) + shared contracts (D8). Do not build eight new services; consolidate existing stage functions behind a shared context and thin orchestrator.
