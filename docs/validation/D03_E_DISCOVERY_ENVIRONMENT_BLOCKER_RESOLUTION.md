# D03.E — Native verification blocker resolution

**14 December 2026 · Read-only diagnostics complete · D03.1 not authorized or started**

| Area | Observed blocker | Smallest next action after approval |
|---|---|---|
| Flutter | Current agent mount is read-only while the underlying filesystem reports read-write. SDK and cache permissions already grant owner-write to Tony. | Run diagnostics as Tony in an ordinary host terminal or authorize an explicitly scoped host execution. Reuse the existing SDK. |
| Android target/build | No ADB USB interface, running ADB process, AVD, emulator executable or system image observed. Current debug build/install not attempted. | Use a founder-approved physical device and explicitly authorize that debug connection before build/install. |
| Backend | Venv and app entry available. No approved isolated DB or verified local runtime. | Approve a loopback-only service, separate DB and test-only config. Prove egress isolation and readiness before connecting the app. |
| PostgreSQL | Docker client exists but local daemon version query was denied on the socket. No local PostgreSQL tools found. | Use existing infrastructure through an authorized operator, or approve an explicitly separate temporary verification instance. |
| iOS | Linux host, no Xcode/CocoaPods or verified iPhone/simulator. | Provide separate approved macOS/Xcode access and signing when necessary. Independent Android/backend work can proceed first once authorized. |

Baseline: `main` at `ddb3f50840a164db25aabd8161c7ed6af32c9c7e`, with 523 porcelain status entries before this report. The working tree includes existing Android launch-resource edits and prior verification documentation. Re-pin actual working-tree content and configuration for the approved run. Source: [Current state](../../CURRENT_STATE.md), [D02 closure](../product/D02_DISCOVERY_FUNCTIONAL_SPECIFICATION_CLOSURE_REPORT.md), [D03 handoff](D03_DISCOVERY_MOUNTED_VERIFICATION_HANDOFF.md), [D03.0 readiness](D03_0_MOBILE_AND_VERIFICATION_ENVIRONMENT_READINESS_REPORT.md).

## 1. Flutter and the path to the first Android launch

Executable resolves to `/home/tony/development/flutter/bin/flutter`. Tony owns the SDK and `bin/cache` (0755) and `engine.stamp` (0644). `findmnt` reported the agent's mount flags as `ro` and underlying filesystem flags as `rw`. Even `flutter --version` tried to write `engine.stamp` from the launcher and failed with “Read-only file system.” This identifies the present execution restriction, not a host ownership defect. Ordinary-terminal execution remains unverified during D03.E. The targeted search did not find a second candidate SDK in the inspected development, `/opt` and `/usr/local` roots. Cache metadata from D03.0 identifies Flutter 3.35.7 and the Dart binary reported 3.9.2. No permission changes, copying or cache repair attempted.

After approving SDK cache writes, run this as Tony in the **host terminal**. These commands allow Flutter's normal cache refresh and device enumeration. Stop if Flutter requests a download, license acceptance or installation outside the approval.

```sh
findmnt -T /home/tony/development/flutter/bin/cache -o TARGET,VFS-OPTIONS,FS-OPTIONS
test -w /home/tony/development/flutter/bin/cache
/home/tony/development/flutter/bin/flutter --version --no-version-check --suppress-analytics
/home/tony/development/flutter/bin/dart --version
/home/tony/development/flutter/bin/flutter doctor -v --no-version-check --suppress-analytics
/home/tony/development/flutter/bin/flutter devices --no-version-check --suppress-analytics
```

If the host check is writable but the agent remains read-only, use the host terminal or authorize a scoped execution outside the sandbox. If the host check itself fails, inspect that terminal's mount and account. Use a dedicated user-owned writable SDK only if reuse is impossible and separately approved. No recursive permissions or root Flutter.

Existing Android SDK has platform tools ADB 37.0.1, API 35/36 and JDK 17. Source delegates compile/target/min SDK to Flutter, cached defaults 36/36/24; wrapper Gradle 8.12, AGP 8.9.1, Kotlin 2.1.0, JVM target 11. Linux exposes a CPU VMX flag, about 15 GiB RAM and 302 GiB free on the SDK volume. No `/dev/kvm` is exposed here. Emulator acceleration and host access are unverified, and an AVD/system image would require separate installation/configuration approval. Prefer a physical target. [Android Gradle](../../newproject/flutter_application_1/android/app/build.gradle.kts), [Android manifest](../../newproject/flutter_application_1/android/app/src/main/AndroidManifest.xml)

On the **approved test phone**, open Settings → About phone → Build number and tap seven times (manufacturer path may vary). Enable USB debugging in Developer options, connect with a data cable, unlock the phone and approve only the expected host fingerprint. This changes device trust; obtain approval first. In the host terminal, run `adb devices -l`. Proceed only for the approved serial in state `device`. `unauthorized` requires device-side approval; `offline` or absent requires transport diagnosis. Record a redacted target identifier. Do not query or use an unfamiliar connected device.

**Planned build/install after approval.** Verify the working tree and lockfiles, run `flutter pub get --offline --enforce-lockfile` from the app directory if authorized to update generated local metadata, and stop if dependencies are missing or tracked source/lock changes would be required. Confirm a controlled backend is ready and approve a device-reachable debug URL. For the preferred USB path, `adb reverse` explicitly changes only the selected device's forwarding for the test; remove it after the run. This example uses a proposed loopback listener on port 18802 and is contingent on allowing device loopback in the debug network config.

```sh
cd /home/tony/projects/fansivibe_v1_backup/newproject/flutter_application_1
flutter build apk --debug --no-pub --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18802
adb -s '<approved-serial>' reverse tcp:18802 tcp:18802
adb -s '<approved-serial>' install -r build/app/outputs/flutter-apk/app-debug.apk
adb -s '<approved-serial>' shell am start -n com.fansivibe.fansivibe/.MainActivity
# Cleanup the temporary tunnel once authorized verification is complete:
adb -s '<approved-serial>' reverse --remove tcp:18802
```

Use a dedicated test phone or approved test profile. Do not replace an actual customer installation or uninstall to bypass a signature conflict. Stop on config/dependency/compile failure and capture sanitized error, pinned build/hash, authorized target identifier and exact stage. A successful launch establishes runtime availability, not a V01–V06 pass.

## 2. Backend and synthetic verification environment

Python/venv 3.12.3, FastAPI/Uvicorn/Alembic and psycopg are present from D03.0. Entrypoint `app.main:app`. Liveness `/health`; DB readiness `/health/ready`. Detailed readiness may probe optional dependencies. Startup can recover pending jobs, another reason to use an empty disposable DB. Env identifiers include `DATABASE_URL`, `FANSIVIBE_ENV`, `FANSIVIBE_AUTH_SECRET`, `FANSIVIBE_ALLOW_DEV_TOKEN`, `FANSIVIBE_DISABLE_DOTENV`, `FANSIVIBE_DISABLE_VISION`, `FANSIVIBE_DISABLE_REASONING`, `FANSIVIBE_TRYON_ENABLED`, `MEDIA_STORAGE_PROVIDER` and app `ASSISTANT_BASE_URL`. Use test-only auth, no dev token bypass, fake media, external egress blocked and no provider credentials. Hold optional analytics collection/learning and retailer actions disabled. Check effective config and available routes in the approved runtime before app connection. [Startup README](../../backend/README.md), [Settings](../../backend/app/config/settings.py), [App startup and health](../../backend/app/main.py)

**Preferred DB proposal, not established:** existing authorized local container operator, dedicated PostgreSQL 18 project and volume, publish only `127.0.0.1:55433`, database `fansivibe_d03e_verify`, restricted runtime role `fansivibe_d03e_app` and separately authorized setup/migration operator. Proposed identities and ports await approval and availability checks. Docker 29.10.1 and Compose 5.8.1 are installed, but `docker --host unix:///var/run/docker.sock version` returned permission denied. Do not broaden socket privileges just for this task. No `psql`, `initdb`, `pg_ctl` or standard installed PostgreSQL bin directory was found. An authorized existing operator or approved isolated temporary instance is a viable fallback. Shared Neon and existing shared dev containers are excluded. [Compose](../../backend/docker-compose.yml), [Alembic](../../backend/alembic.ini), [Previous isolated fixture run](FANSIVIBE_DISCOVERY_LD1_1_STABILIZATION_REPORT.md)

Before migration or inserts, the operator verifies server/port, current database and role, separate storage and no shared data, clean fixture counts, approved migration head and credential injection. Repo migration file 0042 was observed; runtime target revision is unverified. Use a test-specific auth secret and DB URL injected securely, without printing or committing values. Approve mutations and cleanup first. If approved, apply migrations only to the independently identified disposable target, load minimal synthetic fixtures, capture sanitized counts, then use this startup from repository root with test DB/auth variables securely supplied and all external egress denied:

```sh
cd /home/tony/projects/fansivibe_v1_backup/backend
test -n "${DATABASE_URL:-}" && test -n "${FANSIVIBE_AUTH_SECRET:-}" &&
  FANSIVIBE_ENV=development FANSIVIBE_DISABLE_DOTENV=1 \
  FANSIVIBE_ALLOW_DEV_TOKEN=false FANSIVIBE_DISABLE_VISION=true \
  FANSIVIBE_DISABLE_REASONING=true FANSIVIBE_TRYON_ENABLED=false \
  MEDIA_STORAGE_PROVIDER=fake \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 18802 --workers 1
```

The nonempty-variable guard is supplemental; the operator must prove both variables point to the approved test scope before start. Confirm `/health`, basic `/health/ready` and declared endpoint coverage under controls before native launch. Do not request detailed readiness unless optional probes are known safe. Cleanup stops the approved test service, clears only its authorized synthetic fixtures/disposable volume and removes the device tunnel. No container, DB, migrations, fixture mutations, backend or device service was started in D03.E.

**Minimum fixture set for V01–V06:** Guest G and new empty-context owner N. A and B distinct synthetic owners only for authenticated scope/isolation checks. Add a small typed set covering eligible, draft and withdrawn references, one revision change, exact detail route and near-name collision, category/collection membership, strict positive/negative search and filter outcomes, and a stable tie crossing the page boundary. Tag all records synthetic and exclude from public content/analytics; distinguish test eligibility in the isolated environment from production publication. No P1 fixtures needed. Capture only synthetic pseudonyms, exact fixture IDs/revisions, intended versus observed responses, page and auth dispositions and sanitized UI evidence.

## 3. Independent iOS path

**IOS NATIVE VERIFICATION BLOCKED — APPROPRIATE MACOS/XCODE ENVIRONMENT REQUIRED.** Current host is Linux. Runner workspace/project, app bundle `com.fansivibe.fansivibe`, deployment target iOS 13.0, Swift app entry and camera/photo permission plus local-network ATS declarations exist. No checked-in Podfile, lockfile or entitlements found in the inspection scope. Obtain authorization for a Mac/Xcode host, approved simulator and plugin resolution (including camera/image picker and secure storage). For physical-device checks require approved iPhone, signing team/profile and host/device trust without exposing credentials. Pin the same approved source and backend config, test permission denial, secure storage, native gestures and transport on that platform. No deployment changes. [Runner](../../newproject/flutter_application_1/ios/Runner.xcodeproj/project.pbxproj), [Info.plist](../../newproject/flutter_application_1/ios/Runner/Info.plist), [Plug-in manifest](../../newproject/flutter_application_1/pubspec.yaml)

## 4. Founder approval record and entry gate

All entries pending. Product sign-off alone does not authorize machine changes, runtime execution or fixture writes.

| Approval | Exact scope for the founder to record |
|---|---|
| A · Product/design | Approved D01 reference and D02 F01–F24 scope/P0–P1 separation; reference, approver and date. |
| B · Policy | Record FD01–FD15 decisions or explicit deferrals from D02. For V01–V06 authorize observation against provisional labels if final policy awaits review, without claiming policy conformance. Keep optional commerce, learning and P1 off. |
| C · Environment | Approved host/operator, candidate branch, exact checkout/patch and build config, CLI egress boundary, fixture and media origin. |
| D · Machine/device changes | Authorize only normal Flutter cache writes, generated dependency/build output and needed USB tunnel/device trust first. Separate authorization for installs, daemon access changes, license acceptance or emulator/host reconfiguration. |
| E · Android target | Named physical test target, approved serial recorded privately, install/launch permission, no customer app replacement. |
| F · Backend | Approve loopback-only test app on proposed port 18802, disposable config and runtime owner; prevent unapproved egress. |
| G · Database | Approve actual host/port/name/role/volume and expected revision, not generic “dev DB.” Proposed loopback 55433 and identities above remain unverified. |
| H · Fixtures and cleanup | Approve migrations and synthetic G/N/A/B and catalogue setup only in approved DB, bounded concurrency and cleanup owner. |
| I · Providers | No external AI, media, retailer or production analytics activation. Approve local doubles/fake storage and denied paths. |
| J · Evidence | Approve retained sanitized toolchain/build/launch output and test artifacts. No secrets, customer records or device serials in shared output. |

**D03.1 is blocked.** Before V01–V06, pin authorized source/config, verify normal Flutter diagnostics and a usable approved Android target, produce the current debug build and capture authorized launch, prove disposable DB identity and migration/fixture permission, establish isolated backend readiness, and record external services disabled and safe evidence collection. This milestone is Android launch against the isolated backend; iOS remains a separately gated requirement. D03.E executed read-only probes only. No application, FFO, device, machine, runtime or database changes occurred.
