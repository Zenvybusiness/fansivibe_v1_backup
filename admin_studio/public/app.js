/**
 * Fansivibe Admin Studio V1 — All 13 screens (VC-04A).
 * Pure ESM, zero build step, server-side cookie auth (zero browser secrets).
 */

const SCREENS = [
  { id: "dashboard", label: "1. Dashboard" },
  { id: "library", label: "2. Catalogue Library" },
  { id: "editor", label: "3. Create / Edit Entry" },
  { id: "dynamic", label: "4. Dynamic Form Fields" },
  { id: "media", label: "5. Media & Rights" },
  { id: "variants", label: "6. Product Variants" },
  { id: "offers", label: "7. Retailer Offers" },
  { id: "knowledge", label: "8. Knowledge Mapper" },
  { id: "looks", label: "9. Look Composer" },
  { id: "import", label: "10. Bulk Import" },
  { id: "review", label: "11. Review & Publish" },
  { id: "preview", label: "12. Customer Preview" },
  { id: "revisions", label: "13. Revisions & Audit" },
];

const state = {
  screen: "dashboard",
  actor: null,
  csrfToken: null,
  schema: { categories: [], fields: [], families: ["A", "B", "C", "D", "E"] },
  entries: [],
  selectedId: null,
  selectedEntry: null,
  filters: { family: "", publication_status: "", q: "" },
};

const $ = (id) => document.getElementById(id);

function toast(msg, isErr = false) {
  const el = $("toast");
  el.textContent = msg;
  el.className = `toast${isErr ? " err" : ""}`;
  setTimeout(() => el.classList.add("hidden"), 4000);
}

async function api(path, opts = {}) {
  const method = (opts.method || "GET").toUpperCase();
  const csrfHeaders = !["GET", "HEAD"].includes(method) && state.csrfToken ? { "X-CSRF-Token": state.csrfToken } : {};
  const res = await fetch(`/api${path}`, {
    ...opts,
    headers: {
      ...(opts.body && !(opts.body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
      ...csrfHeaders,
      ...(opts.headers || {}),
    },
  });
  if (res.status === 401) {
    showLogin();
    throw new Error("Session expired");
  }
  const ct = res.headers.get("content-type") || "";
  const data = ct.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) {
    const msg = typeof data === "object" ? (data.message || data.error || JSON.stringify(data)) : data;
    throw new Error(msg);
  }
  return data;
}

function showLogin() {
  $("login-view").classList.remove("hidden");
  $("app-shell").classList.add("hidden");
}

function showApp(actor, csrfToken) {
  state.actor = actor;
  if (csrfToken) state.csrfToken = csrfToken;
  $("actor-badge").textContent = actor;
  $("login-view").classList.add("hidden");
  $("app-shell").classList.remove("hidden");
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderNav() {
  const nav = $("nav-list");
  nav.innerHTML = SCREENS.map(
    (s) => `<button class="nav-item ${state.screen === s.id ? "active" : ""}" data-screen="${s.id}">${esc(s.label)}</button>`
  ).join("");
  nav.querySelectorAll("button").forEach((b) =>
    b.addEventListener("click", () => {
      state.screen = b.dataset.screen;
      render();
    })
  );
}

async function loadEntries() {
  const params = new URLSearchParams();
  if (state.filters.family) params.set("family", state.filters.family);
  if (state.filters.publication_status) params.set("publication_status", state.filters.publication_status);
  if (state.filters.q) params.set("q", state.filters.q);
  const res = await api(`/entries?${params.toString()}`);
  state.entries = res.items || [];
  if (state.selectedId) {
    state.selectedEntry = state.entries.find((e) => e.id === state.selectedId) || state.selectedEntry;
  }
}

async function selectEntry(id) {
  state.selectedId = id;
  state.selectedEntry = await api(`/entries/${id}`);
}

function requireSelectedHtml() {
  if (!state.selectedEntry) {
    return `<div class="card"><p class="muted">Select an entry from Catalogue Library first.</p></div>`;
  }
  return null;
}

async function renderDashboard(el) {
  const data = await api("/analytics");
  el.innerHTML = `
    <div class="grid-4">
      <div class="card"><div class="muted">Total Entries</div><div class="stat-val">${data.total_entries}</div><div class="muted">Final target: ${data.target_final}</div></div>
      <div class="card"><div class="muted">First-100 Target</div><div class="stat-val">${data.total_entries} / ${data.target_first_100}</div></div>
      <div class="card"><div class="muted">Published</div><div class="stat-val">${data.by_publication_status?.published || 0}</div></div>
      <div class="card"><div class="muted">Audit Events</div><div class="stat-val">${data.audit_events_count}</div></div>
    </div>
    <div class="card">
      <h3>Progress by Content Family</h3>
      <div class="row">${Object.entries(data.by_family).map(([f, c]) => `<span class="badge">Family ${esc(f)}: ${c}</span>`).join("")}</div>
    </div>
    <div class="card">
      <h3>Subcategory Collection Progress (${data.subcategory_progress.length} subcategories, showing ${Math.min(20, data.subcategory_progress.length)})</h3>
      <table><thead><tr><th>Domain</th><th>Subcategory</th><th>Family</th><th>Collected</th><th>First 100</th><th>Final</th></tr></thead>
      <tbody>${data.subcategory_progress.slice(0, 20).map((r) => `<tr><td>${esc(r.domain)}</td><td>${esc(r.primary_subcategory)}</td><td>${esc(r.content_family)}</td><td>${r.collected_count}</td><td>${r.first_100_target}</td><td>${r.proposed_target}</td></tr>`).join("")}</tbody></table>
    </div>`;
}

async function renderLibrary(el) {
  await loadEntries();
  el.innerHTML = `
    <div class="card row">
      <input id="f-q" placeholder="Search title or code..." value="${esc(state.filters.q)}" />
      <select id="f-fam"><option value="">All families</option>${["A", "B", "C", "D", "E"].map((f) => `<option value="${f}" ${state.filters.family === f ? "selected" : ""}>Family ${f}</option>`).join("")}</select>
      <select id="f-pub"><option value="">All statuses</option>${["not_published", "published", "unpublished", "archived"].map((s) => `<option value="${s}" ${state.filters.publication_status === s ? "selected" : ""}>${s}</option>`).join("")}</select>
      <button id="f-apply" class="btn primary">Filter</button>
    </div>
    <div class="card">
      <table><thead><tr><th>Code</th><th>Title</th><th>Family</th><th>Category</th><th>Review</th><th>Publish</th><th>Ver</th><th>Actions</th></tr></thead>
      <tbody>${state.entries.length ? state.entries.map((e) => `
        <tr>
          <td><strong>${esc(e.collection_code)}</strong></td>
          <td>${esc(e.title)}</td>
          <td>${esc(e.content_family)}</td>
          <td>${esc(e.primary_category)} / ${esc(e.primary_subcategory)}</td>
          <td><span class="badge ${esc(e.review_status)}">${esc(e.review_status)}</span></td>
          <td><span class="badge ${esc(e.publication_status)}">${esc(e.publication_status)}</span></td>
          <td>v${e.version}</td>
          <td><button class="btn small" data-open="${e.id}">Open</button></td>
        </tr>`).join("") : `<tr><td colspan="8" class="muted">No entries yet. Click "+ Add Entry" or run Bulk Import.</td></tr>`}
      </tbody></table>
    </div>`;
  $("f-apply").addEventListener("click", () => {
    state.filters.q = $("f-q").value;
    state.filters.family = $("f-fam").value;
    state.filters.publication_status = $("f-pub").value;
    render();
  });
  el.querySelectorAll("[data-open]").forEach((b) =>
    b.addEventListener("click", async () => {
      await selectEntry(b.dataset.open);
      state.screen = "editor";
      render();
    })
  );
}

function renderEditor(el) {
  const e = state.selectedEntry;
  const catOpts = state.schema.categories.map((c) => `<option value="${esc(c.primary_category)}|${esc(c.primary_subcategory)}|${c.content_family}" ${e && e.primary_category === c.primary_category && e.primary_subcategory === c.primary_subcategory ? "selected" : ""}>[${c.content_family}] ${esc(c.primary_category)} — ${esc(c.primary_subcategory)}</option>`).join("");
  el.innerHTML = `
    <form id="entry-form" class="card" style="display:flex;flex-direction:column;gap:12px;">
      <div class="row" style="justify-content:space-between;">
        <h3>${e ? `Editing ${esc(e.collection_code)} (v${e.version})` : "Create New Draft Entry"}</h3>
        ${e ? `<button type="button" id="btn-validate" class="btn">Validate</button>` : ""}
      </div>
      <div class="grid-2">
        <label>Collection Code <input id="e-code" value="${esc(e?.collection_code || "")}" ${e ? "disabled" : "required"} placeholder="FV-CLO-SH-001" /></label>
        <label>Family / Category / Subcategory <select id="e-cat">${catOpts}</select></label>
      </div>
      <label>Title <input id="e-title" value="${esc(e?.title || "")}" required /></label>
      <label>Subtitle <input id="e-sub" value="${esc(e?.subtitle || "")}" /></label>
      <label>Short Description <textarea id="e-desc" required>${esc(e?.short_description || "")}</textarea></label>
      <div class="grid-2">
        <label>Secondary Tags (comma-separated) <input id="e-tags" value="${esc((e?.secondary_tags || []).join(", "))}" /></label>
        <label>Evidence Source Layer
          <select id="e-layer">${["verified_fact", "visual_observation", "general_knowledge", "editorial_judgment"].map((l) => `<option value="${l}" ${e?.source_layer === l ? "selected" : ""}>${l}</option>`).join("")}</select>
        </label>
      </div>
      <div class="row">
        <button type="submit" class="btn primary">${e ? "Save Draft Changes" : "Create Draft"}</button>
        ${e ? `<button type="button" id="btn-new" class="btn">Start Fresh Draft</button>` : ""}
      </div>
    </form>`;
  $("entry-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const [primary_category, primary_subcategory, content_family] = $("e-cat").value.split("|");
    const payload = {
      collection_code: $("e-code").value.trim().toUpperCase(),
      content_family,
      primary_category,
      primary_subcategory,
      title: $("e-title").value.trim(),
      subtitle: $("e-sub").value.trim() || null,
      short_description: $("e-desc").value.trim(),
      secondary_tags: $("e-tags").value.split(",").map((s) => s.trim()).filter(Boolean),
      source_layer: $("e-layer").value,
    };
    try {
      if (e) {
        payload.expected_version = e.version;
        state.selectedEntry = await api(`/entries/${e.id}`, { method: "PATCH", body: JSON.stringify(payload) });
        toast("Draft updated.");
      } else {
        state.selectedEntry = await api("/entries", { method: "POST", body: JSON.stringify(payload) });
        state.selectedId = state.selectedEntry.id;
        toast("Draft created.");
      }
      render();
    } catch (err) { toast(err.message, true); }
  });
  if (e) {
    $("btn-new").addEventListener("click", () => { state.selectedId = null; state.selectedEntry = null; render(); });
    $("btn-validate").addEventListener("click", async () => {
      const r = await api(`/entries/${e.id}/validate?for_publish=true`, { method: "POST" });
      toast(r.valid ? "Valid for publishing!" : `Issues: ${r.errors.map((x) => x.message).join("; ")}`, !r.valid);
    });
  }
}

function renderDynamic(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  const fields = state.schema.fields.filter((f) => f.applies_to_family === e.content_family && !f.field_id.startsWith("off_") && !f.field_id.startsWith("var_"));
  const ext = e.extension_payload || {};
  el.innerHTML = `
    <form id="dyn-form" class="card" style="display:flex;flex-direction:column;gap:12px;">
      <h3>Family ${esc(e.content_family)} Attributes — ${esc(e.collection_code)}</h3>
      <p class="muted">Explicitly leave unknown values blank; never fabricate measurements, prices, or personal verdicts.</p>
      <div class="grid-2">${fields.map((f) => `
        <label>${esc(f.display_name)} <span class="muted">(${esc(f.evidence_layer)})</span>
          <input data-fid="${esc(f.field_id)}" value="${esc(Array.isArray(ext[f.field_id]) ? ext[f.field_id].join(", ") : (ext[f.field_id] ?? ""))}" placeholder="${esc(f.allowed_values || "unknown / blank")}" />
        </label>`).join("")}
      </div>
      <button type="submit" class="btn primary">Save Category Attributes</button>
    </form>`;
  $("dyn-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const extPayload = {};
    ev.target.querySelectorAll("[data-fid]").forEach((inp) => {
      const k = inp.dataset.fid;
      const v = inp.value.trim();
      if (!v) return;
      extPayload[k] = ["prod_materials", "prod_colors", "prod_seasonality", "app_texture_compat", "app_palette_hex_swatches", "look_climate_suitability", "trd_source_citations", "edu_do_list", "edu_dont_list", "app_barber_instructions"].includes(k)
        ? v.split(",").map((x) => x.trim()).filter(Boolean)
        : v;
    });
    try {
      state.selectedEntry = await api(`/entries/${e.id}`, {
        method: "PATCH",
        body: JSON.stringify({ expected_version: e.version, extension_payload: extPayload }),
      });
      toast("Category attributes saved.");
      render();
    } catch (err) { toast(err.message, true); }
  });
}

function bytesToBase64(buf) {
  const bytes = new Uint8Array(buf);
  const chunk = 0x8000;
  let binary = "";
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

function renderMedia(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  el.innerHTML = `
    <div class="card">
      <h3>Attached Media (${e.media.length}) — ${esc(e.collection_code)}</h3>
      <table><thead><tr><th>Preview</th><th>Role</th><th>Type</th><th>SHA-256</th><th>Rights</th><th>Action</th></tr></thead>
      <tbody>${e.media.map((m) => `<tr><td><img src="${esc(m.preview_url || "")}" alt="${esc(m.alt_text || m.asset_role)}" style="width:48px;height:48px;object-fit:cover;border-radius:6px;border:1px solid var(--line);" /></td><td>${esc(m.asset_role)}</td><td>${esc(m.content_type)}</td><td><code>${esc(m.checksum_sha256.slice(0, 12))}…</code></td><td><span class="badge ${esc(m.provenance?.rights_status || "")}">${esc(m.provenance?.rights_status || "missing")}</span></td><td>${m.asset_role === "primary" ? `<span class="badge approved">Primary</span>` : `<button class="btn small" data-primary="${m.id}">Set Primary</button>`}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">No images attached yet.</td></tr>`}</tbody></table>
    </div>
    <form id="media-form" class="card" style="display:flex;flex-direction:column;gap:10px;">
      <h3>Attach Authorized Image (Isolated Test/R2 Contract)</h3>
      <div class="grid-2">
        <label>Image File (JPEG/PNG/WebP, max 15 MB) <input type="file" id="m-file" accept="image/jpeg,image/png,image/webp" required /></label>
        <label>Asset Role <select id="m-role"><option>primary</option><option>front</option><option>side</option><option>back</option><option>detail</option><option>swatch</option><option>diagram</option></select></label>
        <label>Provider <input id="m-prov" value="founder_original" required /></label>
        <label>Rights Status <select id="m-rights"><option value="approved_for_public">approved_for_public</option><option value="rights_check_required">rights_check_required</option><option value="rejected">rejected</option></select></label>
        <label>Source URL <input id="m-url" value="https://example.invalid/source" required /></label>
        <label>License Label <input id="m-lic" value="Founder Original" required /></label>
        <label>License URL <input id="m-lurl" value="https://example.invalid/license" required /></label>
        <label>Attribution <input id="m-attr" value="Founder test asset" /></label>
      </div>
      <button type="submit" class="btn primary">Upload & Record Provenance</button>
    </form>`;
  $("media-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const file = $("m-file").files[0];
    if (!file) return;
    const buf = await file.arrayBuffer();
    const b64 = bytesToBase64(buf);
    try {
      await api(`/entries/${e.id}/media`, {
        method: "POST",
        body: JSON.stringify({
          content_base64: b64,
          content_type: file.type,
          asset_role: $("m-role").value,
          sort_order: e.media.length,
          provider: $("m-prov").value,
          rights_status: $("m-rights").value,
          source_page_url: $("m-url").value,
          license_label: $("m-lic").value,
          license_source_url: $("m-lurl").value,
          attribution_text: $("m-attr").value,
        }),
      });
      await selectEntry(e.id);
      toast("Image attached.");
      render();
    } catch (err) { toast(err.message, true); }
  });
  el.querySelectorAll("[data-primary]").forEach((b) =>
    b.addEventListener("click", async () => {
      try {
        await api(`/entries/${e.id}/media/${b.dataset.primary}/primary`, { method: "PATCH" });
        await selectEntry(e.id);
        toast("Primary image updated.");
        render();
      } catch (err) { toast(err.message, true); }
    })
  );
}

function renderVariants(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  el.innerHTML = `
    <div class="card"><h3>Variants (${e.variants.length})</h3>
    <table><thead><tr><th>SKU</th><th>GTIN</th><th>Size</th><th>Color</th></tr></thead>
    <tbody>${e.variants.map((v) => `<tr><td>${esc(v.sku)}</td><td>${esc(v.gtin)}</td><td>${esc(v.size)}</td><td>${esc(v.color)}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">No variants yet.</td></tr>`}</tbody></table></div>
    <form id="var-form" class="card grid-2">
      <label>SKU <input id="v-sku" /></label><label>GTIN <input id="v-gtin" /></label>
      <label>Size <input id="v-size" required /></label><label>Color <input id="v-color" required /></label>
      <button type="submit" class="btn primary">Add Variant</button>
    </form>`;
  $("var-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      await api(`/entries/${e.id}/variants`, { method: "POST", body: JSON.stringify({ sku: $("v-sku").value || null, gtin: $("v-gtin").value || null, size: $("v-size").value, color: $("v-color").value }) });
      await selectEntry(e.id); toast("Variant added."); render();
    } catch (err) { toast(err.message, true); }
  });
}

function renderOffers(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  el.innerHTML = `
    <div class="card"><h3>Retailer Offers (${e.offers.length}) — D4 14-Day Freshness TTL</h3>
    <table><thead><tr><th>Retailer</th><th>Price</th><th>Freshness</th><th>Warning</th></tr></thead>
    <tbody>${e.offers.map((o) => `<tr><td>${esc(o.retailer_name || o.retailer_slug)}</td><td>${o.price != null ? `${o.currency} ${o.price}` : "Unverified"}</td><td><span class="badge ${esc(o.freshness_status)}">${esc(o.freshness_status)}</span></td><td class="muted">${esc(o.freshness_warning || "Verified")}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">No offers yet.</td></tr>`}</tbody></table></div>
    <form id="off-form" class="card grid-2">
      <label>Retailer Slug <input id="o-slug" required placeholder="example-store" /></label>
      <label>Product URL <input id="o-url" required placeholder="https://example.invalid/item" /></label>
      <label>Price (INR) <input id="o-price" type="number" step="0.01" /></label>
      <label>Last Checked (ISO UTC) <input id="o-ts" value="${new Date().toISOString()}" /></label>
      <button type="submit" class="btn primary">Add Offer</button>
    </form>`;
  $("off-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      await api(`/entries/${e.id}/offers`, { method: "POST", body: JSON.stringify({ retailer_slug: $("o-slug").value, product_url: $("o-url").value, price: $("o-price").value ? Number($("o-price").value) : null, currency: "INR", in_stock: true, last_checked_at: $("o-ts").value || null }) });
      await selectEntry(e.id); toast("Offer added."); render();
    } catch (err) { toast(err.message, true); }
  });
}

async function renderKnowledge(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  el.innerHTML = `
    <div class="card"><h3>Mapped M3 Entities (${e.knowledge_mappings.length}) — D1 Preserved</h3>
    <table><thead><tr><th>doc_id</th><th>Label</th><th>Status</th><th>Customer Eligible</th></tr></thead>
    <tbody>${e.knowledge_mappings.map((m) => `<tr><td><code>${esc(m.canonical_doc_id)}</code></td><td>${esc(m.label)}</td><td><span class="badge ${esc(m.effective_status)}">${esc(m.effective_status)}</span></td><td>${m.customer_eligible ? "YES" : "NO (withheld)"}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">No M3 mappings yet.</td></tr>`}</tbody></table></div>
    <div class="card">
      <div class="row"><input id="k-q" placeholder="Search M3 doc_id (e.g. oxford)" /><button id="k-search" class="btn primary">Search M3</button></div>
      <div id="k-results" style="margin-top:12px;"></div>
    </div>`;
  $("k-search").addEventListener("click", async () => {
    const r = await api(`/knowledge/search?q=${encodeURIComponent($("k-q").value)}`);
    $("k-results").innerHTML = `<table><thead><tr><th>doc_id</th><th>Kind</th><th>Effective</th><th>Eligible</th><th></th></tr></thead><tbody>${r.items.map((i) => `<tr><td><code>${esc(i.doc_id)}</code></td><td>${esc(i.entity_kind || i.doc_type)}</td><td><span class="badge ${esc(i.effective_status)}">${esc(i.effective_status)}</span></td><td>${i.customer_eligible ? "YES" : "NO"}</td><td><button class="btn small" data-map="${esc(i.doc_id)}">Link</button></td></tr>`).join("")}</tbody></table>`;
    $("k-results").querySelectorAll("[data-map]").forEach((b) =>
      b.addEventListener("click", async () => {
        try {
          await api(`/entries/${e.id}/knowledge-mappings`, { method: "POST", body: JSON.stringify({ canonical_doc_id: b.dataset.map, mapping_role: "primary" }) });
          await selectEntry(e.id); toast(`Linked ${b.dataset.map}`); render();
        } catch (err) { toast(err.message, true); }
      })
    );
  });
}

function renderLooks(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  el.innerHTML = `
    <div class="card"><h3>Look Components (${e.look_components.length}) — Family C</h3>
    <table><thead><tr><th>Slot</th><th>Component</th><th>Required</th></tr></thead>
    <tbody>${e.look_components.map((c) => `<tr><td>${esc(c.slot_name)}</td><td>${esc(c.component_collection_code || c.placeholder_label)}</td><td>${c.is_required ? "Yes" : "Optional"}</td></tr>`).join("") || `<tr><td colspan="3" class="muted">No components configured.</td></tr>`}</tbody></table></div>
    <form id="look-form" class="card" style="display:flex;flex-direction:column;gap:10px;">
      <label>Components JSON (slot_name, component_collection_code, is_required)
        <textarea id="l-json">${esc(JSON.stringify(e.look_components.length ? e.look_components : [{ slot_name: "top", component_collection_code: "", is_required: true }, { slot_name: "bottom", component_collection_code: "", is_required: true }], null, 2))}</textarea>
      </label>
      <button type="submit" class="btn primary">Save Look Composition</button>
    </form>`;
  $("look-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      const comps = JSON.parse($("l-json").value);
      await api(`/entries/${e.id}/look-components`, { method: "PUT", body: JSON.stringify({ components: comps }) });
      await selectEntry(e.id); toast("Look components saved."); render();
    } catch (err) { toast(err.message, true); }
  });
}

function renderImport(el) {
  el.innerHTML = `
    <div class="card row" style="justify-content:space-between;">
      <div><strong>Master Collection Workbook (25 Sheets)</strong><div class="muted">All imported rows enter as pending_review / not_published drafts. Formulas rejected.</div></div>
      <a class="btn" href="/api/workbook/template">Download XLSX Template</a>
    </div>
    <form id="imp-form" class="card row">
      <input type="file" id="imp-file" accept=".xlsx" required />
      <button type="button" id="imp-dry" class="btn">Dry-Run Validate</button>
      <button type="button" id="imp-run" class="btn primary">Confirm Import</button>
    </form>
    <div id="imp-result" class="card hidden"></div>`;
  const run = async (dry) => {
    const f = $("imp-file").files[0]; if (!f) { toast("Choose an .xlsx file.", true); return; }
    const fd = new FormData(); fd.append("file", f);
    try {
      const r = await api(`/workbook/import?dry_run=${dry}`, { method: "POST", body: fd });
      const box = $("imp-result"); box.classList.remove("hidden");
      box.innerHTML = `<h3>${dry ? "Dry-Run Result" : "Import Result"} — ${esc(r.status)}</h3><pre>${esc(JSON.stringify(r, null, 2))}</pre>`;
      toast(dry ? "Dry-run completed." : "Workbook imported as drafts.");
    } catch (err) { toast(err.message, true); }
  };
  $("imp-dry").addEventListener("click", () => run(true));
  $("imp-run").addEventListener("click", () => run(false));
}

function renderReview(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const e = state.selectedEntry;
  el.innerHTML = `
    <div class="card" style="display:flex;flex-direction:column;gap:12px;">
      <h3>Review & Publishing — ${esc(e.collection_code)}</h3>
      <div class="row">
        <span>Review: <span class="badge ${esc(e.review_status)}">${esc(e.review_status)}</span></span>
        <span>Publish: <span class="badge ${esc(e.publication_status)}">${esc(e.publication_status)}</span></span>
        <span>Version: v${e.version}</span>
      </div>
      <div class="row">
        <button class="btn ok" id="rv-approve">Approve</button>
        <button class="btn" id="rv-rights">Flag Rights Check</button>
        <button class="btn danger" id="rv-reject">Reject</button>
      </div>
      <div class="row">
        <button class="btn primary" id="rv-pub">Publish Entry</button>
        <button class="btn" id="rv-unpub">Unpublish</button>
        <button class="btn danger" id="rv-arch">Archive</button>
      </div>
    </div>`;
  const act = async (path, body, confirmMsg) => {
    if (confirmMsg && !confirm(confirmMsg)) return;
    try {
      state.selectedEntry = await api(`/entries/${e.id}${path}`, { method: "POST", body: JSON.stringify(body || {}) });
      toast(`Action ${path} succeeded.`);
      render();
    } catch (err) { toast(err.message, true); }
  };
  $("rv-approve").addEventListener("click", () => act("/review", { decision: "approved", notes: "Approved in Admin Studio" }));
  $("rv-rights").addEventListener("click", () => act("/review", { decision: "rights_check_required", notes: "Rights review requested" }));
  $("rv-reject").addEventListener("click", () => act("/review", { decision: "rejected", notes: "Rejected in review" }));
  $("rv-pub").addEventListener("click", () => act("/publish"));
  $("rv-unpub").addEventListener("click", () => act("/unpublish", { reason: "Manual unpublish" }, "Unpublish this entry from live customer reads?"));
  $("rv-arch").addEventListener("click", () => act("/archive", { reason: "Archived" }, "Archive this entry?"));
}

async function renderPreview(el) {
  const miss = requireSelectedHtml(); if (miss) { el.innerHTML = miss; return; }
  const p = await api(`/entries/${state.selectedEntry.id}/preview`);
  const swatches = p.extension_payload?.app_palette_hex_swatches || [];
  el.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h3>Discover Card Preview</h3>
        <div class="preview-card">
          <div class="preview-img">${p.media.length ? `<img src="/api/media/${esc(p.media[0].id)}/content?variant=thumbnail" alt="${esc(p.title)}" style="width:100%;height:100%;object-fit:cover;" />` : "No image"}</div>
          <div class="preview-body">
            <strong>${esc(p.title)}</strong>
            <span class="muted">${esc(p.subtitle || `${p.primary_category} · ${p.primary_subcategory}`)}</span>
            <span style="font-size:12px;">${esc(p.short_description)}</span>
            ${swatches.length ? `<div class="swatch-row">${swatches.map((h) => `<span class="swatch" style="background:${esc(h)}" title="${esc(h)}"></span>`).join("")}</div>` : ""}
          </div>
        </div>
      </div>
      <div class="card">
        <h3>Customer-Safe JSON (D1 & D4 Filtered)</h3>
        <pre style="max-height:360px;overflow:auto;font-size:11px;">${esc(JSON.stringify(p, null, 2))}</pre>
      </div>
    </div>`;
}

async function renderRevisions(el) {
  const audit = await api("/audit-events?limit=30");
  let revs = { items: [] };
  if (state.selectedEntry) revs = await api(`/entries/${state.selectedEntry.id}/revisions`);
  el.innerHTML = `
    <div class="card"><h3>Revision History ${state.selectedEntry ? `— ${esc(state.selectedEntry.collection_code)}` : "(select an entry)"}</h3>
    <table><thead><tr><th>Version</th><th>Action</th><th>Actor</th><th>Summary</th><th>At</th></tr></thead>
    <tbody>${revs.items.map((r) => `<tr><td>v${r.version}</td><td>${esc(r.action)}</td><td>${esc(r.actor_id)}</td><td>${esc(r.diff_summary)}</td><td class="muted">${esc(r.created_at)}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">No revisions to show.</td></tr>`}</tbody></table></div>
    <div class="card"><h3>Recent Admin Audit Events</h3>
    <table><thead><tr><th>Actor</th><th>Action</th><th>Target</th><th>At</th></tr></thead>
    <tbody>${audit.items.map((a) => `<tr><td>${esc(a.actor_id)}</td><td>${esc(a.action)}</td><td><code>${esc(a.target_id.slice(0, 8))}…</code></td><td class="muted">${esc(a.created_at)}</td></tr>`).join("")}</tbody></table></div>`;
}

async function render() {
  renderNav();
  const s = SCREENS.find((x) => x.id === state.screen);
  $("view-title").textContent = s ? s.label : "Dashboard";
  const el = $("content-area");
  try {
    if (state.screen === "dashboard") await renderDashboard(el);
    else if (state.screen === "library") await renderLibrary(el);
    else if (state.screen === "editor") renderEditor(el);
    else if (state.screen === "dynamic") renderDynamic(el);
    else if (state.screen === "media") renderMedia(el);
    else if (state.screen === "variants") renderVariants(el);
    else if (state.screen === "offers") renderOffers(el);
    else if (state.screen === "knowledge") await renderKnowledge(el);
    else if (state.screen === "looks") renderLooks(el);
    else if (state.screen === "import") renderImport(el);
    else if (state.screen === "review") renderReview(el);
    else if (state.screen === "preview") await renderPreview(el);
    else if (state.screen === "revisions") await renderRevisions(el);
  } catch (err) {
    el.innerHTML = `<div class="card"><p class="error-text">${esc(err.message)}</p></div>`;
  }
}

$("login-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("login-error").textContent = "";
  const res = await fetch("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: $("login-user").value, password: $("login-pass").value }),
  });
  const data = await res.json();
  if (!res.ok) { $("login-error").textContent = data.error || "Sign in failed"; return; }
  showApp(data.actor, data.csrfToken);
  state.schema = await api("/meta/schema");
  await render();
});

$("logout-btn").addEventListener("click", async () => {
  await fetch("/auth/logout", {
    method: "POST",
    headers: state.csrfToken ? { "X-CSRF-Token": state.csrfToken } : {},
  });
  state.csrfToken = null;
  showLogin();
});

$("global-new-btn").addEventListener("click", () => {
  state.selectedId = null;
  state.selectedEntry = null;
  state.screen = "editor";
  render();
});

(async () => {
  const res = await fetch("/auth/me");
  if (!res.ok) return showLogin();
  const me = await res.json();
  showApp(me.actor, me.csrfToken);
  state.schema = await api("/meta/schema");
  await render();
})();
