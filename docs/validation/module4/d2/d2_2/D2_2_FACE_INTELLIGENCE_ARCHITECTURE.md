# D2.2 Face Intelligence Architecture

## 1. Completion Outcome

**Outcome B — D2.2 INTERNAL FACE EVALUATION FOUNDATION COMPLETE — REAL RELATIONSHIP EVALUATION BLOCKED**

## 2. Shared Layered Architecture

- **Module 2 (Personal Information):** Resolved once by `ContextBuilder` (`backend/app/domain/services/context_builder.py`) into `DecisionContext`, projected via `AppearanceResolvedInputBoundary` (`backend/app/domain/services/appearance_evaluation.py`), and further projected read-only into `FacialEvaluationInputBoundary` (`backend/app/domain/services/face_evaluation.py`).
- **Module 3 (Fashion Knowledge):** Resolved via `KnowledgeResolver` + `resolve_domain_knowledge` (`backend/app/domain/services/knowledge_resolver.py`, `backend/app/application/knowledge_resolution.py`) with fail-closed `TrustedKnowledgeAuthorization` and K6 `corpus.is_rankable` / `qualitative_rule_reviewed`.
- **Module 4 (Pure-Domain Face Evaluation):** `backend/app/domain/services/face_evaluation.py` (0 forbidden imports).
- **Module 4 (Internal/Test-Only Composition):** `backend/app/application/face_evaluation.py` (`evaluate_face_relationships_internal`).

## 3. Non-Activation & Separation

- Zero FastAPI routers or customer endpoints modified or wired.
- Legacy `analysis_rules.recommend_hairstyle` (`_BOOSTS`) and `grooming_rules.recommend_grooming` (`_GROOMING_BOOSTS`) preserved unchanged.
- All 7 K8–K14 production gates remain `None`; `APP-01..04` remain blocked; authoritative corpus (489 docs) untouched.
