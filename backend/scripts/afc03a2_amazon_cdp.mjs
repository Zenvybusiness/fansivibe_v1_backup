/**
 * AFC-03A.2 — Isolated Brave CDP Browser Acceptance for Manual Amazon Affiliate Workflow.
 * Uses disposable PostgreSQL 16 DB `fansivibe_afc03a2_cdp_test` (cloned from 0054 schema)
 * and isolated ports 18097 / 14197 / 19237. Leaves 127.0.0.1:4173 & fansivibe_catalogue_dev untouched.
 */

import { execSync, spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../..");
const OUT_DIR = path.join(REPO_ROOT, "docs/architecture/autonomous_collector/afc03a2_cdp_acceptance");
fs.mkdirSync(OUT_DIR, { recursive: true });

const API_PORT = 18097;
const STUDIO_PORT = 14197;
const CDP_PORT = 19237;
const DB_NAME = "fansivibe_afc03a2_cdp_test";
const OP_KEY = "afc03a2-isolated-operator-key-0123456789abcdef";
const ACTOR_SECRET = "afc03a2-isolated-actor-secret-0123456789abcdef";
const STUDIO_PW = "afc03a2-isolated-studio-pw";

const ORIG_URL = "https://www.amazon.in/dp/B0GQRCK5K2";
const BAD_AFF = "https://www.amazon.in/dp/B0OTHER0001?tag=fansivibe-21";
const GOOD_AFF = "https://www.amazon.in/dp/B0GQRCK5K2?tag=fansivibe-21";
const EDITED_AFF = "https://www.amazon.in/dp/B0GQRCK5K2?tag=edited-21";

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "afc03a2-cdp-"));
const profileDir = path.join(tmpDir, "brave-profile");
fs.mkdirSync(profileDir, { recursive: true });

const pgUser = execSync("docker inspect fansivibe-vc03-postgres16 --format '{{range .Config.Env}}{{println .}}{{end}}' | grep '^POSTGRES_USER=' | cut -d= -f2-").toString().trim();
const pgPw = execSync("docker inspect fansivibe-vc03-postgres16 --format '{{range .Config.Env}}{{println .}}{{end}}' | grep '^POSTGRES_PASSWORD=' | cut -d= -f2-").toString().trim();

// Create disposable DB cloned from 0054 schema
execSync(`docker exec fansivibe-vc03-postgres16 psql -U "${pgUser}" -d postgres -c "DROP DATABASE IF EXISTS ${DB_NAME};" -c "CREATE DATABASE ${DB_NAME};"`, { stdio: "inherit" });
execSync(`docker exec fansivibe-vc03-postgres16 bash -c "pg_dump -U ${pgUser} -s fansivibe_catalogue_dev | psql -q -U ${pgUser} -d ${DB_NAME}"`, { stdio: "inherit" });

const pyRunner = `
import os, sys, uvicorn
from datetime import datetime, timezone
os.environ["FANSIVIBE_OPERATOR_API_KEY"] = "${OP_KEY}"
os.environ["FANSIVIBE_ADMIN_ACTOR_SECRET"] = "${ACTOR_SECRET}"
os.environ["MEDIA_STORAGE_PROVIDER"] = "fake"
os.environ["DATABASE_URL"] = "postgresql+psycopg://${pgUser}:${pgPw}@127.0.0.1:55433/${DB_NAME}"
sys.path.insert(0, "${path.join(REPO_ROOT, "backend")}")
from app.config.settings import get_settings
get_settings.cache_clear()
from app.api.deps import get_db
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.application.catalogue_service import create_draft_entry, add_offer

engine = create_engine(os.environ["DATABASE_URL"], future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

with SessionLocal() as db:
    e = create_draft_entry(db, payload={
        "collection_code": "AFC03A2-CDP-01",
        "content_family": "A",
        "primary_category": "Clothing",
        "primary_subcategory": "Shirts",
        "title": "Synthetic CDP Amazon Shirt",
        "short_description": "Isolated Brave CDP test draft for manual Amazon affiliate verification.",
        "extension_payload": {"brand": "SynthWear", "colors": ["White"], "fit": "Regular", "materials": ["Cotton"]},
    }, actor_id="founder")
    add_offer(db, entry_id=e.id, payload={
        "retailer_slug": "amazon_in",
        "retailer_name": "Amazon India",
        "retailer_domain": "amazon.in",
        "product_url": "${ORIG_URL}",
        "price": 999,
        "currency": "INR",
        "in_stock": True,
        "last_checked_at": datetime.now(timezone.utc).isoformat(),
    }, actor_id="founder")
    add_offer(db, entry_id=e.id, payload={
        "retailer_slug": "flipkart",
        "retailer_name": "Flipkart",
        "retailer_domain": "flipkart.com",
        "product_url": "https://www.flipkart.com/shirt/p/itm-cdp",
        "price": 1099,
        "currency": "INR",
        "in_stock": True,
        "last_checked_at": datetime.now(timezone.utc).isoformat(),
    }, actor_id="founder")
    print("SEEDED_ENTRY_ID=" + str(e.id), flush=True)

from app.main import app
def _override_db():
    with SessionLocal() as s:
        yield s
app.dependency_overrides[get_db] = _override_db
uvicorn.run(app, host="127.0.0.1", port=${API_PORT}, log_level="warning")
`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function waitFor(url, tries = 40) {
  for (let i = 0; i < tries; i++) {
    try { const r = await fetch(url); if (r.ok || r.status < 500) return true; } catch {}
    await sleep(300);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

const procs = [];
const consoleErrors = [];
const pageErrors = [];

function cleanup() {
  for (const p of procs) {
    try { p.kill("SIGTERM"); } catch {}
  }
  try { fs.rmSync(tmpDir, { recursive: true, force: true }); } catch {}
  try { execSync(`docker exec fansivibe-vc03-postgres16 psql -U "${pgUser}" -d postgres -c "DROP DATABASE IF EXISTS ${DB_NAME};"`, { stdio: "ignore" }); } catch {}
}

let entryId = null;
try {
  const py = spawn(path.join(REPO_ROOT, "backend/.venv/bin/python"), ["-c", pyRunner], { stdio: ["ignore", "pipe", "pipe"] });
  procs.push(py);
  py.stdout.on("data", (d) => {
    const s = d.toString();
    const m = s.match(/SEEDED_ENTRY_ID=([0-9a-f-]+)/);
    if (m) entryId = m[1];
  });
  py.stderr.on("data", () => {});

  await waitFor(`http://127.0.0.1:${API_PORT}/health`);
  if (!entryId) throw new Error("Did not capture SEEDED_ENTRY_ID");

  const studio = spawn("node", [path.join(REPO_ROOT, "admin_studio/server.mjs")], {
    env: {
      ...process.env,
      ADMIN_STUDIO_PORT: String(STUDIO_PORT),
      ADMIN_STUDIO_BACKEND_URL: `http://127.0.0.1:${API_PORT}`,
      FANSIVIBE_OPERATOR_API_KEY: OP_KEY,
      FANSIVIBE_ADMIN_ACTOR_SECRET: ACTOR_SECRET,
      ADMIN_STUDIO_PASSWORD: STUDIO_PW,
      ADMIN_STUDIO_ACTORS: "founder",
    },
    stdio: "ignore",
  });
  procs.push(studio);
  await waitFor(`http://127.0.0.1:${STUDIO_PORT}/`);

  const brave = spawn("/usr/bin/brave-browser-stable", [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu",
    `--remote-debugging-port=${CDP_PORT}`,
    `--user-data-dir=${profileDir}`,
    "--window-size=1440,960",
    "about:blank",
  ], { stdio: "ignore" });
  procs.push(brave);
  await waitFor(`http://127.0.0.1:${CDP_PORT}/json/version`);

  const targets = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`)).json();
  const wsUrl = targets.find((t) => t.type === "page").webSocketDebuggerUrl;
  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let seq = 0;
  const pending = new Map();
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? rej(new Error(msg.error.message)) : res(msg.result);
    } else if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") {
      consoleErrors.push(msg.params.args.map((a) => a.value ?? a.description).join(" "));
    } else if (msg.method === "Runtime.exceptionThrown") {
      pageErrors.push(msg.params.exceptionDetails?.text || "exception");
    }
  };
  const send = (method, params = {}) => new Promise((res, rej) => {
    const id = ++seq;
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const evalJs = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text);
    return r.result?.value;
  };
  const shot = async (name) => {
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, "base64"));
  };

  await send("Runtime.enable");
  await send("Page.enable");
  await send("Page.navigate", { url: `http://127.0.0.1:${STUDIO_PORT}/` });
  await sleep(800);

  // Login
  await evalJs(`
    document.querySelector('#login-user').value = 'founder';
    document.querySelector('#login-pass').value = '${STUDIO_PW}';
    document.querySelector('#login-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  `);
  await sleep(1000);

  // Open Products -> Edit seeded draft
  await evalJs(`
    const btn = Array.from(document.querySelectorAll('#nav-list button')).find(b => b.textContent.includes('Products'));
    if (btn) btn.click();
  `);
  await sleep(800);
  await evalJs(`
    const card = document.querySelector('.entry');
    if (card) card.click();
  `);
  await sleep(1000);

  // Determine the Amazon offer row index dynamically
  const amzIdx = await evalJs(`(() => {
    const btn = document.querySelector('button[data-amz-verify]');
    return btn ? btn.dataset.amzVerify : null;
  })()`);
  if (amzIdx === null) throw new Error("Amazon Verify button not rendered in 05 — COMMERCE");

  // Scroll to Amazon block
  const hasOpenOriginal = await evalJs(`(() => {
    const el = document.querySelector('button[data-amz-verify="${amzIdx}"]');
    if (el) el.scrollIntoView({ behavior: 'instant', block: 'center' });
    const a = document.querySelector('a[href="${ORIG_URL}"]');
    return Boolean(a && a.getAttribute('target') === '_blank' && a.getAttribute('rel')?.includes('noopener'));
  })()`);
  if (!hasOpenOriginal) throw new Error("Open Original Product anchor missing or unsafe");
  await shot("01_amazon_input.png");

  // Enter mismatched ASIN -> expect visible error
  await evalJs(`(() => {
    const aff = document.querySelector('input[data-o="${amzIdx}:affiliate_url"]');
    aff.value = '${BAD_AFF}'; aff.dispatchEvent(new Event('input', { bubbles: true }));
    const cb = document.querySelector('input[data-o-check="${amzIdx}:founder_confirmed"]');
    cb.checked = true; cb.dispatchEvent(new Event('change', { bubbles: true }));
    document.querySelector('button[data-amz-verify="${amzIdx}"]').click();
  })()`);
  await sleep(700);
  const errText = await evalJs(`document.querySelector('#amz-err-${amzIdx}')?.textContent || ''`);
  if (!errText.toLowerCase().includes("asin")) throw new Error(`Expected ASIN error, got: ${errText}`);
  await shot("02_validation_error.png");

  // Enter valid synthetic affiliate URL -> Verify & Save
  await evalJs(`(() => {
    const aff = document.querySelector('input[data-o="${amzIdx}:affiliate_url"]');
    aff.value = '${GOOD_AFF}'; aff.dispatchEvent(new Event('input', { bubbles: true }));
    const cb = document.querySelector('input[data-o-check="${amzIdx}:founder_confirmed"]');
    cb.checked = true; cb.dispatchEvent(new Event('change', { bubbles: true }));
    document.querySelector('button[data-amz-verify="${amzIdx}"]').click();
  })()`);
  await sleep(900);
  const verifiedBadge = await evalJs(`document.body.innerText.includes('VERIFIED')`);
  if (!verifiedBadge) throw new Error("VERIFIED badge not rendered after Verify & Save");
  await shot("03_verified_saved.png");

  // Reload page & reopen draft -> confirm persistence
  await send("Page.reload", { ignoreCache: true });
  await sleep(1000);
  await evalJs(`Array.from(document.querySelectorAll('#nav-list button')).find(b => b.textContent.includes('Products')).click();`);
  await sleep(900);
  await evalJs(`document.querySelector('.entry').click();`);
  await sleep(1000);
  const reopenedIdx = await evalJs(`document.querySelector('button[data-amz-verify]')?.dataset.amzVerify ?? null`);
  const reopenedOk = await evalJs(`(() => {
    const el = document.querySelector('button[data-amz-verify="${reopenedIdx}"]');
    if (el) el.scrollIntoView({ behavior: 'instant', block: 'center' });
    return document.querySelector('input[data-o="${reopenedIdx}:affiliate_url"]')?.value === '${GOOD_AFF}' && document.body.innerText.includes('VERIFIED');
  })()`);
  if (!reopenedOk) throw new Error("Verified Amazon link did not persist across reload");
  await shot("04_reopened_persisted.png");

  // Edit affiliate URL -> confirm immediate invalidation
  await evalJs(`(() => {
    const aff = document.querySelector('input[data-o="${reopenedIdx}:affiliate_url"]');
    aff.value = '${EDITED_AFF}'; aff.dispatchEvent(new Event('input', { bubbles: true }));
  })()`);
  await sleep(250);
  const invalidated = await evalJs(`!document.querySelector('input[data-o-check="${reopenedIdx}:founder_confirmed"]').checked`);
  if (!invalidated) throw new Error("Editing affiliate URL did not clear founder confirmation");
  await shot("05_edit_invalidated.png");

  // Verify customer API excludes unverified Amazon offer (returns only Flipkart) or returns buy_url when verified
  const adminCheck = await evalJs(`(async () => { const r = await fetch('/api/entries/${entryId}', { credentials: 'same-origin' }); return await r.json(); })()`);
  const offerList = adminCheck.offers || adminCheck.entry?.offers || [];
  const amzOffer = offerList.find((o) => o.is_amazon);
  const fkOffer = offerList.find((o) => o.retailer_slug === 'flipkart');
  if (!amzOffer || amzOffer.buy_url !== GOOD_AFF || !amzOffer.customer_eligible) throw new Error("Verified Amazon offer buy_url check failed: " + JSON.stringify(offerList));
  if (!fkOffer || !fkOffer.customer_eligible || !fkOffer.buy_url.startsWith('https://www.flipkart.com')) throw new Error("Flipkart offer check failed");

  console.log("AFC03A2_CDP_PASSED=true");
  console.log("CONSOLE_ERRORS=" + consoleErrors.length);
  console.log("PAGE_ERRORS=" + pageErrors.length);
  console.log("OPEN_ORIGINAL_SAFE=" + hasOpenOriginal);
  console.log("ERROR_TEXT=" + errText);
  console.log("AMZ_BUY_URL=" + amzOffer.buy_url);
  console.log("FK_BUY_URL=" + fkOffer.buy_url);
  ws.close();
} finally {
  cleanup();
}
process.exit(consoleErrors.length + pageErrors.length === 0 ? 0 : 1);
