# AFC-12B — Flutter Regression Report

**Date:** 2026-12-31

- **`flutter analyze --no-pub`:** **`0` errors in `lib/`**; **`5` pre-existing issues in unrelated test files**:
  - `test/auth_screens_test.dart:16:7` (`non_abstract_class_inherits_abstract_member`)
  - `test/onboarding_v2_visual_validation_test.dart:2,282,290` (`undefined_shown_name` / `undefined_identifier`: `Tristate`)
  - `test/style_domain_test.dart:154:22` (`not_map_spread`)
- **Targeted Flutter tests (5 suites):** **`+87: All tests passed!`**
  - `discover_product_offers_test.dart`
  - `discover_unified_api_test.dart`
  - `discover_unified_widgets_test.dart`
  - `home_discover_shell_regression_test.dart`
  - `assistant_outfit_wardrobe_wiring_test.dart`
- **Flutter Web build:** **`✓ Built build/web`** (`37.2s`, Wasm dry run succeeded).
