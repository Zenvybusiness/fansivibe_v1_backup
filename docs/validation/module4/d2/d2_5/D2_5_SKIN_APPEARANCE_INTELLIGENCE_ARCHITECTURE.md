# D2.5 — Skin Appearance Intelligence Architecture

## 1. Outcome Classification

**Outcome B — D2.5 INTERNAL SKIN APPEARANCE EVALUATION FOUNDATION COMPLETE — REAL FASHION RELATIONSHIP EVALUATION BLOCKED**

## 2. Pure-Domain & Application Layers

- **Pure-Domain Service:** `backend/app/domain/services/skin_evaluation.py`
  - AST-verified pure Python (0 imports from `fastapi`, `sqlalchemy`, `httpx`, `requests`, `os`, `pathlib`, `app.application`, or `app.infrastructure`).
  - Reuses `DecisionContext`, `ContextBuildResult`, `ResolutionTrace`, `AttributeEvidenceSnapshot`, `CombinedDecisionInput`, `ResolvedKnowledgeItem`, `AppearanceResolvedInputBoundary`, `build_appearance_input_boundary`, and `DimensionEvaluation`.
  - Projects the 5 existing skin attributes (`skin_tone`, `skin_undertone`, `skin_surface_appearance`, `skin_visible_texture`, `skin_tone_evenness`) into an immutable `SkinAppearanceInputBoundary` (`Mapping[str, SkinFieldState]`) without creating a new persistent `SkinProfile` or another information-resolution mechanism.
  - Evaluates 9 explicit non-scored `DimensionEvaluation` dimensions (`skin_tone_information`, `undertone_information`, `surface_appearance_information`, `visible_texture_information`, `tone_evenness_information`, `non_medical_boundary`, `skin_color_relationship`, `explicit_preference_alignment`, `evidence_and_uncertainty`) into `SkinCandidateEvaluation` and `SkinAppearanceResult`.
  - Enforces `score_influence = False`, `ranking_influence = False`, `explanation_influence = False`, and zero aggregate skin/beauty score.
- **Internal / Test-Only Application Composition:** `backend/app/application/skin_evaluation.py`
  - `evaluate_skin_appearance_internal` composes `resolve_domain_knowledge(..., domain="color", ...)` and `CatalogKnowledgeSource` with `evaluate_skin_appearance_intelligence`.
  - Not wired to any FastAPI router or customer-facing endpoint; all 7 K8–K14 production gates remain dormant (`None`).
