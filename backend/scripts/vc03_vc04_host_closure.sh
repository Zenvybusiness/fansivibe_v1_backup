#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT_DIR="$REPO_ROOT/docs/architecture/validation_catalogue/admin_studio_acceptance"
SUMMARY="$OUT_DIR/host_closure_summary.txt"
mkdir -p "$OUT_DIR"
exec > >(tee "$SUMMARY") 2>&1

echo "=== VC-03 & VC-04 Consolidated Host Closure ==="
date -u

echo ""
echo "--- [1/3] VC-03 Live R2 HTTP & Process-Restart Acceptance ---"
if pgrep -af vc03_live_r2_http_acceptance.py >/dev/null 2>&1; then
  echo "EXISTING vc03_live_r2_http_acceptance.py process is still running:"
  pgrep -af vc03_live_r2_http_acceptance.py
  echo "Aborting competing launch; inspect or wait for the existing PID."
  exit 2
fi
set -a && source "$HOME/.config/fansivibe/vc03-test.env" && set +a
export DATABASE_URL="$FANSIVIBE_TEST_DATABASE_URL"
(cd "$REPO_ROOT/backend" && .venv/bin/python scripts/vc03_live_r2_http_acceptance.py)

echo ""
echo "--- [2/3] VC-03 Remaining Fresh-Schema Checks (read-only on existing fansivibe_vc03_fresh_test) ---"
docker exec fansivibe-vc03-postgres16 psql -U vc03_test -d fansivibe_vc03_fresh_test -v ON_ERROR_STOP=1 -c "
  SELECT version_num FROM alembic_version;
  SELECT conname, conrelid::regclass, contype, pg_get_constraintdef(oid)
    FROM pg_constraint
    WHERE conrelid::regclass::text IN ('catalogue_entries','catalogue_knowledge_mappings','look_components','visual_assets','saved_looks')
      AND contype IN ('f','u')
    ORDER BY conrelid::regclass::text, conname;
  SELECT table_name, column_name, data_type FROM information_schema.columns
    WHERE table_schema='public' AND data_type='jsonb'
      AND table_name IN ('catalogue_import_batches','catalogue_entries','catalogue_revisions','catalogue_audit_events','saved_looks')
    ORDER BY table_name, column_name;
  SELECT indexname, tablename FROM pg_indexes
    WHERE schemaname='public'
      AND tablename IN ('catalogue_entries','catalogue_knowledge_mappings','look_components','catalogue_revisions','catalogue_audit_events','visual_assets','saved_looks')
    ORDER BY tablename, indexname;
"

echo ""
echo "--- [3/3] VC-04 Brave Headless CDP Acceptance (13 screens + >64KB PNG + 1280/1440px) ---"
node "$REPO_ROOT/backend/scripts/vc04_brave_cdp_acceptance.mjs"

echo ""
echo "=== HOST CLOSURE SCRIPT FINISHED OK ==="
