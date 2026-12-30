# AFC-03 — Source Adapter Register

**Date:** 2026-12-30  
**Reuses:** WP-03 `SOURCE_REGISTRY` via `list_registered_discovery_sources()`.

| Source / Adapter | Type | Status | Authorized | Live Discovery? | Notes |
|---|---|---|---|---|---|
| `LocalCatalogueDiscoveryAdapter` | Authorized local fixture / approved index | **`ENABLED` (infra/tests)** | `true` (explicit) | Local only | Verified in `test_afc03_product_discovery.py` |
| `founder_studio` | Assisted manual | **`ENABLED`** | `true` | No (manual) | Founder Combined Content Studio |
| `research_package` | Assisted JSON v1.0 | **`ENABLED`** | `true` | No (manual) | URL refs only; no auto-download |
| `amazon_in` | Commercial retailer | **`BLOCKED_AUTH`** | `false` | **No** | Needs PA-API / Associates credentials |
| `flipkart` | Commercial retailer | **`BLOCKED_AUTH`** | `false` | **No** | Needs Flipkart Affiliate API token |
| `myntra` | Commercial retailer | **`NOT_CONFIGURED`** | `false` | **No** | Needs partner/affiliate feed |
| `ajio` | Commercial retailer | **`NOT_CONFIGURED`** | `false` | **No** | Needs partner feed |
| `meesho` | Commercial retailer | **`NOT_CONFIGURED`** | `false` | **No** | Needs supplier/partner feed |
| `brand_website` | D2C brand | **`NOT_CONFIGURED`** | `false` | **No** | Needs written brand allowlist |
| `authorized_supplier` | Supplier feed | **`NOT_CONFIGURED`** | `false` | **No** | Needs signed supplier contract |
