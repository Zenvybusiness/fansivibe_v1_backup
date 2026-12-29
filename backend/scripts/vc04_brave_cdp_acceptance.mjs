/**
 * VC-04 Admin Studio — Real Brave Headless CDP Acceptance (Zero external deps, Node.js v24+).
 *
 * - Spawns an isolated FastAPI backend (temp SQLite + temp local storage, zero PG/R2 touch)
 *   and the real `admin_studio/server.mjs` proxy on unused localhost ports.
 * - Drives an existing Brave/Chromium binary via CDP native WebSocket.
 * - Exercises all 13 Admin Studio screens with real clicks, form submits, reload persistence,
 *   >64 KB PNG upload, image rendering check, 1280x800 & 1440x900 layout checks, and logout.
 * - Captures screenshots under docs/architecture/validation_catalogue/admin_studio_acceptance/.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(__dirname, "../..");
const SHOT_DIR = path.join(REPO, "docs/architecture/validation_catalogue/admin_studio_acceptance");
fs.mkdirSync(SHOT_DIR, { recursive: true });

const API_PORT = Number(process.env.VC04_API_PORT || 18084);
const STUDIO_PORT = Number(process.env.VC04_STUDIO_PORT || 14173);
const CDP_PORT = Number(process.env.VC04_CDP_PORT || 19222);
const STUDIO_URL = `http://127.0.0.1:${STUDIO_PORT}`;

const OP_KEY = "vc04-cdp-operator-key-0123456789abcdef";
const ACTOR_SECRET = "vc04-cdp-actor-secret-0123456789abcdef";
const ADMIN_PASS = "vc04-cdp-founder-passcode";

function findBrowser() {
  const candidates = [
    process.env.VC04_BROWSER_BIN,
    "/usr/bin/brave-browser-stable",
    "/usr/bin/brave-browser",
    "/opt/brave.com/brave/brave-browser",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
  ].filter(Boolean);
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  throw new Error("No Brave/Chromium/Chrome binary found on host.");
}

function makeLargePng(width = 256, height = 256) {
  // Generates a valid uncompressed-feel noisy RGB PNG > 64 KB to prove chunked base64 upload.
  const crcTable = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    crcTable[n] = c >>> 0;
  }
  const crc32 = (buf) => {
    let c = 0xffffffff;
    for (let i = 0; i < buf.length; i++) c = crcTable[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };
  const chunk = (type, data) => {
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length, 0);
    const t = Buffer.from(type, "ascii");
    const crcBuf = Buffer.alloc(4);
    crcBuf.writeUInt32BE(crc32(Buffer.concat([t, data])), 0);
    return Buffer.concat([len, t, data, crcBuf]);
  };
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 2; // RGB
  const raw = Buffer.alloc(height * (1 + width * 3));
  let s = 1337;
  for (let y = 0; y < height; y++) {
    const rowStart = y * (1 + width * 3);
    raw[rowStart] = 0;
    for (let x = 0; x < width * 3; x++) {
      s = (s * 1103515245 + 12345) & 0x7fffffff;
      raw[rowStart + 1 + x] = (s >>> 16) & 0xff;
    }
  }
  const idat = zlib.deflateSync(raw, { level: 0 }); // deterministic > 64 KB valid PNG
  const sig = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
  return Buffer.concat([sig, chunk("IHDR", ihdr), chunk("IDAT", idat), chunk("IEND", Buffer.alloc(0))]);
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function waitHttp(url, timeoutMs = 15000) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    try {
      const ok = await new Promise((resolve) => {
        const req = http.get(url, (res) => {
          res.resume();
          resolve(res.statusCode < 500);
        });
        req.on("error", () => resolve(false));
        req.setTimeout(1500, () => { req.destroy(); resolve(false); });
      });
      if (ok) return;
    } catch {}
    await sleep(200);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.consoleErrors = [];
    this.pageErrors = [];
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve);
      this.ws.addEventListener("error", reject);
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(String(ev.data));
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method === "Runtime.exceptionThrown") {
        const d = msg.params?.exceptionDetails || {};
        this.pageErrors.push(d.exception?.description || d.exception?.value || d.text || "exception");
      } else if (msg.method === "Runtime.consoleAPICalled" && msg.params?.type === "error") {
        this.consoleErrors.push(msg.params.args?.map((a) => a.value || a.description).join(" ") || "console.error");
      }
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expression) {
    const res = await this.send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`Eval error: ${JSON.stringify(res.exceptionDetails)}`);
    }
    return res.result?.value;
  }
  async waitFor(selector, timeoutMs = 10000) {
    const end = Date.now() + timeoutMs;
    while (Date.now() < end) {
      const found = await this.eval(`Boolean(document.querySelector(${JSON.stringify(selector)}))`);
      if (found) return;
      await sleep(150);
    }
    throw new Error(`Timed out waiting for selector: ${selector}`);
  }
  async setViewport(width, height) {
    await this.send("Emulation.setDeviceMetricsOverride", {
      width, height, deviceScaleFactor: 1, mobile: false,
    });
    await sleep(150);
  }
  async checkNoOverflow(label) {
    const info = await this.eval(`({ sw: document.documentElement.scrollWidth, iw: window.innerWidth })`);
    if (info.sw > info.iw + 2) {
      throw new Error(`Horizontal overflow on ${label}: scrollWidth=${info.sw} > innerWidth=${info.iw}`);
    }
  }
  async screenshot(filename) {
    await sleep(250);
    const { data } = await this.send("Page.captureScreenshot", { format: "png" });
    const out = path.join(SHOT_DIR, filename);
    fs.writeFileSync(out, Buffer.from(data, "base64"));
    return out;
  }
  async setFileInput(selector, filePath) {
    const { root } = await this.send("DOM.getDocument");
    const { nodeId } = await this.send("DOM.querySelector", { nodeId: root.nodeId, selector });
    if (!nodeId) throw new Error(`File input not found: ${selector}`);
    await this.send("DOM.setFileInputFiles", { nodeId, files: [filePath] });
  }
  close() {
    this.ws.close();
  }
}

async function main() {
  const browserBin = findBrowser();
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "vc04_cdp_"));
  const dbPath = path.join(tmp, "vc04.sqlite");
  const mediaDir = path.join(tmp, "media");
  fs.mkdirSync(mediaDir);
  const largePngPath = path.join(tmp, "large_synthetic.png");
  const largePng = makeLargePng(180, 180);
  fs.writeFileSync(largePngPath, largePng);
  if (largePng.length <= 65536) throw new Error(`Expected >64KB PNG, got ${largePng.length}`);
  const bootPy = path.join(tmp, "boot_api.py");
  fs.writeFileSync(bootPy, `
import sys
sys.path.insert(0, ${JSON.stringify(path.join(REPO, "backend"))})
from sqlalchemy import Column, MetaData, String, Table, Uuid, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
import uvicorn

@compiles(JSONB, "sqlite")
def _j(_t, _c, **_kw): return "JSON"

from app.api.deps import get_db
from app.application import catalogue_service
from app.infrastructure.db.models import (
    CatalogueAuditEvent, CatalogueEntry, CatalogueImportBatch,
    CatalogueKnowledgeMapping, CatalogueRevision, DiscoveryEvent,
    FeedbackEvents, LookComponent, OfferPriceHistory, Product,
    ProductVariant, Retailer, RetailerOffer, VisualAssetRow,
    VisualItem, VisualProvenance,
)
from app.infrastructure.external.local_catalogue_storage import LocalCatalogueObjectStorage
from app.infrastructure.external.production_visual_asset_storage import ProductionVisualAssetStorage
from app.main import app

engine = create_engine("sqlite:///${dbPath}", connect_args={"check_same_thread": False})
meta = MetaData()
Table("looks", meta, Column("code", String, primary_key=True))
Table("raw_source_records", meta, Column("id", Uuid, primary_key=True))
Table("users", meta, Column("id", Uuid, primary_key=True))
Table("saved_looks", meta, Column("id", Uuid, primary_key=True))
for tbl in [
    Product.__table__, ProductVariant.__table__, Retailer.__table__,
    RetailerOffer.__table__, OfferPriceHistory.__table__, VisualItem.__table__,
    VisualAssetRow.__table__, VisualProvenance.__table__, DiscoveryEvent.__table__,
    FeedbackEvents.__table__, CatalogueImportBatch.__table__, CatalogueEntry.__table__,
    CatalogueKnowledgeMapping.__table__, LookComponent.__table__,
    CatalogueRevision.__table__, CatalogueAuditEvent.__table__,
]:
    c = tbl.to_metadata(meta)
    for col in c.columns: col.server_default = None
    c.constraints = {x for x in c.constraints if not (hasattr(x, "sqltext") and ("char_length" in str(x.sqltext) or "::" in str(x.sqltext) or "btrim" in str(x.sqltext)))}
meta.create_all(engine)
Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
store = ProductionVisualAssetStorage(LocalCatalogueObjectStorage(root=${JSON.stringify(mediaDir)}))
catalogue_service.get_default_catalogue_visual_storage = lambda: store
def override_db():
    db = Session()
    try: yield db
    finally: db.close()
app.dependency_overrides[get_db] = override_db
uvicorn.run(app, host="127.0.0.1", port=${API_PORT}, log_level="warning")
`);

  const pApi = spawn(path.join(REPO, "backend/.venv/bin/python"), [bootPy], {
    env: {
      ...process.env,
      FANSIVIBE_OPERATOR_API_KEY: OP_KEY,
      FANSIVIBE_ADMIN_ACTOR_SECRET: ACTOR_SECRET,
      MEDIA_STORAGE_PROVIDER: "fake",
    },
    stdio: "pipe",
  });
  const pStudio = spawn("node", [path.join(REPO, "admin_studio/server.mjs")], {
    env: {
      ...process.env,
      ADMIN_STUDIO_PORT: String(STUDIO_PORT),
      ADMIN_STUDIO_BACKEND_URL: `http://127.0.0.1:${API_PORT}`,
      FANSIVIBE_OPERATOR_API_KEY: OP_KEY,
      FANSIVIBE_ADMIN_ACTOR_SECRET: ACTOR_SECRET,
      ADMIN_STUDIO_PASSWORD: ADMIN_PASS,
      ADMIN_STUDIO_ACTORS: "founder",
    },
    stdio: "pipe",
  });
  const profileDir = path.join(tmp, "brave_profile");
  const pBrowser = spawn(browserBin, [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    `--user-data-dir=${profileDir}`,
    `--remote-debugging-port=${CDP_PORT}`,
    "--window-size=1440,900",
    "about:blank",
  ], { stdio: "pipe" });

  let exitCode = 0;
  let cdp = null;
  try {
    await waitHttp(`http://127.0.0.1:${API_PORT}/health`);
    await waitHttp(`${STUDIO_URL}/auth/me`);
    await waitHttp(`http://127.0.0.1:${CDP_PORT}/json/version`);

    const targets = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
    const pageTarget = targets.find((t) => t.type === "page") || targets[0];
    cdp = new CDP(pageTarget.webSocketDebuggerUrl);
    await cdp.ready;
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("DOM.enable");

    const shots = [];
    let currentScreen = "login";
    const nav = async (screenId) => {
      currentScreen = screenId;
      const sel = `[data-screen="${screenId}"]:not([disabled])`;
      await cdp.waitFor(sel, 10000);
      await cdp.eval(`(() => {
        const btn = document.querySelector(${JSON.stringify(sel)});
        if (!btn) throw new Error('Navigation button missing after wait: ' + ${JSON.stringify(sel)});
        btn.click();
      })()`);
      await sleep(400);
    };

    try {
    // Login screen (unauthenticated)
    await cdp.setViewport(1440, 900);
    await cdp.send("Page.navigate", { url: STUDIO_URL });
    await cdp.waitFor("#login-form");
    shots.push(await cdp.screenshot("00_login_1440x900.png"));

    // Real login form submit
    await cdp.eval(`
      document.querySelector('#login-user').value = 'founder';
      document.querySelector('#login-pass').value = ${JSON.stringify(ADMIN_PASS)};
      document.querySelector('#login-form button[type=submit]').click();
    `);
    await cdp.waitFor("#app-shell:not(.hidden)");
    await cdp.waitFor('[data-screen="dashboard"]:not([disabled])');
    currentScreen = "dashboard";
    await sleep(400);

    // 1. Dashboard (1440x900 and 1280x800)
    await cdp.checkNoOverflow("dashboard-1440");
    shots.push(await cdp.screenshot("01_dashboard_1440x900.png"));
    await cdp.setViewport(1280, 800);
    await cdp.checkNoOverflow("dashboard-1280");
    shots.push(await cdp.screenshot("01_dashboard_1280x800.png"));
    await cdp.setViewport(1440, 900);

    // 3. Create Entry (Family A)
    await nav("editor");
    await cdp.waitFor("#entry-form");
    await cdp.eval(`
      document.querySelector('#e-code').value = 'BR-A1';
      document.querySelector('#e-title').value = 'Browser Verified Oxford Shirt';
      document.querySelector('#e-desc').value = 'Synthetic Family A entry created in real Brave browser.';
      document.querySelector('#entry-form button[type=submit]').click();
    `);
    await sleep(600);
    shots.push(await cdp.screenshot("03_editor_1440x900.png"));

    // Refresh persistence check -> Library shows BR-A1 (wait for async nav render after reload)
    await cdp.send("Page.reload");
    await cdp.waitFor("#app-shell:not(.hidden)", 10000);
    await cdp.waitFor('[data-screen="library"]:not([disabled])', 10000);
    await nav("library");
    await cdp.waitFor("[data-open]", 10000);
    const libText = await cdp.eval("document.querySelector('#content-area').innerText");
    if (!libText.includes("BR-A1")) throw new Error("BR-A1 missing after page reload");
    shots.push(await cdp.screenshot("02_library_1440x900.png"));

    // Open BR-A1
    await cdp.eval("document.querySelector('[data-open]').click()");
    await cdp.waitFor("#entry-form", 10000);
    await sleep(300);

    // 4. Dynamic Form Fields
    await nav("dynamic");
    await cdp.waitFor("#dyn-form");
    await cdp.eval(`(() => {
      const b = document.querySelector('[data-fid="prod_brand"]');
      if (b) b.value = 'BrowserBrand';
      document.querySelector('#dyn-form button[type=submit]').click();
    })()`);
    await sleep(400);
    shots.push(await cdp.screenshot("04_dynamic_1440x900.png"));

    // 5. Media & Rights — upload >64 KB PNG through real file input!
    await nav("media");
    await cdp.waitFor("#media-form");
    await cdp.setFileInput("#m-file", largePngPath);
    await cdp.eval(`document.querySelector('#media-form button[type=submit]').click()`);
    await cdp.waitFor("#content-area img", 10000);
    await sleep(400);
    const imgOk = await cdp.eval(`(() => {
      const img = document.querySelector('#content-area img');
      return img ? { complete: img.complete, nw: img.naturalWidth } : null;
    })()`);
    if (!imgOk || imgOk.nw <= 0) throw new Error(`Media preview image failed to render: ${JSON.stringify(imgOk)}`);
    shots.push(await cdp.screenshot("05_media_1440x900.png"));

    // 6. Product Variants
    await nav("variants");
    await cdp.waitFor("#var-form");
    await cdp.eval(`
      document.querySelector('#v-sku').value = 'BR-OX-M';
      document.querySelector('#v-size').value = 'M';
      document.querySelector('#v-color').value = 'White';
      document.querySelector('#var-form button[type=submit]').click();
    `);
    await sleep(400);
    shots.push(await cdp.screenshot("06_variants_1440x900.png"));

    // 7. Retailer Offers
    await nav("offers");
    await cdp.waitFor("#off-form");
    await cdp.eval(`
      document.querySelector('#o-slug').value = 'brave-shop';
      document.querySelector('#o-url').value = 'https://example.invalid/brave';
      document.querySelector('#o-price').value = '1499';
      document.querySelector('#off-form button[type=submit]').click();
    `);
    await sleep(400);
    shots.push(await cdp.screenshot("07_offers_1440x900.png"));

    // 8. Knowledge Mapper
    await nav("knowledge");
    await cdp.waitFor("#k-search");
    await cdp.eval(`(() => {
      document.querySelector('#k-q').value = 'oxford';
      document.querySelector('#k-search').click();
    })()`);
    await cdp.waitFor('[data-map="term-oxford-shirt"]', 10000);
    await cdp.eval(`(() => {
      const btn = document.querySelector('[data-map="term-oxford-shirt"]');
      if (!btn) throw new Error('term-oxford-shirt Link button missing');
      btn.click();
    })()`);
    await sleep(400);
    shots.push(await cdp.screenshot("08_knowledge_1440x900.png"));

    // 9. Look Composer
    await nav("looks");
    await cdp.waitFor("#look-form");
    shots.push(await cdp.screenshot("09_looks_1440x900.png"));

    // 10. Bulk Import (dry-run synthetic workbook)
    await nav("import");
    await cdp.waitFor("#imp-file");
    await cdp.setFileInput("#imp-file", path.join(REPO, "backend/tests/fixtures/synthetic_catalogue_test_workbook.xlsx"));
    await cdp.eval("document.querySelector('#imp-dry').click()");
    await cdp.waitFor("#imp-result:not(.hidden)", 10000);
    await sleep(300);
    shots.push(await cdp.screenshot("10_import_1440x900.png"));

    // 11. Review & Publish
    await nav("review");
    await cdp.waitFor("#rv-approve");
    await cdp.eval("document.querySelector('#rv-approve').click()");
    await sleep(400);
    await cdp.eval("document.querySelector('#rv-pub').click()");
    await sleep(500);
    shots.push(await cdp.screenshot("11_review_1440x900.png"));

    // 12. Customer Preview
    await nav("preview");
    await cdp.waitFor(".preview-card", 10000);
    await sleep(300);
    shots.push(await cdp.screenshot("12_preview_1440x900.png"));

    // 13. Revisions & Audit
    await nav("revisions");
    await cdp.waitFor("#content-area table", 10000);
    await sleep(300);
    shots.push(await cdp.screenshot("13_revisions_1440x900.png"));

    // Logout verification
    await cdp.eval("document.querySelector('#logout-btn').click()");
    await cdp.waitFor("#login-view:not(.hidden)");
    const meStatus = await cdp.eval("fetch('/auth/me').then(r => r.status)");
    if (meStatus !== 401) throw new Error(`Expected /auth/me 401 after logout, got ${meStatus}`);

    if (cdp.pageErrors.length || cdp.consoleErrors.length) {
      throw new Error(`Browser errors detected: page=${JSON.stringify(cdp.pageErrors)} console=${JSON.stringify(cdp.consoleErrors)}`);
    }

    console.log(JSON.stringify({
      status: "PASSED",
      browser: browserBin,
      large_png_bytes: largePng.length,
      media_preview: imgOk,
      screenshots_count: shots.length,
      screenshots: shots.map((s) => path.basename(s)),
      console_errors: 0,
      page_errors: 0,
    }, null, 2));
    } catch (stepErr) {
      let diag = { currentScreen, pageErrors: cdp.pageErrors, consoleErrors: cdp.consoleErrors };
      try {
        diag.dom = await cdp.eval(`({
          url: location.href,
          viewTitle: document.querySelector('#view-title')?.textContent || null,
          loginVisible: !document.querySelector('#login-view')?.classList.contains('hidden'),
          shellVisible: !document.querySelector('#app-shell')?.classList.contains('hidden'),
          navButtons: document.querySelectorAll('#nav-list [data-screen]').length,
          contentSnippet: (document.querySelector('#content-area')?.innerText || '').slice(0, 300),
        })`);
      } catch {}
      try {
        diag.failureScreenshot = path.basename(await cdp.screenshot("99_failure_diagnostic.png"));
      } catch {}
      console.error("VC04_DIAGNOSTICS:", JSON.stringify(diag, null, 2));
      throw stepErr;
    }
  } catch (err) {
    exitCode = 1;
    throw err;
  } finally {
    if (cdp) {
      try { cdp.close(); } catch {}
    }
    for (const p of [pBrowser, pStudio, pApi]) {
      try { p.stdout?.destroy(); p.stderr?.destroy(); } catch {}
      if (p.exitCode === null) {
        try { p.kill("SIGTERM"); } catch {}
      }
    }
    await sleep(300);
    for (const p of [pBrowser, pStudio, pApi]) {
      if (p.exitCode === null) {
        try { p.kill("SIGKILL"); } catch {}
      }
    }
    fs.rmSync(tmp, { recursive: true, force: true });
    process.exit(exitCode);
  }
}

main().catch((err) => {
  console.error("VC04_BRAVE_CDP_FAILED:", err);
  process.exit(1);
});
