#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
APP_DIR="$REPO_ROOT/newproject/flutter_application_1"
REPORT_DIR="$REPO_ROOT/docs/architecture/validation_catalogue"
JSON_LOG="$REPORT_DIR/vc05_flutter_regression.jsonl"
FAIL_SUMMARY="$REPORT_DIR/vc05_flutter_regression_failures.txt"

echo "=== VC-05 Consolidated Flutter Host Acceptance ==="
date -u
which flutter dart
flutter --version

cd "$APP_DIR"

echo ""
echo "--- [1/5] flutter analyze --no-pub ---"
flutter analyze --no-pub

echo ""
echo "--- [2/5] Focused VC-05, D03-R1, D03-R4 & saved-looks tests ---"
flutter test --no-pub \
  test/discover_category_integration_d03_r1_test.dart \
  test/vc05_saved_lifecycle_and_templates_test.dart \
  test/discover_catalog_feed_d03_r4_test.dart \
  test/saved_looks_test.dart \
  test/saved_look_hydration_test.dart \
  test/visual_catalogue_client_test.dart

echo ""
echo "--- [3/5] Full Flutter regression (--exclude-tags integration, machine-readable JSONL) ---"
rm -f "$JSON_LOG" "$FAIL_SUMMARY"
set +e
flutter test --no-pub --exclude-tags integration \
  --file-reporter "json:$JSON_LOG"
TEST_RC=$?
set -e

python3 - "$JSON_LOG" "$FAIL_SUMMARY" <<'PY'
import json, pathlib, sys
log_path = pathlib.Path(sys.argv[1])
out_path = pathlib.Path(sys.argv[2])
suites = {}
tests = {}
failed = []
if log_path.is_file():
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        t = ev.get("type")
        if t == "suite":
            s = ev.get("suite") or {}
            suites[s.get("id")] = s.get("path") or ""
        elif t == "testStart":
            info = ev.get("test") or {}
            suite_path = suites.get(info.get("suiteID")) or info.get("url") or ""
            tests[info.get("id")] = (suite_path, info.get("name", ""))
        elif t == "testDone" and ev.get("result") in ("failure", "error"):
            suite_path, name = tests.get(ev.get("testID"), ("", str(ev.get("testID"))))
            failed.append(f"{ev.get('result').upper()}: {suite_path} :: {name}")
out_path.write_text("\n".join(failed) + ("\n" if failed else "NO_FAILURES\n"), encoding="utf-8")
print(f"Machine-readable failure inventory ({len(failed)}): {out_path}")
for f in failed:
    print("  -", f)
PY

if [ "$TEST_RC" -ne 0 ]; then
  echo "Full Flutter regression exited with code $TEST_RC; see $FAIL_SUMMARY"
  exit "$TEST_RC"
fi

echo ""
echo "--- [4/5] Flutter web release build ---"
flutter build web --no-pub

echo ""
echo "--- [5/5] Android debug APK build (build check only; NOT physical device acceptance) ---"
flutter build apk --debug --no-pub

echo ""
echo "=== VC-05 HOST ACCEPTANCE SCRIPT FINISHED OK ==="
