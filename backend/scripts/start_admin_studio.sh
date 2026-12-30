#!/usr/bin/env bash
set -euo pipefail

# Consolidated Founder Startup — FastAPI + Private Admin Studio (Zero Secrets in Repo)
# Usage: bash backend/scripts/start_admin_studio.sh [path/to/catalogue-pilot.env]

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="${1:-$HOME/.config/fansivibe/catalogue-pilot.env}"
EXPECTED_DB="${EXPECTED_CATALOGUE_DB:-fansivibe_catalogue_dev}"
EXPECTED_ALEMBIC="${EXPECTED_ALEMBIC_VERSION:-0054}"
EXPECTED_R2_BUCKET="${EXPECTED_R2_BUCKET:-fansivibe-media-dev}"
LOG_DIR="${HOME}/.local/state/fansivibe/logs"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: Env file not found: $ENV_FILE"
  echo "Create it outside Git (chmod 600) with:"
  echo "  DATABASE_URL=postgresql+psycopg://<user>:<pass>@127.0.0.1:<port>/$EXPECTED_DB"
  echo "  FANSIVIBE_OPERATOR_API_KEY=<32+-char-random-key>"
  echo "  FANSIVIBE_ADMIN_ACTOR_SECRET=<32+-char-random-secret>"
  echo "  ADMIN_STUDIO_PASSWORD=<founder-login-passcode>"
  echo "  ADMIN_STUDIO_ACTORS=founder"
  echo "  MEDIA_STORAGE_PROVIDER=r2"
  echo "  R2_BUCKET_NAME=$EXPECTED_R2_BUCKET"
  exit 1
fi

ENV_MODE="$(stat -c '%a' "$ENV_FILE" 2>/dev/null || echo "")"
if [ -n "$ENV_MODE" ] && [ "$ENV_MODE" != "600" ] && [ "$ENV_MODE" != "400" ]; then
  echo "ERROR: Secret env file $ENV_FILE has insecure permissions ($ENV_MODE). Run: chmod 600 \"$ENV_FILE\""
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

for var in DATABASE_URL FANSIVIBE_OPERATOR_API_KEY FANSIVIBE_ADMIN_ACTOR_SECRET ADMIN_STUDIO_PASSWORD; do
  if [ -z "${!var:-}" ]; then
    echo "ERROR: Required env var missing in $ENV_FILE: $var"
    exit 1
  fi
done

if [ "${ALLOW_DISPOSABLE_DB:-0}" != "1" ]; then
  case "$DATABASE_URL" in
    *fansivibe_vc03_test*|*fansivibe_vc03_fresh_test*|*fansivibe_test*)
      echo "ERROR: Refusing to collect real catalogue entries into a disposable acceptance DB."
      echo "Point DATABASE_URL to $EXPECTED_DB."
      exit 1
      ;;
  esac
fi

export MEDIA_STORAGE_PROVIDER="${MEDIA_STORAGE_PROVIDER:-r2}"
export ADMIN_STUDIO_ACTORS="${ADMIN_STUDIO_ACTORS:-founder}"
export ADMIN_STUDIO_PORT="${ADMIN_STUDIO_PORT:-4173}"
export ADMIN_STUDIO_BACKEND_PORT="${ADMIN_STUDIO_BACKEND_PORT:-8000}"
export ADMIN_STUDIO_BACKEND_URL="http://127.0.0.1:${ADMIN_STUDIO_BACKEND_PORT}"

if [ "$MEDIA_STORAGE_PROVIDER" = "r2" ]; then
  if [ "${R2_BUCKET_NAME:-}" != "$EXPECTED_R2_BUCKET" ]; then
    echo "ERROR: R2_BUCKET_NAME (${R2_BUCKET_NAME:-unset}) does not match approved bucket ($EXPECTED_R2_BUCKET)."
    exit 1
  fi
  if [ -z "${R2_ACCESS_KEY_ID:-}" ] || [ -z "${R2_SECRET_ACCESS_KEY:-}" ]; then
    echo "ERROR: Missing R2_ACCESS_KEY_ID or R2_SECRET_ACCESS_KEY for MEDIA_STORAGE_PROVIDER=r2."
    exit 1
  fi
  if [ -z "${R2_ENDPOINT_URL:-}" ] && [ -z "${R2_ACCOUNT_ID:-}" ]; then
    echo "ERROR: Missing R2_ENDPOINT_URL (or R2_ACCOUNT_ID) for MEDIA_STORAGE_PROVIDER=r2."
    exit 1
  fi
elif [ "$MEDIA_STORAGE_PROVIDER" != "fake" ]; then
  echo "ERROR: Unsupported MEDIA_STORAGE_PROVIDER=$MEDIA_STORAGE_PROVIDER (expected 'r2' or 'fake')."
  exit 1
fi

BACKEND_PY="$REPO_ROOT/backend/.venv/bin/python"
BACKEND_UVICORN="$REPO_ROOT/backend/.venv/bin/uvicorn"
for exe in "$BACKEND_PY" "$BACKEND_UVICORN"; do
  if [ ! -x "$exe" ]; then
    echo "ERROR: Required backend executable not found: $exe"
    exit 1
  fi
done
if ! command -v node >/dev/null 2>&1; then
  echo "ERROR: Required executable 'node' not found on PATH."
  exit 1
fi

# Verify port availability and DB identity + Alembic migration version before starting services
"$BACKEND_PY" - "$EXPECTED_DB" "$EXPECTED_ALEMBIC" "$ADMIN_STUDIO_BACKEND_PORT" "$ADMIN_STUDIO_PORT" <<'PY'
import os, socket, sys
import psycopg

expected_db, expected_alembic, api_port, studio_port = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])

for label, port in (("FastAPI backend", api_port), ("Admin Studio", studio_port)):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            print(f"ERROR: 127.0.0.1:{port} is already in use ({label}). Stop the existing process first.")
            sys.exit(1)

dsn = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
try:
    with psycopg.connect(dsn, connect_timeout=5) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_user")
            db, user = cur.fetchone()
            if db != expected_db:
                print(f"ERROR: Connected DB '{db}' does not match approved '{expected_db}'.")
                sys.exit(1)
            cur.execute("SELECT version_num FROM alembic_version")
            row = cur.fetchone()
            rev = row[0] if row else "none"
            if rev != expected_alembic:
                print(f"ERROR: Alembic version '{rev}' does not match expected '{expected_alembic}'.")
                sys.exit(1)
            cur.execute("SELECT rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname = current_user")
            rsuper, rcd, rcr = cur.fetchone()
            if rsuper or rcd or rcr:
                print(f"ERROR: Runtime DB role '{user}' has excessive privileges.")
                sys.exit(1)
            print(f"Preflight DB OK: db={db} role={user} alembic={rev}")
except Exception as exc:
    print(f"ERROR: PostgreSQL preflight failed: {type(exc).__name__}")
    sys.exit(1)
PY

mkdir -p "$LOG_DIR"
chmod 700 "$LOG_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
API_LOG="$LOG_DIR/backend-${STAMP}.log"
STUDIO_LOG="$LOG_DIR/admin-studio-${STAMP}.log"
umask 077
: > "$API_LOG"
: > "$STUDIO_LOG"

API_PID=""
STUDIO_PID=""
cleanup() {
  local rc=$?
  echo ""
  echo "Shutting down Admin Studio and backend (persistent DB and R2 data preserved)..."
  if [ -n "$STUDIO_PID" ] && kill -0 "$STUDIO_PID" 2>/dev/null; then
    kill "$STUDIO_PID" 2>/dev/null || true
  fi
  if [ -n "$API_PID" ] && kill -0 "$API_PID" 2>/dev/null; then
    kill "$API_PID" 2>/dev/null || true
  fi
  wait 2>/dev/null || true
  exit "$rc"
}
trap cleanup EXIT INT TERM

echo "Starting FastAPI backend on http://127.0.0.1:${ADMIN_STUDIO_BACKEND_PORT} (storage=${MEDIA_STORAGE_PROVIDER}, bucket=${R2_BUCKET_NAME:-none})..."
(cd "$REPO_ROOT/backend" && exec "$BACKEND_UVICORN" app.main:app --host 127.0.0.1 --port "$ADMIN_STUDIO_BACKEND_PORT") >"$API_LOG" 2>&1 &
API_PID=$!

echo "Starting Private Admin Studio on http://127.0.0.1:${ADMIN_STUDIO_PORT}..."
node "$REPO_ROOT/admin_studio/server.mjs" >"$STUDIO_LOG" 2>&1 &
STUDIO_PID=$!

wait_for_http() {
  local name="$1" url="$2" pid="$3" log="$4" expected_codes="$5"
  local i
  for i in $(seq 1 60); do
    if ! kill -0 "$pid" 2>/dev/null; then
      echo "ERROR: $name exited prematurely (pid=$pid). Last 25 log lines ($log):"
      tail -n 25 "$log" || true
      exit 1
    fi
    local code
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 "$url" || true)"
    case " $expected_codes " in
      *" $code "*)
        echo "$name ready ($url -> HTTP $code)"
        return 0
        ;;
    esac
    sleep 0.5
  done
  echo "ERROR: $name did not become ready at $url within 30s. Last 25 log lines ($log):"
  tail -n 25 "$log" || true
  exit 1
}

wait_for_http "FastAPI backend" "http://127.0.0.1:${ADMIN_STUDIO_BACKEND_PORT}/health" "$API_PID" "$API_LOG" "200"
wait_for_http "Private Admin Studio" "http://127.0.0.1:${ADMIN_STUDIO_PORT}/auth/me" "$STUDIO_PID" "$STUDIO_LOG" "401"

echo ""
echo "Admin Studio ready: http://127.0.0.1:${ADMIN_STUDIO_PORT}"
echo "Actors enabled: ${ADMIN_STUDIO_ACTORS}"
echo "Logs: $API_LOG | $STUDIO_LOG"
echo "Press Ctrl+C to stop both services."

# Stop both if either child exits unexpectedly
wait -n "$API_PID" "$STUDIO_PID"
echo "ERROR: One of the services exited unexpectedly. Check logs: $API_LOG | $STUDIO_LOG"
exit 1
