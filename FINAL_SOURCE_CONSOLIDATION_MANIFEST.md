# Final Source Consolidation Manifest

Date: 2026-12-28 | Branch: `main` | HEAD: `ae20b747e5019e227e066a2de7958303c04d5953` | **No commits or pushes performed.**

## 1. Classification of Accumulated Uncommitted Changes

- **Backend application & intelligence:** `backend/app/ai/tools.py`, `backend/app/application/fashion_evaluation.py`, `backend/app/application/outfits.py`, `backend/app/application/today.py`, `backend/app/domain/services/fashion_evaluation.py`, `backend/app/config/settings.py`.
- **Flutter application:** `lib/features/outfit_builder/data/outfit_models.dart`, `lib/features/outfit_builder/presentation/outfit_generation_screen.dart`, `lib/features/profile/data/saved_looks_client.dart`.
- **Platform & infra config:** `ios/Runner/Info.plist`, `backend/docker-compose.production.yml`, `backend/.env.staging.example`.
- **Regression tests:** `backend/tests/test_fc03r_provider_config.py`, `test_imp04_fashion_comparison.py`, `test_imp06_profile_outage_contract.py`, `test_imp07_today_look_safety.py`, reconciled existing tests (`test_c10_*`, `test_ct06_*`, `test_ffo_*`, `test_k12_*`, `test_module3_*`, `test_product_consumer.py`, `test_production_hardening.py`, `test_r4*`, `test_wardrobe_close02a_r1.py`, `test_wear_observations_evidence.py`, `tests/verification/test_user_model_0041.py`), Flutter tests (`saved_looks_test.dart`, `home_daily_http_test.dart`, `home_style_progress_e2e_http_test.dart`, `as08_r9_live_roundtrip_test.dart`, `sj3_style_journey_e2e_test.dart`).
- **Governance & acceptance documentation:** `DECISIONS.md` (`DEC-069`–`DEC-077`), `CURRENT_STATE.md`, `IMP_01_02_V2`–`IMP_14`, `FC_01`–`FC_06B` reports and registers.
- **Excluded from version control (NEVER commit):** `backend/.env`, `backend/.env.staging`, `backend/secrets/`, signing keystores, `scratch/backup_*`, and local temp files.

## 2. Proposed Logical Commit Groups (For Authorized `FC-06B` Only)

1. `feat(intelligence):` M2–M5 shared intelligence, fail-closed `outfits.py`/`today.py`, comparison contracts & `ai/tools.py`
2. `fix(config):` `settings.py` (`qwen3-vl:4b-instruct` dev/staging default + R2 endpoint `.strip()`), `.env.staging.example`, `docker-compose.production.yml` pinned tags, `ios/Runner/Info.plist` hardening
3. `fix(flutter):` `saved_looks_client.dart` `_resolvedBaseUrl` + `outfit_models.dart`/`outfit_generation_screen.dart` outage contract
4. `test:` backend & Flutter regression fixes and new focused suites (`test_fc03r_provider_config.py`, `test_imp04/06/07_*`, `saved_looks_test.dart`, live-HTTP test platform/date fixes)
5. `docs:` `DECISIONS.md` (`DEC-069`–`DEC-077`), `CURRENT_STATE.md`, `IMP_*`, `FC_*`, and final acceptance registers
