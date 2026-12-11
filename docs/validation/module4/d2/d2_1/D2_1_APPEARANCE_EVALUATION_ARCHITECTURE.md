# D2.1 Appearance Evaluation Architecture

## 1. D2 Execution Structure (Reconciled with D1→D2 Handoff)

- **D2.1 — Shared appearance evaluation foundation and bounded feasibility pilot** (this package — internal/test-only).
- **D2.2 — Face intelligence and supported facial feature relationships** (blocked on `APP-01..04`, `KE5` face representation / linked-completion route).
- **D2.3 — Hairstyle intelligence** (blocked on `KE6` hair review/publication, `K7`/`K8` authorization).
- **D2.4 — Beard and grooming intelligence** (blocked on `KE7` beard & grooming review/publication, `APP-05..07`, `K8` gate).
- **D2.5 — Skin appearance intelligence** (blocked on `APP-08` non-medical boundaries, unassigned future skin knowledge expansion).
- **D2.6 — Body appearance intelligence** (blocked on `POL-13/14`, unassigned future body knowledge expansion).
- **D2.7 — Combined appearance harmony** (depends on D2.2–D2.6, `POL-15`, `POL-18`).
- **D2.8 — Combined appearance decision quality verification**.

## 2. Module Boundaries Preserved

- **Module 2 (Personal Information):** Resolved once by `ContextBuilder` into immutable `DecisionContext`. Projected read-only via `build_appearance_input_boundary` into `AppearanceResolvedInputBoundary`. No second `AppearanceProfile` or User Model created.
- **Module 3 (Fashion Knowledge):** Resolved via `KnowledgeResolver` + `resolve_domain_knowledge` with fail-closed `TrustedKnowledgeAuthorization`. Authoritative corpus (489 docs: 66 published, 9 reviewed, 414 draft) untouched.
- **Module 4 (Appearance Decisions):** Pure-domain evaluation in `backend/app/domain/services/appearance_evaluation.py`; internal/test-only composition in `backend/app/application/appearance_evaluation.py`.

## 3. Non-Activation & Separation

- Zero customer endpoints modified or wired.
- All 7 K8–K14 production gates remain `None`.
- Legacy `analysis_rules.recommend_hairstyle` and `grooming_rules.recommend_grooming` scoring (`_BOOSTS`, `_GROOMING_BOOSTS`), ranking, and reasons remain unchanged.
