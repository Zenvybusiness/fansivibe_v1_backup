# WP-03 — Source Capability & Permission Register

| Source ID | Status | Authorized | Modes | Rate Limit | Blocker / Policy |
|---|---|---|---|---|---|
| `founder_studio` | **`ENABLED`** | `true` | `founder_studio` | 60 rpm | Founder-verified originals/authorized assets only |
| `research_package` | **`ENABLED`** | `true` | `research_package` | 30 rpm | URL refs only; never auto-downloaded or rehosted |
| `amazon_in` | **`BLOCKED_AUTH`** | `false` | `authorized_api`, `approved_feed` | 0 | No Amazon PA-API / Associates credentials enrolled |
| `flipkart` | **`BLOCKED_AUTH`** | `false` | `authorized_api`, `approved_feed` | 0 | No Flipkart Affiliate API credentials enrolled |
| `myntra` | **`NOT_CONFIGURED`** | `false` | `approved_feed`, `authorized_api` | 0 | No partner feed configured |
| `ajio` | **`NOT_CONFIGURED`** | `false` | `approved_feed` | 0 | No partner feed configured |
| `meesho` | **`NOT_CONFIGURED`** | `false` | `approved_feed` | 0 | No supplier/partner feed configured |
| `brand_website` | **`NOT_CONFIGURED`** | `false` | `permitted_extract`, `approved_feed` | 0 | No brand domains allowlisted with written permission |
| `authorized_supplier` | **`NOT_CONFIGURED`** | `false` | `approved_feed` | 0 | No signed supplier feed contract |
