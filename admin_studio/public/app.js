/**
 * Fansivibe Content Studio — Reference-Matched Frontend (CS-UI-01).
 * Connects 100% to existing FastAPI endpoints, unified submission engine,
 * PostgreSQL (0053), R2 storage adapter, auth cookie & CSRF protection.
 */

const CONTENT_TYPES = [
  { key: "Products", mode: "product", desc: "Clothing, sneakers, accessories and grooming" },
  { key: "Hairstyles", mode: "hairstyle", desc: "Images, suitability and barber guidance" },
  { key: "Beard Styles", mode: "beard", desc: "Growth, proportions and maintenance" },
  { key: "Complete Outfits", mode: "outfit", desc: "Outfit combinations and styling" },
  { key: "Style Guides", mode: "guide", desc: "Practical guidance and principles" },
  { key: "Trends", mode: "trend", desc: "Dated evidence and style references" },
];

const NAV_ITEMS = [
  "Dashboard",
  "Products",
  "Hairstyles",
  "Beard Styles",
  "Complete Outfits",
  "Style Guides",
  "Trends",
  "All Content",
  "Drafts",
  "Bulk Import",
  "Discover Preview",
  "Advanced Management",
];

const RETAILERS = [
  { slug: "amazon", label: "Amazon" },
  { slug: "flipkart", label: "Flipkart" },
  { slug: "myntra", label: "Myntra" },
  { slug: "meesho", label: "Meesho" },
  { slug: "ajio", label: "AJIO" },
  { slug: "official-brand", label: "Official brand" },
  { slug: "other", label: "Other" },
];

const ASSET_ROLES = ["primary", "front", "side", "back", "detail", "swatch", "diagram"];

const ADV_TABS = [
  { id: "collection", label: "Collection Center" },
  { id: "matches", label: "Match Review Queue" },
  { id: "review", label: "Review & Publish" },
  { id: "revisions", label: "Revisions & Audit" },
];

const state = {
  view: "Dashboard",
  backView: "Dashboard",
  advTab: "matches",
  actor: null,
  csrfToken: null,
  schema: { categories: [], fields: [], families: ["A", "B", "C", "D", "E"] },
  entries: [],
  selectedEntry: null,
  searchQuery: "",
  studio: null,
  detail: null,
};

const $ = (id) => document.getElementById(id);
const esc = (x) => String(x ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function toast(msg, isErr = false) {
  const el = $("toast");
  if (!el) return;
  el.textContent = msg;
  el.className = `toast${isErr ? " err" : ""}`;
  setTimeout(() => el.classList.add("hidden"), 4500);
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
    const rawMsg = typeof data === "object" && data !== null
      ? (data.message || data.detail?.message || data.error?.message || (typeof data.detail === "string" ? data.detail : null) || (typeof data.error === "string" ? data.error : null) || JSON.stringify(data))
      : String(data);
    throw new Error(typeof rawMsg === "string" ? rawMsg : JSON.stringify(rawMsg));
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

function bytesToBase64(buf) {
  const bytes = new Uint8Array(buf);
  const chunk = 0x8000;
  let binary = "";
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

function modeForEntry(e) {
  if (!e) return "product";
  const cat = (e.primary_category || "").toLowerCase();
  const sub = (e.primary_subcategory || "").toLowerCase();
  if (e.content_family === "A") return "product";
  if (e.content_family === "C") return "outfit";
  if (e.content_family === "E") return "trend";
  if (cat.includes("hairstyle")) return "hairstyle";
  if (cat.includes("beard") && !sub.includes("routine") && !sub.includes("product")) return "beard";
  return "guide";
}

function typeLabelForMode(mode) {
  return CONTENT_TYPES.find((t) => t.mode === mode)?.key || "Products";
}

function modeForType(typeKey) {
  return CONTENT_TYPES.find((t) => t.key === typeKey)?.mode || "product";
}

function categoriesForMode(mode) {
  const cats = state.schema.categories || [];
  if (mode === "product") return cats.filter((c) => c.content_family === "A");
  if (mode === "hairstyle") return cats.filter((c) => c.content_family === "B" && c.primary_category.toLowerCase().includes("hair"));
  if (mode === "beard") return cats.filter((c) => c.content_family === "B" && c.primary_category.toLowerCase().includes("beard"));
  if (mode === "outfit") return cats.filter((c) => c.content_family === "C");
  if (mode === "trend") return cats.filter((c) => c.content_family === "E");
  if (mode === "guide") return cats.filter((c) => c.content_family === "D" || (c.content_family === "B" && !c.primary_category.toLowerCase().includes("hair") && !c.primary_category.toLowerCase().includes("beard")));
  return cats;
}

function statusLabel(e) {
  if (e.publication_status === "published") return "Published";
  if (e.review_status === "pending_review") return "Pending review";
  if (e.review_status === "rights_check_required") return "Rights check";
  if (e.publication_status === "unpublished") return "Unpublished";
  if (e.publication_status === "archived") return "Archived";
  return "Draft";
}

function statusClass(e) {
  if (e.publication_status === "published") return "published";
  if (e.review_status === "pending_review") return "pending_review";
  if (e.review_status === "rights_check_required" || e.review_status === "rejected") return "rights_check_required";
  return "";
}

async function loadEntries() {
  const res = await api("/entries?limit=200&include_signed_urls=true");
  state.entries = res.items || [];
}

function filterEntriesForView(view) {
  if (view === "Discover Preview") return state.entries.filter((e) => e.publication_status === "published");
  if (view === "Drafts") return state.entries.filter((e) => e.publication_status !== "published");
  if (view === "All Content") return state.entries;
  const mode = modeForType(view);
  return state.entries.filter((e) => modeForEntry(e) === mode);
}

async function openStudio(mode, existing = null) {
  const allowedCats = categoriesForMode(mode);
  const firstCat = existing
    ? { primary_category: existing.primary_category, primary_subcategory: existing.primary_subcategory, content_family: existing.content_family }
    : (allowedCats[0] || state.schema.categories[0] || { primary_category: "Clothing", primary_subcategory: "Shirts", content_family: "A" });

  let suggestedCode = existing?.collection_code || "";
  if (!suggestedCode) {
    try {
      const r = await api(`/meta/next-code?category=${encodeURIComponent(firstCat.primary_category)}&subcategory=${encodeURIComponent(firstCat.primary_subcategory)}`);
      suggestedCode = r.collection_code || "";
    } catch { /* ignore */ }
  }

  const ext = { ...(existing?.extension_payload || {}) };
  state.studio = {
    mode,
    entry_id: existing?.id || null,
    expected_version: existing?.version ?? null,
    publication_status: existing?.publication_status || "not_published",
    review_status: existing?.review_status || "draft",
    collection_code: suggestedCode,
    content_family: firstCat.content_family,
    primary_category: firstCat.primary_category,
    primary_subcategory: firstCat.primary_subcategory,
    title: existing?.title || "",
    subtitle: existing?.subtitle || "",
    short_description: existing?.short_description || "",
    secondary_tags: (existing?.secondary_tags || []).join(", "),
    source_layer: existing?.source_layer || "verified_fact",
    brand: ext.prod_brand || "",
    sku: ext.prod_model_code || "",
    extension_payload: ext,
    suits: ext.cs_who_it_suits || ext.app_suitable_face_shapes || "",
    why: ext.cs_why_it_suits || "",
    limitations: ext.cs_limitations || "",
    guidance: ext.cs_practical_guidance || "",
    media: (existing?.media || []).map((m, idx) => ({
      persisted: true,
      asset_id: m.id,
      preview_url: m.preview_url || `/api/media/${m.id}/content?variant=thumbnail`,
      full_url: `/api/media/${m.id}/content?variant=original`,
      asset_role: m.asset_role || (idx === 0 ? "primary" : "detail"),
      variant_id: m.variant_id || null,
      variant_client_id: "",
      sort_order: m.sort_order ?? idx,
      alt_text: m.alt_text || "",
      content_type: m.content_type || "image/png",
      provider: m.provenance?.provider || "founder_original",
      rights_status: m.provenance?.rights_status || "approved_for_public",
      source_page_url: m.provenance?.source_page_url || "",
      license_label: m.provenance?.license_label || "Founder Original",
      license_source_url: m.provenance?.license_source_url || "",
      attribution_text: m.provenance?.attribution_text || "",
    })),
    source_evidence: existing?.media?.[0]?.provenance?.source_page_url || "",
    rights_confirmed: existing?.media?.length ? existing.media.every((m) => m.provenance?.rights_status === "approved_for_public") : false,
    provider: existing?.media?.[0]?.provenance?.provider || "founder_original",
    license_label: existing?.media?.[0]?.provenance?.license_label || "Founder Original",
    license_url: existing?.media?.[0]?.provenance?.license_source_url || "",
    attribution_text: existing?.media?.[0]?.provenance?.attribution_text || "",
    variants: (existing?.variants || []).map((v, idx) => ({
      client_id: String(idx),
      id: v.id,
      color: v.color || "",
      size: v.size || "",
      sku: v.sku || "",
      persisted: true,
    })),
    offers: (existing?.offers || []).map((o) => ({
      id: o.id,
      retailer_slug: o.retailer_slug || "amazon",
      price: o.price ?? "",
      product_url: o.product_url || "",
      affiliate_url: o.affiliate_url || "",
      expanded_destination_url: o.expanded_destination_url || "",
      affiliate_verification_status: o.affiliate_verification_status || "MISSING_AFFILIATE_LINK",
      affiliate_verification_reason: o.affiliate_verification_reason || "",
      founder_confirmed: Boolean(o.founder_confirmed),
      customer_eligible: Boolean(o.customer_eligible),
      variant_client_id: "",
      in_stock: o.in_stock === false ? "Out of stock" : o.in_stock === true ? "In stock" : "Unknown",
      last_checked_at: (o.last_checked_at || "").slice(0, 10) || new Date().toISOString().slice(0, 10),
      freshness_status: o.freshness_status || "unverified",
      persisted: true,
    })),
    knowledge_mappings: (existing?.knowledge_mappings || []).map((m) => ({
      canonical_doc_id: m.canonical_doc_id,
      label: m.label || m.canonical_doc_id,
      mapping_role: m.mapping_role || "primary",
      effective_status: m.effective_status || "published",
    })),
    look_components: (existing?.look_components || []).map((c) => ({
      slot_name: c.slot_name || "",
      component_collection_code: c.component_collection_code || "",
      is_required: c.is_required !== false,
    })),
    lastResult: null,
    submitting: false,
  };
  state.view = "Editor";
  await render();
}

function renderNav() {
  const activeNav = state.view === "Editor"
    ? typeLabelForMode(state.studio?.mode || "product")
    : (state.view === "Detail" ? state.backView : state.view);
  const nav = $("nav-list");
  nav.innerHTML = NAV_ITEMS.map((n) => `<button type="button" class="${activeNav === n ? "active" : ""}" data-nav="${esc(n)}">${esc(n)}</button>`).join("");
  nav.querySelectorAll("button").forEach((b) =>
    b.addEventListener("click", () => {
      state.view = b.dataset.nav;
      state.searchQuery = "";
      render();
    })
  );
}

async function renderDashboard(el) {
  const data = await api("/analytics");
  const total = data.total_entries ?? 0;
  const published = data.published_count ?? data.by_publication_status?.published ?? 0;
  const drafts = data.draft_count ?? Math.max(0, total - published);
  el.innerHTML = `
    <h1>Content Studio</h1>
    <p class="muted" style="margin-bottom:16px;">Collect once. Publish everywhere relevant.</p>
    <div class="three">
      <div class="panel" style="margin-bottom:0;"><small>Total content</small><div class="stat">${total}</div></div>
      <div class="panel" style="margin-bottom:0;"><small>Published</small><div class="stat">${published}</div></div>
      <div class="panel" style="margin-bottom:0;"><small>Drafts</small><div class="stat">${drafts}</div></div>
    </div>
    <h2>Create new content</h2>
    <div class="grid">
      ${CONTENT_TYPES.map((t) => `
        <div class="panel" style="margin-bottom:0;">
          <h2 style="margin-bottom:6px;">${esc(t.key)}</h2>
          <p class="muted" style="margin-bottom:12px;">${esc(t.desc)}</p>
          <button type="button" class="primary" data-create="${esc(t.mode)}">+ Create</button>
        </div>`).join("")}
    </div>`;
  el.querySelectorAll("[data-create]").forEach((b) => b.addEventListener("click", () => openStudio(b.dataset.create)));
}

async function renderLibrary(el, view) {
  await loadEntries();
  const isType = CONTENT_TYPES.some((t) => t.key === view);
  const mode = isType ? modeForType(view) : "product";
  const items = filterEntriesForView(view);
  const categories = [...new Set(items.map((e) => e.primary_category).filter(Boolean))].sort();
  const vaStatusOf = (e) => String((e.visual_assessment || {}).status || (e.extension_payload || {})._visual_assessment?.status || "missing");
  const vaLabel = (s) => s === "passed" ? "VA: passed" : s === "uncertain_needs_review" ? "VA: uncertain" : s === "rejected_irrelevant" ? "VA: rejected" : `VA: ${s}`;
  el.innerHTML = `
    <div class="top">
      <h1>${esc(view)}</h1>
      ${isType ? `<button type="button" class="primary" id="lib-add">+ Add new</button>` : ""}
    </div>
    <div style="display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:8px;margin-bottom:10px;align-items:center;">
      <input id="lib-search" placeholder="Search content" value="${esc(state.searchQuery)}" />
      <select id="lib-va-filter" aria-label="Filter by visual assessment">
        <option value="">All visual states</option>
        <option value="passed">VA: Passed</option>
        <option value="uncertain_needs_review">VA: Uncertain</option>
        <option value="rejected_irrelevant">VA: Rejected irrelevant</option>
      </select>
      <select id="lib-cat-filter" aria-label="Filter by category">
        <option value="">All categories</option>
        ${categories.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}
      </select>
      <select id="lib-rev-filter" aria-label="Filter by review status">
        <option value="">All review states</option>
        <option value="pending_review">Pending review</option>
        <option value="approved">Approved</option>
        <option value="rejected">Rejected</option>
      </select>
    </div>
    <small id="lib-count" class="muted" style="display:block;margin-bottom:8px;">Showing ${items.length} of ${items.length}</small>
    <div class="cards" id="lib-cards">
      ${items.map((e) => {
        const m0 = e.media?.[0];
        const imgUrl = m0?.signed_url || m0?.preview_url || (m0?.id ? `/api/media/${m0.id}/content?variant=original` : "");
        const vaSt = vaStatusOf(e);
        return `
          <div class="entry" data-id="${esc(e.id)}" data-va="${esc(vaSt)}" data-cat="${esc(e.primary_category || "")}" data-rev="${esc(e.review_status || "")}" data-search="${esc(`${e.title} ${e.collection_code} ${e.primary_category} ${e.primary_subcategory}`.toLowerCase())}">
            ${imgUrl ? `<img src="${esc(imgUrl)}" data-asset-id="${esc(m0?.id || "")}" loading="lazy" alt="${esc(e.title)}" />` : `<div class="entry-placeholder">No image</div>`}
            <small>${esc(e.primary_category)} — ${esc(e.primary_subcategory)}</small>
            <h3 style="margin:0;">${esc(e.title || "Untitled draft")}</h3>
            <div class="between" style="flex-wrap:wrap;gap:4px;">
              <span class="pill ${statusClass(e)}">${esc(statusLabel(e))}</span>
              ${vaSt !== "missing" ? `<span class="chip">${esc(vaLabel(vaSt))}</span>` : ""}
              ${view !== "Discover Preview" ? `<button type="button" class="small" data-prev="${esc(e.id)}">Preview</button>` : ""}
            </div>
          </div>`;
      }).join("")}
    </div>
    ${items.length ? "" : `<p class="muted">No content here yet. Create an entry from Dashboard.</p>`}`;

  if ($("lib-add")) $("lib-add").addEventListener("click", () => openStudio(mode));
  const applyFilters = () => {
    const q = $("lib-search").value.toLowerCase();
    state.searchQuery = $("lib-search").value;
    const va = $("lib-va-filter").value;
    const cat = $("lib-cat-filter").value;
    const rev = $("lib-rev-filter").value;
    let shown = 0;
    el.querySelectorAll(".entry").forEach((card) => {
      const ok = card.dataset.search.includes(q)
        && (!va || card.dataset.va === va)
        && (!cat || card.dataset.cat === cat)
        && (!rev || card.dataset.rev === rev);
      card.hidden = !ok;
      if (ok) shown += 1;
    });
    if ($("lib-count")) $("lib-count").textContent = `Showing ${shown} of ${items.length}`;
  };
  ["lib-search", "lib-va-filter", "lib-cat-filter", "lib-rev-filter"].forEach((id) => {
    const node = $(id);
    if (node) node.addEventListener(id === "lib-search" ? "input" : "change", applyFilters);
  });
  // Refresh expired presigned URL once; otherwise show clean unavailable placeholder.
  el.querySelectorAll(".entry img[data-asset-id]").forEach((img) => {
    img.addEventListener("error", async () => {
      const aid = img.dataset.assetId;
      if (aid && !img.dataset.retried) {
        img.dataset.retried = "1";
        try {
          const r = await api(`/media/${aid}/signed-url?variant=original`);
          if (r && r.url) { img.src = r.url; return; }
        } catch {}
      }
      const ph = document.createElement("div");
      ph.className = "entry-placeholder";
      ph.textContent = "Image unavailable";
      img.replaceWith(ph);
    });
  });
  el.querySelectorAll("[data-prev]").forEach((b) =>
    b.addEventListener("click", async (ev) => {
      ev.stopPropagation();
      const full = await api(`/entries/${b.dataset.prev}`);
      openDetailFromEntry(full, view);
    })
  );
  el.querySelectorAll(".entry").forEach((card) =>
    card.addEventListener("click", async () => {
      const full = await api(`/entries/${card.dataset.id}`);
      state.selectedEntry = full;
      if (view === "Discover Preview") openDetailFromEntry(full, view);
      else await openStudio(modeForEntry(full), full);
    })
  );
}

function collectStudio() {
  const s = state.studio;
  if (!s) return;
  document.querySelectorAll("[data-field]").forEach((el) => {
    const k = el.dataset.field;
    if (k === "category") {
      const [primary_category, primary_subcategory, content_family] = el.value.split("|");
      s.primary_category = primary_category;
      s.primary_subcategory = primary_subcategory;
      s.content_family = content_family;
    } else if (k === "rights_confirmed") {
      s.rights_confirmed = el.checked;
    } else {
      s[k] = el.value;
    }
  });
  document.querySelectorAll("[data-spec]").forEach((el) => {
    const k = el.dataset.spec;
    const v = el.value.trim();
    if (!v) delete s.extension_payload[k];
    else {
      s.extension_payload[k] = ["prod_materials", "prod_colors", "prod_seasonality", "app_texture_compat", "app_palette_hex_swatches", "look_climate_suitability", "trd_source_citations", "edu_do_list", "edu_dont_list", "app_barber_instructions"].includes(k)
        ? v.split(",").map((x) => x.trim()).filter(Boolean)
        : v;
    }
  });
  if (s.brand) s.extension_payload.prod_brand = s.brand;
  if (s.sku) s.extension_payload.prod_model_code = s.sku;
  if (s.suits) s.extension_payload.cs_who_it_suits = s.suits; else delete s.extension_payload.cs_who_it_suits;
  if (s.why) s.extension_payload.cs_why_it_suits = s.why; else delete s.extension_payload.cs_why_it_suits;
  if (s.limitations) s.extension_payload.cs_limitations = s.limitations; else delete s.extension_payload.cs_limitations;
  if (s.guidance) s.extension_payload.cs_practical_guidance = s.guidance; else delete s.extension_payload.cs_practical_guidance;
}

const VIEW_ROLE_LABELS = {
  front: "Front",
  left: "Left",
  right: "Right",
  back: "Back",
  neckline: "Neckline",
};
const formatViewRole = (r) => (typeof r === "string" ? (VIEW_ROLE_LABELS[r.trim().toLowerCase()] || "") : "");

function studioToDetailSnapshot() {
  const s = state.studio;
  const specs = {};
  for (const f of state.schema.fields || []) {
    if (f.applies_to_family !== s.content_family || f.field_id.startsWith("off_") || f.field_id.startsWith("var_")) continue;
    const v = s.extension_payload[f.field_id];
    if (v !== undefined && v !== null && String(v).trim() !== "") {
      specs[f.display_name] = Array.isArray(v) ? v.join(", ") : String(v);
    }
  }
  const ext = s.extension_payload || {};
  return {
    isPreview: true,
    published: s.publication_status === "published",
    code: s.collection_code,
    mode: s.mode,
    category: `${s.primary_category} — ${s.primary_subcategory}`,
    title: s.title || "Untitled draft",
    subtitle: s.subtitle || "",
    description: s.short_description || "No description entered yet.",
    review_status: s.review_status || "unknown",
    publication_status: s.publication_status || "unknown",
    professional_review_status: ext.professional_review_status || "not recorded",
    usage_rights_status: ext.usage_rights_status || "unknown",
    knowledge: (s.knowledge_mappings || []).map((km) => ({
      doc_id: km.canonical_doc_id || "",
      role: km.mapping_role || "primary",
      version: ext.ffo_doc_version ?? null,
    })).filter((km) => km.doc_id),
    images: s.media.map((m) => {
      const fullSrc = m.asset_id ? `/api/media/${m.asset_id}/content?variant=original` : (m.full_url || m.preview_url || m.data_url || "");
      const thumbSrc = m.asset_id ? `/api/media/${m.asset_id}/content?variant=thumbnail` : (m.preview_url || m.data_url || m.full_url || "");
      return {
        src: fullSrc,
        full_src: fullSrc,
        thumb_src: thumbSrc,
        role: m.asset_role,
        view_role: m.view_role || null,
        variant_id: m.variant_id || m.variant_client_id || null,
      };
    }),
    specs,
    variants: s.variants.map((v, i) => ({ id: v.client_id || String(i), color: v.color, size: v.size, sku: v.sku })),
    offers: s.offers.filter((o) => o.product_url).map((o) => ({
      retailer: RETAILERS.find((r) => r.slug === o.retailer_slug)?.label || o.retailer_slug,
      price: o.price,
      url: o.product_url,
      variant: o.variant_client_id || "",
      stock: o.in_stock,
      date: o.last_checked_at,
      freshness: o.freshness_status || "fresh",
    })),
    suits: s.suits,
    why: s.why,
    guidance: s.guidance,
    limitations: s.limitations,
  };
}

function openDetailFromEntry(e, backView) {
  const ext = e.extension_payload || {};
  const specs = {};
  for (const f of state.schema.fields || []) {
    if (f.applies_to_family !== e.content_family || f.field_id.startsWith("off_") || f.field_id.startsWith("var_")) continue;
    const v = ext[f.field_id];
    if (v !== undefined && v !== null && String(v).trim() !== "") {
      specs[f.display_name] = Array.isArray(v) ? v.join(", ") : String(v);
    }
  }
  state.detail = {
    isPreview: e.publication_status !== "published",
    published: e.publication_status === "published",
    code: e.collection_code,
    mode: modeForEntry(e),
    category: `${e.primary_category} — ${e.primary_subcategory}`,
    title: e.title || "Untitled",
    subtitle: e.subtitle || "",
    description: e.short_description || "",
    review_status: e.review_status || "unknown",
    publication_status: e.publication_status || "unknown",
    professional_review_status: ext.professional_review_status || "not recorded",
    usage_rights_status: ext.usage_rights_status || e.media?.[0]?.provenance?.rights_status || "unknown",
    knowledge: (e.knowledge_mappings || []).length
      ? (e.knowledge_mappings || []).map((km) => ({
          doc_id: km.canonical_doc_id || "",
          role: km.mapping_role || "primary",
          version: ext.ffo_doc_version ?? null,
        })).filter((km) => km.doc_id)
      : (ext.ffo_doc_id ? [{ doc_id: ext.ffo_doc_id, role: "primary", version: ext.ffo_doc_version ?? null }] : []),
    images: (e.media || []).map((m) => {
      const fullSrc = m.id ? `/api/media/${m.id}/content?variant=original` : (m.signed_url || m.preview_url || "");
      const thumbSrc = m.id ? `/api/media/${m.id}/content?variant=thumbnail` : (m.preview_url || m.signed_url || "");
      return {
        src: fullSrc,
        full_src: fullSrc,
        thumb_src: thumbSrc,
        asset_id: m.id,
        role: m.asset_role,
        view_role: m.view_role || null,
        variant_id: m.variant_id || null,
        provenance: m.provenance || null,
      };
    }),
    visual_assessment: e.visual_assessment || ext._visual_assessment || null,
    fashion_intelligence: ext.fashion_intelligence || null,
    source_meta: {
      source_id: ext.source_id || null,
      source_page_url: ext.source_page_url || e.media?.[0]?.provenance?.source_page_url || null,
      artist: ext.artist || e.media?.[0]?.provenance?.attribution_text || null,
      license: ext.license || e.media?.[0]?.provenance?.license_label || null,
      rights_status: ext.rights_status || e.media?.[0]?.provenance?.rights_status || null,
    },
    specs,
    variants: (e.variants || []).map((v, i) => ({ id: v.id || String(i), color: v.color || "", size: v.size || "", sku: v.sku || "" })),
    offers: (e.offers || []).map((o) => ({
      retailer: o.retailer_name || o.retailer_slug,
      price: o.price,
      url: o.product_url,
      variant: o.variant_id || "",
      stock: o.in_stock === false ? "Out of stock" : o.in_stock === true ? "In stock" : "Unknown",
      date: (o.last_checked_at || "").slice(0, 10),
      freshness: o.freshness_status || "unverified",
    })),
    suits: ext.cs_who_it_suits || ext.app_suitable_face_shapes || "",
    why: ext.cs_why_it_suits || "",
    guidance: ext.cs_practical_guidance || "",
    limitations: ext.cs_limitations || "",
  };
  state.backView = backView;
  state.view = "Detail";
  render();
}

function renderEditor(el) {
  const s = state.studio;
  if (!s) { state.view = "Dashboard"; return renderDashboard(el); }
  const isProduct = s.mode === "product";
  const isOutfit = s.mode === "outfit";
  const studioTitle = s.mode === "product" ? "Product Studio" : `${typeLabelForMode(s.mode)} Studio`;
  const cats = categoriesForMode(s.mode);
  const catOpts = cats.map((c) => `<option value="${esc(c.primary_category)}|${esc(c.primary_subcategory)}|${c.content_family}" ${s.primary_category === c.primary_category && s.primary_subcategory === c.primary_subcategory ? "selected" : ""}>${esc(c.primary_category)} — ${esc(c.primary_subcategory)}</option>`).join("");
  const specFields = (state.schema.fields || []).filter((f) => f.applies_to_family === s.content_family && !f.field_id.startsWith("off_") && !f.field_id.startsWith("var_") && f.field_id !== "prod_brand" && f.field_id !== "prod_model_code");
  const curPill = s.publication_status === "published" ? "Published" : s.review_status === "pending_review" ? "Pending review" : "Draft";

  const banner = s.lastResult ? (() => {
    const r = s.lastResult;
    if (r.status === "published") return `<div class="notice ok"><strong>Published:</strong> ${esc(r.message)}</div>`;
    if (r.status === "pending_review") return `<div class="notice warn"><strong>Awaiting approval:</strong> ${esc(r.message)}</div>`;
    if (r.status === "incomplete") {
      const errs = [...(r.validation_errors || []).map((x) => x.message), ...(r.failed_media || []).map((x) => `Image: ${x.error}`), ...(r.offer_errors || []).map((x) => `Offer: ${x.error}`)];
      return `<div class="notice err"><strong>${esc(r.message)}</strong><ul style="margin:6px 0 0 18px;">${errs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`;
    }
    return `<div class="notice ok">${esc(r.message)}</div>`;
  })() : "";

  el.innerHTML = `
    <div class="top">
      <div>
        <h1>${esc(studioTitle)}</h1>
        <small>${esc(s.collection_code)} · One complete content editor</small>
      </div>
      <div class="row">
        <span class="pill ${s.publication_status === "published" ? "published" : s.review_status === "pending_review" ? "pending_review" : ""}">${esc(curPill)}</span>
        <button type="button" id="ed-back">Back to library</button>
      </div>
    </div>
    ${banner}

    <section class="panel">
      <div class="step">01 — IDENTITY</div>
      <h2>Basic information</h2>
      <div class="field"><label>Category and subcategory</label><select data-field="category">${catOpts}</select></div>
      <div class="grid">
        <div class="field"><label>Content name</label><input data-field="title" value="${esc(s.title)}" placeholder="Enter verified title" /></div>
        <div class="field"><label>Subtitle</label><input data-field="subtitle" value="${esc(s.subtitle)}" placeholder="Concise factual subtitle" /></div>
        ${isProduct ? `
          <div class="field"><label>Brand</label><input data-field="brand" value="${esc(s.brand)}" placeholder="Brand name" /></div>
          <div class="field"><label>Model / SKU</label><input data-field="sku" value="${esc(s.sku)}" placeholder="Manufacturer or model ID" /></div>` : ""}
      </div>
      <div class="field"><label>Complete description</label><textarea data-field="short_description" placeholder="Factual description. Leave unknown specs blank; do not claim guaranteed individual suitability.">${esc(s.short_description)}</textarea></div>
      <div class="field"><label>Tags</label><input data-field="secondary_tags" value="${esc(s.secondary_tags)}" placeholder="${s.mode === "hairstyle" ? "short, textured, low-maintenance" : s.mode === "beard" ? "stubble, short, sharp-neckline" : "smart-casual, cotton, breathable"}" /></div>
    </section>

    <section class="panel">
      <div class="step">02 — VISUAL CONTENT</div>
      <h2>Image gallery</h2>
      ${isProduct && !s.media.length ? `<div class="offer" style="margin-bottom:8px;"><strong class="error-text">Missing product image</strong> <span class="muted">· No authorized product images supplied. Do not substitute unrelated images.</span></div>` : ""}
      <div class="upload" id="ed-dropzone">
        <strong>Upload multiple images</strong>
        <p class="muted" style="margin:4px 0;">Primary, front, side, back and detail views</p>
        <input id="ed-files" type="file" multiple accept="image/jpeg,image/png,image/webp" />
      </div>
      <div class="gallery">
        ${s.media.map((im, i) => `
          <div class="asset ${i === 0 || im.asset_role === "primary" ? "is-primary" : ""}">
            <img src="${esc(im.preview_url || im.data_url || "")}" alt="${esc(im.alt_text || im.asset_role)}" />
            <div class="between" style="margin:6px 0;">
              <small>${i === 0 || im.asset_role === "primary" ? "Primary" : "Additional"}</small>
              <select style="width:auto;padding:3px 6px;font-size:11px;" data-mrole="${i}">${ASSET_ROLES.map((r) => `<option value="${r}" ${im.asset_role === r ? "selected" : ""}>${r}</option>`).join("")}</select>
            </div>
            ${isProduct && s.variants.length ? `
              <select style="width:100%;padding:4px 6px;font-size:11px;margin-bottom:6px;" data-mvar="${i}">
                <option value="">Shared product gallery</option>
                ${s.variants.map((v, vi) => {
                  const val = im.persisted ? (v.id || "") : (v.client_id || String(vi));
                  const cur = im.persisted ? (im.variant_id || "") : (im.variant_client_id || "");
                  return `<option value="${esc(val)}" ${cur === val && val !== "" ? "selected" : ""}>${esc([v.color, v.size].filter(Boolean).join(" · ") || v.sku || `Variant ${vi + 1}`)}</option>`;
                }).join("")}
              </select>` : ""}
            <div class="row">
              ${i !== 0 ? `<button type="button" class="small" data-mprim="${i}">Set primary</button>` : ""}
              <button type="button" class="small" data-mrem="${i}">Remove</button>
            </div>
          </div>`).join("")}
      </div>
      <div class="field"><label>Image source / permission evidence</label><textarea data-field="source_evidence" placeholder="https://... source page URL or studio ownership note">${esc(s.source_evidence)}</textarea></div>
      <label class="check"><input type="checkbox" data-field="rights_confirmed" ${s.rights_confirmed ? "checked" : ""} /> I have appropriate usage rights.</label>
      <details>
        <summary>Optional license &amp; attribution details</summary>
        <div class="grid" style="margin-top:8px;">
          <div class="field"><label>Provider</label><input data-field="provider" value="${esc(s.provider)}" /></div>
          <div class="field"><label>License label</label><input data-field="license_label" value="${esc(s.license_label)}" /></div>
          <div class="field"><label>License URL</label><input data-field="license_url" value="${esc(s.license_url)}" placeholder="https://..." /></div>
          <div class="field"><label>Attribution</label><input data-field="attribution_text" value="${esc(s.attribution_text)}" /></div>
        </div>
      </details>
    </section>

    <section class="panel">
      <div class="step">03 — STRUCTURED DETAILS</div>
      <h2>Category-specific specifications</h2>
      <div class="grid">
        ${specFields.map((f) => `
          <div class="field">
            <label>${esc(f.display_name)}</label>
            <input data-spec="${esc(f.field_id)}" value="${esc(Array.isArray(s.extension_payload[f.field_id]) ? s.extension_payload[f.field_id].join(", ") : (s.extension_payload[f.field_id] ?? ""))}" placeholder="${esc(f.allowed_values || "Leave blank if unknown")}" />
          </div>`).join("")}
      </div>
      ${isOutfit ? `
        <h3 style="margin-top:12px;">Look components</h3>
        <button type="button" id="add-comp" class="small" style="margin-bottom:8px;">+ Component</button>
        ${s.look_components.map((c, i) => `
          <div class="offer"><div class="grid">
            <div class="field"><label>Slot</label><input data-lc="${i}:slot_name" value="${esc(c.slot_name)}" placeholder="top / bottom / shoes" /></div>
            <div class="field"><label>Collection code</label><input data-lc="${i}:component_collection_code" value="${esc(c.component_collection_code)}" placeholder="FV-CLO-SH-001" /></div>
          </div><button type="button" class="small" data-lcrem="${i}">Remove</button></div>`).join("")}` : ""}
    </section>

    ${isProduct ? `
      <section class="panel">
        <div class="step">04 — VARIANTS</div>
        <h2>Colors and sizes</h2>
        <button type="button" id="add-var">+ Variant</button>
        ${s.variants.map((v, i) => `
          <div class="offer">
            <div class="grid">
              <div class="field"><label>Color / option</label><input data-v="${i}:color" value="${esc(v.color)}" placeholder="Light blue" /></div>
              <div class="field"><label>Size / quantity</label><input data-v="${i}:size" value="${esc(v.size)}" placeholder="M" /></div>
              <div class="field"><label>Variant identifier</label><input data-v="${i}:sku" value="${esc(v.sku)}" placeholder="SKU-M" /></div>
            </div>
            <button type="button" class="small" data-vrem="${i}" ${v.persisted ? "disabled" : ""}>Remove</button>
          </div>`).join("")}
      </section>

      <section class="panel">
        <div class="step">05 — COMMERCE</div>
        <h2>Retailer buying links</h2>
        <button type="button" id="add-off">+ Retailer</button>
        ${s.offers.map((o, i) => `
          <div class="offer">
            <div class="grid">
              <div class="field"><label>Retailer</label><select data-o="${i}:retailer_slug">${RETAILERS.map((r) => `<option value="${r.slug}" ${o.retailer_slug === r.slug ? "selected" : ""}>${r.label}</option>`).join("")}</select></div>
              <div class="field"><label>Price in INR</label><input data-o="${i}:price" type="number" step="0.01" value="${esc(o.price)}" placeholder="1299" /></div>
            </div>
            <div class="field"><label>Exact HTTPS buying link</label><input data-o="${i}:product_url" value="${esc(o.product_url)}" placeholder="https://..." /></div>
            ${o.retailer_slug === "amazon" || o.retailer_slug === "amazon_in" ? `
              <div class="field" style="margin-top:8px;padding:10px;border:1px solid #d7e0ea;border-radius:8px;background:#f8fafc;">
                <div class="between" style="margin-bottom:6px;">
                  <strong>Amazon Manual Affiliate Verification</strong>
                  <span class="chip">${esc(o.affiliate_verification_status || "MISSING_AFFILIATE_LINK")}</span>
                </div>
                ${o.product_url ? `<div style="margin-bottom:6px;"><a href="${esc(o.product_url)}" target="_blank" rel="noopener noreferrer">Open Original Product ↗</a></div>` : ""}
                <label>Amazon Affiliate URL (from SiteStripe)</label>
                <input data-o="${i}:affiliate_url" value="${esc(o.affiliate_url || "")}" placeholder="https://www.amazon.in/dp/ASIN?tag=yourtag-21" />
                <label style="margin-top:6px;">Expanded Destination URL (required for shortened amzn.to / amzn.in / link.amazon links — internal only)</label>
                <input data-o="${i}:expanded_destination_url" value="${esc(o.expanded_destination_url || "")}" placeholder="https://www.amazon.in/dp/ASIN?tag=yourtag-21" />
                <label style="display:flex;gap:6px;align-items:center;margin-top:6px;font-weight:400;">
                  <input type="checkbox" data-o-check="${i}:founder_confirmed" ${o.founder_confirmed ? "checked" : ""} />
                  Founder verified matching Amazon product &amp; variant
                </label>
                ${o.affiliate_verification_reason ? `<div class="muted" style="font-size:12px;margin-top:4px;">${esc(o.affiliate_verification_reason)}</div>` : ""}
                <div id="amz-err-${i}" class="error-text" style="margin-top:4px;"></div>
                ${o.persisted && s.entry_id ? `<button type="button" class="small primary" data-amz-verify="${i}" style="margin-top:6px;">Verify &amp; Save</button>` : `<small class="muted">Save draft first to run server-side verification.</small>`}
              </div>` : ""}
            <div class="grid">
              <div class="field"><label>Matching variant</label><select data-o="${i}:variant_client_id"><option value="">All / default</option>${s.variants.map((v, vi) => `<option value="${esc(v.client_id || vi)}" ${o.variant_client_id === String(v.client_id || vi) ? "selected" : ""}>${esc(v.sku || `${v.color} ${v.size}`.trim() || `Variant ${vi + 1}`)}</option>`).join("")}</select></div>
              <div class="field"><label>Availability</label><select data-o="${i}:in_stock">${["In stock", "Out of stock", "Unknown"].map((x) => `<option ${o.in_stock === x ? "selected" : ""}>${x}</option>`).join("")}</select></div>
              <div class="field"><label>Verified date</label><input data-o="${i}:last_checked_at" type="date" value="${esc(o.last_checked_at)}" /></div>
            </div>
            <button type="button" class="small" data-orem="${i}" ${o.persisted ? "disabled" : ""}>Remove</button>
          </div>`).join("")}
      </section>` : ""}

    <section class="panel">
      <div class="step">06 — FASHION INTELLIGENCE</div>
      <h2>Suitability and practical guidance</h2>
      <div class="field"><label>Who it may suit</label><textarea data-field="suits" placeholder="General suitability only; never guarantee individual results.">${esc(s.suits)}</textarea></div>
      <div class="field"><label>Why it may suit</label><textarea data-field="why">${esc(s.why)}</textarea></div>
      <div class="field"><label>Limitations / alternatives</label><textarea data-field="limitations">${esc(s.limitations)}</textarea></div>
      <div class="field"><label>Styling or maintenance guidance</label><textarea data-field="guidance">${esc(s.guidance)}</textarea></div>
      ${s.extension_payload && (s.extension_payload.fashion_enrichment || s.extension_payload.quality_and_content) ? `
        <div class="offer" id="fi-enrichment-summary" style="margin-top:8px;">
          <strong>Automated Enrichment &amp; Quality Summary (read-only)</strong>
          <p class="muted" style="margin-top:4px;">M3 refs: ${esc(((s.extension_payload.fashion_enrichment?.provenance_buckets?.m3_knowledge_refs) || []).map((r) => r.doc_id).join(", ") || "None")} · Blockers: ${esc(((s.extension_payload.quality_and_content?.hard_compliance_blockers) || []).join(", ") || "None")}</p>
          <p class="muted" style="margin-top:4px;">Missing: ${esc(((s.extension_payload.fashion_enrichment?.provenance_buckets?.unknown_attributes) || []).join(", ") || "None")} · Fit guarantee: false · Personal recommendation: false</p>
          ${(s.extension_payload.source_conflicts || []).length ? `<div style="margin-top:6px;"><strong>Quality Conflicts:</strong> ${(s.extension_payload.source_conflicts || []).map((c) => `<div class="error-text" style="font-size:12px;">${esc(c.code || "CONFLICT")}: ${esc(c.message || "")}</div>`).join("")}</div>` : ""}
          ${s.extension_payload.amazon_source_facts ? `<div style="margin-top:6px;font-size:12px;" class="muted"><strong>Source Provenance:</strong> ${esc(s.extension_payload.verification_status || "founder_supplied_unverified")} · Independently verified: ${s.extension_payload.independently_verified_against_amazon ? "true" : "false"} · ASIN: ${esc(s.extension_payload.asin || "—")} · Image status: ${esc(s.extension_payload.image_status || "MISSING_PRODUCT_IMAGE")} · Affiliate: ${esc(s.extension_payload.affiliate_verification_status || "MISSING_AFFILIATE_LINK")}</div>` : ""}
          ${s.extension_payload.mpn_hint_note ? `<p class="muted" style="margin-top:4px;font-size:12px;">${esc(s.extension_payload.mpn_hint_note)}</p>` : ""}
        </div>` : ""}
      <details>
        <summary>Knowledge reference links (${s.knowledge_mappings.length})</summary>
        <div class="chip-row" style="margin-top:8px;">
          ${s.knowledge_mappings.map((m, idx) => `<span class="chip">${esc(m.canonical_doc_id)} <button type="button" data-kmrem="${idx}">×</button></span>`).join("") || `<span class="muted">None linked yet.</span>`}
        </div>
        <div class="row">
          <input id="ed-kq" placeholder="Search knowledge (e.g. oxford, textured crop)" style="flex:1;" />
          <button type="button" id="ed-ksearch" class="small">Search</button>
        </div>
        <div id="ed-kresults" style="margin-top:8px;"></div>
      </details>
    </section>

    <div class="sticky">
      <div class="row">
        <button type="button" id="ed-draft" ${s.submitting ? "disabled" : ""}>Save draft</button>
        <button type="button" id="ed-preview" ${s.submitting ? "disabled" : ""}>Preview</button>
      </div>
      <div class="row">
        <button type="button" id="ed-review" ${s.submitting ? "disabled" : ""}>Submit for review</button>
        <button type="button" id="ed-publish" class="primary" ${s.submitting ? "disabled" : ""}>${s.submitting ? "Submitting..." : "Submit & Publish"}</button>
      </div>
    </div>`;

  $("ed-back").addEventListener("click", () => { state.view = typeLabelForMode(s.mode); render(); });
  el.querySelector('[data-field="category"]').addEventListener("change", () => { collectStudio(); renderEditor(el); });

  const handleFiles = async (files) => {
    collectStudio();
    for (const f of Array.from(files || [])) {
      if (!["image/jpeg", "image/png", "image/webp"].includes(f.type)) { toast(`Unsupported type: ${f.name}`, true); continue; }
      if (f.size > 15 * 1024 * 1024) { toast(`Too large (>15 MB): ${f.name}`, true); continue; }
      const buf = await f.arrayBuffer();
      const b64 = bytesToBase64(buf);
      const url = URL.createObjectURL(f);
      s.media.push({
        persisted: false,
        filename: f.name,
        content_type: f.type,
        content_base64: b64,
        data_url: url,
        full_url: url,
        asset_role: s.media.length === 0 ? "primary" : "detail",
        sort_order: s.media.length,
        alt_text: s.title || f.name,
      });
    }
    renderEditor(el);
  };
  const dz = $("ed-dropzone");
  $("ed-files").addEventListener("change", (ev) => handleFiles(ev.target.files));
  dz.addEventListener("dragover", (ev) => { ev.preventDefault(); dz.classList.add("dragover"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
  dz.addEventListener("drop", (ev) => { ev.preventDefault(); dz.classList.remove("dragover"); handleFiles(ev.dataTransfer.files); });

  el.querySelectorAll("[data-mrole]").forEach((sel) => sel.addEventListener("change", () => { s.media[Number(sel.dataset.mrole)].asset_role = sel.value; }));
  el.querySelectorAll("[data-mvar]").forEach((sel) => sel.addEventListener("change", async () => {
    const idx = Number(sel.dataset.mvar);
    const item = s.media[idx];
    const val = sel.value || null;
    if (item.persisted && s.entry_id) {
      try {
        await api(`/entries/${s.entry_id}/media/${item.asset_id}/variant`, { method: "PATCH", body: JSON.stringify({ variant_id: val }) });
        item.variant_id = val;
        toast(val ? "Image linked to variant." : "Image moved to shared gallery.");
      } catch (err) { toast(err.message, true); }
      return;
    }
    item.variant_client_id = val || "";
  }));
  el.querySelectorAll("[data-mprim]").forEach((b) => b.addEventListener("click", async () => {
    collectStudio();
    const idx = Number(b.dataset.mprim);
    const item = s.media[idx];
    if (item.persisted && s.entry_id) {
      await api(`/entries/${s.entry_id}/media/${item.asset_id}/primary`, { method: "PATCH" });
      const fresh = await api(`/entries/${s.entry_id}`);
      await openStudio(s.mode, fresh);
      return;
    }
    const [moved] = s.media.splice(idx, 1);
    s.media.unshift(moved);
    s.media.forEach((m, i) => { m.asset_role = i === 0 ? "primary" : (m.asset_role === "primary" ? "detail" : m.asset_role); m.sort_order = i; });
    renderEditor(el);
  }));
  el.querySelectorAll("[data-mrem]").forEach((b) => b.addEventListener("click", async () => {
    collectStudio();
    const idx = Number(b.dataset.mrem);
    const item = s.media[idx];
    if (item.persisted && s.entry_id) {
      await api(`/entries/${s.entry_id}/media/${item.asset_id}`, { method: "DELETE" });
      const fresh = await api(`/entries/${s.entry_id}`);
      await openStudio(s.mode, fresh);
      return;
    }
    s.media.splice(idx, 1);
    renderEditor(el);
  }));

  if ($("add-var")) $("add-var").addEventListener("click", () => { collectStudio(); s.variants.push({ client_id: String(Date.now()), color: "", size: "", sku: "", persisted: false }); renderEditor(el); });
  el.querySelectorAll("[data-v]").forEach((inp) => inp.addEventListener("input", () => { const [i, k] = inp.dataset.v.split(":"); s.variants[Number(i)][k] = inp.value; }));
  el.querySelectorAll("[data-vrem]").forEach((b) => b.addEventListener("click", () => { s.variants.splice(Number(b.dataset.vrem), 1); renderEditor(el); }));

  if ($("add-off")) $("add-off").addEventListener("click", () => { collectStudio(); s.offers.push({ retailer_slug: "amazon", price: "", product_url: "", variant_client_id: "", in_stock: "In stock", last_checked_at: new Date().toISOString().slice(0, 10), persisted: false }); renderEditor(el); });
  el.querySelectorAll("[data-o]").forEach((inp) => inp.addEventListener("input", () => {
    const [i, k] = inp.dataset.o.split(":");
    const row = s.offers[Number(i)];
    row[k] = inp.value;
    if (k === "affiliate_url" || k === "product_url" || k === "expanded_destination_url") {
      row.founder_confirmed = false;
      row.customer_eligible = false;
      row.affiliate_verification_status = "PENDING_REVERIFICATION";
      const cbEl = el.querySelector(`input[data-o-check="${i}:founder_confirmed"]`);
      if (cbEl) cbEl.checked = false;
      const chipEl = el.querySelector(`button[data-amz-verify="${i}"]`)?.closest(".field")?.querySelector(".chip");
      if (chipEl) chipEl.textContent = "PENDING_REVERIFICATION";
    }
  }));
  el.querySelectorAll("[data-o-check]").forEach((cb) => cb.addEventListener("change", () => {
    const [i, k] = cb.dataset.oCheck.split(":");
    s.offers[Number(i)][k] = cb.checked;
  }));
  el.querySelectorAll("[data-amz-verify]").forEach((btn) => btn.addEventListener("click", async () => {
    const i = Number(btn.dataset.amzVerify);
    const o = s.offers[i];
    const errEl = $(`amz-err-${i}`);
    if (errEl) errEl.textContent = "";
    try {
      const updated = await api(`/entries/${s.entry_id}/offers/${o.id}/verify-amazon`, {
        method: "POST",
        body: JSON.stringify({
          affiliate_url: o.affiliate_url || "",
          expanded_destination_url: o.expanded_destination_url || null,
          founder_confirmed: Boolean(o.founder_confirmed),
        }),
      });
      Object.assign(o, {
        affiliate_url: updated.affiliate_url || "",
        expanded_destination_url: updated.expanded_destination_url || "",
        affiliate_verification_status: updated.affiliate_verification_status,
        affiliate_verification_reason: updated.affiliate_verification_reason,
        founder_confirmed: Boolean(updated.founder_confirmed),
        customer_eligible: Boolean(updated.customer_eligible),
      });
      toast("Amazon affiliate link verified and saved.");
      renderEditor(el);
    } catch (err) {
      const msg = typeof err?.detail?.message === "string"
        ? err.detail.message
        : typeof err?.message === "string"
          ? err.message
          : typeof err?.detail === "string"
            ? err.detail
            : JSON.stringify(err?.detail || err?.message || "Verification failed.");
      if (errEl) errEl.textContent = msg;
    }
  }));
  el.querySelectorAll("[data-orem]").forEach((b) => b.addEventListener("click", () => { s.offers.splice(Number(b.dataset.orem), 1); renderEditor(el); }));

  if ($("add-comp")) $("add-comp").addEventListener("click", () => { collectStudio(); s.look_components.push({ slot_name: "", component_collection_code: "", is_required: true }); renderEditor(el); });
  el.querySelectorAll("[data-lc]").forEach((inp) => inp.addEventListener("input", () => { const [i, k] = inp.dataset.lc.split(":"); s.look_components[Number(i)][k] = inp.value; }));
  el.querySelectorAll("[data-lcrem]").forEach((b) => b.addEventListener("click", () => { s.look_components.splice(Number(b.dataset.lcrem), 1); renderEditor(el); }));

  el.querySelectorAll("[data-kmrem]").forEach((b) => b.addEventListener("click", () => { collectStudio(); s.knowledge_mappings.splice(Number(b.dataset.kmrem), 1); renderEditor(el); }));
  $("ed-ksearch").addEventListener("click", async () => {
    const r = await api(`/knowledge/search?q=${encodeURIComponent($("ed-kq").value)}`);
    $("ed-kresults").innerHTML = r.items.map((i) => `<div class="between" style="padding:5px 0;border-bottom:1px solid #edf0f4;"><span><strong>${esc(i.doc_id)}</strong> <small>${esc(i.effective_status)}</small></span><button type="button" class="small" data-klink="${esc(i.doc_id)}" data-klabel="${esc(i.label)}">Link</button></div>`).join("") || `<small class="muted">No matching references.</small>`;
    $("ed-kresults").querySelectorAll("[data-klink]").forEach((b) => b.addEventListener("click", () => {
      collectStudio();
      if (!s.knowledge_mappings.some((m) => m.canonical_doc_id === b.dataset.klink)) {
        s.knowledge_mappings.push({ canonical_doc_id: b.dataset.klink, label: b.dataset.klabel, mapping_role: "primary" });
      }
      renderEditor(el);
    }));
  });

  $("ed-preview").addEventListener("click", () => {
    collectStudio();
    state.detail = studioToDetailSnapshot();
    state.backView = "Editor";
    state.view = "Detail";
    render();
  });

  const submit = async (action, approveAndPublish) => {
    collectStudio();
    if (!s.title || !s.short_description) { toast("Content name and description are required.", true); return; }
    s.submitting = true;
    renderEditor(el);
    const rightsStatus = s.rights_confirmed ? "approved_for_public" : "rights_check_required";
    const srcUrl = s.source_evidence.startsWith("http") ? s.source_evidence : "https://example.invalid/source";
    const licUrl = s.license_url.startsWith("http") ? s.license_url : srcUrl;
    const payload = {
      entry_id: s.entry_id,
      expected_version: s.expected_version,
      collection_code: s.collection_code || undefined,
      content_family: s.content_family,
      primary_category: s.primary_category,
      primary_subcategory: s.primary_subcategory,
      title: s.title,
      subtitle: s.subtitle || null,
      short_description: s.short_description,
      secondary_tags: s.secondary_tags.split(",").map((x) => x.trim()).filter(Boolean),
      source_layer: s.source_layer,
      extension_payload: s.extension_payload,
      variants: s.variants.filter((v) => !v.persisted && (v.color || v.size || v.sku)).map((v) => ({ client_id: v.client_id, color: v.color, size: v.size, sku: v.sku || null })),
      offers: s.offers.filter((o) => !o.persisted && o.product_url).map((o) => ({
        retailer_slug: o.retailer_slug,
        product_url: o.product_url,
        price: o.price !== "" ? Number(o.price) : null,
        currency: "INR",
        in_stock: o.in_stock === "In stock" ? true : o.in_stock === "Out of stock" ? false : null,
        last_checked_at: o.last_checked_at ? `${o.last_checked_at}T00:00:00Z` : null,
        variant_client_id: o.variant_client_id || null,
      })),
      knowledge_mappings: s.knowledge_mappings.map((m) => ({ canonical_doc_id: m.canonical_doc_id, mapping_role: m.mapping_role })),
      look_components: isOutfit ? s.look_components.filter((c) => c.slot_name) : undefined,
      media: s.media.map((m) => m.persisted ? { asset_id: m.asset_id } : {
        filename: m.filename,
        content_type: m.content_type,
        content_base64: m.content_base64,
        asset_role: m.asset_role,
        sort_order: m.sort_order,
        alt_text: m.alt_text,
        variant_client_id: m.variant_client_id || null,
        provider: s.provider || "founder_original",
        rights_status: rightsStatus,
        source_page_url: srcUrl,
        license_label: s.license_label || "Founder Original",
        license_source_url: licUrl,
        attribution_text: s.attribution_text || s.source_evidence || "",
      }),
      action,
      approve_and_publish: approveAndPublish,
    };
    try {
      const res = await api("/entries/submit", { method: "POST", body: JSON.stringify(payload) });
      state.selectedEntry = res.entry;
      await openStudio(s.mode, res.entry);
      state.studio.lastResult = res;
      toast(res.message, res.status === "incomplete");
      renderEditor(el);
    } catch (err) {
      s.submitting = false;
      toast(err.message, true);
      renderEditor(el);
    }
  };
  $("ed-draft").addEventListener("click", () => submit("draft", false));
  $("ed-review").addEventListener("click", () => submit("submit_publish", false));
  $("ed-publish").addEventListener("click", () => submit("submit_publish", true));
}

function renderDetail(el) {
  const det = state.detail;
  if (!det) { state.view = "Dashboard"; return renderDashboard(el); }
  const renderOffers = (variantId = "") => {
    const filtered = det.offers
      .filter((o) => !variantId || o.variant === variantId)
      .sort((a, b) => Number(a.price || 0) - Number(b.price || 0));
    if (!filtered.length) return `<p class="muted">No matching offers</p>`;
    return filtered.map((o) => `
      <div class="offer">
        <div class="between">
          <strong>${esc(o.retailer)}</strong>
          <strong>${o.price !== "" && o.price !== null ? `₹${esc(o.price)}` : "Unverified"}</strong>
        </div>
        <div class="between" style="margin-top:6px;">
          <small class="muted">${esc(o.stock)} · ${esc(o.date || "Undated")}</small>
          <span class="pill ${esc(o.freshness)}">${esc(o.freshness)}</span>
        </div>
        ${o.url ? `<div style="margin-top:6px;"><a href="${esc(o.url)}" target="_blank" rel="noopener noreferrer" style="font-size:12px;color:#233e58;">Open retailer link ↗</a></div>` : ""}
      </div>`).join("");
  };

  el.innerHTML = `
    <div class="detail">
      <div class="between" style="margin-bottom:12px;">
        <button type="button" id="det-back">← Back</button>
        <span class="pill ${det.published ? "published" : "pending_review"}">${det.published ? "Published" : "Preview — not published"}</span>
      </div>
      <div class="panel">
        ${det.images.length ? `<img id="det-hero" class="hero" src="${esc(det.images[0].full_src || det.images[0].src)}" alt="${esc(det.title)}" />` : `<div class="entry-placeholder" style="height:280px;">No image added yet</div>`}
        ${det.images.length && formatViewRole(det.images[0].view_role) ? `<div id="det-view-label" style="margin-top:8px;font-size:13px;color:#415669;">Selected view: <strong>${esc(formatViewRole(det.images[0].view_role))}</strong></div>` : ""}
        ${det.images.length > 1 ? `<div class="gallery">${det.images.map((im, i) => {
          const roleLabel = formatViewRole(im.view_role);
          return `<div class="asset" style="cursor:pointer;padding:6px;text-align:center;" data-thumb="${i}"><img src="${esc(im.thumb_src || im.src)}" style="height:90px;" alt="${esc(roleLabel || det.title)}" />${roleLabel ? `<div style="font-size:12px;margin-top:4px;font-weight:600;">${esc(roleLabel)}</div>` : ""}</div>`;
        }).join("")}</div>` : ""}
      </div>
      <div class="panel">
        <small>${esc(det.category)}${det.code ? ` · <span id="det-code">${esc(det.code)}</span>` : ""}</small>
        <h1 style="margin-top:4px;">${esc(det.title)}</h1>
        ${det.subtitle ? `<p class="muted">${esc(det.subtitle)}</p>` : ""}
        <p>${esc(det.description)}</p>
        <h2>Identity &amp; Review Status</h2>
        <div class="spec"><span>Collection code</span><strong>${esc(det.code || "not recorded")}</strong></div>
        <div class="spec"><span>Canonical knowledge</span><strong>${det.knowledge && det.knowledge.length ? det.knowledge.map((k) => esc(`${k.doc_id}${k.version !== null && k.version !== undefined ? ` v${k.version}` : ""}`)).join(", ") : "not recorded"}</strong></div>
        <div class="spec"><span>Catalogue review</span><strong>${esc(det.review_status || "unknown")}</strong></div>
        <div class="spec"><span>Professional review</span><strong>${esc(det.professional_review_status || "not recorded")}</strong></div>
        <div class="spec"><span>Usage rights</span><strong>${esc(det.usage_rights_status || "unknown")}</strong></div>
        <div class="spec"><span>Publication</span><strong>${esc(det.publication_status || "unknown")}</strong></div>
        ${det.visual_assessment ? `<h2>Visual assessment (Qwen3-VL)</h2><div class="spec"><span>Status</span><strong>${esc(det.visual_assessment.status || "unknown")}</strong></div>${det.visual_assessment.clarity ? `<div class="spec"><span>Clarity</span><strong>${esc(det.visual_assessment.clarity)}</strong></div>` : ""}${det.visual_assessment.note ? `<div class="spec"><span>Note</span><strong>${esc(det.visual_assessment.note)}</strong></div>` : ""}` : ""}
        ${det.source_meta && (det.source_meta.license || det.source_meta.source_page_url) ? `<h2>Source &amp; Attribution</h2>${det.source_meta.source_id ? `<div class="spec"><span>Source</span><strong>${esc(det.source_meta.source_id)}</strong></div>` : ""}${det.source_meta.license ? `<div class="spec"><span>License</span><strong>${esc(det.source_meta.license)}</strong></div>` : ""}${det.source_meta.artist ? `<div class="spec"><span>Author / Attribution</span><strong>${esc(det.source_meta.artist)}</strong></div>` : ""}${det.source_meta.rights_status ? `<div class="spec"><span>Rights status</span><strong>${esc(det.source_meta.rights_status)}</strong></div>` : ""}${det.source_meta.source_page_url ? `<div class="spec"><span>Source page</span><strong><a href="${esc(det.source_meta.source_page_url)}" target="_blank" rel="noopener noreferrer">Open source ↗</a></strong></div>` : ""}` : ""}
        ${Object.keys(det.specs).length ? `<h2>Complete information</h2>${Object.entries(det.specs).map(([k, v]) => `<div class="spec"><span>${esc(k)}</span><strong>${esc(v)}</strong></div>`).join("")}` : ""}
      </div>
      ${det.mode === "product" ? `
        <div class="panel">
          <h2>Available variants</h2>
          <select id="det-var"><option value="">All variants</option>${det.variants.map((v) => `<option value="${esc(v.id)}">${esc([v.color, v.size].filter(Boolean).join(" · ") || v.sku || "Variant")}</option>`).join("")}</select>
          <h2 style="margin-top:16px;">Compare retailer offers</h2>
          <div id="det-offers">${renderOffers()}</div>
        </div>` : ""}
      ${(det.suits || det.why || det.guidance || det.limitations) ? `
        <div class="panel">
          ${det.suits ? `<h2>Who it may suit</h2><p>${esc(det.suits)}</p>` : ""}
          ${det.why ? `<h2>Why it may suit</h2><p>${esc(det.why)}</p>` : ""}
          ${det.guidance ? `<h2>Practical guidance</h2><p>${esc(det.guidance)}</p>` : ""}
          ${det.limitations ? `<h2>Considerations</h2><p>${esc(det.limitations)}</p>` : ""}
        </div>` : ""}
    </div>`;

  $("det-back").addEventListener("click", () => { state.view = state.backView || "Dashboard"; render(); });
  el.querySelectorAll("[data-thumb]").forEach((t) => t.addEventListener("click", () => {
    const im = det.images[Number(t.dataset.thumb)];
    const hero = $("det-hero");
    if (hero && im) hero.src = im.full_src || im.src;
    const vl = $("det-view-label");
    const roleLabel = im ? formatViewRole(im.view_role) : "";
    if (vl && roleLabel) vl.innerHTML = `Selected view: <strong>${esc(roleLabel)}</strong>`;
  }));
  if ($("det-var")) $("det-var").addEventListener("change", (ev) => {
    const vid = ev.target.value;
    $("det-offers").innerHTML = renderOffers(vid);
    const exactImgs = vid ? det.images.filter((im) => im.variant_id === vid) : [];
    const showImgs = exactImgs.length ? exactImgs : det.images.filter((im) => !im.variant_id);
    const hero = $("det-hero");
    if (hero && showImgs.length) hero.src = showImgs[0].full_src || showImgs[0].src;
  });
}

async function renderImport(el) {
  let sources = [];
  try {
    const sr = await api("/acquisition/sources");
    sources = sr.sources || [];
  } catch { /* keep UI usable */ }
  el.innerHTML = `
    <div class="top">
      <div><h1>Bulk Import &amp; Acquisition</h1><p class="muted" style="margin:0;">Approved JSON collection packages (v1.0) and Master Workbook (.xlsx). All entries land safely as drafts.</p></div>
      <a href="/api/workbook/template"><button type="button">Download XLSX Template</button></a>
    </div>
    <section class="panel">
      <div class="step">SOURCE CAPABILITY STATUS (FAIL-CLOSED)</div>
      <table><thead><tr><th>Source</th><th>Status</th><th>Modes</th><th>Blocker / Policy</th></tr></thead>
      <tbody>${sources.map((s) => `<tr><td><strong>${esc(s.display_name)}</strong></td><td><span class="pill ${s.authorized ? "published" : "rights_check_required"}">${esc(s.status)}</span></td><td><small>${esc((s.supported_modes || []).join(", "))}</small></td><td><small>${esc(s.blocker_reason || s.image_usage_policy)}</small></td></tr>`).join("")}</tbody></table>
    </section>
    <section class="panel">
      <div class="step">JSON COLLECTION PACKAGE (V1.0)</div>
      <h2>Validate &amp; import as draft</h2>
      <div class="field"><label>Collection package JSON</label><textarea id="pkg-json" placeholder='{"schema_version":"1.0","source_id":"research_package","items":[...]}' style="min-height:110px;font-family:monospace;font-size:12px;"></textarea></div>
      <div class="row">
        <button type="button" id="pkg-dry">Dry-Run Validate</button>
        <button type="button" id="pkg-run" class="primary">Import as Drafts</button>
      </div>
      <div id="pkg-result" class="notice hidden" style="margin-top:12px;"></div>
    </section>
    <section class="panel">
      <div class="step">MASTER WORKBOOK (.XLSX)</div>
      <div class="row">
        <input type="file" id="imp-file" accept=".xlsx" style="max-width:340px;" />
        <button type="button" id="imp-dry">Dry-Run Validate</button>
        <button type="button" id="imp-run" class="primary">Confirm Import</button>
      </div>
      <div id="imp-result" class="panel hidden" style="margin-top:12px;"></div>
    </section>`;
  const runPkg = async (dry) => {
    let payload;
    try { payload = JSON.parse($("pkg-json").value || ""); } catch { toast("Invalid JSON package.", true); return; }
    try {
      const r = await api(`/acquisition/package/import?dry_run=${dry}`, { method: "POST", body: JSON.stringify(payload) });
      const box = $("pkg-result");
      box.className = `notice ${r.status === "rejected" ? "err" : "ok"}`;
      box.innerHTML = `<strong>${esc(r.status)}</strong> (${r.results?.length || 0} item(s))<pre style="font-size:11px;overflow:auto;margin:6px 0 0;">${esc(JSON.stringify(r, null, 2))}</pre>`;
      toast(dry ? "Package dry-run completed." : "Package processed as drafts.");
    } catch (err) { toast(err.message, true); }
  };
  $("pkg-dry").addEventListener("click", () => runPkg(true));
  $("pkg-run").addEventListener("click", () => runPkg(false));
  const run = async (dry) => {
    const f = $("imp-file").files[0]; if (!f) { toast("Choose an .xlsx file.", true); return; }
    const fd = new FormData(); fd.append("file", f);
    try {
      const r = await api(`/workbook/import?dry_run=${dry}`, { method: "POST", body: fd });
      const box = $("imp-result"); box.classList.remove("hidden");
      box.innerHTML = `<h3>${dry ? "Dry-Run Result" : "Import Result"}</h3><pre style="font-size:11px;overflow:auto;">${esc(JSON.stringify(r, null, 2))}</pre>`;
      toast(dry ? "Dry-run completed." : "Workbook imported as drafts.");
    } catch (err) { toast(err.message, true); }
  };
  $("imp-dry").addEventListener("click", () => run(true));
  $("imp-run").addEventListener("click", () => run(false));
}

async function renderAdvanced(el) {
  const e = state.selectedEntry;
  el.innerHTML = `
    <h1>Advanced Management</h1>
    <p class="muted" style="margin-bottom:14px;">Review lifecycle, unpublishing, archiving, revisions and audit history.</p>
    <div class="tabs">${ADV_TABS.map((t) => `<button type="button" class="tab-btn ${state.advTab === t.id ? "active" : ""}" data-tab="${t.id}">${esc(t.label)}</button>`).join("")}</div>
    <div id="adv-body"></div>`;
  el.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => { state.advTab = b.dataset.tab; renderAdvanced(el); }));
  const body = $("adv-body");
  if (state.advTab === "collection") {
    const mode = state.ccMode || "single";
    body.innerHTML = `
      <div class="panel">
        <div class="tabs" style="margin-bottom:12px;">
          <button type="button" class="tab-btn ${mode === "single" ? "active" : ""}" data-cc-mode="single">Single Product</button>
          <button type="button" class="tab-btn ${mode === "batch" ? "active" : ""}" data-cc-mode="batch">Batch Collection</button>
          <button type="button" class="tab-btn ${mode === "campaigns" ? "active" : ""}" data-cc-mode="campaigns">Campaigns</button>
          <button type="button" class="tab-btn ${mode === "autonomous" ? "active" : ""}" data-cc-mode="autonomous">Autonomous Collection</button>
        </div>
        <div id="cc-body"></div>
      </div>`;
    body.querySelectorAll("[data-cc-mode]").forEach((b) =>
      b.addEventListener("click", () => { state.ccMode = b.dataset.ccMode; renderAdvanced(el); })
    );
    const ccBody = $("cc-body");
    if (mode === "single") {
      ccBody.innerHTML = `
        <h3>Single Product Assisted Intake</h3>
        <p class="muted" style="margin-bottom:10px;">Uses server-side tracking config, sequential Qwen3-VL OCR, rights gate, and fail-closed Short Link verification. Never auto-publishes.</p>
        <div class="grid">
          <div class="field"><label>Original Amazon Product URL</label><input id="cc-url" placeholder="https://www.amazon.in/.../dp/ASIN" /></div>
          <div class="field"><label>ASIN (10-char, optional if in URL)</label><input id="cc-asin" placeholder="B0DP7PQX5Y" /></div>
        </div>
        <div class="field" style="margin:8px 0;">
          <label>Copied Product Information (title, About this item, Additional information, Style, Item details, pricing, ratings, variants)</label>
          <textarea id="cc-raw-text" rows="10" style="width:100%;font-family:monospace;font-size:12px;" placeholder="Paste copied Amazon product text here. Leave missing fields absent — do not invent data."></textarea>
        </div>
        <div class="grid">
          <div class="field"><label>Source Observation Date</label><input id="cc-observed-at" type="date" value="${new Date().toISOString().slice(0, 10)}" /></div>
          <div class="field"><label>Intended Use</label><select id="cc-intended-use"><option value="internal_review">Internal review draft</option><option value="preview_only">Isolated preview only</option></select></div>
        </div>
        <div class="field" style="margin:6px 0;"><label>Source Permission Note</label><input id="cc-perm-note" placeholder="e.g. Founder-supplied Amazon listing text for internal draft review only" /></div>
        <div class="grid">
          <div class="field"><label>Amazon Short Link (optional — SiteStripe)</label><input id="cc-short" placeholder="https://link.amazon/..." /></div>
          <div class="field"><label>Expanded Destination URL (internal only)</label><input id="cc-exp" placeholder="https://www.amazon.in/dp/ASIN?tag=..." /></div>
        </div>
        <div class="grid">
          <div class="field"><label>Permitted Screenshot / Image (optional, ≤10 MB)</label><input id="cc-shot" type="file" accept="image/png,image/jpeg,image/webp" /></div>
          <div class="field"><label>Authorized Image Rights Evidence Ref (optional)</label><input id="cc-rights" placeholder="Leave blank if MISSING_PRODUCT_IMAGE" /></div>
        </div>
        <label class="check" style="margin:8px 0;">
          <input type="checkbox" id="cc-persist" style="width:auto;" /> Confirm source permission for persistent internal draft in Products (never publishes)
        </label>
        <label class="check" style="margin:4px 0 8px;">
          <input type="checkbox" id="cc-confirm" style="width:auto;" /> Founder confirmed product &amp; variant match (attestation only)
        </label>
        <button type="button" class="primary" id="cc-run-single">Process Product</button>
        <div id="cc-single-out" style="margin-top:12px;"></div>`;
      $("cc-run-single").addEventListener("click", async () => {
        const out = $("cc-single-out");
        out.innerHTML = `<p class="muted">Processing...</p>`;
        try {
          let screenshot_b64 = null;
          const file = $("cc-shot").files?.[0];
          if (file) {
            screenshot_b64 = await new Promise((resolve, reject) => {
              const r = new FileReader();
              r.onload = () => resolve(String(r.result).split(",")[1] || "");
              r.onerror = reject;
              r.readAsDataURL(file);
            });
          }
          const rightsRef = $("cc-rights").value.trim();
          const storageOk = $("cc-persist").checked;
          const res = await api("/assisted-amazon-draft", {
            method: "POST",
            body: JSON.stringify({
              original_product_url: $("cc-url").value.trim(),
              asin: $("cc-asin").value.trim(),
              raw_product_text: $("cc-raw-text").value,
              observed_at: $("cc-observed-at").value || null,
              intended_use: $("cc-intended-use").value,
              source_permission_note: $("cc-perm-note").value.trim() || null,
              persist_draft: storageOk,
              storage_authorized: storageOk,
              affiliate_short_link: $("cc-short").value.trim() || null,
              expanded_destination_url: $("cc-exp").value.trim() || null,
              founder_confirmed: $("cc-confirm").checked,
              screenshot_b64,
              authorized_images: rightsRef ? [{ source_url: "founder_upload", rights_status: "approved_for_public", rights_evidence_ref: rightsRef }] : [],
            }),
          });
          const av = res.affiliate_verification || {};
          const d = res.draft || {};
          const qc = res.quality_and_content || {};
          const gc = qc.generated_content || {};
          const fe = res.fashion_enrichment || {};
          const dg = (fe.provenance_buckets || {}).derived_general_guidance || {};
          const blockers = qc.hard_compliance_blockers || [];
          const conflicts = res.source_conflicts || [];
          const m3 = (gc.m3_knowledge_refs || []).map((r) => r.doc_id);
          const missing = res.missing_fields || gc.missing_information || [];
          out.innerHTML = `
            <div class="offer">
              <div class="between">
                <strong>${esc(d.brand || "Unknown")} · ${esc(res.asin || "unknown")} (${esc(res.draft_action || "preview_only")})</strong>
                <span class="chip">${esc(res.image_status || "MISSING_PRODUCT_IMAGE")}</span>
              </div>
              <p style="margin-top:4px;"><strong>Classification:</strong> ${esc(d.primary_category || "—")} → ${esc(d.primary_subcategory || "—")} · <strong>Gender:</strong> ${esc(d.gender || "—")} · <strong>Product type:</strong> ${esc(d.product_type || "—")}</p>
              <p class="muted" style="margin-top:4px;">Title: ${esc(d.title || "—")} · Color: ${esc(d.color || "—")} · Material: ${esc(d.material || "Unknown")} · Fit: ${esc(d.fit || "—")} · Pattern: ${esc(d.pattern || "—")} · Collar: ${esc(d.collar_style || "—")} · Sleeve: ${esc(d.sleeve_type || "—")}</p>
              <p class="muted" style="margin-top:4px;">Price: ${esc(d.price ?? "Unknown")} · MRP: ${esc(d.mrp ?? "Unknown")} · Availability: ${esc(d.availability ?? "Unknown")} · Rating: ${esc(d.rating ?? "—")} (${esc(d.review_count ?? "—")} reviews)</p>
              <p class="muted" style="margin-top:4px;">Provenance: ${esc(res.verification_status || "founder_supplied_unverified")} · Independently verified: ${res.independently_verified_against_amazon ? "true" : "false"} · Affiliate: ${esc(av.status || "MISSING_AFFILIATE_LINK")} · buy_url: ${esc(res.customer_buy_url || "null (blocked)")}</p>
              ${res.storage_blocker ? `<p class="error-text" style="margin-top:4px;">${esc(res.storage_blocker)}</p>` : ""}
              ${conflicts.length ? `<div style="margin-top:6px;"><strong>Quality Conflicts (${conflicts.length}):</strong>${conflicts.map((c) => `<div class="error-text" style="font-size:12px;">${esc(c.code)}: ${esc(c.message)}</div>`).join("")}</div>` : ""}
              ${res.mpn_hint_note ? `<p class="muted" style="margin-top:4px;font-size:12px;">${esc(res.mpn_hint_note)}</p>` : ""}
              <p style="margin-top:6px;"><strong>Compliance Blockers (${blockers.length}):</strong> ${blockers.length ? blockers.map((b) => `<span class="chip">${esc(b)}</span>`).join(" ") : "None"}</p>
              <p class="muted" style="margin-top:4px;"><strong>Fashion Intelligence (derived, separate from source facts):</strong> Style: ${esc((dg.style_classification || []).join(", ") || "—")} · Colors: ${esc((dg.compatible_colors || []).join(", ") || "—")} · Pair with: ${esc((dg.compatible_garments || []).join(", ") || "—")} · Footwear: ${esc((dg.compatible_footwear || []).join(", ") || "—")}</p>
              <p class="muted" style="margin-top:4px;"><strong>M3 Knowledge Refs:</strong> ${esc(m3.join(", ") || "None")} · <strong>Missing:</strong> ${esc(missing.join(", ") || "None")}</p>
              <button type="button" class="small primary" id="cc-open-editor" style="margin-top:8px;">${res.catalogue_entry_id ? "Open Saved Draft in Products" : "Open in Product Studio (Draft)"}</button>
            </div>`;
          $("cc-open-editor").addEventListener("click", async () => {
            if (res.catalogue_entry_id) {
              const saved = await api(`/entries/${res.catalogue_entry_id}`);
              await openStudio("product", saved);
              return;
            }
            const ext = {
              asin: res.asin,
              original_product_url: res.original_product_url,
              prod_brand: d.brand,
              prod_color: d.color,
              prod_fit: d.fit,
              prod_pattern: d.pattern,
              prod_material: d.material,
              amazon_source_facts: d,
              source_conflicts: conflicts,
              mpn_hint_note: res.mpn_hint_note,
              image_status: res.image_status,
              affiliate_verification_status: av.status || "MISSING_AFFILIATE_LINK",
              verification_status: res.verification_status,
              independently_verified_against_amazon: false,
              fashion_enrichment: fe,
              quality_and_content: qc,
            };
            await openStudio("product", {
              content_family: "A",
              primary_category: d.primary_category || "Clothing",
              primary_subcategory: d.primary_subcategory || "T-shirts and polos",
              title: d.title || "",
              short_description: (gc.summary || d.title || ""),
              collection_code: res.collection_code || "",
              extension_payload: ext,
              media: [],
              variants: [],
              offers: [{
                retailer_slug: "amazon_in",
                product_url: res.original_product_url || "",
                affiliate_url: $("cc-short").value.trim() || "",
                expanded_destination_url: $("cc-exp").value.trim() || "",
                price: d.price || "",
                in_stock: d.availability || "Unknown",
                last_checked_at: $("cc-observed-at").value || new Date().toISOString().slice(0, 10),
                founder_confirmed: false,
                affiliate_verification_status: av.status || "MISSING_AFFILIATE_LINK",
                persisted: false,
              }],
            });
          });
        } catch (err) {
          out.innerHTML = `<p class="error-text">${esc(err.message)}</p>`;
        }
      });
    } else if (mode === "batch") {
      ccBody.innerHTML = `
        <h3>Batch Assisted Collection</h3>
        <p class="muted" style="margin-bottom:8px;">Sequential processing with per-item failure isolation and duplicate detection. Zero auto-publish.</p>
        <textarea id="cc-batch-json" rows="8" style="width:100%;font-family:monospace;" placeholder='[{"original_product_url":"https://www.amazon.in/dp/B0H8SWQBNL","asin":"B0H8SWQBNL","affiliate_short_link":"https://link.amazon/B04AKHWdS"}]'></textarea>
        <div style="margin-top:8px;"><button type="button" class="primary" id="cc-run-batch">Validate &amp; Process Batch</button></div>
        <div id="cc-batch-out" style="margin-top:12px;"></div>`;
      $("cc-run-batch").addEventListener("click", async () => {
        const out = $("cc-batch-out");
        let items;
        try { items = JSON.parse($("cc-batch-json").value || "[]"); } catch { out.innerHTML = `<p class="error-text">Invalid JSON array.</p>`; return; }
        try {
          const res = await api("/assisted-amazon-batch", { method: "POST", body: JSON.stringify({ items }) });
          const c = res.counts || {};
          out.innerHTML = `
            <p><strong>Batch Complete:</strong> ${c.prepared || 0} prepared · ${c.duplicate || 0} duplicate · ${c.failed || 0} failed (auto-publish: false)</p>
            <div style="margin-top:8px;">${(res.results || []).map((r) => `<div class="offer" style="padding:8px;">#${r.index + 1} ${esc(r.asin || "—")} — <span class="chip">${esc(r.status)}</span> ${r.error ? `<span class="error-text">${esc(r.error)}</span>` : `<span class="muted">${esc(r.result?.affiliate_verification?.status || "")}</span>`}</div>`).join("")}</div>`;
        } catch (err) {
          out.innerHTML = `<p class="error-text">${esc(err.message)}</p>`;
        }
      });
    } else if (mode === "campaigns") {
      const data = await api("/campaigns");
      const items = data.items || [];
      ccBody.innerHTML = `
        <h3>Persistent Collection Campaigns (Mode 2)</h3>
        <div class="grid" style="margin-bottom:8px;">
          <div class="field"><label>Campaign Code</label><input id="cmp-code" placeholder="CMP-OXFORD-01" /></div>
          <div class="field"><label>Category</label><input id="cmp-cat" value="Clothing" /></div>
          <div class="field"><label>Target Qty</label><input id="cmp-qty" type="number" value="5" min="1" /></div>
          <div class="field"><label>Source</label><select id="cmp-src"><option value="amazon_in_assisted">amazon_in_assisted</option><option value="amazon_in">amazon_in (PA-API / Creators API — awaiting auth)</option><option value="wikimedia_commons">wikimedia_commons (paused — isolated reference)</option><option value="admitad_india">admitad_india (awaiting auth)</option></select></div>
        </div>
        <button type="button" class="primary" id="cmp-create">Create Campaign</button>
        <div id="cmp-list" style="margin-top:12px;">
          ${items.map((c) => `
            <div class="offer" style="padding:10px;">
              <div class="between">
                <strong>${esc(c.campaign_code)} · ${esc(c.primary_category)} (${c.target_quantity})</strong>
                <span class="chip">${esc(c.status)}</span>
              </div>
              <p class="muted" style="margin-top:4px;">Source: ${esc(c.source_id)} · Mode: ${esc(c.automation_mode)} · Jobs: ${esc(JSON.stringify(c.job_counts || {}))}</p>
              <div style="margin-top:6px;display:flex;gap:6px;">
                <button type="button" class="small primary" data-cmp-run="${c.id}">Run Next Job</button>
                <button type="button" class="small" data-cmp-act="pause:${c.id}">Pause</button>
                <button type="button" class="small" data-cmp-act="resume:${c.id}">Resume</button>
              </div>
            </div>`).join("") || `<p class="muted">No campaigns yet.</p>`}
        </div>`;
      ccBody.querySelectorAll("[data-cmp-run]").forEach((btn) =>
        btn.addEventListener("click", async () => {
          try {
            const r = await api(`/campaigns/${btn.dataset.cmpRun}/run-next`, { method: "POST" });
            toast(r.executed ? `Job processed: ${r.result?.status || "done"}` : "No claimable jobs.");
            renderAdvanced(el);
          } catch (err) { toast(err.message, true); }
        })
      );
      $("cmp-create").addEventListener("click", async () => {
        try {
          await api("/campaigns", {
            method: "POST",
            body: JSON.stringify({
              campaign_code: $("cmp-code").value.trim(),
              primary_category: $("cmp-cat").value.trim(),
              target_quantity: Number($("cmp-qty").value || 1),
              source_id: $("cmp-src").value,
            }),
          });
          toast("Campaign created.");
          renderAdvanced(el);
        } catch (err) { toast(err.message, true); }
      });
      ccBody.querySelectorAll("[data-cmp-act]").forEach((btn) =>
        btn.addEventListener("click", async () => {
          const [act, id] = btn.dataset.cmpAct.split(":");
          try { await api(`/campaigns/${id}/${act}`, { method: "POST" }); toast(`Campaign ${act}d.`); renderAdvanced(el); }
          catch (err) { toast(err.message, true); }
        })
      );
    } else {
      ccBody.innerHTML = `
        <h3>Autonomous Collection (Future Placement)</h3>
        <div class="offer"><div class="between"><strong>Unattended Amazon Discovery</strong><span class="chip">DISABLED</span></div><p class="muted">Prohibited without Creators API or authorized feed.</p></div>
        <div class="offer"><div class="between"><strong>Unattended SiteStripe Automation</strong><span class="chip">DISABLED</span></div><p class="muted">Not permitted under Amazon Associates Operating Agreement.</p></div>
        <div class="offer"><div class="between"><strong>Amazon Creators API</strong><span class="chip">PENDING (10 sales / 30d)</span></div><p class="muted">Long-term compliant programmatic discovery &amp; link path.</p></div>
        <div class="offer"><div class="between"><strong>Mobile App Channel Approval</strong><span class="chip">NOT APPROVED</span></div><p class="muted">Customer publication remains blocked until documented.</p></div>`;
    }
    return;
  }
  if (state.advTab === "matches") {
    const data = await api("/match-candidates");
    const counts = data.counts || {};
    const items = data.items || [];
    body.innerHTML = `
      <div class="three" style="margin:0 0 14px;">
        <div class="panel" style="margin:0;"><small>Pending review</small><div class="stat">${counts.pending_review || 0}</div></div>
        <div class="panel" style="margin:0;"><small>Approved</small><div class="stat">${(counts.approved_exact || 0) + (counts.approved_similar || 0)}</div></div>
        <div class="panel" style="margin:0;"><small>Rejected</small><div class="stat">${counts.rejected || 0}</div></div>
      </div>
      <div id="mr-list">
        ${items.length ? items.map((c) => {
          const cand = c.normalized_fields?.candidate || {};
          const targ = c.canonical_product || {};
          const blocked = Boolean(c.has_hard_conflicts);
          return `
            <div class="panel">
              <div class="between" style="margin-bottom:10px;">
                <strong>${esc(c.source_name)}:${esc(c.source_product_id)}</strong>
                <div class="row">
                  <span class="pill">${esc(c.match_status)} · ${(Number(c.similarity_score || 0) * 100).toFixed(0)}%</span>
                  <span class="pill ${c.review_status === "approved_exact" || c.review_status === "approved_similar" ? "published" : c.review_status === "rejected" ? "rights_check_required" : "pending_review"}">${esc(c.review_status)}</span>
                </div>
              </div>
              <div class="grid">
                <div class="offer" style="margin:0;"><small>Incoming</small><div><strong>${esc(cand.original_title || c.source_product_id)}</strong></div><small>${esc(cand.original_brand || "Unknown brand")} · ${esc(cand.color || "—")} · ${esc(cand.size || "—")}</small></div>
                <div class="offer" style="margin:0;"><small>Existing canonical</small><div><strong>${esc(targ.title || c.candidate_product_id)}</strong></div><small>${esc(targ.brand || "Unknown brand")} · ${esc(targ.category || "—")}</small></div>
              </div>
              ${blocked ? `<div class="notice err" style="margin-top:10px;"><strong>Hard conflict:</strong> ${esc(c.conflict_reasons.join(", "))} — Exact approval blocked until evidence is corrected.</div>` : ""}
              ${c.review_status === "pending_review" ? `
                <div class="field" style="margin-top:10px;"><label>Review notes</label><input data-mrnotes="${esc(c.id)}" placeholder="Optional governance notes" /></div>
                <div class="row">
                  <button type="button" class="ok" data-mrdec="approved_exact:${esc(c.id)}" ${blocked ? "disabled" : ""}>Approve Exact</button>
                  <button type="button" data-mrdec="approved_similar:${esc(c.id)}">Keep Separate / Similar</button>
                  <button type="button" class="danger" data-mrdec="rejected:${esc(c.id)}">Reject Match</button>
                </div>` : `<p class="muted" style="margin:8px 0 0;">Reviewed by <strong>${esc(c.reviewer_id || "—")}</strong> at ${esc((c.reviewed_at || "").slice(0, 16).replace("T", " "))}</p>`}
            </div>`;
        }).join("") : `<div class="panel"><p class="muted" style="margin:0;">No match candidates pending review.</p></div>`}
      </div>`;
    body.querySelectorAll("[data-mrdec]").forEach((btn) =>
      btn.addEventListener("click", async () => {
        const [decision, id] = btn.dataset.mrdec.split(":");
        const notesEl = body.querySelector(`[data-mrnotes="${id}"]`);
        try {
          await api(`/match-candidates/${id}/review`, { method: "POST", body: JSON.stringify({ decision, notes: notesEl?.value || "" }) });
          toast(`Decision recorded: ${decision}`);
          renderAdvanced(el);
        } catch (err) { toast(err.message, true); }
      })
    );
    return;
  }
  if (state.advTab === "revisions") {
    const audit = await api("/audit-events?limit=30");
    const revs = e ? await api(`/entries/${e.id}/revisions`) : { items: [] };
    body.innerHTML = `
      <div class="panel"><h2>Revision history ${e ? `— ${esc(e.collection_code)}` : ""}</h2><table><thead><tr><th>Ver</th><th>Action</th><th>Actor</th><th>Summary</th><th>At</th></tr></thead><tbody>${revs.items.map((r) => `<tr><td>v${r.version}</td><td>${esc(r.action)}</td><td>${esc(r.actor_id)}</td><td>${esc(r.diff_summary)}</td><td class="muted">${esc((r.created_at || "").slice(0, 16).replace("T", " "))}</td></tr>`).join("") || `<tr><td colspan="5" class="muted">Select an entry first.</td></tr>`}</tbody></table></div>
      <div class="panel"><h2>Recent audit events</h2><table><thead><tr><th>Actor</th><th>Action</th><th>Target</th><th>At</th></tr></thead><tbody>${audit.items.map((a) => `<tr><td>${esc(a.actor_id)}</td><td>${esc(a.action)}</td><td><code>${esc(a.target_id.slice(0, 8))}…</code></td><td class="muted">${esc((a.created_at || "").slice(0, 16).replace("T", " "))}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">No events yet.</td></tr>`}</tbody></table></div>`;
    return;
  }
  if (!e) {
    body.innerHTML = `<div class="panel"><p class="muted" style="margin:0;">Select an entry from any content library first to manage review, unpublish or archive actions.</p></div>`;
    return;
  }
  body.innerHTML = `
    <div class="panel">
      <div class="between" style="margin-bottom:12px;">
        <strong>${esc(e.collection_code)} — ${esc(e.title)}</strong>
        <span class="pill ${statusClass(e)}">${esc(statusLabel(e))}</span>
      </div>
      <div class="row">
        <button type="button" class="ok" id="rv-app">Approve</button>
        <button type="button" id="rv-rights">Flag Rights Check</button>
        <button type="button" class="danger" id="rv-rej">Reject</button>
        <button type="button" class="primary" id="rv-pub">Publish</button>
        <button type="button" id="rv-unpub">Unpublish</button>
        <button type="button" class="danger" id="rv-arch">Archive</button>
      </div>
    </div>`;
  const act = async (path, payload, msg) => {
    if (msg && !confirm(msg)) return;
    try { state.selectedEntry = await api(`/entries/${e.id}${path}`, { method: "POST", body: JSON.stringify(payload || {}) }); toast(`Action succeeded.`); renderAdvanced(el); }
    catch (err) { toast(err.message, true); }
  };
  $("rv-app").addEventListener("click", () => act("/review", { decision: "approved", notes: "Approved" }));
  $("rv-rights").addEventListener("click", () => act("/review", { decision: "rights_check_required", notes: "Rights review requested" }));
  $("rv-rej").addEventListener("click", () => act("/review", { decision: "rejected", notes: "Rejected" }));
  $("rv-pub").addEventListener("click", () => act("/publish"));
  $("rv-unpub").addEventListener("click", () => act("/unpublish", { reason: "Manual unpublish" }, "Unpublish this entry?"));
  $("rv-arch").addEventListener("click", () => act("/archive", { reason: "Archived" }, "Archive this entry?"));
}

async function render() {
  renderNav();
  const el = $("content-area");
  try {
    if (state.view === "Dashboard") await renderDashboard(el);
    else if (state.view === "Editor") renderEditor(el);
    else if (state.view === "Detail") renderDetail(el);
    else if (state.view === "Bulk Import") await renderImport(el);
    else if (state.view === "Advanced Management") await renderAdvanced(el);
    else await renderLibrary(el, state.view);
  } catch (err) {
    el.innerHTML = `<div class="panel"><p class="error-text">${esc(err.message)}</p></div>`;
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
  await fetch("/auth/logout", { method: "POST", headers: state.csrfToken ? { "X-CSRF-Token": state.csrfToken } : {} });
  state.csrfToken = null;
  showLogin();
});

(async () => {
  const res = await fetch("/auth/me");
  if (!res.ok) return showLogin();
  const me = await res.json();
  showApp(me.actor, me.csrfToken);
  state.schema = await api("/meta/schema");
  await render();
})();
