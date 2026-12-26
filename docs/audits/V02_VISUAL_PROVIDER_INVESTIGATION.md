# V02 — Visual Provider Investigation

**Date checked:** 2026-12-26 (Asia/Calcutta)  
**Scope:** Official documentation and terms only. No provider API calls, keys, downloads, installs, or source/config/database changes.  
**Status labels:** **Confirmed** = stated by official source; **Inferred** = engineering/product assessment from confirmed facts; **Unknown** = not stated or not verifiable from the reviewed official sources; **Requires provider confirmation** = should be answered directly by provider before launch.

## 1. Executive summary

- **Confirmed:** Pexels offers image search, a stable numeric photo ID, page pagination, and free default quota of 200 requests/hour and 20,000/month. Its currently published help page says new API key issuance is paused. Pexels asks API users to prominently link Pexels and credit photographers when possible. [Pexels API docs](https://www.pexels.com/api/documentation/), [key issuance status](https://help.pexels.com/hc/en-us/articles/900004904026-How-do-I-get-an-API-key)
- **Confirmed:** Unsplash offers search with stable photo IDs and page pagination; demo quota is 50 requests/hour and production quota is 1,000/hour after approval. API display requires hotlinked API image URLs and attribution to Unsplash and photographer. Production approval is required to leave demo mode. [Unsplash API docs](https://unsplash.com/documentation), [API guidelines](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines)
- **Confirmed:** Openverse searches openly licensed media, includes work IDs, license, creator, source, dimensions and URLs, and supports page/page_size. Anonymous and registered use is rate limited; scraping is expressly disallowed. Each result points to an external work and carries a license that must be evaluated per item. [Openverse API](https://api.openverse.org/v1/), [Openverse terms](https://api.openverse.org/v1/terms/)
- **Inferred:** None is evidence-backed as a production primary provider today. Pexels is blocked at account preparation by the published key issuance pause and may require provider review for a visual discovery experience. Unsplash has strong visual API mechanics but strict hotlink/display conditions and a human production gate. Openverse is the best candidate for further evaluation because it exposes license metadata and a broad federated catalog, but fashion relevance, data quality and operational reliability have not been measured.
- **Recommendation:** **Primary: INVESTIGATE FURTHER — Openverse. Fallback: INVESTIGATE FURTHER — Pexels, subject to key issuance resuming and written/use-case eligibility confirmation.** Unsplash: **DEFER** until its production team confirms the app model and required display/storage behavior. Do not ship a provider selection based on this desk review alone.
- **Unknown:** Actual search-result quality for the eight Fansivibe categories, Indian-market share, provider-specific India access restrictions, and end-to-end rights for a persistent curated inspiration catalog. No API calls or visual sampling were performed by design.

## 2. Provider-by-provider analysis

### Pexels

**Content and API — Confirmed from official documentation**

- Search endpoint: `GET https://api.pexels.com/v1/search`; Authorization header carries an API key. Search supports a text query and documented filters including orientation, size, color and locale. Response photo objects have a numeric `id`, photographer fields, source page URL, and image-size URLs. [API docs](https://www.pexels.com/api/documentation/)
- Pagination is page/per_page, maximum 80 results per request; response includes `next_page`/`prev_page` when available. This can map to `SourceBatch.continuation` by encoding the next page or URL opaquely. There is no cursor documented. [API docs](https://www.pexels.com/api/documentation/)
- Default quota: 200 requests/hour and 20,000/month. Successful responses expose `X-Ratelimit-Limit`, `X-Ratelimit-Remaining`, and `X-Ratelimit-Reset`; `429` indicates quota exceeded. Documented status cases include 401, 403, 429 and 5xx. [API docs](https://www.pexels.com/api/documentation/), [status codes](https://help.pexels.com/hc/en-us/articles/900006376303-What-does-this-HTTP-response-code-mean)
- Provider says new API key issuance is currently paused (published help page). Increased/unlimited quota is free but needs review; its help page says rate increase requests are currently paused too. [API key help](https://help.pexels.com/hc/en-us/articles/900004904026-How-do-I-get-an-API-key), [quota increase help](https://help.pexels.com/hc/en-us/articles/900005852323-How-do-I-get-unlimited-requests)
- Search records provide numeric stable photo IDs, photographer, URL and several image renditions. Resolution ceilings and guarantees for each URL: **Unknown** from reviewed docs. API response reuse can return a 24-hour cached result; a cached response still counts against quota. [Pexels cached results](https://help.pexels.com/hc/en-us/articles/900005538826-Why-do-I-get-the-same-content-from-multiple-requests)

**Rights and use — Confirmed / Unknown**

- Pexels grants broad royalty-free commercial and noncommercial use subject to prohibited uses. API use requires a prominent Pexels link; photographer credit is requested “when possible.” API users may not copy Pexels’ core functionality, including turning the service into a stock-media platform. [Pexels API docs](https://www.pexels.com/api/documentation/), [Terms](https://www.pexels.com/terms-of-service/)
- Pexels content may not be sold/distributed standalone; bulk, large-scale or systematic copying and compiling content to replicate a similar/competing service are prohibited absent explicit permission. A curated visual inspiration feature could be within an existing product, but whether Fansivibe’s proposed catalog crosses these limits is **Requires provider confirmation**. [Terms](https://www.pexels.com/terms-of-service/)
- API docs do not require hotlinking. Whether persistent R2/local caching, derivative thumbnail generation, and specific retention periods are permitted for this use case is **Unknown / Requires provider confirmation**; broad content license language should not be treated as approval for bulk collection.
- Pexels terms prohibit unauthorized automated data extraction, including ML purposes; bulk/systematic copying requires explicit permission. Using displayed images for deterministic metadata classification is **Requires provider confirmation**. Training/evaluation dataset use is not allowed without explicit permission. [Terms](https://www.pexels.com/terms-of-service/)
- Pexels terms warn that visible trademarks/brands cannot be used commercially in relation to goods/services; they disclaim rights warranties and users remain responsible for third-party rights. Model/publicity releases for each image are **Unknown**. [Terms](https://www.pexels.com/terms-of-service/)
- Removal/withdrawal procedure and an API-user obligation to purge cached records after source removal: **Unknown** in reviewed docs; request written policy.

**Fansivibe fit — Inferred**

- Broad stock photography is likely useful for hair, beard/grooming, outfits, full looks, clothing, footwear and accessories, but quality by category and Indian-market relevance are unverified without sampling. Search response locale options do not establish India-specific inventory.
- Likely a reasonable `fetch_batch` match: page/per_page, bounded result sets, stable photo IDs, and structured metadata. Adapter can preserve provider payload and source ID, while respecting daily/monthly rate budget.
- **Decision: INVESTIGATE FURTHER.** Key issuance pause currently blocks new-account preparation. Confirm access status, catalog-display eligibility, storage/cache policy and actual category yield before selection.

### Unsplash

**Content and API — Confirmed from official documentation**

- Search endpoint `GET https://api.unsplash.com/search/photos`; bearer/access key through `Authorization`. Photos have stable IDs, photographer identity/profile links, `urls`, dimensions and download-location fields. [API docs](https://unsplash.com/documentation)
- Page-based pagination; API provides page links and `X-Per-Page`/`X-Total`. No cursor is documented. This maps to an opaque page continuation. [API docs](https://unsplash.com/documentation)
- Demo mode: 50 API requests/hour. Production: 1,000/hour after approval. Rate headers report current limit and remaining calls. Quotas beyond these published values and any technology fee for a business are **Unknown**; API terms reserve possible fees for certain businesses and say Unsplash will contact them. [API docs](https://unsplash.com/documentation), [API terms](https://unsplash.com/api-terms)
- API search returns dynamic image URLs that support URL query transformations; transformations must retain the required `ixid` parameter. Resolution availability is therefore flexible, but maximum guaranteed source resolution is **Unknown**. [API docs](https://unsplash.com/documentation)
- Error response contract and stable ID are documented in API schemas; exact production behavior for all failures should be handled via HTTP status and provider guidance. **Confirmed:** 401/403/404/429/5xx are relevant documented HTTP failures. **Unknown:** any contractual retry-after guarantee.

**Rights and use — Confirmed / Requires provider confirmation**

- API images are provided under Unsplash License and Terms, which allow commercial use subject to restrictions. API display specifically requires Unsplash attribution, photographer attribution and photographer-profile link. [API terms](https://unsplash.com/api-terms)
- **Required display rule:** use/hotlink the image URLs returned from the API for all image display; API guidelines apply this to all image use. If an app action is similar to a download, call the returned `download_location`. The API is described as for non-automated, high-quality, authentic experiences. [API guidelines](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines)
- R2/local asset hosting instead of the required API URLs is incompatible with the documented API guideline for displaying API images. Whether an additional internal analytical copy is permitted is **Requires provider confirmation**. URL resizing is supported through Unsplash’s image URL parameters; external image processing/storage is not established by that fact.
- API terms explicitly direct ML/AI uses to Unsplash Data; ordinary classification versus training is not clearly resolved in the reviewed API docs. Classification use is **Requires provider confirmation**. Training must use the separately described data offering/permission path. [API terms](https://unsplash.com/api-terms), [Unsplash Data](https://unsplash.com/data)
- Image rights may not include model/property/trademark permission for the app’s context. Unsplash terms tell users they may need permission from a depicted individual or brand owner. Removal behavior, API record invalidation and cache lifetime: **Unknown**. [Terms](https://unsplash.com/terms)

**Fansivibe fit — Inferred**

- Likely broad lifestyle/fashion coverage, but category quality and India relevance are **Unknown** absent sampling. Search itself can map to a page-based batch adapter.
- Product fit depends on displaying source-hosted URLs and fitting mandatory per-image attribution into the UI. If V01’s proposed visual store requires R2/local copies, Unsplash is not suitable for that display path.
- **Decision: DEFER.** Production approval and explicit acceptance of hotlinking, attribution and non-automated experience requirements are needed first.

### Openverse

**Content and API — Confirmed from official documentation**

- Image search endpoint: `GET https://api.openverse.org/v1/images/` (OpenAPI operation `images_search`). It searches a federated catalog of openly licensed media, with query and filters such as license, license_type, source, creator, tags, mature and dimensions/format. [Openverse API](https://api.openverse.org/v1/)
- Public anonymous requests are supported; registered requests use a client ID/secret flow to obtain a bearer token. It has page/page_size pagination, a bounded `page_count`, and limits on total searchable depth. No cursor is documented. [Openverse API](https://api.openverse.org/v1/)
- API returns a UUID record ID, title, landing URL, media URL, creator/creator URL, license/version/license URL, source/provider, tags, attribution, dimensions, thumbnail and detail URLs. Metadata can be incomplete or stale because Openverse indexes external sources; a non-dead result can still fail at its source. **Inferred from federated index; exact freshness guarantees Unknown.** [Openverse API](https://api.openverse.org/v1/)
- Current exact rate-limit numbers are **Unknown** in the live API reference because it exposes dynamic rate-limit models/headers without fixed values. Official project discussion (Jan 2025) reported anonymous 20/min and 200/day, authenticated 100/min and 10,000/day, enhanced 200/min and 20,000/day, while stating limits may change. Treat those figures as historical guidance, not a guaranteed current quota. [Openverse throttling docs](https://wordpress.github.io/openverse-api/reference/api/authentication_and_throttling.html), [official project response](https://github.com/WordPress/openverse/issues/5315)
- Documented response errors include 400, 401, 404, 429 and 500 for endpoints. The batch interface can encode page and page_size in continuation; keep each call bounded. Search depth is capped (documented top ~10,000 relevant results) and scraping is prohibited. [Openverse API](https://api.openverse.org/v1/), [terms](https://api.openverse.org/v1/terms/)

**Rights and use — Confirmed / Unknown**

- Openverse is a search/index service, not the host or licensor of all images. Each result’s license and source landing page must be inspected; a broad “Openverse license” does not exist. CC0/public-domain, CC BY, CC BY-SA and other licenses have distinct conditions; commercial use must filter/validate eligible licenses and comply with attribution/share-alike terms as applicable. [Openverse handbook](https://make.wordpress.org/openverse/handbook/openverse-and-photo-directory/), [API result fields](https://api.openverse.org/v1/)
- API terms prohibit scraping. The reviewed terms/API docs do not establish blanket permission to bulk-cache original files in R2, generate/store derivatives, or retain content indefinitely. Those permissions derive from each work’s license and source rules; **Requires provider confirmation** whether API metadata/thumbnail caching and production-scale requests fit Openverse’s service terms.
- Thumbnails are exposed through Openverse API endpoint, but thumbnail endpoint availability does not itself grant rights beyond the underlying work’s license. Direct URL hotlinking is **not stated as a universal requirement** in reviewed docs. Exact image resizing permission is license-specific and **Unknown** per item.
- Automated retrieval through the documented API is supported; scraping / exhaustive harvesting is prohibited. Metadata classification is generally distinct from training, but use of API records/images for ML classification at scale is **Requires provider confirmation**. Training/embedding permission depends on item license and applicable terms; no provider-wide blanket permission verified.
- Openverse warns users they are responsible for checking rights and that search results may have inaccurate license/metadata. Model, publicity, property and trademark releases are generally not supplied as a guaranteed field and are **Unknown** per work. Removal/notice mechanisms: source-specific; no universal API purge SLA verified.

**Fansivibe fit — Inferred**

- Best metadata structure for rights-aware ingestion, but uneven source coverage and inconsistent metadata likely increase selection/review work. Indian-market relevance is **Unknown**. Each result’s creator/source/license fields are useful for provenance and attribution.
- Likely a good `fetch_batch` technical match using page/page_size and UUID IDs. Avoid deep pagination/bulk collection. Handle broken source links and item-level license checks.
- **Decision: INVESTIGATE FURTHER.** Candidate primary only after a small, policy-compliant manual sampling plan (not executed in this V02), rights workflow definition and provider confirmation on production/API caching behavior.

## 3. Official documentation links

### Pexels

- [API documentation](https://www.pexels.com/api/documentation/)
- [Terms of Service](https://www.pexels.com/terms-of-service/)
- [API key status](https://help.pexels.com/hc/en-us/articles/900004904026-How-do-I-get-an-API-key)
- [Default limits and unlimited request process](https://help.pexels.com/hc/en-us/articles/900005852323-How-do-I-get-unlimited-requests)
- [API response codes](https://help.pexels.com/hc/en-us/articles/900006376303-What-does-this-HTTP-response-code-mean)
- [Cached results behavior](https://help.pexels.com/hc/en-us/articles/900005538826-Why-do-I-get-the-same-content-from-multiple-requests)

### Unsplash

- [API documentation](https://unsplash.com/documentation)
- [API Guidelines](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines)
- [API Terms](https://unsplash.com/api-terms)
- [Terms and image license summary](https://unsplash.com/terms)
- [Unsplash Data offering](https://unsplash.com/data)

### Openverse

- [Live API reference and OpenAPI schema](https://api.openverse.org/v1/)
- [API Terms of Service](https://api.openverse.org/v1/terms/)
- [Authentication and throttling reference](https://wordpress.github.io/openverse-api/reference/api/authentication_and_throttling.html)
- [Search algorithm documentation](https://docs.openverse.org/api/reference/search_algorithm.html)
- [Openverse handbook: relationship to images and Photo Directory](https://make.wordpress.org/openverse/handbook/openverse-and-photo-directory/)
- [Official project statement on rate limits (Jan 2025; values may change)](https://github.com/WordPress/openverse/issues/5315)

## 4. Rights comparison

| Topic | Pexels | Unsplash | Openverse |
|---|---|---|---|
| Commercial app display | **Confirmed:** broad commercial license subject to restrictions; API requires prominent Pexels link. | **Confirmed:** commercial image license, API display has attribution and hotlink rules. | **Confirmed:** depends on each item’s license; no provider-wide grant. |
| Attribution | **Confirmed:** prominent Pexels link required; photographer credit requested when possible. | **Confirmed:** Unsplash + photographer + profile link required for every displayed API image. | **Confirmed:** item/license-specific; preserve attribution and license terms where required. |
| Hotlink | **Unknown:** no universal API hotlink rule found. | **Confirmed:** API image URLs must be used directly for display. | **Unknown:** no universal rule found in reviewed docs. |
| R2/local original storage | **Requires provider confirmation:** terms prohibit bulk/systematic copying absent permission; API-specific storage policy not explicit. | **Not supported for display under API hotlink guideline;** separate internal copy **Requires confirmation**. | **Unknown per work/license;** API terms do not grant blanket storage rights. |
| Thumbnails/resizing | **Unknown** API-specific derivative/storage policy. | **Confirmed:** URL transformations supported while preserving `ixid`; external copy not established. | API thumbnail endpoint confirmed; underlying license still controls use. |
| Caching | Provider response cache is 24 hours; our asset cache policy **Unknown**. | **Unknown** permitted cache duration; API terms require hotlinked URLs. | **Unknown** blanket cache policy; terms prohibit scraping. |
| Automated API use | API expressly documented; no competing stock platform or unauthorized bulk harvesting. | **Confirmed:** API allowed, but experience must be non-automated/high-quality/authentic; interpretation for Fansivibe **Requires confirmation**. | **Confirmed:** API automation supported, scraping prohibited. |
| AI classification | **Requires confirmation** for classification; unauthorized ML/data extraction prohibited. | **Requires confirmation** for classification; AI data route is separate. | **Requires confirmation** for scale; work-specific license applies. |
| Training/embeddings | No dataset/model use without explicit permission. | Use Data offering/permission path; ordinary API image use terms do not grant this. | Work-specific terms; no blanket permission verified. |
| Removal and releases | No universal purge SLA or model release guarantee verified. | No cache purge SLA or universal model/property release guarantee verified. | Per-source removal and release status; no universal guarantee. |

## 5. Technical compatibility

**Repository contract — Confirmed from local source:** `backend/app/domain/ports/source_adapter.py` defines `fetch_batch(*, continuation: Optional[str] = None, limit: int = 50) -> SourceBatch`. Each batch has a source ID, bounded raw records, and opaque continuation; records can carry a provider stable ID and original payload. Provider transport/auth/errors stay in the adapter.

| Provider | Auth | Search and paging | Stable ID / metadata | `fetch_batch` fit |
|---|---|---|---|---|
| Pexels | API key in Authorization header | `GET /v1/search`; page/per_page, max 80 | Numeric photo ID, attribution and image URLs | **Inferred: high.** Encode page or next URL in continuation; cap `per_page` at `limit`; translate 401/429/5xx to typed source errors. |
| Unsplash | Access key in Authorization; secret must remain confidential | `GET /search/photos`; page and response links | Photo ID, creator/profile, dimensions, URLs | **Inferred: high.** Encode next page; preserve `download_location` event handling and display URL constraints. |
| Openverse | Anonymous or bearer token from client credentials | `GET /v1/images/`; page/page_size with access-level limits | UUID ID, license, creator, source, tags, dimensions, links | **Inferred: high.** Encode page/page_size; enforce `page_count` and bounded depth. |

All three expose page pagination, so lack of cursor is not a blocker: contract continuation is opaque, not cursor-specific. No API has been called to verify live behavior. Error mapping/retry details need provider-specific implementation later; 429 should become `SourceRateLimitError`, auth errors `SourceAuthError`, transport/5xx transient and invalid payload `SourcePayloadError` per local contract.

## 6. Cost and quota comparison

| Provider | Published free use | Approval / paid plan | India | Cost risk |
|---|---|---|---|---|
| Pexels | **Confirmed:** free; 200/hour, 20,000/month default. | Unlimited is free if approved, but new key issuance and rate-increase requests currently reported paused. No paid plan found. | **Unknown:** no India-specific restriction/pricing statement found. | **Medium:** quota is limited; every cached API response still counts; access currently paused. |
| Unsplash | **Confirmed:** demo 50/hour; production 1,000/hour after approval. | Production approval required. API terms reserve possible technology fee for certain/heavy business use, negotiated if applicable. | **Unknown:** no India-specific availability statement found. | **Medium/high:** app approval and possible negotiated fee; rate can be revoked for excess. |
| Openverse | Public anonymous access; authenticated limits higher. | Registration/access token free in docs; enhanced limits by request. Exact live fixed quotas **Unknown**. | **Unknown:** no India-specific restriction/pricing statement found. | **Medium:** dynamic quotas and limited search depth; external source assets can break. |

## 7. Category coverage comparison

**Legend:** “Potentially broad” is an **Inference** from general image search/catalog scope, not measured search results. All quality and India-specific judgments remain unverified.

| Category | Pexels | Unsplash | Openverse |
|---|---|---|---|
| Hair / men’s hairstyles | Potentially broad; quality and style diversity **Unknown** | Potentially broad; quality and style diversity **Unknown** | Searchable but likely uneven metadata; quality **Unknown** |
| Beard / grooming | Potentially broad; specialist density **Unknown** | Potentially broad; specialist density **Unknown** | Searchable; specialist density **Unknown** |
| Outfits / clothing | Potentially broad, likely strongest stock use case; actual yield **Unknown** | Potentially broad; actual yield **Unknown** | Broad federated pool; license/metadata filtering may reduce useful yield |
| Full looks | Potentially broad lifestyle/fashion; Indian styles **Unknown** | Potentially broad lifestyle/fashion; Indian styles **Unknown** | Possible, but source consistency **Unknown** |
| Footwear / accessories | Potentially searchable; category quality **Unknown** | Potentially searchable; category quality **Unknown** | Searchable; item/source rights vary |
| Indian-market relevance | **Unknown** | **Unknown** | **Unknown** |
| Resolution | Several size URLs documented; guaranteed max **Unknown** | Transformable CDN URLs; guaranteed max **Unknown** | Width/height fields when indexed; original resolution varies by source |
| Metadata | Photo ID, photographer, URL, dimensions/size URLs | Photo ID, photographer, profile, dimensions, dynamic URLs | Richest rights/provenance fields, but incomplete/stale values possible |

**Inferred:** Specialist creator content is likely still needed for culturally specific Indian men’s cuts, beard patterns, regional attire, fit details and current styling. This cannot be proven from API documentation alone.

## Provider decision matrix

| Provider | Content quality | Category coverage | Rights | API quality | Storage rules | Cost | India relevance | Integration effort | Decision |
|---|---|---|---|---|---|---|---|---|---|
| Pexels | **Unknown** until sampled | Broad potential; exact yields **Unknown** | Broad commercial grant with restrictions and attribution link | Good documented search, IDs, pagination, quotas | API-specific cache/local copy **Unknown**; bulk restrictions | Free default; key issuance currently paused | **Unknown** | Low/medium (page adapter); medium legal gate | **INVESTIGATE FURTHER** |
| Unsplash | **Unknown** until sampled | Broad potential; exact yields **Unknown** | Commercial image use, strict API attribution/hotlink rules | Good documented search/paging; production approval | Display must hotlink API URLs; internal copy **Unknown** | Free demo/production quota; possible business fee | **Unknown** | Medium (approval, attribution, download events) | **DEFER** |
| Openverse | **Unknown** until sampled; variable source quality inferred | Potentially broad; rights filter may narrow results | Per-work license review required | Rich metadata, page pagination, dynamic quotas | Per-work rights; no blanket cache permission verified | No paid plan published; exact quotas dynamic | **Unknown** | Medium/high (license validation and source failures) | **INVESTIGATE FURTHER** |

## 8. Risk and blocker list

1. **Confirmed — Pexels access blocker:** new API key issuance currently paused according to its official help page.
2. **Requires provider confirmation — Pexels product eligibility:** Fansivibe’s inspiration feed/catalog must be checked against restrictions on copying core functionality and bulk/systematic compilation.
3. **Confirmed — Unsplash display dependency:** API image display must hotlink Unsplash-returned URLs and show provider/photographer/profile attribution. This can conflict with an R2/local-copy architecture.
4. **Requires provider confirmation — Unsplash automated workflow:** whether scheduled/provider-driven content ingestion or algorithmic ranking meets its “non-automated” API experience guideline.
5. **Confirmed — Openverse rights fragmentation:** each item has separate license/source conditions; provider does not host or warrant all underlying images.
6. **Unknown — India relevance:** none of the reviewed official API docs publishes category-level India inventory or guarantees.
7. **Unknown — commercial fashion releases:** no provider guarantees model/property/trademark releases for every result. Particularly relevant where an image is tied to a product recommendation or brand.
8. **Unknown — persistent storage/removal:** no fully verified end-to-end cache lifetime and takedown process for the proposed catalog across all providers.
9. **Inferred — category gaps:** hair/beard and India-specific full looks may need specialist creator content even if a stock provider is selected.
10. **Unknown — actual throughput:** quota fit depends on batch size, refresh frequency, dedupe and planned active inventory; no assumptions should be turned into an account plan before V03.

## 9. Primary provider recommendation

**Openverse — INVESTIGATE FURTHER (candidate, not final).** **Inferred:** It is the strongest rights-aware investigation candidate because search results expose license and provenance metadata and the API supports bounded page batches. Official docs do not prove enough useful fashion inventory, India relevance, caching rights, or production quota. Require a rights-aware per-item acceptance policy and provider confirmation before using it as primary.

## 10. Fallback provider recommendation

**Pexels — INVESTIGATE FURTHER (conditional fallback).** **Inferred:** Its API is technically simple and its broad commercial license may fit inspiration imagery with attribution. However, key issuance is currently paused, default request limits are finite, and catalog-like use needs eligibility confirmation. Keep it as a fallback candidate only if provider access resumes and written answers clear these gates.

**Unsplash — DEFER.** A later fallback is possible only if Fansivibe can comply with per-image attribution, source hotlinking, download event reporting, production approval and the app-experience guideline.

## 11. Exact information still requiring provider confirmation

### Pexels

- Is new API key issuance still paused, and can a new India-based company/app obtain a key now?
- Is a personalized men’s grooming/style inspiration feed inside a wardrobe app an eligible API use, or does curated retention/search functionality risk replicating core Pexels functionality?
- May Fansivibe store returned image assets or generated thumbnails on private/public R2 or local storage? What retention, refresh and deletion rules apply?
- Is automated visual classification for search ranking/moderation allowed if images are not used to train or evaluate a model?
- Does photographer “when possible” credit become required in this specific app, in addition to prominent Pexels linking?
- Are quotas and any approval review expected to change from currently published paused status?

### Unsplash

- Would Fansivibe’s provider-ingested/cached visual inspiration experience qualify as a “non-automated, high-quality, authentic” API experience and pass production approval?
- Is any internal R2/local copy or cache permitted for operational processing, while the app still displays the required hotlinked CDN URL? If so, what maximum retention?
- Is automated tagging/classification/ranking of API images allowed, separate from model training or face identification?
- Could Unsplash assess a technology fee for Fansivibe’s expected business/API volume, and what is the approval process for India?
- What removal/cache invalidation and model/property release expectations apply to API clients?

### Openverse

- What are the current anonymous and authenticated request limits, quota reset windows, and request path for production/enhanced access?
- Is Fansivibe’s described bounded discovery ingestion and API metadata/thumbnail caching compliant with current Terms of Service? What limits/retention apply?
- Does Openverse offer a source-removal notification or bulk invalidation mechanism for previously indexed results?
- Are there any India-specific access restrictions or usage conditions? (**No such restriction found in reviewed docs; ask to confirm.**)
- What is Openverse’s policy on automated ML classification of API-returned images/metadata, distinct from training or embedding models?

## 12. V03 API-account preparation checklist

1. **Confirmed from local project contract:** take `SourceAdapter.fetch_batch(continuation, limit)` as the target; keep provider auth and pagination internal and emit bounded raw records with stable IDs.
2. **Confirmed:** prepare an app description, ownership/contact details, intended user journey and expected request rate for each provider; do not create keys in V02.
3. **Requires provider confirmation:** send the questions in section 11 before account creation or production use, particularly storage/caching, automated classification, app eligibility and removal rules.
4. **Inferred:** draft attribution UX for Pexels and Unsplash and per-item creator/license presentation for Openverse; validate in the real mobile layout before seeking approval.
5. **Inferred:** define a rights acceptance record per asset (provider ID, source page, creator, license/version, attribution text, retrieval timestamp, chosen display URL, status/removal state) before persistent ingestion.
6. **Confirmed:** budget calls against published limits; implement response-header tracking and typed `401/403/429/5xx` handling. Openverse’s exact current numbers and Pexels key availability must be rechecked immediately before V03.
7. **Inferred:** establish category and Indian-market quality criteria before any permitted manual search sampling; no “coverage” claim should be made from provider marketing copy.
8. **Requires provider confirmation:** document written answers, production approval status and any special terms alongside the account record.
9. **Confirmed:** do not use any provider for model training, embeddings, or identity recognition unless the relevant written license/permission expressly allows the intended use.

---

**Not checked:** no live API samples, image assets, provider account flows, India-region access, or production UI were tested. **Risk:** official terms and quotas can change; the candidate decision depends on provider confirmations and a later permitted category-quality review.
