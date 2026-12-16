# D2.8 — Final Shared Appearance Architecture

## 1. Layering & Dependency Direction (AST-Verified)

All D1 and D2 pure-domain services reside under `backend/app/domain/services/` and have **0** forbidden imports (`fastapi`, `sqlalchemy`, `httpx`, `requests`, `os`, `pathlib`, `app.application`, `app.infrastructure`):

- **D1 Foundation:** `decision_context.py`, `context_builder.py`, `knowledge_resolver.py`
- **D2.1 Shared Appearance:** `appearance_evaluation.py`
- **D2.2 Face:** `face_evaluation.py`
- **D2.3 Hairstyle:** `hairstyle_evaluation.py`
- **D2.4 Beard & Grooming:** `grooming_evaluation.py`
- **D2.5 Skin:** `skin_evaluation.py`
- **D2.6 Body:** `body_evaluation.py`
- **D2.7 Combined Harmony (+ D2.8 Binding Hardening):** `combined_appearance_evaluation.py`

Internal/test-only application composition modules reside under `backend/app/application/`:
- `decision_composition.py` (`SharedDecisionSession.for_task_request`), `knowledge_resolution.py` (`resolve_domain_knowledge`)
- `appearance_evaluation.py`, `face_evaluation.py`, `hairstyle_evaluation.py`, `grooming_evaluation.py`, `skin_evaluation.py`, `body_evaluation.py`, `combined_appearance_evaluation.py`

## 2. Authority & Persistence Invariants

- **Module 2 Authority:** `ContextBuilder` resolves personal information from `style_profile`, `preferences`, `facial_profile`, `skin_body_observations`, and `AppearanceProfile` into immutable `DecisionContext` + `ResolutionTrace`. No second persistent User Model exists.
- **Module 3 Authority:** `KnowledgeResolver` + `CatalogKnowledgeSource` keep operational catalogs distinct from FFO corpus knowledge (`489` docs).
- **Module 4 Scope:** Evaluates resolved information and knowledge in-memory; introduces **0** database schemas, **0** migrations (baseline `0042`), and **0** customer-facing endpoints.
- **Individual Evaluator Reuse:** `evaluate_combined_appearance_harmony` directly reuses `evaluate_facial_relationships_pilot`, `evaluate_hairstyle_intelligence`, `evaluate_grooming_intelligence`, `evaluate_skin_appearance_intelligence`, and `evaluate_body_appearance_intelligence` without duplicating evaluator logic.
