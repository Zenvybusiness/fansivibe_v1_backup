# WP-03 — Unified Retailer Acquisition Architecture

**Date:** 2026-12-30 | **Migration reused:** `0054` (zero new migrations).

- **Layer 1 — Fail-closed Source Capability Registry (`backend/app/domain/services/source_acquisition.py`):** Only `founder_studio` and `research_package` are `ENABLED`; all external retailers (`amazon_in`, `flipkart`, `myntra`, `ajio`, `meesho`, `brand_website`, `authorized_supplier`) default to `authorized=False`, `rate_limit_rpm=0`.
- **Layer 2 — Adapter Protocol & Security Guards:** `AcquisitionAdapter` Protocol + `validate_safe_url()` (HTTPS-only, rejects loopback/private/link-local/metadata IPs and non-allowlisted domains) + `validate_collection_package()` (schema `1.0`, max `50` items, missing-field warnings without fabrication).
- **Layer 3 — Application Service (`backend/app/application/acquisition_service.py`):** Integrates `ProductSourceMap`, `classify_fashion_match` (`fashion_matching.py`), and `record_match_candidate` (`match_candidates.py`). Dry-run makes zero writes; imports land strictly as **`not_published` drafts**; visual references are **never** auto-downloaded/rehosted.
- **Layer 4 — Quarantine Safety Fix (`catalogue_service.py`):** `assign_media_variant()` now checks `VisualProvenance.rights_status` before clearing `storage_status='removed'`, so rights-takedown assets cannot be accidentally restored via variant reassignment.
- **Layer 5 — Admin API & Content Studio (`DEC-082` preserved):** `GET /acquisition/sources`, `POST /acquisition/package/import?dry_run=...`, `GET /acquisition/package/export/{entry_id}`, wired inside existing **Bulk Import** view.
