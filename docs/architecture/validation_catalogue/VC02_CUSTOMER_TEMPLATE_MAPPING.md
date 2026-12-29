# VC-02G — Customer Template Mapping

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**Goal:** Reuse approved Discover 2.0 card and detail widgets across all 14 customer-facing templates without product-specific Flutter code.

**Shared Card Tokens (preserved from `visual_catalogue_section.dart`):**
`FansivibeRadius.smdBorder` (12px), `AspectRatio(1.05)`, `gap = 10.0`, `EdgeInsets.fromLTRB(10, 8, 10, 10)`, `titleSmall` / `labelSmall` / `bodySmall`, top-right filled-tonal bookmark toggle (`SavedLooksClient`).

---

## 1. Template Matrix (14 Reusable Templates)

| # | Template | Family | Card Visual / Title / Subtitle / Desc | Detail Sections | Empty / Unknown State | Enabled Actions | Data Source | Flutter Reuse | Missing Presentation Work |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Clothing** | A | Primary image, `title`, `brand · primary_subcategory`, `short_description` | Gallery, Key Specs (fit/material/pattern/color/season), Care Notes, Verified Retailer Offers, Related Looks | "Not specified" for missing material/fit; "Price unavailable" if no offer | Save, Ask AI Stylist, Style it with, View retailer offers, Buy, Try on (only if VTON-eligible) | `products`, `product_variants`, `retailer_offers`, `visual_assets` | `VisualCatalogueSection`, `DiscoverCategoryDetailScreen`, `ProductOfferComparisonSheet` | Enable `clothing` slug in `visualCatalogueSlugFor` |
| 2 | **Footwear** | A | Primary image, `title`, `brand · primary_subcategory`, `short_description` | Gallery, Specs (material/closure/formality/color), Verified Retailer Offers, Outfit Pairings | "Size/material not verified" | Save, Ask AI Stylist, Style it with, View retailer offers, Buy | Same as #1 | Existing (`footwear` enabled) | Bind structured specs section |
| 3 | **Accessories** | A | Primary image, `title`, `brand · primary_subcategory`, `short_description` | Gallery, Specs (material/shape/size/color), Verified Retailer Offers | "Not specified" | Save, Ask AI Stylist, Style it with, View retailer offers, Buy | Same as #1 | Existing (`accessories` enabled) | Bind structured specs section |
| 4 | **Hairstyles** | B | Primary image, `title`, `length_band · fade_height`, `short_description` | Multi-angle Gallery (front/side/back), Specs (texture/density/finish/maintenance), Barber Instructions, Attribution | Hide Barber section if empty; "Varies — ask barber" for unknown texture | Save, Ask AI Stylist, View barber instructions | `visual_items`, `ext`, `visual_provenance` | Existing (`hair` enabled) | Render multi-angle carousel & Barber Instructions drawer |
| 5 | **Beard & Moustache** | B | Primary image, `title`, `length_band · maintenance_level`, `short_description` | Multi-angle Gallery, Density/Growth Notes, Maintenance & Trimming Steps, Attribution | "Density requirement unknown" | Save, Ask AI Stylist, View grooming instructions | `visual_items`, `ext`, `visual_provenance` | `VisualCatalogueSection` | Enable `beard` slug in `visualCatalogueSlugFor` |
| 6 | **Grooming Products** | A | Primary image, `title`, `brand · product_type`, `short_description` | Gallery, Purpose, Verified Ingredients (verbatim), Offers | "Ingredients not verified" (never inferred) | Save, Ask AI Stylist, View retailer offers, Buy | `products`, `retailer_offers`, `visual_assets` | `VisualCatalogueSection` | Enable `grooming` slug + Ingredients block |
| 7 | **Grooming Routines** | D | Cover/diagram, `title`, `frequency · time_required_min`, `short_description` | Overview, Ordered Steps, Do / Avoid Lists, Linked Products (if any) | Hide Linked Products if empty | Save, Ask AI Stylist, View grooming instructions | Family D `ext` + linked A refs | `DiscoverCategoryDetailSections` | Add Step List & Do/Avoid section widget |
| 8 | **Complete Outfits** | C | Cover look photo, `title`, `occasion · climate`, `short_description` | Look Gallery, Component Breakdown (slots A/B), Derived Budget Band, Layering & Prep Notes | "Budget varies (not all prices verified)" | Save, Ask AI Stylist, Recreate look, View retailer offers (per component) | `looks`, `look_components`, `retailer_offers` | `LookDetailsScreen`, `AdaptiveCompleteLooksView` | Wire `look_components` live refs & partial-price fallback |
| 9 | **Hair & Beard Combos** | C | Split/paired photo, `title`, `hair + beard summary`, `short_description` | Side-by-Side Component Cards (linked Hair B + Beard B), Maintenance Summary, Barber Notes | Hide missing component instructions | Save, Ask AI Stylist, View barber instructions, View grooming instructions | Family C `ext` + linked B refs | `LookDetailsScreen` | Add dual-component reference card block |
| 10 | **Color Palettes** | B | Swatch-grid preview, `title`, `contrast_level`, `short_description` | Hex Swatches with labels, Undertone Notes (general only), Paired Garment Examples | Omit undertone claims if unknown | Save, Ask AI Stylist | Family B `ext` (`palette_hex_swatches`) | Generic card base | New swatch-grid card & palette detail block |
| 11 | **Fashion Aesthetics** | B | Editorial cover, `title`, `aesthetic label`, `short_description` | Visual Mood Grid, Characteristic Colors/Garments/Materials, Example Looks | Hide empty example lists | Save, Ask AI Stylist | Family B `ext` + M3 `aesthetic` | `DiscoverEditorialWidgets` | Wire dynamic aesthetic detail sections |
| 12 | **Appearance Education** | D | Diagram/photo, `title`, `face / body & fit`, `short_description` | Visual Explainer, Key Proportions / Takeaways, Do / Avoid Lists | "General guidance only — not personal verdict" | Save, Ask AI Stylist | Family D `ext` + M3 `face`/`fit`/`silhouette` | `DiscoverCategoryDetailSections` | Add reusable Education article template |
| 13 | **Practical Styling Guides** | D | Editorial cover, `title`, `guide_format · difficulty`, `short_description` | Checklist / Steps, Common Mistakes, Linked Rules & Examples | Omit optional reading time | Save, Ask AI Stylist | Family D `ext` + M3 `rule` | `DiscoverCategoryDetailSections` | Reuse Education article template (#12) |
| 14 | **Trend References** | E | Reference photo, `title`, `trend_scope · season_window`, `short_description` | Trend Stage Badge, Honest Confidence Note, Source Citations, Linked Examples | Always show "Editorial observation — not sales volume" | Save, Ask AI Stylist | Family E `ext` | `AdaptiveTrendingView` | Add Citations & Confidence badge section |

---

## 2. Action Gating Matrix (Only Enable When Underlying Capability Exists)

| Action | Enabled Condition | Backend Contract |
|---|---|---|
| **Save** | Always (auth required; prompts login if guest) | `POST /v1/looks/saved` (`SavedLooksClient`) |
| **Ask AI Stylist** | Always (passes `entry_id` + `collection_code` context) | `POST /v1/assistant/...` |
| **Try on** | **ONLY** Family A garment with verified eligible image & active VTON provider | `POST /v1/tryon/...` (`genlook_tryon.py`) |
| **Style it with** | Family A garment/footwear/accessory when M4 pairing succeeds | `GET /v1/discovery/for-you` / `complete_looks` |
| **Recreate look** | Family C outfit with ≥ 2 linked Family A components | `LookDetailsScreen` + component offer sheets |
| **View barber instructions** | Family B hairstyle or C hair+beard combo with non-empty `app_barber_instructions` | Embedded in entry detail response |
| **View grooming instructions** | Family B beard or D routine with non-empty steps/`app_barber_instructions` | Embedded in entry detail response |
| **View retailer offers** | Family A item with ≥ 1 active `retailer_offers` row | `GET /v1/discovery/products/{id}/offers` |
| **Buy** | Specific active `retailer_offers` row with verified `https://` URL & `in_stock = true` (external browser redirect; never in-app checkout) | Offer click attribution redirect in `discovery.py` |
