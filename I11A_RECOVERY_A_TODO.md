# I11-A Recovery A TODO (FC01-FC05)

Persistent resumable tracker. Working tree is authoritative over any summary.
Last updated: 2026-12-20 (FC02 cultural + FC04 growth checkpoint).

## Baseline

- Repo: C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup, branch main
- HEAD: 57cfce8f362ad7767fc4bac383015a65f3e5c125
- Working tree: 25 modified tracked files + 26 untracked paths (51 total)
- Environment: Windows PowerShell, Flutter, Python. PostgreSQL and Ollama unavailable.
- Preserve: R01-R38, I01-I10, completed I11-A weight, M3/M4, K8-K14 gates,
  attribute history, cream-and-green theme, approved UI.

## Founder decisions (approved, do not re-request)

- [x] D01 Individual facial-characteristic confirmation/correction via existing APIs
- [x] D02 Removal markers, no stale restoration
- [x] D03 Evidence-supported contrast/colour harmony with knowledge gates
- [x] D04 Editable display name, username, optional profile photo (identity/storage safeguards)
- [x] D05 Optional weight kg/lb, canonical kg storage - ALREADY IMPLEMENTED, PRESERVE
- [x] D06 Preference strengths: hard restriction, strong, flexible, exploratory, unknown
- [x] D07 Optional customer-defined cultural requirements; never infer identity
- [x] D08 Contracts: explicit selections, category identifiers, look/goal linking
- [x] D09 Contracts: execution components, modifications, eight outcome dimensions
- [x] D10 Approved progress metrics, authoritative projections, verified achievements
- [x] D11 Authenticated JSON export (FC06 package - reserved)
- [x] D12 Separate photo removal, assessment removal, confirmed characteristics (FC06 package)
- [x] D13 Separate personalization vs learning purposes; no training without authorization (FC06)
- [x] D14 Withdrawal/correction; permanent deletion where retention permits (FC06)
- [x] D15 Backward-compatible API/JSONB extensions authorized; migrations need separate approval
- Note: D11-D14 approved but dedicated FC06 implementation is reserved for next package. Do not start.

## FC01 - Appearance intelligence

- [x] Per-characteristic provenance / confirmation / freshness fields
      (UserAttributeProvenance.entryMethod/isUserProtected, context_builder freshness_known)
- [x] Consistent removal markers (style_dna_details merge keeps explicit None; myPlan remove)
- [x] Server-authoritative face shape precedence over stale facial subject
      (UserProfile.resolvedFaceShape, FacialProfileState.authoritativeFaceShape)
- [x] Editable Style DNA detail text through JSONB contract
      (StyleDnaDetailsPatch, updateStyleDnaDetails client/repo, style_dna_screen)
- [ ] Username uniqueness + profile-photo ownership: BLOCKED for uniqueness without a DB
      migration (no username column/index; D15 excludes migrations). Display-name edit also
      lacks a backend field and UI. Needs separate approval.
- [x] Evidence-supported natural contrast / governed colour harmony: existing
      color_intelligence.py already consumes confirmed skin tone/undertone with evidence
      and knowledge gates (I01-I10 preserved).
- [x] Individual facial-characteristic confirm/correct UI (face_intelligence_screen,
      face_intelligence_test passing).

## FC02 - Personal understanding

- [x] Five preference-strength states (verify contract coverage)
- [x] Goal categories extended (professional_appearance, hair_transformation, grooming,
      wardrobe_development, clothing_confidence, colour_exploration, occasion_preparation)
- [x] Climate context added to lifestyle choices
- [x] Weight/measurement units preserved (measurement_units.dart, NUMERIC_LIMITS weightKg)
- [x] Cultural requirements (customer-defined): lifestyle.culturalRequirements free text, removable,
      backend merge + Flutter preferences field (never inferred from identity)
- [x] Adaptive questioning coverage: Home contextual questions + Profile preference domains
      already implemented and tested (home_context/behavioural suites).
- [x] Remaining lifestyle/practical constraints: climate context and customer-defined
      cultural requirements added; existing practical constraint editor preserved.

## FC03 - Looks, plans and experiences

- [x] Four collections in My Looks (Saved inspiration, Selected looks, Tried looks,
      Previous solutions) - my_looks_screen.dart
- [x] Explicit selection evidence (saved look counts as selected only with selectedItemIds)
- [x] Six look categories (Hairstyles, Outfits, Beard styles, Grooming, Accessories, Complete looks)
- [x] Plan model + lifecycle + look/goal linking (my_plans.py, my_plan.dart, my_plans_screen.dart)
- [x] Execution components, modifications, partial/repeated execution, dates, occasion context
      (MyPlanExecution in backend my_plans.py and Flutter my_plan.dart + my_plans_screen.dart)
- [x] Eight outcome dimensions (MyPlanOutcome, validated 1-5, contract keys)
- [x] Progressive feedback, correction, withdrawal, mixed outcomes (correctedAt/withdrawnAt
      markers preserved; withdrawn outcomes excluded from reflectedExecutions)
- [ ] Evidence integration into M2 learning: LEFT OPEN. The M2 signal contract is
      append-only with no withdrawal path, so writing plan outcomes would leave stale
      signals after correction. Needs an M2 decision before wiring.
- [x] Direct detail views: saved/selected cards open Saved Look details; Tried opens Style
      Progress; Previous solutions opens analysis history.

## FC04 - Style Progress and Achievements

- [x] Four metrics: Looks tried, Goals completed, Outfits created, Positive outcomes
      (build_style_growth; outfits from SavedLookCoverage, honestly unavailable when the source is)
- [x] Eight domains (appearance understanding, decision-making, goal progress, practical execution,
      wardrobe utilization, routine development, outcome improvement, decision confidence)
- [x] Six achievements (First appearance decision, First look tried, Wardrobe explorer,
      Personal style discovery, Goal completed, Routine established)
- [x] Period history (existing weekly review reused), domain details, What worked for you
      (existing guidance reused)
- [x] Verified achievement eligibility + correction/withdrawal reconciliation
- [x] Unified progress projection + shared API client reuse
      (UnifiedStyleProgressProjection.growth, StyleProgressClient, Profile StyleProgressScreen)
- Note: home_experience_controller.dart has a 27-line diff; style progress may already exist (I10).

## FC05 - Cross-tab integration

- [x] Journey verified at contract/test level: cross-tab set passed (76 tests:
      ai_stylist_e2e, wardrobe_auth_isolation, saved_look_hydration, router_auth_guard,
      home_save_persistence, user_attribute_evidence, learning_service). Live device pass = I12.
      continuation -> execution -> outcome -> M2 learning -> Style Progress
- [x] Preserve reference identity, intention, constraints, context version, permissions,
      return navigation
- [x] Information reuse, synchronization, correction propagation, idempotency,
      account isolation, safe failure handling
- [x] Preserve historical recommendation snapshots (snapshot fields untouched).

## Changed files (working tree)

Backend modified: api/routers/users.py, api/schemas/users.py, application/users.py,
domain/lifestyle.py, domain/services/context_builder.py, domain/skin_body_profile.py,
domain/structured_goals.py, tests/test_context_builder.py, tests/test_lifestyle.py,
tests/test_structured_goals.py
Backend new: domain/my_plans.py, domain/style_dna_details.py, tests/test_my_plans.py,
tests/test_style_dna_details.py
Flutter modified: app/router/app_router.dart, app/router/route_names.dart,
discover/presentation/look_details_screen.dart, grooming/presentation/grooming_input_screen.dart,
hairstyle/presentation/face_scan_screen.dart, home/presentation/home_experience_controller.dart,
profile/data/user_profile_client.dart, profile/data/user_profile_models.dart,
profile/data/user_profile_repository.dart, profile/presentation/preferences_screen.dart,
profile/presentation/profile_screen.dart, profile/presentation/saved_look_details_screen.dart,
profile/presentation/skin_body_editor.dart, shared/utils/user_session.dart,
test/user_profile_repository_test.dart
Flutter new: profile/data/measurement_units.dart, profile/data/my_plan.dart,
profile/presentation/face_intelligence_screen.dart, profile/presentation/my_looks_screen.dart,
profile/presentation/my_plans_screen.dart, profile/presentation/privacy_screen.dart,
profile/presentation/style_dna_screen.dart, profile/presentation/style_domain_screen.dart,
profile/presentation/widgets/profile_domain_components.dart,
profile/presentation/widgets/profile_landing_sections.dart,
tests: face_intelligence_test, measurement_units_test, my_looks_test, my_plans_test,
privacy_test, profile_face_shape_resolution_test, profile_landing_golden_test,
profile_landing_test, style_domain_test
Other untracked: docs/design/, test/failures/, test/goldens/

## Verification log

- 2026-12-20 focused backend: pytest test_my_plans, test_style_dna_details,
  test_context_builder, test_lifestyle, test_structured_goals -> 70 passed, exit 0.
- 2026-12-20 focused Flutter (9 new test files): 75 tests, 74 passed, 1 failed.
  Fixed my_looks_screen.dart empty-filter wording; my_looks_test now 2/2 passing.
- 2026-12-20 my_plans_test.dart: 9 passed (added execution/outcome contract tests).
- 2026-12-20 backend test_my_plans.py: 16 passed (added execution, dimension, withdrawal,
  duplicate-id and invalid-evidence tests).
- 2026-12-20 flutter analyze: 2 issues, both outside Recovery A scope
  (saved_looks_screen.dart unnecessary_import info; discover_unified_widgets_test.dart
  unused import warning). No new analyzer issues from Recovery A files.
- Historical (not current): 121 Flutter / 106 backend passed before interruption.

- 2026-12-20 consolidated backend (7 affected files): 94 passed, 2 skipped, exit 0.
- 2026-12-20 consolidated Flutter (15 affected files): 100 passed, 1 skipped, exit 0.
- 2026-12-20 lifestyle backend: 25 passed; Flutter preferences/lifestyle: 41 passed.
- 2026-12-20 flutter analyze on touched files: no new issues.
## Blockers

- None genuine yet. PostgreSQL/Ollama unavailable: live persistence and AI quality are I12.

## Next task

1. Inspect profile_screen.dart, my_plans_screen.dart, style_domain_screen.dart,
   face_intelligence_screen.dart and home_experience_controller.dart diffs to mark
   FC01-FC05 items above.
2. Implement FC04 growth projection (four metrics, eight domains, six achievements) in
   style_unified_intelligence.py + style_progress schema + tests.
3. Surface FC04 in Profile (style progress / achievements entries).
