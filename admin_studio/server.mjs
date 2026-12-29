/**
 * Fansivibe Private Admin Studio — Server-Side Session Proxy (D2 + D3).
 *
 * Zero external dependencies (Node.js built-ins only).
 * - Never exposes FANSIVIBE_OPERATOR_API_KEY or FANSIVIBE_ADMIN_ACTOR_SECRET to the browser.
 * - Uses HttpOnly + SameSite=Strict session cookies mapped server-side.
 * - Signs X-Admin-Actor with HMAC-SHA256 so the backend verifies actor identity.
 */

import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(__dirname, "public");

const PORT = Number(process.env.ADMIN_STUDIO_PORT || 4173);
const BACKEND_URL = (process.env.ADMIN_STUDIO_BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const OPERATOR_KEY = process.env.FANSIVIBE_OPERATOR_API_KEY || "";
const ACTOR_SECRET = process.env.FANSIVIBE_ADMIN_ACTOR_SECRET || OPERATOR_KEY;
const LOGIN_PASSWORD = process.env.ADMIN_STUDIO_PASSWORD || OPERATOR_KEY;
const LOGIN_USERS = (process.env.ADMIN_STUDIO_ACTORS || "founder").split(",").map((s) => s.trim()).filter(Boolean);
const SESSION_TTL_MS = Number(process.env.ADMIN_STUDIO_SESSION_TTL_HOURS || 8) * 3600 * 1000;
const SECURE_COOKIE = process.env.ADMIN_STUDIO_SECURE_COOKIE === "true";

const sessions = new Map();
const SESSION_COOKIE = "fv_admin_sid";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json; charset=utf-8",
};

function parseCookies(header) {
  const out = {};
  if (!header) return out;
  for (const part of header.split(";")) {
    const idx = part.indexOf("=");
    if (idx === -1) continue;
    out[part.slice(0, idx).trim()] = decodeURIComponent(part.slice(idx + 1).trim());
  }
  return out;
}

function signActor(actor, ts, nonce, method, upstreamPathname) {
  const payload = `${actor}|${ts}|${nonce}|${method.toUpperCase()}|${upstreamPathname}`;
  return crypto.createHmac("sha256", ACTOR_SECRET || "dev-unconfigured").update(payload).digest("hex");
}

function getActiveSession(req) {
  const cookies = parseCookies(req.headers.cookie);
  const sid = cookies[SESSION_COOKIE];
  if (!sid) return null;
  const sess = sessions.get(sid);
  if (!sess) return null;
  if (Date.now() - sess.createdAt > SESSION_TTL_MS) {
    sessions.delete(sid);
    return null;
  }
  return { sid, ...sess };
}

function cookieFlags(maxAge) {
  const parts = ["HttpOnly", "SameSite=Strict", "Path=/"];
  if (SECURE_COOKIE) parts.push("Secure");
  if (typeof maxAge === "number") parts.push(`Max-Age=${maxAge}`);
  return parts.join("; ");
}

function sendJson(res, status, data, extraHeaders = {}) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    ...extraHeaders,
  });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

function safeEqual(a, b) {
  const ab = Buffer.from(a || "");
  const bb = Buffer.from(b || "");
  if (ab.length !== bb.length) return false;
  return crypto.timingSafeEqual(ab, bb);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
  const pathname = url.pathname;

  // --- Auth endpoints ---
  if (pathname === "/auth/login" && req.method === "POST") {
    if (!OPERATOR_KEY || !LOGIN_PASSWORD) {
      return sendJson(res, 503, { error: "Admin Studio server credentials not configured." });
    }
    const raw = await readBody(req);
    let body = {};
    try { body = JSON.parse(raw.toString("utf-8")); } catch { return sendJson(res, 400, { error: "Invalid JSON" }); }
    const actor = String(body.username || "").trim();
    const password = String(body.password || "");
    if (!LOGIN_USERS.includes(actor) || !safeEqual(password, LOGIN_PASSWORD)) {
      return sendJson(res, 401, { error: "Invalid founder credentials." });
    }
    const sid = crypto.randomBytes(32).toString("hex");
    const csrfToken = crypto.randomBytes(24).toString("hex");
    sessions.set(sid, { actor, csrfToken, createdAt: Date.now() });
    return sendJson(
      res,
      200,
      { authenticated: true, actor, csrfToken },
      { "Set-Cookie": `${SESSION_COOKIE}=${sid}; ${cookieFlags()}` }
    );
  }

  if (pathname === "/auth/logout" && req.method === "POST") {
    const sess = getActiveSession(req);
    if (sess) {
      const providedCsrf = String(req.headers["x-csrf-token"] || "");
      if (!safeEqual(providedCsrf, sess.csrfToken)) {
        return sendJson(res, 403, { error: "CSRF token missing or invalid." });
      }
      sessions.delete(sess.sid);
    }
    return sendJson(
      res,
      200,
      { authenticated: false },
      { "Set-Cookie": `${SESSION_COOKIE}=; ${cookieFlags(0)}` }
    );
  }

  if (pathname === "/auth/me" && req.method === "GET") {
    const sess = getActiveSession(req);
    if (!sess) return sendJson(res, 401, { authenticated: false });
    return sendJson(res, 200, { authenticated: true, actor: sess.actor, csrfToken: sess.csrfToken });
  }

  // --- Authenticated API proxy to FastAPI ---
  if (pathname.startsWith("/api/")) {
    const sess = getActiveSession(req);
    if (!sess) return sendJson(res, 401, { error: "Authentication required." });
    const isMutating = !["GET", "HEAD", "OPTIONS"].includes(req.method);
    if (isMutating) {
      const providedCsrf = String(req.headers["x-csrf-token"] || "");
      if (!safeEqual(providedCsrf, sess.csrfToken)) {
        return sendJson(res, 403, { error: "CSRF token missing or invalid." });
      }
    }

    const upstreamPathname = pathname.replace(/^\/api/, "/v1/admin/catalogue");
    const upstreamPath = upstreamPathname + url.search;
    const upstreamUrl = new URL(upstreamPath, BACKEND_URL);
    const body = await readBody(req);
    const ts = Math.floor(Date.now() / 1000);
    const nonce = crypto.randomBytes(16).toString("hex");
    const headers = {
      "X-Operator-Key": OPERATOR_KEY,
      "X-Admin-Actor": sess.actor,
      "X-Admin-Actor-Ts": String(ts),
      "X-Admin-Actor-Nonce": nonce,
      "X-Admin-Actor-Sig": signActor(sess.actor, ts, nonce, req.method, upstreamPathname),
    };
    if (req.headers["content-type"]) headers["content-type"] = req.headers["content-type"];
    if (body.length) headers["content-length"] = String(body.length);

    try {
      const upstreamRes = await fetch(upstreamUrl, {
        method: req.method,
        headers,
        body: ["GET", "HEAD"].includes(req.method) ? undefined : body,
      });
      const respBuf = Buffer.from(await upstreamRes.arrayBuffer());
      const outHeaders = { "Cache-Control": "no-store" };
      const ct = upstreamRes.headers.get("content-type");
      const cd = upstreamRes.headers.get("content-disposition");
      if (ct) outHeaders["Content-Type"] = ct;
      if (cd) outHeaders["Content-Disposition"] = cd;
      res.writeHead(upstreamRes.status, outHeaders);
      res.end(respBuf);
    } catch (err) {
      sendJson(res, 502, { error: "Backend unreachable.", detail: String(err.message || err) });
    }
    return;
  }

  // --- Static files ---
  let filePath = path.join(PUBLIC_DIR, pathname === "/" ? "index.html" : pathname);
  if (!filePath.startsWith(PUBLIC_DIR) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    filePath = path.join(PUBLIC_DIR, "index.html");
  }
  const ext = path.extname(filePath);
  res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream", "Cache-Control": "no-store" });
  fs.createReadStream(filePath).pipe(res);
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Fansivibe Admin Studio listening on http://127.0.0.1:${PORT} -> proxy ${BACKEND_URL}`);
});
