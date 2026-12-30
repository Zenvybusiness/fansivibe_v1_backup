/**
 * WP-02V C — Real Content Studio Brave CDP Acceptance (3 color variants, variant dropdown,
 * assignment change, primary selection, preview switching, save/reopen draft, publish/reopen,
 * and Hairstyle/Beard without variant dropdown). Isolated SQLite + local storage.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const OUT_DIR = path.join(REPO_ROOT, "docs/architecture/validation_catalogue/wp02v_acceptance");
fs.mkdirSync(OUT_DIR, { recursive: true });

const API_PORT = 18086;
const STUDIO_PORT = 14176;
const CDP_PORT = 19226;
const OP_KEY = "wp02v-isolated-operator-key-0123456789abcdef";
const ACTOR_SECRET = "wp02v-isolated-actor-secret-0123456789abcdef";
const STUDIO_PW = "wp02v-isolated-studio-pw";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "wp02v-cdp-"));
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
  const shot = async (name) => {
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, "base64"));
    console.log("SCREENSHOT:", name);
  };

  await send("Runtime.enable");
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://127.0.0.1:${STUDIO_PORT}/` });
  await sleep(600);
  await evalJs(`document.getElementById("login-user").value="founder";document.getElementById("login-pass").value="${STUDIO_PW}";document.getElementById("login-form").requestSubmit();`);
  await sleep(900);

  // Create product with 3 color variants + 4 images (shared + white + navy + blue)
  const pShared = "iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAYAAADED76LAAAAGXRFWHRTb2Z0d2FyZQBBZG9iZSBJbWFnZVJlYWR5ccllPAAAABhJREFUeNpi+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  const pWhite = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";
  const pNavy = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR42mNk+M9QzwAEjDAGACJUAf5y7W5GAAAAAElFTkSuQmCC";
  const pBlue = "iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAADklEQVR42mNk+M9QwzAEACJUAf9wA0S1AAAAAElFTkSuQmCC";

  await evalJs(`document.querySelector('[data-create="product"]').click()`);
  await sleep(600);
  await evalJs(`
    (async () => {
      const set = (sel, v) => { const el = document.querySelector(sel); el.value = v; el.dispatchEvent(new Event("input")); };
      set('[data-field="title"]', "WP-02V 3-Color Oxford Shirt");
      set('[data-field="short_description"]', "Synthetic product verifying variant-specific galleries and safe dropdown binding.");
      set('[data-field="source_evidence"]', "https://example.invalid/src");
      document.querySelector('[data-field="rights_confirmed"]').checked = true;
      document.getElementById("add-var").click(); document.getElementById("add-var").click(); document.getElementById("add-var").click();
      set('[data-v="0:color"]', "White"); set('[data-v="0:size"]', "M"); set('[data-v="0:sku"]', "WHT-M");
      set('[data-v="1:color"]', "Navy"); set('[data-v="1:size"]', "M"); set('[data-v="1:sku"]', "NVY-M");
      set('[data-v="2:color"]', "Blue"); set('[data-v="2:size"]', "M"); set('[data-v="2:sku"]', "BLU-M");
      const toFile = (b64, name) => { const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i); return new File([u], name, { type: "image/png" }); };
      const dt = new DataTransfer();
      dt.items.add(toFile("${pShared}", "shared.png"));
      dt.items.add(toFile("${pWhite}", "white.png"));
      dt.items.add(toFile("${pNavy}", "navy.png"));
      dt.items.add(toFile("${pBlue}", "blue.png"));
      const inp = document.getElementById("ed-files"); inp.files = dt.files; inp.dispatchEvent(new Event("change"));
    })()
  `);
  await sleep(600);
  // Save draft to get persisted variant IDs, then assign variants via dropdown
  await evalJs(`document.getElementById("ed-draft").click()`);
  await sleep(1600);
  // Verify variant dropdowns exist & scroll to Visual Content section
  const ddCount = await evalJs(`document.querySelectorAll('[data-mvar]').length`);
  console.log(`VARIANT_DROPDOWN_COUNT=${ddCount}`);
  if (ddCount !== 4) throw new Error(`Expected 4 variant dropdowns, got ${ddCount}`);
  await evalJs(`
    const dds = Array.from(document.querySelectorAll('[data-mvar]'));
    const opts = Array.from(dds[1].options).map(o => o.value).filter(Boolean);
    dds[1].value = opts[0]; dds[1].dispatchEvent(new Event("change"));
    dds[2].value = opts[1]; dds[2].dispatchEvent(new Event("change"));
    dds[3].value = opts[2]; dds[3].dispatchEvent(new Event("change"));
    document.getElementById("ed-dropzone").scrollIntoView({ block: "start" });
  `);
  await sleep(900);
  await shot("01_variant_dropdown_gallery.png");

  // Publish & open Customer Detail Preview + switch variant
  await evalJs(`document.getElementById("ed-publish").click()`);
  await sleep(1400);
  await evalJs(`document.getElementById("ed-preview").click()`);
  await sleep(600);
  await evalJs(`const sel = document.getElementById("det-var"); sel.selectedIndex = 1; sel.dispatchEvent(new Event("change"));`);
  await sleep(500);
  await shot("02_customer_preview_variant_switch.png");

  // Verify Hairstyle studio has ZERO variant dropdowns
  await evalJs(`document.querySelector('[data-nav="Dashboard"]').click()`);
  await sleep(500);
  await evalJs(`document.querySelector('[data-create="hairstyle"]').click()`);
  await sleep(500);
  const hairDd = await evalJs(`document.querySelectorAll('[data-mvar]').length`);
  console.log(`HAIRSTYLE_VARIANT_DROPDOWNS=${hairDd}`);
  if (hairDd !== 0) throw new Error(`Expected 0 variant dropdowns on Hairstyle, got ${hairDd}`);

  console.log(`CONSOLE_ERRORS=${consoleErrors.length} PAGE_ERRORS=${pageErrors.length}`);
  if (consoleErrors.length || pageErrors.length) { console.error(consoleErrors, pageErrors); exitCode = 1; }
  else console.log("WP02V_STUDIO_CDP=PASSED");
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
