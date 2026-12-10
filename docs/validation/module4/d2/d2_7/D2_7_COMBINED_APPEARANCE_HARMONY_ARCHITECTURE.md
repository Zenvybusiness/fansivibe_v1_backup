# D2.7 — Combined Appearance Harmony Architecture

## 1. Purpose and Scope

D2.7 implements the internal/test-only **Combined Appearance Harmony** composition layer (`backend/app/domain/services/combined_appearance_evaluation.py` and `backend/app/application/combined_appearance_evaluation.py`) without altering production recommendation scoring, ranking, or customer-facing APIs.

## 2. Pure-Domain vs Application Separation

- **Pure-Domain Composition (`backend/app/domain/services/combined_appearance_evaluation.py`):**
  - Verified pure Python (BA-3: 0 forbidden imports — no FastAPI, SQLAlchemy, HTTP, `os`, `pathlib`, `app.application`, or `app.infrastructure`).
  - Reuses `ContextBuildResult`, `DecisionContext`, `ResolutionTrace`, `CombinedDecisionInput`, `AppearanceResolvedInputBoundary`, `DimensionEvaluation`, and the D2.2–D2.6 evaluators (`evaluate_facial_relationships_pilot`, `evaluate_hairstyle_intelligence`, `evaluate_grooming_intelligence`, `evaluate_skin_appearance_intelligence`, `evaluate_body_appearance_intelligence`).
  - Enforces shared owner/snapshot consistency (`verify_shared_context_consistency`), optional domain applicability (`CombinedAppearanceRequest`), non-scoring explicit outcome collections (`CombinedAppearanceOutcomeSummary`), non-additive maintenance boundaries (`CombinedPracticalAndPreferenceSummary`), and mixed-result authorization without eligibility widening (`CombinedAuthorizationSummary`).
- **Application Composition (`backend/app/application/combined_appearance_evaluation.py`):**
  - Internal/test-only entry point `evaluate_combined_appearance_internal`.
  - Accepts either `ContextBuildResult` or `SharedDecisionSession` (reusing `for_task_request` for D1.5 task-request trace reisolation).
  - Resolves per-domain FFO knowledge via `resolve_domain_knowledge` (`hair`, `grooming`, `color`, `garment`) from the exact same scoped `ContextBuildResult` and `CatalogKnowledgeSource`.
  - All 7 K8–K14 production gates remain `None` (dormant); no FastAPI router or Flutter screen is wired.

## 3. Explicit Non-Goals Preserved

- No invented cross-domain fashion rules, hair–beard balancing formulas, skin-tone color lookup tables, or garment fit allowances.
- No aggregate attractiveness score, numerical harmony weights, or combined suitability percentage.
- No eight-stage recommendation orchestrator (deferred to later packages).
