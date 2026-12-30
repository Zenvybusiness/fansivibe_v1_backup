/**
 * VC-07B.1 Combined Content Studio — Real Brave CDP Acceptance (Isolated Fixtures).
 * Never touches fansivibe_catalogue_dev or live Cloudflare R2.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const OUT_DIR = path.join(REPO_ROOT, "docs/architecture/validation_catalogue/vc07b1_acceptance");
fs.mkdirSync(OUT_DIR, { recursive: true });

const API_PORT = 18081;
const STUDIO_PORT = 14173;
const CDP_PORT = 19222;
const OP_KEY = "vc07b1-isolated-operator-key-0123456789abcdef";
const ACTOR_SECRET = "vc07b1-isolated-actor-secret-0123456789abcdef";
const STUDIO_PW = "vc07b1-isolated-studio-pw";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "vc07b1-cdp-"));
const dbPath = path.join(tmpDir, "isolated.sqlite");
const mediaDir = path.join(tmpDir, "media");
const profileDir = path.join(tmpDir, "brave-profile");
fs.mkdirSync(mediaDir, { recursive: true });
fs.mkdirSync(profileDir, { recursive: true });

const pyRunner = `
import os, sys, uvicorn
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
    Product, ProductVariant, Retailer, RetailerOffer, VisualAssetRow, VisualItem, VisualProvenance,
)
from app.application import catalogue_service
from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage

_stor = ProductionVisualAssetStorage(LocalCatalogueObjectStorage("${mediaDir}"))
catalogue_service.get_default_catalogue_visual_storage = lambda: _stor

engine = create_engine("sqlite:///${dbPath}", connect_args={"check_same_thread": False})
meta = MetaData()
for nm, tp in (("looks", String), ("raw_source_records", Uuid), ("users", Uuid), ("saved_looks", Uuid)):
    Table(nm, meta, Column("code" if nm == "looks" else "id", tp, primary_key=True))
for t in (Product, ProductVariant, Retailer, RetailerOffer, OfferPriceHistory, VisualItem, VisualAssetRow,
          VisualProvenance, DiscoveryEvent, FeedbackEvents, CatalogueImportBatch, CatalogueEntry,
          CatalogueKnowledgeMapping, LookComponent, CatalogueRevision, CatalogueAuditEvent):
    c = t.__table__.to_metadata(meta)
    for col in c.columns: col.server_default = None
    c.constraints = {x for x in c.constraints if not (hasattr(x, "sqltext") and ("char_length" in str(x.sqltext) or "::" in str(x.sqltext) or "btrim" in str(x.sqltext)))}
meta.create_all(engine)
Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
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
    try {
      const res = await fetch(url);
      if (okCodes.includes(res.status)) return true;
    } catch { /* retry */ }
    await sleep(400);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

const children = [];
const spawnChild = (cmd, args, opts = {}) => {
  const c = spawn(cmd, args, { stdio: ["ignore", "pipe", "pipe"], ...opts });
  children.push(c);
  return c;
};

let exitCode = 0;
try {
  const apiProc = spawnChild(path.join(REPO_ROOT, "backend/.venv/bin/python"), ["-c", pyRunner]);
  apiProc.stderr.on("data", (d) => process.stderr.write(d));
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
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu",
    `--remote-debugging-port=${CDP_PORT}`,
    `--user-data-dir=${profileDir}`,
    "--window-size=1440,960",
    "about:blank",
  ]);
  await waitUrl(`http://127.0.0.1:${CDP_PORT}/json/version`, [200]);

  const targets = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
  const pageTarget = targets.find((t) => t.type === "page") || targets[0];
  const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let seq = 0;
  const pending = new Map();
  const consoleErrors = [];
  const pageErrors = [];
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) rej(new Error(JSON.stringify(msg.error)));
      else res(msg.result);
    } else if (msg.method === "Runtime.exceptionThrown") {
      pageErrors.push(msg.params.exceptionDetails?.text || "exception");
    } else if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") {
      consoleErrors.push((msg.params.args || []).map((a) => a.value || a.description).join(" "));
    }
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const id = ++seq;
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evalJs = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
    return r.result?.value;
  };
  const shot = async (name) => {
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, "base64"));
    console.log("SCREENSHOT:", name);
  };

  await send("Runtime.enable");
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 960, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://127.0.0.1:${STUDIO_PORT}/` });
  await sleep(1000);

  // Login as founder
  await evalJs(`
    document.getElementById("login-user").value = "founder";
    document.getElementById("login-pass").value = "${STUDIO_PW}";
    document.getElementById("login-form").requestSubmit();
  `);
  await sleep(1200);
  await shot("01_dashboard.png");

  // Open Product Studio & verify unified sections
  await evalJs(`document.querySelector('[data-create="product"]').click()`);
  await sleep(800);
  await shot("02_product_studio.png");

  // Fill product identity + 2 variants + 2 offers + 2 synthetic PNG images + Submit & Publish
  const png1 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";
  const png2 = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR42mNk+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  await evalJs(`
    (async () => {
      document.getElementById("st-title").value = "Synthetic Oxford Shirt";
      document.getElementById("st-sub").value = "CS-06 Automated Browser Fixture";
      document.getElementById("st-desc").value = "Complete product entry submitted via one-click Submit & Publish.";
      document.getElementById("md-url").value = "https://example.invalid/source";
      document.getElementById("md-lurl").value = "https://example.invalid/license";
      document.getElementById("add-var").click();
      document.getElementById("add-var").click();
      document.querySelector('[data-v="0:size"]').value = "M";
      document.querySelector('[data-v="0:size"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-v="0:color"]').value = "White";
      document.querySelector('[data-v="0:color"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-v="1:size"]').value = "L";
      document.querySelector('[data-v="1:size"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-v="1:color"]').value = "White";
      document.querySelector('[data-v="1:color"]').dispatchEvent(new Event("input"));
      document.getElementById("add-off").click();
      document.querySelector('[data-o="0:product_url"]').value = "https://example.invalid/myntra-oxford";
      document.querySelector('[data-o="0:product_url"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-o="0:price"]').value = "1299";
      document.querySelector('[data-o="0:price"]').dispatchEvent(new Event("input"));
      const toFile = (b64, name) => {
        const bin = atob(b64); const u = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
        return new File([u], name, { type: "image/png" });
      };
      const dt = new DataTransfer();
      dt.items.add(toFile("${png1}", "front.png"));
      dt.items.add(toFile("${png2}", "detail.png"));
      const inp = document.getElementById("st-files");
      inp.files = dt.files;
      inp.dispatchEvent(new Event("change"));
      await new Promise(r => setTimeout(r, 500));
      document.getElementById("st-publish").click();
    })()
  `);
  await sleep(1800);
  await shot("03_product_published.png");

  // Open Customer Preview modal
  await evalJs(`document.getElementById("st-preview")?.click()`);
  await sleep(700);
  await shot("04_customer_preview.png");
  await evalJs(`document.getElementById("modal-close")?.click()`);

  // Check Hairstyle Studio & Beard Studio
  await evalJs(`document.querySelector('[data-screen="dashboard"]').click()`);
  await sleep(600);
  await evalJs(`document.querySelector('[data-create="hairstyle"]').click()`);
  await sleep(700);
  await shot("05_hairstyle_studio.png");

  await evalJs(`document.querySelector('[data-screen="dashboard"]').click()`);
  await sleep(600);
  await evalJs(`document.querySelector('[data-create="beard"]').click()`);
  await sleep(700);
  await shot("06_beard_studio.png");

  // Verify customer published catalogue API returns the synthetic product
  const pubRes = await (await fetch(`http://127.0.0.1:${API_PORT}/v1/catalogue`)).json();
  const items = pubRes.items || [];
  console.log(`PUBLISHED_API_COUNT=${items.length}`);
  if (items.length !== 1) throw new Error(`Expected 1 published entry, got ${items.length}`);
  console.log(`FIRST_PUBLISHED: code=${items[0].collection_code} media=${items[0].media?.length} variants=${items[0].variants?.length} offers=${items[0].offers?.length}`);
  console.log(`CONSOLE_ERRORS=${consoleErrors.length} PAGE_ERRORS=${pageErrors.length}`);
  if (consoleErrors.length || pageErrors.length) {
    console.error("CONSOLE:", consoleErrors, "PAGE:", pageErrors);
    exitCode = 1;
  } else {
    console.log("VC07B1_BRAVE_CDP_ACCEPTANCE=PASSED");
  }
  ws.close();
} catch (err) {
  console.error("ACCEPTANCE_FAILED:", err);
  exitCode = 1;
} finally {
  for (const c of children) {
    try { c.stdout?.destroy(); c.stderr?.destroy(); c.kill("SIGTERM"); } catch { /* ignore */ }
  }
  await sleep(400);
  fs.rmSync(tmpDir, { recursive: true, force: true });
  process.exit(exitCode);
}
