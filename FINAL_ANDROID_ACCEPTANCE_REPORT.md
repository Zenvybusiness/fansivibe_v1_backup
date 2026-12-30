# FANSIVIBE — Physical Android Device Acceptance Report (`SM_A125F`)

Date: 2026-12-30
Device: Samsung Galaxy A12 (`RZ8R90QXT9A`, `SM_A125F`, `android-arm64`, **Android 12 / API 31**)
Backend: Isolated FastAPI (`127.0.0.1:8009` via `adb reverse tcp:8009 tcp:8009`) + `fansivibe-vc03-postgres16` (`127.0.0.1:55433`, Alembic `0054`) + Ollama (`qwen3-vl:4b-instruct`, `127.0.0.1:11434`)

## Release Gate
**`NOT_READY_EXTERNAL_BLOCKERS`** — physical Android install, all 5 tabs, live phone-to-backend HTTP, background/hot-resume, cold relaunch, permissions, and memory checks all **PASSED** with zero crashes or `AndroidRuntime:E` / `flutter:E` errors. Remaining blockers are strictly external (iOS macOS/Xcode device QA, release signing keystore, live launch catalogue population, production R2/alerting/JWT secret, authorized real-photo camera-capture walkthrough).

## 1. Executed Physical Device Evidence

| Check | Command / Action | Result |
|---|---|---|
| **Connectivity** | `adb devices -l`, `flutter devices` | **PASS** (`RZ8R90QXT9A`, `SM_A125F`, Android 12 API 31) |
| **USB reverse tunnel** | `adb -s RZ8R90QXT9A reverse tcp:8009 tcp:8009` | **PASS** (`GET /v1/knowledge/looks?page_size=4` from phone → **`200 OK`**) |
| **Build & install** | `flutter build apk --debug --no-pub --target-platform android-arm64 --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:8009` (`30.9s`) + `adb install -r` | **PASS** (`Success`, PID `5364`) |
| **Debug cleartext config** | `src/debug/res/xml/network_security_config.xml` | Verified allows `127.0.0.1`/`localhost` only in debug; release stays `cleartextTrafficPermitted="false"` |
| **All 5 tabs visual QA** | Screenshots pulled & inspected on `720×1600` | **PASS** — **Home** (`Make it yours.`, `Your intention`, `Quiet luxury`), **Discover** (`Trending`/`For You`/`Complete Looks`, honest `AI-generated outfit example`), **Stylist** (`Ask AI Stylist`, `Scan My Outfit`, `Build Outfit From My Wardrobe`), **Wardrobe** (`Illustrative examples`, `Add my clothes`, `Scan an outfit with AI`, `My collection 0`), **Profile** (`Guest profile`, `My Style DNA` `Not assessed`) |
| **Runtime errors / logs** | `logcat -d -s AndroidRuntime:E flutter:E` | **PASS** — 0 crashes, 0 Dart/Android errors (Impeller Vulkan → OpenGLES initialized cleanly) |
| **Memory (debug build)** | `dumpsys meminfo com.fansivibe.fansivibe` | `TOTAL PSS: 344,662 KB` (~336 MB debug) |
| **Background → Hot Resume (`LC07`/`LC08`)** | `KEYCODE_HOME` → `am start -W` | **PASS** (`LaunchState: HOT`, `TotalTime: 263ms`, `WaitTime: 271ms`) |
| **Cold force-stop → Relaunch (`LC11`/`LC12`)** | `am force-stop` → `am start -W` | **PASS** (relaunched cleanly to PID `6191`; debug cold start `WaitTime: 10207ms` on A12) |
| **Permissions** | `dumpsys package com.fansivibe.fansivibe` | **PASS** (`INTERNET: granted=true`, `CAMERA: granted=false`, `USER_SENSITIVE_WHEN_GRANTED|USER_SENSITIVE_WHEN_DENIED`) |

## 2. Minor Observation (Non-Blocking)
- On the Guest `Profile` tab (`tab_profile_clean.png`), the avatar circle displays **`M`** next to `Guest profile` (likely a leftover initial/placeholder — worth checking in a quick polish pass).
- Physical **release/profile** cold-start timing should be measured once release signing is configured (debug A12 cold start was `~10.2s` due to Dart VM/debug overhead).

## 3. Updated 227-Feature Register (`01_FEATURE_INVENTORY.md` §8)
- **Verified working (PG16 + Flutter + Web build + Physical Android `SM_A125F`):** **197** (+12 from physical Android 5-tab UI, live USB backend, hot resume, cold relaunch, and permission checks)
- **Implemented, awaiting authorized real-photo camera/upload & iOS physical device QA:** **10**
- **Partially implemented (external-gated):** **10** (`DEMAND_SIGNAL_AVAILABLE = False`, direct support backend, live external catalogue population)
- **Missing or disconnected:** **0**
- **Explicitly deferred (`DEC-082`–`DEC-084`):** **10**

## 4. Remaining External Blockers
- Authorized real-photo camera capture & appearance-analysis walkthrough on device (requires user tapping camera permission & capturing consented photos).
- Physical iOS build/device QA & App Store signing (requires macOS + Xcode + Apple Developer certs).
- Android release signing keystore & signed AAB/APK build.
- Live launch catalogue population, production R2 media storage authorization, production `>=32`-byte `JWT_SECRET`, alerting & off-host encrypted backup schedule.
- No production deployment or app-store submission was performed.
