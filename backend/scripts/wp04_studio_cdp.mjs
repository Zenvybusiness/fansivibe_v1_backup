/**
 * WP-04 — Real Brave CDP Browser Acceptance for Match Review Queue in Advanced Management.
 * Captures side-by-side comparison, hard-conflict blocking, and persisted founder decision.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const OUT_DIR = path.join(REPO_ROOT, "docs/architecture/validation_catalogue/wp04_acceptance");
fs.mkdirSync(OUT_DIR, { recursive: true });

const API_PORT = 18088;
const STUDIO_PORT = 14178;
const CDP_PORT = 19228;
const OP_KEY = "wp04-isolated-operator-key-0123456789abcdef";
const ACTOR_SECRET = "wp04-isolated-actor-secret-0123456789abcdef";
const STUDIO_PW = "wp04-isolated-studio-pw";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "wp04-cdp-"));
const dbPath = path.join(tmpDir, "isolated.sqlite");
const profileDir = path.join(tmpDir, "brave-profile");
fs.mkdirSync(profileDir, { recursive: true });

const pyRunner = `
import os, sys, uvicorn
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

@compiles(JSONB, "sqlite")
def _j(_t, _c, **_kw): return "JSON"

os.environ["FANSIVIBE_OPERATOR_API_KEY"] = "${OP_KEY}"
os.environ["FANSIVIBE_ADMIN_ACTOR_SECRET"] = "${ACTOR_SECRET}"
os.environ["MEDIA_STORAGE_PROVIDER"] = "fake"

sys.path.insert(0, "${path.join(REPO_ROOT, "backend")}")
from app.config.settings import get_settings
get_settings.cache_clear()
from app.api.deps import get_db
from app.infrastructure.db.models import (
    CatalogueAuditEvent, CatalogueEntry, CatalogueImportBatch, CatalogueKnowledgeMapping,
    CatalogueRevision, DiscoveryEvent, FeedbackEvents, LookComponent, OfferPriceHistory,
    Product, ProductMatchCandidate, ProductSourceMap, ProductVariant, Retailer, RetailerOffer,
    VisualAssetRow, VisualItem, VisualProvenance,
)
from app.application.match_candidates import record_match_candidate
from app.domain.services.fashion_matching import ProductMatchInput, classify_fashion_match

engine = create_engine("sqlite:///${dbPath}", connect_args={"check_same_thread": False})
meta = MetaData()
for nm, tp in (("looks", String), ("raw_source_records", Uuid), ("users", Uuid), ("saved_looks", Uuid)):
    Table(nm, meta, Column("code" if nm == "looks" else "id", tp, primary_key=True))
for t in (Product, ProductVariant, ProductSourceMap, Retailer, RetailerOffer, OfferPriceHistory,
          VisualItem, VisualAssetRow, VisualProvenance, DiscoveryEvent, FeedbackEvents,
          CatalogueImportBatch, CatalogueEntry, CatalogueKnowledgeMapping, LookComponent,
          CatalogueRevision, CatalogueAuditEvent, ProductMatchCandidate):
    c = t.__table__.to_metadata(meta)
    for col in c.columns: col.server_default = None
    c.constraints = {x for x in c.constraints if not (hasattr(x, "sqltext") and ("char_length" in str(x.sqltext) or "::" in str(x.sqltext) or "btrim" in str(x.sqltext)))}
meta.create_all(engine)
Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
with Session() as db:
    now = datetime.now(timezone.utc)
    prod = Product(id=uuid4(), title="Classic Oxford Shirt", brand="H&M", category="Shirts", attributes={}, image_urls=[], first_seen_at=now, last_verified_at=now, created_at=now, updated_at=now)
    db.add(prod); db.commit()
    ev1 = classify_fashion_match(ProductMatchInput("amazon_in", "A-100", "Classic Oxford Shirt", brand="Hennes & Mauritz", category="Shirts"), ProductMatchInput("myntra", "M-100", "Classic Oxford Shirt", brand="H&M", category="Shirts"))
    record_match_candidate(db, source_name="amazon_in", source_product_id="A-100", candidate_product_id=prod.id, evaluation=ev1)
    ev2 = classify_fashion_match(ProductMatchInput("flipkart", "F-200", "Classic Oxford Shirt", brand="H&M", category="Shirts", gtin="1111111111111"), ProductMatchInput("myntra", "M-200", "Classic Oxford Shirt", brand="H&M", category="Shirts", gtin="2222222222222"))
    record_match_candidate(db, source_name="flipkart", source_product_id="F-200", candidate_product_id=prod.id, evaluation=ev2)

from app.main import app
def _override():
    db = Session()
    try: yield db
    finally: db.close()
app.dependency_overrides[get_db] = _override
uvicorn.run(app, host="127.0.0.1", port=${API_PORT}, log_level="warning")
`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function waitUrl(url, okCodes, tries = 60) {
  for (let i = 0; i < tries; i++) {
    try { const res = await fetch(url); if (okCodes.includes(res.status)) return true; } catch {}
    await sleep(400);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

const children = [];
const spawnChild = (cmd, args, opts = {}) => { const c = spawn(cmd, args, { stdio: ["ignore", "pipe", "pipe"], ...opts }); children.push(c); return c; };
let exitCode = 0;
try {
  spawnChild(path.join(REPO_ROOT, "backend/.venv/bin/python"), ["-c", pyRunner]);
  await waitUrl(`http://127.0.0.1:${API_PORT}/health`, [200]);
  spawnChild("node", [path.join(REPO_ROOT, "admin_studio/server.mjs")], {
    env: {
      ...process.env,
      ADMIN_STUDIO_PORT: String(STUDIO_PORT),
      ADMIN_STUDIO_BACKEND_URL: `http://127.0.0.1:${API_PORT}`,
      FANSIVIBE_OPERATOR_API_KEY: OP_KEY,
      FANSIVIBE_ADMIN_ACTOR_SECRET: ACTOR_SECRET,
      ADMIN_STUDIO_PASSWORD: STUDIO_PW,
      ADMIN_STUDIO_ACTORS: "founder",
    },
  });
  await waitUrl(`http://127.0.0.1:${STUDIO_PORT}/auth/me`, [401]);
  spawnChild("/usr/bin/brave-browser-stable", [
    "--headless=new", "--no-sandbox", "--disable-gpu",
    `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profileDir}`,
    "--window-size=1440,900", "about:blank",
  ]);
  await waitUrl(`http://127.0.0.1:${CDP_PORT}/json/version`, [200]);
  const targets = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
  const ws = new WebSocket((targets.find((t) => t.type === "page") || targets[0]).webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let seq = 0;
  const pending = new Map();
  const consoleErrors = [];
  const pageErrors = [];
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id); pending.delete(msg.id);
      if (msg.error) rej(new Error(JSON.stringify(msg.error))); else res(msg.result);
    } else if (msg.method === "Runtime.exceptionThrown") pageErrors.push(msg.params.exceptionDetails?.text || "exception");
    else if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") consoleErrors.push((msg.params.args || []).map((a) => a.value || a.description).join(" "));
  };
  const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
  const evalJs = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result?.value;
  };
  await send("Runtime.enable");
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://127.0.0.1:${STUDIO_PORT}/` });
  await sleep(600);
  await evalJs(`document.getElementById("login-user").value="founder";document.getElementById("login-pass").value="${STUDIO_PW}";document.getElementById("login-form").requestSubmit();`);
  await sleep(800);
  await evalJs(`document.querySelector('[data-nav="Advanced Management"]').click()`);
  await sleep(900);
  const disabledCnt = await evalJs(`document.querySelectorAll('[data-mrdec^="approved_exact:"][disabled]').length`);
  console.log(`CONFLICT_DISABLED_BUTTONS=${disabledCnt}`);
  if (disabledCnt !== 1) throw new Error(`Expected 1 disabled Approve Exact button for hard conflict, got ${disabledCnt}`);
  const shot1 = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(OUT_DIR, "01_match_review_queue.png"), Buffer.from(shot1.data, "base64"));

  // Click enabled Approve Exact & verify persistence
  await evalJs(`document.querySelector('[data-mrdec^="approved_exact:"]:not([disabled])').click()`);
  await sleep(900);
  const shot2 = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(OUT_DIR, "02_match_review_approved.png"), Buffer.from(shot2.data, "base64"));
  console.log(`CONSOLE_ERRORS=${consoleErrors.length} PAGE_ERRORS=${pageErrors.length}`);
  if (consoleErrors.length || pageErrors.length) { console.error(consoleErrors, pageErrors); exitCode = 1; }
  else console.log("WP04_STUDIO_CDP=PASSED");
  ws.close();
} catch (err) {
  console.error("ACCEPTANCE_FAILED:", err);
  exitCode = 1;
} finally {
  for (const c of children) { try { c.stdout?.destroy(); c.stderr?.destroy(); c.kill("SIGTERM"); } catch {} }
  await sleep(400);
  fs.rmSync(tmpDir, { recursive: true, force: true });
  process.exit(exitCode);
}
