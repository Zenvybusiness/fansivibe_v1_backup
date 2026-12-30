/**
 * CS-06 A + D — Full Admin Studio Brave CDP Workflow & 1280x800 Capture.
 * Isolated SQLite DB + LocalCatalogueObjectStorage (zero pilot DB / live R2 writes).
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const OUT_DIR = path.join(REPO_ROOT, "docs/architecture/validation_catalogue/cs06_final_acceptance");
fs.mkdirSync(OUT_DIR, { recursive: true });

const API_PORT = 18083;
const STUDIO_PORT = 14175;
const CDP_PORT = 19224;
const OP_KEY = "cs06-isolated-operator-key-0123456789abcdef";
const ACTOR_SECRET = "cs06-isolated-actor-secret-0123456789abcdef";
const STUDIO_PW = "cs06-isolated-studio-pw";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "cs06-cdp-"));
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
    try { const res = await fetch(url); if (okCodes.includes(res.status)) return true; } catch { /* retry */ }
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
    "--headless=new", "--no-sandbox", "--disable-gpu",
    `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${profileDir}`,
    "--window-size=1280,800", "about:blank",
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
  const shot = async (name) => {
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, "base64"));
    console.log("SCREENSHOT:", name);
  };

  await send("Runtime.enable");
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://127.0.0.1:${STUDIO_PORT}/` });
  await sleep(600);
  await evalJs(`document.getElementById("login-user").value="founder";document.getElementById("login-pass").value="${STUDIO_PW}";document.getElementById("login-form").requestSubmit();`);
  await sleep(900);
  await shot("1280x800_dashboard.png");

  // A1. Create product with 3 images, 2 variants, 3 retailer offers -> save draft -> change primary -> reopen -> preview -> publish -> edit
  const p1 = "iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAYAAADED76LAAAAGXRFWHRTb2Z0d2FyZQBBZG9iZSBJbWFnZVJlYWR5ccllPAAAABhJREFUeNpi+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  const p2 = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR42mNk+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  const p3 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

  await evalJs(`document.querySelector('[data-create="product"]').click()`);
  await sleep(600);
  await evalJs(`
    (async () => {
      const set = (sel, v) => { const el = document.querySelector(sel); el.value = v; el.dispatchEvent(new Event("input")); };
      set('[data-field="title"]', "CS-06 Oxford Shirt");
      set('[data-field="brand"]', "SyntheticBrand");
      set('[data-field="sku"]', "CS06-OX-1");
      set('[data-field="short_description"]', "Synthetic CS-06 product with 3 images, 2 variants, and 3 retailer offers.");
      set('[data-field="source_evidence"]', "https://example.invalid/src");
      document.querySelector('[data-field="rights_confirmed"]').checked = true;
      set('[data-field="suits"]', "Office and smart-casual wardrobes");
      set('[data-field="limitations"]', "Check shoulder fit before purchase.");
      set('[data-field="guidance"]', "Pair with chinos or dark denim.");
      document.getElementById("add-var").click(); document.getElementById("add-var").click();
      set('[data-v="0:color"]', "White"); set('[data-v="0:size"]', "M"); set('[data-v="0:sku"]', "CS06-M");
      set('[data-v="1:color"]', "White"); set('[data-v="1:size"]', "L"); set('[data-v="1:sku"]', "CS06-L");
      document.getElementById("add-off").click(); document.getElementById("add-off").click(); document.getElementById("add-off").click();
      set('[data-o="0:retailer_slug"]', "amazon"); set('[data-o="0:product_url"]', "https://example.invalid/amz"); set('[data-o="0:price"]', "1199");
      set('[data-o="1:retailer_slug"]', "myntra"); set('[data-o="1:product_url"]', "https://example.invalid/myn"); set('[data-o="1:price"]', "1299");
      set('[data-o="2:retailer_slug"]', "flipkart"); set('[data-o="2:product_url"]', "https://example.invalid/flp"); set('[data-o="2:price"]', "1399");
      const toFile = (b64, name) => { const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i); return new File([u], name, { type: "image/png" }); };
      const dt = new DataTransfer();
      dt.items.add(toFile("${p1}", "1.png")); dt.items.add(toFile("${p2}", "2.png")); dt.items.add(toFile("${p3}", "3.png"));
      const inp = document.getElementById("ed-files"); inp.files = dt.files; inp.dispatchEvent(new Event("change"));
    })()
  `);
  await sleep(600);
  // Save draft
  await evalJs(`document.getElementById("ed-draft").click()`);
  await sleep(1500);
  // Leave to Drafts and reopen
  await evalJs(`document.querySelector('[data-nav="Drafts"]').click()`);
  await sleep(600);
  await evalJs(`document.querySelector('.entry').click()`);
  await sleep(700);
  // Change primary image
  await evalJs(`document.querySelector('[data-mprim="1"]')?.click()`);
  await sleep(700);
  await shot("1280x800_product_studio.png");
  // Preview
  await evalJs(`document.getElementById("ed-preview").click()`);
  await sleep(500);
  // Back & Submit & Publish
  await evalJs(`document.getElementById("det-back").click()`);
  await sleep(500);
  await evalJs(`document.getElementById("ed-publish").click()`);
  await sleep(1500);
  // Edit existing entry without duplicate
  await evalJs(`document.querySelector('[data-field="subtitle"]').value="Updated without duplicate"; document.getElementById("ed-draft").click();`);
  await sleep(1200);
  // Screenshot library at 1280x800
  await evalJs(`document.querySelector('[data-nav="Products"]').click()`);
  await sleep(700);
  await shot("1280x800_product_library.png");

  // A2. Create & publish 1 Hairstyle (no offers)
  await evalJs(`document.querySelector('[data-nav="Dashboard"]').click()`);
  await sleep(500);
  await evalJs(`document.querySelector('[data-create="hairstyle"]').click()`);
  await sleep(500);
  await evalJs(`
    (async () => {
      const set = (sel, v) => { const el = document.querySelector(sel); el.value = v; el.dispatchEvent(new Event("input")); };
      set('[data-field="title"]', "CS-06 Textured Crop");
      set('[data-field="short_description"]', "Synthetic hairstyle reference with suitability, limitations, and maintenance.");
      set('[data-field="source_evidence"]', "https://example.invalid/hair-src");
      document.querySelector('[data-field="rights_confirmed"]').checked = true;
      set('[data-field="suits"]', "Straight to wavy hair textures");
      set('[data-field="limitations"]', "May require extra styling for tight curls");
      set('[data-field="guidance"]', "Trim every 3-4 weeks; matte clay finish.");
      const toFile = (b64, name) => { const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i); return new File([u], name, { type: "image/png" }); };
      const dt = new DataTransfer(); dt.items.add(toFile("${p2}", "hair.png"));
      const inp = document.getElementById("ed-files"); inp.files = dt.files; inp.dispatchEvent(new Event("change"));
      await new Promise(r => setTimeout(r, 400));
      document.getElementById("ed-publish").click();
    })()
  `);
  await sleep(1400);

  // A3. Create & publish 1 Beard reference (no offers)
  await evalJs(`document.querySelector('[data-nav="Dashboard"]').click()`);
  await sleep(500);
  await evalJs(`document.querySelector('[data-create="beard"]').click()`);
  await sleep(500);
  await evalJs(`
    (async () => {
      const set = (sel, v) => { const el = document.querySelector(sel); el.value = v; el.dispatchEvent(new Event("input")); };
      set('[data-field="title"]', "CS-06 Short Stubble");
      set('[data-field="short_description"]', "Synthetic beard reference with suitability, limitations, and trimming guidance.");
      set('[data-field="source_evidence"]', "https://example.invalid/beard-src");
      document.querySelector('[data-field="rights_confirmed"]').checked = true;
      set('[data-field="suits"]', "Even moderate-to-high facial hair growth");
      set('[data-field="limitations"]', "Patchy cheeks may benefit from cleaner line placement");
      set('[data-field="guidance"]', "Trim at 3mm twice weekly; clean neckline above Adam's apple.");
      const toFile = (b64, name) => { const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i); return new File([u], name, { type: "image/png" }); };
      const dt = new DataTransfer(); dt.items.add(toFile("${p3}", "beard.png"));
      const inp = document.getElementById("ed-files"); inp.files = dt.files; inp.dispatchEvent(new Event("change"));
      await new Promise(r => setTimeout(r, 400));
      document.getElementById("ed-publish").click();
    })()
  `);
  await sleep(1400);

  // Verify Discover Preview card count & API
  const pubRes = await (await fetch(`http://127.0.0.1:${API_PORT}/v1/catalogue`)).json();
  const items = pubRes.items || [];
  console.log(`PUBLISHED_COUNT=${items.length}`);
  for (const it of items) {
    console.log(`  ENTRY: code=${it.collection_code} title="${it.title}" media=${it.media?.length} variants=${it.variants?.length} offers=${it.offers?.length}`);
  }
  if (items.length !== 3) throw new Error(`Expected 3 published entries (product + hairstyle + beard), got ${items.length}`);
  const prod = items.find((x) => x.title === "CS-06 Oxford Shirt");
  if (!prod || prod.media.length !== 3 || prod.variants.length !== 2 || prod.offers.length !== 3) {
    throw new Error(`Product mismatch: ${JSON.stringify(prod)}`);
  }
  console.log(`CONSOLE_ERRORS=${consoleErrors.length} PAGE_ERRORS=${pageErrors.length}`);
  if (consoleErrors.length || pageErrors.length) { console.error(consoleErrors, pageErrors); exitCode = 1; }
  else console.log("CS06_ADMIN_WORKFLOW=PASSED");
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
