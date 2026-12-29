#!/usr/bin/env bash
set -euo pipefail

# Consolidated Founder Startup — FastAPI + Private Admin Studio (Zero Secrets in Repo)
# Usage: bash backend/scripts/start_admin_studio.sh [path/to/catalogue-pilot.env]

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="${1:-$HOME/.config/fansivibe/catalogue-pilot.env}"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: Env file not found: $ENV_FILE"
  echo "Create it outside Git (chmod 600) with:"
  echo "  DATABASE_URL=postgresql+psycopg://<user>:<pass>@127.0.0.1:<port>/<persistent_catalogue_db>"
  echo "  FANSIVIBE_OPERATOR_API_KEY=<32+-char-random-key>"
  echo "  FANSIVIBE_ADMIN_ACTOR_SECRET=<32+-char-random-secret>"
  echo "  ADMIN_STUDIO_PASSWORD=<founder-login-passcode>"
  echo "  ADMIN_STUDIO_ACTORS=founder,cofounder"
  echo "  MEDIA_STORAGE_PROVIDER=fake   # use 'r2' only after explicit R2 pilot authorization"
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
      echo "Point DATABASE_URL to your authorized persistent catalogue DB."
      exit 1
      ;;
  esac
fi

export MEDIA_STORAGE_PROVIDER="${MEDIA_STORAGE_PROVIDER:-fake}"
export ADMIN_STUDIO_ACTORS="${ADMIN_STUDIO_ACTORS:-founder,cofounder}"
export ADMIN_STUDIO_PORT="${ADMIN_STUDIO_PORT:-4173}"
export ADMIN_STUDIO_BACKEND_PORT="${ADMIN_STUDIO_BACKEND_PORT:-8000}"
export ADMIN_STUDIO_BACKEND_URL="http://127.0.0.1:${ADMIN_STUDIO_BACKEND_PORT}"

API_PID=""
STUDIO_PID=""
cleanup() {
  echo ""
  echo "Shutting down Admin Studio and backend..."
  [ -n "$STUDIO_PID" ] && kill "$STUDIO_PID" 2>/dev/null || true
  [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null || true
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting FastAPI backend on http://127.0.0.1:${ADMIN_STUDIO_BACKEND_PORT} (storage=${MEDIA_STORAGE_PROVIDER})..."
(cd "$REPO_ROOT/backend" && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$ADMIN_STUDIO_BACKEND_PORT") &
API_PID=$!

echo "Starting Private Admin Studio on http://127.0.0.1:${ADMIN_STUDIO_PORT}..."
node "$REPO_ROOT/admin_studio/server.mjs" &
STUDIO_PID=$!

echo ""
echo "Admin Studio ready: http://127.0.0.1:${ADMIN_STUDIO_PORT}"
echo "Actors enabled: ${ADMIN_STUDIO_ACTORS}"
echo "Press Ctrl+C to stop both services."
wait "$API_PID" "$STUDIO_PID"
