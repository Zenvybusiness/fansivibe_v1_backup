# AUDIT-03 — Systems and Subsystems (S01–S24)

**Source Spec:** `docs/expected_product/D03_SYSTEMS_AND_SUBSYSTEMS (1).md` + `systems/01–08`.  
**Caveat:** D03 header explicitly states it is *reconstructed from recovered discussion summary; original full response unavailable*. `D05/01_FEATURE_INVENTORY.md` references *204 subsystem responsibilities*, while verbatim original subsystem IDs are unavailable in D03; this audit maps S01–S24 at system level against verified repository modules without inventing missing subsystem IDs.

| System | Name | Authoritative Owner (Expected) | Key Repository Modules | Impl | Verif | Key Finding / Gap |
|---|---|---|---|---|---|---|
| **S01** | Identity & Account | Identity & auth records | `routers/auth.py`, `application/auth.py`, `infrastructure/auth.py`, `Users`, `UserSession` | PARTIAL | NOT VERIFIED | Auth isolation/erasure DB tests blocked in this env |
| **S02** | Customer Profile | Explicit profile & preferences | `routers/users.py`, `domain/style_preferences.py`, `UserState` | PARTIAL | **FAIL/BLOCKED** | `outfits.py` conflict violates `disliked_colors` policy |
| **S03** | Appearance | Appearance attributes | `facial_profile.py`, `mediapipe_face_adapter.py`, `vision_appearance_adapter.py`, `UserAttributeHistory` | PARTIAL | NOT VERIFIED | R9Q-D: face proportions collection-only; physical camera unverified |
| **S04** | Intention & Context | Active task context | `routers/events.py`, `domain/owner_context.py`, `UserEvent`, `ScanStylistContext` | PARTIAL | NOT VERIFIED | Cross-tab restoration unverified live |
| **S05** | Wardrobe | Owned items | `routers/wardrobe.py`, `application/wardrobe*.py`, `WardrobeItems`, `WardrobeCategories`, `Colors`, `Materials` | PARTIAL | PARTIAL | WD-CLOSE-04 open P1s; `0046` downgrade safety restriction |
| **S06** | Fashion Knowledge | Fashion knowledge records | `backend/app/data/ffo/*`, `dev_knowledge/` (archive-only, 1,002 docs), `knowledge_gates.py` | PARTIAL | PARTIAL | Overlay docs remain **draft / non-rankable** for customer boundary |
| **S07** | Visual Catalogue | Visual references | `fashion_catalog_seed.py`, `D06_D_ASSET_CLEARANCE_MANIFEST.json`, `Product` | PARTIAL | NOT VERIFIED | Authorized sourcing/image rights clearance incomplete |
| **S08** | Discovery | Discovery coordination | `routers/discovery.py`, `for_you.py`, `complete_looks.py`, `trending.py` | PARTIAL | BLOCKED | Trend observations absent; Flutter/DB checks blocked |
| **S09** | M2 User Intelligence | Derived customer understanding | `domain/services/personalization.py`, `context_builder.py`, `behavioral_evidence.py`, `learning_controls.py` | PARTIAL | FAIL/BLOCKED | No outfit-wear learning consumer; `outfits.py` conflict breaks benchmarks |
| **S10** | M3 Fashion Intelligence | Interpreted fashion knowledge | `ffo_retrieval.py`, `ffo_reasoning.py`, `ffo_compatibility.py`, `knowledge_resolver.py` | PARTIAL | PARTIAL | Face FFO retrieval closed; draft overlays non-rankable |
| **S11** | M4 Decision Engine | Evaluated decision results | `decision_composition.py`, `outfit_compatibility.py`, `candidate_retrieval.py`, `outfits.py` | **INCORRECT (broken)** | **FAIL** | **`outfits.py` merge conflict breaks syntax & import** |
| **S12** | M5 Quality & Improvement | Quality evaluation | `conclusion_admission.py`, `knowledge_gates.py`, `analysis_rules.py` | PARTIAL | NOT VERIFIED | No explicit `QG01`–`QG08` orchestrator found in `backend/app/` |
| **S13** | Workflow Orchestration | Workflow state & coordination | `decision_composition.py`, `ai/occasion_journeys.py`, `ai/interview_prep.py` | PARTIAL | **FAIL** | `interview_prep.py` fails import chain at `outfits.py:260` |
| **S14** | AI Stylist | Stylist coordination | `routers/assistant.py`, `ai/engine.py`, `ai/tools.py`, `ai/ollama_reasoner.py` | PARTIAL | **FAIL** | `ai/tools.py` fails import at `outfits.py:260`; live LLM unverified |
| **S15** | Home Experience | Home coordination | `decision_composition.py:494`, `home/` (41 dart files) | PARTIAL | NOT VERIFIED | Flutter runtime unverified |
| **S16** | Looks Management | Look records | `routers/looks.py`, `SavedLooks`, `Looks` | PARTIAL | PARTIAL | OUT-04 conditional acceptance; native/live media unverified |
| **S17** | Action & Maintenance | Action & maintenance records | `StylePreparationTask`, `StyleRoutine`, `StyleRoutineCheckIn`, `style_actions_outcomes.py` | PARTIAL | NOT VERIFIED | Live customer execution unverified |
| **S18** | Style Progress | Evidence-based progress | `routers/style_progress.py`, `style_unified_progress.py`, `StyleJourneyWeeklySnapshots` | PARTIAL | NOT VERIFIED | Live outcome synchronization unverified |
| **S19** | Feedback & Outcomes | Feedback & outcome evidence | `routers/feedback.py`, `FeedbackEvents`, `StyleOutcomeRecord`, `LearningSignals` | PARTIAL | NOT VERIFIED | Outcome→M2/M5 learning loop not proven end-to-end |
| **S20** | Data & Persistence | Persistence infrastructure | `infrastructure/db/*` (44 models), Alembic `0001`–`0051` | COMPLETE (schema) / PARTIAL (ops) | BLOCKED | PG16/18 not running in sandbox; `0007` missing; `0046` downgrade caveat |
| **S21** | Integration & Providers | External adapters | `genlook_tryon.py`, `weather.py`, `pixabay_provider.py`, `amazon_source.py`, `youtube_source.py`, `gdelt_source.py`, `storage.py` | PARTIAL | NOT VERIFIED | External API creds, live R2, live VTON, real retailer feeds unverified |
| **S22** | Application Runtime | Flutter/FastAPI runtime | `app/main.dart`, `app_router.dart`, `backend/app/main.py` | PARTIAL | **FAIL / BLOCKED** | Backend import broken (`outfits.py`); Flutter SDK absent |
| **S23** | Security & Privacy | Auth, isolation, privacy | `rate_limit.py`, `RateLimitBucket`, `personal_data_export.py`, `assessment_removal.py`, `privacy_controls.py` | PARTIAL | PARTIAL | `scan_stylist_context` fixed in `personal_data_export.py:21`; prod security audit/pen-test absent |
| **S24** | Production Operations | Deployment, observability, DR | `.github/workflows/ci.yml`, `backend/Dockerfile`, `docs/ops/*`, `telemetry/` | **PARTIAL** | **BLOCKED** | Staging infra proposal only; no active prod backups, KMS, alerting, or D08 thresholds |
