# Fansivibe Private Admin Studio V1

Zero-dependency desktop-first web application (Node.js built-ins + pure ESM) implementing all 13 Admin Studio screens with server-side session authentication and HMAC-signed operator actor forwarding.

## Security Model (D3)
- **Zero secrets in the browser:** `FANSIVIBE_OPERATOR_API_KEY` and `FANSIVIBE_ADMIN_ACTOR_SECRET` stay strictly on the Node.js proxy process.
- Sessions use `HttpOnly; SameSite=Strict` cookies mapped server-side.
- The proxy signs `X-Admin-Actor` with HMAC-SHA256; FastAPI rejects invalid signatures.

## Local Startup

1. Start FastAPI backend (pointing at an isolated dev/test database):
   ```bash
   export FANSIVIBE_OPERATOR_API_KEY="<your-32+-char-operator-key>"
   export FANSIVIBE_ADMIN_ACTOR_SECRET="<your-actor-hmac-secret>"
   cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. Start Admin Studio proxy in a second terminal:
   ```bash
   export FANSIVIBE_OPERATOR_API_KEY="<same-operator-key>"
   export FANSIVIBE_ADMIN_ACTOR_SECRET="<same-actor-hmac-secret>"
   export ADMIN_STUDIO_PASSWORD="<founder-login-passcode>"
   export ADMIN_STUDIO_ACTORS="founder,cofounder"
   node admin_studio/server.mjs
   ```
3. Open `http://127.0.0.1:4173` and sign in.

## Environment Variables (no secrets committed)
| Variable | Default | Purpose |
|---|---|---|
| `ADMIN_STUDIO_PORT` | `4173` | Local HTTP port |
| `ADMIN_STUDIO_BACKEND_URL` | `http://127.0.0.1:8000` | Upstream FastAPI URL |
| `FANSIVIBE_OPERATOR_API_KEY` | *(required)* | Forwarded server-side as `X-Operator-Key` |
| `FANSIVIBE_ADMIN_ACTOR_SECRET` | falls back to operator key | HMAC-SHA256 key signing `X-Admin-Actor` |
| `ADMIN_STUDIO_PASSWORD` | falls back to operator key | Login passcode checked server-side |
| `ADMIN_STUDIO_ACTORS` | `founder` | Comma-separated allowed actor usernames |
