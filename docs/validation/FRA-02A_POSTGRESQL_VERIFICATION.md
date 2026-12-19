# FRA-02A · Isolated PostgreSQL verification baseline

11 December 2026 · HEAD `ddb3f50` and the existing working tree

**Status · Complete. Authenticated TCP, the existing guarded migration path, persistence, owner isolation and fixture cleanup verified. Ready for FRA-02B.**

## Initial environment and read-only safety boundary

| Host endpoint | Live result | Intended use |
| --- | --- | --- |
| `127.0.0.1:55432` | Docker publishes the port to 5432 in the running `fansivibe-module4-test` container. PostgreSQL 18.6. | Explicitly designated disposable D10 test environment in `CURRENT_STATE.md`. Uses a separate Docker-managed data volume. |
| `127.0.0.1:55433` | Docker publishes the port to 5432 in the running `fansivibe-disposable-0041` container. | Separately documented historical 0041 verification environment. Excluded by the existing test guard's exact port requirement. No database session or schema write was attempted there. |
| `127.0.0.1:5432` | TCP connection refused. The Docker inventory showed `fansivibe-postgres18` stopped. | The port used by the Flutter integration test's hardcoded fallback. With `FANSIVIBE_TEST_DATABASE_URL` absent, the test attempts Alembic against that port and fails before starting FastAPI. |

The 55432 cluster contains `fansivibe_test`, the `postgres` maintenance database and PostgreSQL templates. Its database owner is `fansivibe_test_admin`. Its restricted login `fansivibe_test_user` has no inherited role memberships and has `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOREPLICATION` and `NOBYPASSRLS`. The test role owns the checked application tables and has schema usage and creation privileges in the disposable database. PostgreSQL's default connection privilege on the maintenance database is present, but the role cannot create objects in its public schema and that schema contains zero application tables. Docker volume metadata showed three distinct volumes and the disposable container only published its DB port on host loopback. The authorized target was idle when inspected.

The restricted role read the schema successfully through the container's local Unix socket in a read-only transaction. This confirmed the role and database inside that container. The guard requires authenticated **TCP** using the exact `postgresql+psycopg` driver, `127.0.0.1:55432/fansivibe_test`, `fansivibe_test_user`, a non-default password, and no URL query parameters. It verifies the live identity, owner, privileges and application engine target before migration or truncation. A passwordless TCP probe returned **password required**. No approved restricted-role URL was supplied in the process environment or backend dotenv. The separate admin role was used only for local read-only catalog queries. The guard was not invoked with a substitute target, and no fixture reached its migration or truncation path.

Evidence: [D10 setup in CURRENT_STATE](../../CURRENT_STATE.md), [database guard](../../backend/tests/db_safety.py), [fixtures](../../backend/tests/conftest.py), and [Flutter integration setup](../../newproject/flutter_application_1/test/flutter_to_fastapi_integration_test.dart#L52).

### Environment verification commands

Container identity and volume association were checked without printing Docker environment values. The listener checks used Python `socket.create_connection(('127.0.0.1', port), 1)` for ports 5432, 55432 and 55433.

```bash
docker ps -a --format '{{.Names}} {{.Image}} {{.Status}} {{.Ports}}'
docker inspect --format '{{.Name}} {{range .Mounts}}{{.Name}}:{{.Destination}} {{end}}' \
  fansivibe-module4-test fansivibe-disposable-0041 fansivibe-postgres18
docker exec -i fansivibe-module4-test sh -ec \
  'psql -X -w -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d fansivibe_test'
docker exec -i fansivibe-module4-test sh -ec \
  'psql -X -w -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres'
docker exec -i fansivibe-module4-test psql -X -w -v ON_ERROR_STOP=1 \
  -U fansivibe_test_user -d fansivibe_test
```

The SQL sessions used `BEGIN READ ONLY`, selected from `pg_database`, `pg_roles`, `pg_auth_members`, `pg_hba_file_rules`, `pg_stat_activity`, `pg_tables`, `information_schema.tables`, `alembic_version` and counted rows in scoped application tables before `ROLLBACK`. The published-port probe used `psycopg.connect(host="127.0.0.1", port=55432, dbname="fansivibe_test", user="fansivibe_test_user", connect_timeout=2)` with `PGPASSWORD` unset and the passfile disabled.

## Migration and schema verification

```bash
cd backend
FANSIVIBE_DISABLE_DOTENV=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m alembic heads
```

The repository resolved a single head, **0042**, following **0041**. The live database recorded **0042** and contained **38** public base tables. The restricted role read the Alembic revision as well as Users, User State, Wardrobe Items and Saved Looks. Counts for those four tables, User Sessions and User Attribute History were all zero. No revision conflict was visible when comparing repository and catalog. A guarded `upgrade head` or clean rebuild was not executed, so migration execution and dependency resolution from an empty database were not established in this run. [Alembic configuration](../../backend/alembic.ini) · [0042 revision](../../backend/alembic/versions/0042_user_attribute_history.py)

## Existing verification tests

Executed from `backend/` with dotenv disabled, DB URL variables explicitly unset, and attribute history disabled. These were two repetitions of the same selection. Counts are from the second run's JUnit output. The first run reported the guard's exact skip reason.

```bash
env -u FANSIVIBE_TEST_DATABASE_URL -u DATABASE_URL \
  FANSIVIBE_DISABLE_DOTENV=1 FANSIVIBE_DISABLE_LLM=1 \
  FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m pytest -q -rs -p no:cacheprovider \
  --basetemp=/tmp/fra02a-pytest \
  tests/test_db_safety.py tests/test_d10_persistence_and_integration.py \
  tests/test_d11_knowledge_integration.py tests/test_auth_api.py \
  tests/test_users_api.py tests/test_update_preferences.py \
  tests/test_wardrobe_api.py tests/test_saved_looks.py \
  tests/test_saved_looks_delete_api.py

env -u FANSIVIBE_TEST_DATABASE_URL -u DATABASE_URL \
  FANSIVIBE_DISABLE_DOTENV=1 FANSIVIBE_DISABLE_LLM=1 \
  FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m pytest -q -p no:cacheprovider \
  --basetemp=/tmp/fra02a-counts --junitxml=/tmp/fra02a-junit.xml \
  tests/test_db_safety.py tests/test_d10_persistence_and_integration.py \
  tests/test_d11_knowledge_integration.py tests/test_auth_api.py \
  tests/test_users_api.py tests/test_update_preferences.py \
  tests/test_wardrobe_api.py tests/test_saved_looks.py \
  tests/test_saved_looks_delete_api.py
```

| Test group | Pass | Fail | Skip | Persistence or isolation evidence |
| --- | ---: | ---: | ---: | --- |
| `test_db_safety.py` | 33 | 0 | 0 | Rejection and session-target checks executed in tests. The live TCP guard was not reached. |
| `test_d10_persistence_and_integration.py` | 0 | 0 | 6 | Existing tests cover preference commit and fresh-session load, sparse and explicit clears, versioning, wardrobe-to-outfit, persisted evidence and owner/guest isolation. All six skipped. |
| `test_d11_knowledge_integration.py` | 4 | 0 | 1 | Internal corpus, eligibility and decision checks passed. Persisted User Model → decision counterfactual skipped. |
| `test_auth_api.py` | 0 | 0 | 27 | Registration, login, revocation and two-account API isolation exist. All cases skipped. |
| `test_users_api.py` | 0 | 0 | 7 | Profile projection and owner-scoped reads skipped. |
| `test_update_preferences.py` | 36 | 0 | 3 | In-memory/API-boundary tests covered sparse merge and clear behavior. SQL persistence, auth and version checks skipped. |
| `test_wardrobe_api.py` | 0 | 0 | 49 | Wardrobe CRUD, vocabulary, saved-look affinity and cross-owner reads and deletes skipped. |
| `test_saved_looks.py` | 0 | 0 | 17 | Saved-look creation, details, canonical references and owner list skipped. |
| `test_saved_looks_delete_api.py` | 0 | 0 | 8 | Saved-look deletion and foreign-row preservation skipped. |
| **Total** | **73** | **0** | **118** | No migration, write, fresh-session retrieval or cleanup was attempted by the fixture in either run. |

All seven previously skipped D10/D11 PostgreSQL cases remain skipped. The selected backend suite has existing coverage for the requested functional persistence scenarios. A separate test that asserts the fixture's post-run empty-table state was not found in this selection. Establish that acceptance evidence by comparing scoped before/after counts after the guarded run. Fixture code checks the connection before cleanup. The empty read-only baseline alone does not prove cleanup after writes.

## Initial owner-isolation assessment

Database **role and instance isolation** were demonstrated through the separate volume and cluster inventory, catalog permissions and restricted socket read. **Customer owner isolation** remains unverified at runtime in this task. Existing cases include `test_two_users_are_isolated_across_surfaces`, `test_user_cannot_save_foreign_wardrobe_uuid`, `test_get_profile_is_owner_scoped`, `test_get_foreign_item_404` and `test_delete_foreign_look_returns_404_and_preserves_row`. No browser-to-backend or Flutter-to-FastAPI journey ran. The existing Flutter integration file exercises mock try-on and account lifecycle, so it does not cover a browser wardrobe → outfit → saved look journey by itself.

The initial pass stopped at the missing TCP credential. The authorized continuation below closed that blocker without provisioning a new container.

The initial pass updated this report and [CURRENT_STATE.md](../../CURRENT_STATE.md) using `audit-verify-explain-grade-5`.

## Authorized credential resolution and live verification

The previous sections record the initial, credential-blocked baseline. On continuation the user authorized rotation of only the restricted login for the existing disposable target. Docker metadata matched the documented loopback mapping and isolated volume. Read-only catalog queries reconfirmed PostgreSQL 18.6, `fansivibe_test` owned by `fansivibe_test_admin`, the same role restrictions and no memberships. No other database clients were active. A local process and active-chat check found no other task using the test credential.

No existing runner secret, approved local test URL file or libpq passfile was available. A cryptographically random password was generated and sent to the container's `psql \password fansivibe_test_user` prompt over stdin. No admin password, role grants, authentication settings or other containers were changed. The new URL was passed to subprocesses through `FANSIVIBE_TEST_DATABASE_URL`. The URL is stored outside the repository in an owner-only file at `~/.local/state/fansivibe/fra02a-test-url` (mode `0600`, parent mode `0700`). Prefer a runner secret store injecting the same variable if one is configured. For local reruns use the file as below, with shell tracing disabled. Keep the value out of arguments, shell startup files, logs and version control.

Before tests, `verify_isolated_test_target()` passed with its application-session check enabled. The authenticated TCP connection verified the restricted role, database owner, host-side endpoint and server port. A separate read-only connection reran the live connection check and confirmed `NOBYPASSRLS`, no role memberships, no other client connections, Alembic `0042`, and 38 public tables. The 12 scoped user/session/profile/wardrobe/saved-look/history/analysis/learning/feedback/discovery/media/try-on tables held zero rows. All 38 table counts were recorded for cleanup comparison.

### Guarded migration and exact persistence test command

The existing session fixture verified the target, then ran Alembic `upgrade head`. Alembic logged `PostgresqlImpl` and transactional DDL. The database was already at the repository's single head `0042`, so the upgrade required no revision transition. The run covers an existing-schema upgrade check, with clean initialization and downgrade outside this continuation.

```bash
cd backend
umask 077
set +x
unset DATABASE_URL
FANSIVIBE_TEST_DATABASE_URL=$(cat "$HOME/.local/state/fansivibe/fra02a-test-url")
export FANSIVIBE_TEST_DATABASE_URL
FANSIVIBE_DISABLE_DOTENV=1 FANSIVIBE_DISABLE_LLM=1 \
  FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m pytest -q -ra -p no:cacheprovider \
  --basetemp=/tmp/fra02a-live-pytest --junitxml=/tmp/fra02a-live-junit.xml \
  --log-file=/tmp/fra02a-live-pytest-info.log --log-file-level=INFO \
  tests/test_db_safety.py tests/test_d10_persistence_and_integration.py \
  tests/test_d11_knowledge_integration.py tests/test_auth_api.py \
  tests/test_users_api.py tests/test_update_preferences.py \
  tests/test_wardrobe_api.py tests/test_saved_looks.py \
  tests/test_saved_looks_delete_api.py > /tmp/fra02a-live-output.log 2>&1
unset FANSIVIBE_TEST_DATABASE_URL
```

The run loaded the credential in a task subprocess. The `set +x` and final unset above make that handling explicit for a manual rerun. The fixture populated the application `DATABASE_URL` from the protected value and performed its normal guarded cleanup. No test or fixture was modified.

### Live persistence results

| Test group | Passed | Failed | Skipped | Verified behavior |
| --- | ---: | ---: | ---: | --- |
| `test_db_safety.py` | 33 | 0 | 0 | Rejection and session-target safeguards. The separate preflight also passed the real TCP guard. |
| `test_d10_persistence_and_integration.py` | 6 | 0 | 0 | Fresh-session profile and preference reload; clears, corrections and versioning; behavior evidence boundaries; recommendation and explanation effect; wardrobe and budget integration; owner/guest isolation. |
| `test_d11_knowledge_integration.py` | 5 | 0 | 0 | Four internal knowledge checks and the persisted profile decision counterfactual. |
| `test_auth_api.py` | 27 | 0 | 0 | Synthetic registration, registration idempotency, login, session revocation, cross-surface owner isolation and foreign wardrobe reference rejection. |
| `test_users_api.py` | 7 | 0 | 0 | Authenticated profile reads, owner-scoped projection and attribute read/patch/clear. |
| `test_update_preferences.py` | 39 | 0 | 0 | Sparse preference update and explicit clears, persistence and subsequent GET, auth, and PostgreSQL no-op version behavior. |
| `test_wardrobe_api.py` | 49 | 0 | 0 | CRUD, vocabulary validation, ownership and insights. Foreign reads and deletes were rejected. |
| `test_saved_looks.py` | 17 | 0 | 0 | Creation, canonical item references, owner listing and retrieval. |
| `test_saved_looks_delete_api.py` | 8 | 0 | 0 | Owner removal, foreign deletion rejection and preservation of foreign and unrelated rows. |
| **Total** | **191** | **0** | **0** | **52.36 seconds**. The 27 warnings were from Starlette TestClient deprecation and short JWT secrets in auth tests. |

All seven PostgreSQL cases that skipped in FRA-01 and the first FRA-02A run executed and passed.

| Case | Result and observed assertion |
| --- | --- |
| `test_d10_5_user_model_persistence_reload_and_d1_resolution` | Passed. Committed owner model values were reloaded by a fresh SQLAlchemy session and resolved into the D1 context. |
| `test_d10_5_corrections_clears_sparse_updates_and_optimistic_versioning` | Passed. Omitted values were preserved, explicit clears persisted, and stale version attempts were rejected. |
| `test_d10_5_behavioral_evidence_persistence_cutoff_and_non_promotion` | Passed. Persisted behavior respected the evidence cutoff and did not become confirmed preferences. |
| `test_d10_6_profile_to_recommendation_and_explanation_before_after` | Passed. Persisted profile changes influenced the internal recommendation/explanation comparison. |
| `test_d10_6_wardrobe_persistence_to_outfit_and_budget_integration` | Passed. Persisted owned items entered the internal outfit and budget path. |
| `test_d10_6_cross_owner_and_guest_isolation_db` | Passed. Persisted owner inputs remained owner-bound and guest context did not inherit private data. |
| `test_d11_knowledge_counterfactuals_and_persisted_user_decision_flow` | Passed. The reloaded profile affected internal product ranking and explanation attribution. The style concept factor moved from 15 to 7.5 in the outfit counterfactual, and the selected top changed. |

The two-account FastAPI test exercised distinct registration sessions over real PostgreSQL. The second account could not read, change or delete the first account's protected resources, including wardrobe items and saved looks. The first account retained its data after those requests. The separate cross-owner save test rejected a foreign wardrobe ID with HTTP 404. These are FastAPI/TestClient and database verification results. Flutter, a browser and a deployed environment were outside this run.

### Cleanup and readiness

The live guard and application-engine checks passed again after fixture teardown. The database stayed at `0042` with 38 public tables and zero other client sessions. **All 38 public table counts matched the pre-test snapshot.** Each scoped application table returned to zero, including Users, User Sessions, User State, Wardrobe Items and Saved Looks. No residual synthetic data was observed in those tables. No manual destructive cleanup was performed. The 55433 container and stopped development container retained their observed status, port mapping and volume. Neither was a target of database sessions or changes.

**FRA-02A is complete.** The disposable database baseline, persistence and customer isolation checks are ready for FRA-02B. A full Flutter/browser journey, live media and external providers remain outside this evidence. FRA-02B was not started. The only environment changes were the authorized disposable test password and the protected credential file. Repository changes are limited to this report and CURRENT_STATE.md.
