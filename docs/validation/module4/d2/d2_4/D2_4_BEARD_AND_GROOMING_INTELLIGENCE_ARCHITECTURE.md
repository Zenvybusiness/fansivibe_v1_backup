# D2.4 Beard and Grooming Intelligence Architecture

## 1. Outcome Classification

**Outcome B — D2.4 INTERNAL BEARD AND GROOMING EVALUATION FOUNDATION COMPLETE — REAL CONSTRUCTION AND COMPATIBILITY EVALUATION BLOCKED**

## 2. Layered Architecture

- **Pure-Domain Evaluator (`backend/app/domain/services/grooming_evaluation.py`):**
  - Zero forbidden imports (`fastapi`, `sqlalchemy`, `httpx`, `app.application`, `app.infrastructure`).
  - Reuses D1 (`DecisionContext`, `ContextBuildResult`, `KnowledgeResolver`, `CombinedDecisionInput`), D1.4B (`evaluate_grooming_from_combined_input`), D2.1 (`AppearanceResolvedInputBoundary`, `DimensionEvaluation`, 11 statuses, 5 gap categories), and D2.2 (`FacialEvaluationInputBoundary`, `evaluate_facial_relationships_pilot`).
  - Projects `BeardGroomingInputBoundary` (8 beard attributes + `beard_details_cleared` + goals/preferences) via `build_beard_grooming_input`.
  - Evaluates each grooming candidate across 12 explicit dimensions without computing a unified numerical beard suitability score or altering `grooming_rules._GROOMING_BOOSTS` ranking.
- **Internal/Test-Only Application Composition (`backend/app/application/grooming_evaluation.py`):**
  - `evaluate_grooming_intelligence_internal` wires `ContextBuildResult` + `resolve_domain_knowledge(..., domain="grooming")` + `CatalogKnowledgeSource` into `evaluate_grooming_intelligence`.
  - Not wired to customer-facing FastAPI endpoints (`POST /v1/analysis/grooming`, `POST /v1/analysis/grooming/ephemeral`), `CreateGroomingRun`, `EphemeralGroomingAnalysis`, or dormant `grooming_guidance.py`.
  - All 7 K8–K14 production gates remain dormant (`None`).
