/**
 * CS-UI-01 Side-by-Side Reference vs Implementation Brave CDP Capture.
 * Uses isolated SQLite DB + LocalCatalogueObjectStorage (zero pilot DB / live R2 writes).
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const OUT_DIR = path.join(REPO_ROOT, "docs/architecture/validation_catalogue/cs_ui_01_comparison");
const REF_HTML = path.join(REPO_ROOT, "docs/design/combined_content_studio/fansivibe_combined_content_studio_prototype.html");
fs.mkdirSync(OUT_DIR, { recursive: true });

const API_PORT = 18082;
const STUDIO_PORT = 14174;
const CDP_PORT = 19223;
const OP_KEY = "csui01-isolated-operator-key-0123456789abcdef";
const ACTOR_SECRET = "csui01-isolated-actor-secret-0123456789abcdef";
const STUDIO_PW = "csui01-isolated-studio-pw";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "csui01-cdp-"));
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
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu",
    `--remote-debugging-port=${CDP_PORT}`,
    `--user-data-dir=${profileDir}`,
    "--window-size=1440,900",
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
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

  // 1. Capture REFERENCE prototype screenshots at 1440x900
  await send("Page.navigate", { url: `file://${REF_HTML}` });
  await sleep(600);
  await shot("ref_01_dashboard.png");
  await evalJs(`start('Products'); sample();`);
  await sleep(400);
  await shot("ref_02_product_studio.png");
  await evalJs(`preview();`);
  await sleep(400);
  await shot("ref_03_detail_preview.png");

  // 2. Capture REAL implementation screenshots at 1440x900
  await send("Page.navigate", { url: `http://127.0.0.1:${STUDIO_PORT}/` });
  await sleep(700);
  await evalJs(`
    document.getElementById("login-user").value = "founder";
    document.getElementById("login-pass").value = "${STUDIO_PW}";
    document.getElementById("login-form").requestSubmit();
  `);
  await sleep(1000);
  await shot("impl_01_dashboard.png");

  // Product Studio
  await evalJs(`document.querySelector('[data-create="product"]').click()`);
  await sleep(700);

  // Fill product with 2 synthetic PNGs, 1 variant, 1 offer, suitability info
  const png1 = "iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAYAAADED76LAAAAGXRFWHRTb2Z0d2FyZQBBZG9iZSBJbWFnZVJlYWR5ccllPAAAABhJREFUeNpi+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  const png2 = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR42mNk+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  await evalJs(`
    (async () => {
      document.querySelector('[data-field="title"]').value = "Classic Oxford Shirt";
      document.querySelector('[data-field="subtitle"]').value = "Synthetic CS-UI-01 fixture";
      document.querySelector('[data-field="brand"]').value = "Example Brand";
      document.querySelector('[data-field="sku"]').value = "DEMO-001";
      document.querySelector('[data-field="short_description"]').value = "Illustrative product reference entered inside the real unified Content Studio.";
      document.querySelector('[data-field="source_evidence"]').value = "https://example.invalid/source";
      document.querySelector('[data-field="rights_confirmed"]').checked = true;
      document.querySelector('[data-field="suits"]').value = "Compatible smart-casual and office wardrobes";
      document.querySelector('[data-field="why"]').value = "Structured oxford cloth holds collar shape cleanly.";
      document.querySelector('[data-field="limitations"]').value = "General reference only; check individual chest/shoulder fit.";
      document.querySelector('[data-field="guidance"]').value = "Wear tucked with chinos or untucked over dark denim.";
      document.getElementById("add-var").click();
      document.querySelector('[data-v="0:color"]').value = "Light blue";
      document.querySelector('[data-v="0:color"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-v="0:size"]').value = "M";
      document.querySelector('[data-v="0:size"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-v="0:sku"]').value = "DEMO-M";
      document.querySelector('[data-v="0:sku"]').dispatchEvent(new Event("input"));
      document.getElementById("add-off").click();
      document.querySelector('[data-o="0:product_url"]').value = "https://example.invalid/oxford-m";
      document.querySelector('[data-o="0:product_url"]').dispatchEvent(new Event("input"));
      document.querySelector('[data-o="0:price"]').value = "899";
      document.querySelector('[data-o="0:price"]').dispatchEvent(new Event("input"));
      const toFile = (b64, name) => {
        const bin = atob(b64); const u = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
        return new File([u], name, { type: "image/png" });
      };
      const dt = new DataTransfer();
      dt.items.add(toFile("${png1}", "front.png"));
      dt.items.add(toFile("${png2}", "detail.png"));
      const inp = document.getElementById("ed-files");
      inp.files = dt.files;
      inp.dispatchEvent(new Event("change"));
    })()
  `);
  await sleep(600);
  await shot("impl_02_product_studio.png");

  // Live unsaved customer-style preview
  await evalJs(`document.getElementById("ed-preview").click()`);
  await sleep(500);
  await shot("impl_03_detail_preview.png");

  // Back to editor & Submit & Publish
  await evalJs(`document.getElementById("det-back").click()`);
  await sleep(400);
  await evalJs(`document.getElementById("ed-publish").click()`);
  await sleep(1600);

  // Image-first Product Library
  await evalJs(`document.querySelector('[data-nav="Products"]').click()`);
  await sleep(700);
  await shot("impl_04_product_library.png");

  // Hairstyle & Beard Studios
  await evalJs(`document.querySelector('[data-nav="Dashboard"]').click()`);
  await sleep(500);
  await evalJs(`document.querySelector('[data-create="hairstyle"]').click()`);
  await sleep(500);
  await shot("impl_05_hairstyle_studio.png");

  await evalJs(`document.querySelector('[data-nav="Dashboard"]').click()`);
  await sleep(500);
  await evalJs(`document.querySelector('[data-create="beard"]').click()`);
  await sleep(500);
  await shot("impl_06_beard_studio.png");

  // Responsive check (390x844 mobile viewport)
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await evalJs(`document.querySelector('[data-nav="Dashboard"]').click()`);
  await sleep(500);
  await shot("impl_07_mobile_dashboard.png");

  // Verify published catalogue API
  const pubRes = await (await fetch(`http://127.0.0.1:${API_PORT}/v1/catalogue`)).json();
  console.log(`PUBLISHED_API_COUNT=${(pubRes.items || []).length}`);
  if ((pubRes.items || []).length !== 1) throw new Error(`Expected 1 published entry, got ${(pubRes.items || []).length}`);
  console.log(`CONSOLE_ERRORS=${consoleErrors.length} PAGE_ERRORS=${pageErrors.length}`);
  if (consoleErrors.length || pageErrors.length) {
    console.error("CONSOLE:", consoleErrors, "PAGE:", pageErrors);
    exitCode = 1;
  } else {
    console.log("CS_UI_01_ACCEPTANCE=PASSED");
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
