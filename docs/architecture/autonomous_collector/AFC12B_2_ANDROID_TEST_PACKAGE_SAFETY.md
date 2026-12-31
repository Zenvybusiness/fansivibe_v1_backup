# AFC-12B.2 — Android Test Package Safety

**Date:** 2026-12-31  
**Authorized Package:** **`com.fansivibe.fansivibe.test`** (`Fansivibe Test`) — **side-by-side debug-only**.

- **Zero production changes:** `defaultConfig.applicationId` remains `"com.fansivibe.fansivibe"` with `manifestPlaceholders["appName"] = "fansivibe"`; `release` buildType is completely unchanged.
- **Zero Firebase / `google-services.json` conflict** confirmed in `build.gradle.kts`.
- **Changes made (3 lines total):**
  - [build.gradle.kts](file:///home/tony/projects/fansivibe_v1_backup/newproject/flutter_application_1/android/app/build.gradle.kts): added `debug { applicationIdSuffix = ".test"; manifestPlaceholders["appName"] = "Fansivibe Test" }`.
  - [AndroidManifest.xml](file:///home/tony/projects/fansivibe_v1_backup/newproject/flutter_application_1/android/app/src/main/AndroidManifest.xml): changed `android:label="fansivibe"` → `android:label="${appName}"`.
- Existing installed **`com.fansivibe.fansivibe`** on `RZ8R90QXT9A` was **never overwritten, uninstalled, or modified**.
