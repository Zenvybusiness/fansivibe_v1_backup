# Scan My Outfit journey

## Initial inventory

The checkout was on `main`, tracking `origin/main`, with uncommitted work from the preceding final-screen implementation. That work was retained. No branch or commit was created.

| Component | Initial finding |
| --- | --- |
| Scan screen | Existing camera, gallery and preview |
| Image upload | Existing authenticated and stateless guest transports, incomplete retry journey |
| Outfit detection | Existing Ollama garment adapter with multiple candidates |
| Analysis progress | Existing polling UI, submission completed before navigation |
| AI stylist conversation | Existing general assistant, no scan-specific conversation |
| Contextual questions | Missing |
| Final analysis screen | Existing previous-task implementation |
| Save Look | Existing owner-scoped save and private storage |
| Try Improvements | Existing assistant handoff |
| Database persistence | Existing immutable analysis runs and saved looks, PostgreSQL verification pending at audit |

## Implementation

The scan preview validates supported formats and size. Processing now starts on screen two, displays backend-confirmed candidates, and opens the optional stylist conversation. The final screen remains the previous implementation, extended with the user's context. Guests retain answers in memory. Signed-in users can reload and correct answers. A single recognized explicit profile style is reused with its source identified. Current comfort and occasion are asked separately from long-term preferences. Answers do not change the unified profile.

Authenticated uploads create a pending run and store the original in owner-scoped private storage. Background processing reuses the existing analysis engine. Idempotency keys and PostgreSQL advisory locks protect retries. Startup recovery resumes pending scans from verified originals. Recovery requires accessible storage and a running server. A terminal failure can be retried as a new run. The image read and deletion endpoints check ownership. Saved looks remain independent of a deleted scan. Account erasure collects both scan and saved-look image keys.

Migration `0047` adds owner-scoped optional answers with a composite foreign key to the existing run, version and timestamps. The original run remains immutable. Downgrade refuses to discard populated answers.

API additions include `GET/PUT /v1/analysis/runs/{id}/scan-stylist`, `GET .../scan-image`, and `DELETE .../scan`. The existing outfit submission and saved-scan endpoints are reused. Contextual recommendations use explicit answers and existing compatibility rules. The score is heuristic, with missing evidence withheld as described in `scan_outfit_summary.py`. No live AI model validation is claimed.

## Files

Backend changes cover the analysis and looks routers, analysis application, database models and repositories, startup lifecycle, and the new scan stylist, summary and job modules. Migration `0047_scan_stylist_context.py` adds the context table. Tests cover scan rules, save, adaptive context, router wiring and the PostgreSQL journey.

Flutter changes cover the outfit scan feature, router, assistant handoff, saved-look detail and analysis history. New screens and clients are under `features/outfit_scan`. Focused widget tests exercise scan navigation, optional answers and the existing result actions. The responsive-layout and design-system skills informed the UI.

## Verification

From `backend`, with dotenv disabled and no authoritative database target:

- `pytest -p no:cacheprovider tests/test_scan_stylist.py tests/test_scan_outfit_summary.py tests/test_scan_look_save.py tests/test_outfit_image_router.py tests/test_analysis_use_case.py::test_scan_outfit_does_not_persist_unconfirmed_observations -q` — 21 passed.
- On disposable PostgreSQL 16, `alembic upgrade head` and `alembic current` — 0047 head. `pytest -p no:cacheprovider tests/test_scan_journey_postgres.py -q` — 1 passed. This uses synthetic vision adapters and in-memory object storage, and checks ownership, image access, save replay, deletion, account-media collection and recovery. The container was stopped.
- Full backend suite from the repository root, `PYTHONPATH=backend python -m pytest -p no:cacheprovider backend/tests -q --tb=short`, timed out after 180 seconds. Progress recorded 2,048 passes, 62 failures and 354 skips before timeout. These are partial counts. A separate `--maxfail=3` run reported 47 passed, 3 failed and 7 skipped. The failures included a body evaluation KeyError and two AI stylist expectation failures.

From `newproject/flutter_application_1`:

- `flutter test --no-pub test/outfit_scan_screen_test.dart test/outfit_processing_screen_test.dart test/outfit_scan_client_test.dart test/scan_journey_test.dart test/outfit_result_screen_test.dart` — 44 passed.
- Targeted Dart analysis — no issues.
- Full `flutter test --no-pub --reporter expanded` — 2,587 passed, 86 failed, 4 skipped. This run preceded the final focused test corrections. Failures included unrelated auth, home and body appearance tests and a scan test subsequently corrected. The full suite has not been rerun after those corrections.

Four screen captures use a repository editorial image and explicitly synthetic analysis data. Physical camera permission, live Ollama inference, deployed object storage and production acceptance remain unverified. Full regression failures require investigation before release.

## Working-tree files

This list includes retained changes from the preceding task.

- `CURRENT_STATE.md`
- `backend/app/api/routers/analysis.py`
- `backend/app/api/routers/looks.py`
- `backend/app/application/analysis.py`
- `backend/app/infrastructure/db/models.py`
- `backend/app/infrastructure/db/repositories.py`
- `backend/app/main.py`
- `backend/tests/test_analysis_use_case.py`
- `backend/tests/test_outfit_image_router.py`
- `newproject/flutter_application_1/lib/app/router/app_router.dart`
- `newproject/flutter_application_1/lib/app/router/route_names.dart`
- `newproject/flutter_application_1/lib/features/assistant/presentation/assistant_screen.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/data/outfit_scan_client.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/presentation/outfit_processing_screen.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/presentation/outfit_scan_screen.dart`
- `newproject/flutter_application_1/lib/features/profile/presentation/saved_look_details_screen.dart`
- `newproject/flutter_application_1/lib/features/stylist/presentation/stylist_history_screen.dart`
- `newproject/flutter_application_1/test/outfit_processing_screen_test.dart`
- `newproject/flutter_application_1/test/outfit_scan_screen_test.dart`
- `backend/alembic/versions/0047_scan_stylist_context.py`
- `backend/app/api/routers/scan_stylist.py`
- `backend/app/application/scan_outfit_summary.py`
- `backend/app/application/scan_stylist.py`
- `backend/app/infrastructure/db/scan_jobs.py`
- `backend/tests/test_scan_journey_postgres.py`
- `backend/tests/test_scan_look_save.py`
- `backend/tests/test_scan_outfit_summary.py`
- `backend/tests/test_scan_stylist.py`
- `docs/SCAN_MY_OUTFIT_JOURNEY.md`
- `newproject/flutter_application_1/lib/features/outfit_scan/data/outfit_scan_save_client.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/data/scan_stylist_client.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/presentation/outfit_result_screen.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/presentation/scan_restore_screen.dart`
- `newproject/flutter_application_1/lib/features/outfit_scan/presentation/scan_stylist_screen.dart`
- `newproject/flutter_application_1/test/outfit_result_screen_test.dart`
- `newproject/flutter_application_1/test/scan_journey_test.dart`
