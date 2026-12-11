# D1.2 — Information Resolution Contract

**Status:** Implemented (D1.2 only; no D1.3 knowledge retrieval, no D1.4 consumer migration, no evaluator changes)
**Module:** `backend/app/domain/services/context_builder.py`
**Shared Context:** `backend/app/domain/services/decision_context.py`
**Branch:** `module4-decision-engine` (based on `checkpoint-d0-kp6`, `20b433cc23fe2ddf8e533a695e1e9e572cef11d9`)

---

## 1. Architecture & Boundaries

`ContextBuilder` in `backend/app/domain/services/context_builder.py` is the pure-domain Stage-1 information resolver for Module 4.

- **Pure domain (BA-3):** No FastAPI, no SQLAlchemy, no HTTP, no DB/repository I/O, no environment reads, and no hidden wall-clock calls (accepts explicit `evaluation_time: datetime | None`).
- **Deterministic:** Identical inputs and `evaluation_time` produce identical `ContextBuildResult(context=DecisionContext, trace=ResolutionTrace)`.
- **Preserves Module 2 & Module 3 boundaries:**
  - Does not become another User Model or create a second persistent store.
  - Does not independently collect appearance attributes, infer new attributes, or modify source observations.
  - Does not write `UserState` or persist temporary request constraints.
  - Does not retrieve or authorize fashion knowledge (D1.3).
  - Does not alter scoring, filtering, ranking, or customer-facing explanations.

---

## 2. Inputs & Outputs

- **Primary entrypoint:** `ContextBuilder.build(...) -> ContextBuildResult` (and `ContextBuilder.build_context(...) -> DecisionContext`).
- **Inputs:** `OwnerScope`, `style_profile`, `preferences`, `facial_profile`, run-scoped `observations` (`Mapping` or `HairBeardObservations` / `SkinBodyObservations`), `legacy_appearance` (`AppearanceProfile`), `saved_look_ids`, `favorite_product_ids`, `feedback_signals`, `wardrobe_item_ids`, `wardrobe_item_count`, `clothing_sizes`, `learning_controls`, `RequestContext`, `KnowledgeMetadataSnapshot`, `attribute_history_enabled=False`, `evaluation_time`, `appearance_max_age_days=0`, `weather_max_age_seconds=None`.
- **Outputs:**
  - `context: DecisionContext` — deeply immutable shared Stage-1 snapshot.
  - `trace: ResolutionTrace` — immutable structured trace of `FieldResolutionTrace` entries, `SignalResolutionOutcome` entries, `eligible_feedback_signals`, `excluded_feedback_signals`, `unresolved_policies`, and `limitations`.
