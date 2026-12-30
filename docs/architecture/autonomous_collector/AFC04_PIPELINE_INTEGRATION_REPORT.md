# AFC-04 — Pipeline Integration Report (`AFC-02 → AFC-03 → AFC-04`)

**Date:** 2026-12-30  
**Test:** `test_08_end_to_end_afc02_to_afc03_to_afc04_synthetic_pipeline` (**SYNTHETIC FIXTURES ONLY** — not real discovered products).

- **Input:** *"Collect five men's shirts"* (`CollectionObjective`, zero founder-supplied URLs).
- **Stage 1 (`AFC-02`):** Generated `5` slots + `5` discovery tasks deterministically.
- **Stage 2 (`AFC-03`):** Executed `LocalCatalogueDiscoveryAdapter` over 5 synthetic shirts in budget bucket (`₹750–₹950`) → emitted `5` `acquisition_tasks`.
- **Stage 3 (`AFC-04`):** Extracted normalized facts, INR prices, `field_evidence`, variants, passed WP-03 `validate_collection_package()` (`valid=True`), status **`ACQUIRED`** (`5/5`), `auto_publish_allowed=False`, and emitted `5` AFC-05 `visual_handoff` entries (`allow_r2_upload=False`, `rights_status="rights_check_required"`).
- Zero manual intervention between pipeline stages.
