# AFC-12D — Independent Source Permission Matrix

**Date:** 2026-12-31

| Candidate Source | Automated API Access | Per-Asset License Check | Attribution Required | Commercial App Use | Status |
|---|---|---|---|---|---|
| **Wikimedia Commons official MediaWiki API (`commons.wikimedia.org/w/api.php`)** | **Permitted** (with descriptive `User-Agent`, polite rate limit) | **Mandatory** (`extmetadata.LicenseShortName` — only `CC0`, `CC BY`, `CC BY-SA`, `Public domain`; `NC`/`ND`/missing rejected fail-closed) | **Yes** (`title — artist via Wikimedia Commons (license)`) | **Yes** (per-asset, preserving attribution & ShareAlike notice) | **`ACTIVE (PILOT VERIFIED)`** |
| **Google Images / Pinterest / Instagram** | **Not permitted** | Not reliable | Varies | **Prohibited** without explicit license | **`BLOCKED`** |
| **Amazon India / Admitad / Myntra** | **Blocked** (pending Creators API / mobile-app approval) | N/A | Mandatory disclosure | Pending approval | **`EXTERNALLY BLOCKED`** |
