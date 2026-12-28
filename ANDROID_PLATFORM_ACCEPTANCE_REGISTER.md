# Android Platform Acceptance Register (`FC-05A`)

Date: 2026-12-28 | Host: Linux x86_64 | **`adb devices`: empty | Emulator: `NO_EMULATOR`**

| Check | Source / Evidence | Status |
|---|---|---|
| Application ID | `android/app/build.gradle.kts`: `com.fansivibe.fansivibe` (has TODO comment — confirm final Play ID) | **PASS (static)** |
| Backup & cleartext hardening | `AndroidManifest.xml`: `allowBackup="false"`, `fullBackupContent="false"`, `usesCleartextTraffic="false"`, `networkSecurityConfig` | **PASS (static)** |
| Minimal permissions | `INTERNET`, `CAMERA`, `READ_MEDIA_IMAGES` (legacy storage capped at SDK 32/28); `RECORD_AUDIO` removed via `tools:node="remove"`; **zero location permissions** (`DEC-077`) | **PASS (static)** |
| Release signing guard | `build.gradle.kts`: `isMinifyEnabled=true`, `isShrinkResources=true`, fail-closed strict signing via `REQUIRE_RELEASE_SIGNING` / `CI` / `prodRelease` | **PASS (static)** |
| Debug APK compilation | FC-01R `flutter build apk --debug --no-pub` (`12.0s`) | **PASS** |
| Release AAB/APK signing | No release keystore provided (never fabricated) | **BLOCKED (signing)** |
| Native emulator loopback | Unit-tested in `saved_looks_test.dart`; no emulator installed | **NOT VERIFIED** |
| Physical Android camera, permissions, lifecycle, TalkBack | No device connected | **NOT VERIFIED** |
