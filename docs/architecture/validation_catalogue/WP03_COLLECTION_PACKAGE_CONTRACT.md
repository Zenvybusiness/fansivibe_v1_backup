# WP-03 — Collection Package Contract (JSON v1.0)

```json
{
  "schema_version": "1.0",
  "source_id": "research_package",
  "items": [
    {
      "source_product_id": "RP-OX-001",
      "title": "Oxford Button-Down Shirt",
      "brand": "ExampleBrand",
      "primary_category": "Clothing",
      "primary_subcategory": "Shirts",
      "short_description": "Factual description.",
      "specifications": {},
      "variants": [{"color": "White", "size": "M", "sku": "EX-W-M"}],
      "offers": [{"retailer_slug": "myntra", "product_url": "https://...", "price": 1299, "currency": "INR", "in_stock": true}],
      "visual_refs": [{"source_url": "https://...", "asset_role": "primary", "rights_status": "rights_check_required"}]
    }
  ]
}
```
- Unsupported `schema_version` or unauthorized `source_id` → **rejected**.
- Non-HTTPS, loopback, private, link-local, or metadata IPs → **rejected**.
- Missing optional fields (`brand`, `material`, `fit`, `article_id`, `gtin`) → **warning** (left blank, never invented).
- Unverified `visual_refs` → **warning** (stored as URL reference only; never downloaded/rehosted).
- All imported items land strictly as **`not_published` drafts**; duplicate `(source_id, source_product_id)` skipped idempotently.
