# AFC-04 — Field Evidence & Conflict Contract

**Date:** 2026-12-30  
**Compatibility:** Additive `field_evidence`, `conflicts`, `missing_fields` inside WP-03 JSON v1.0 (zero new tables or migrations).

Each field records:
- `field_name`, `raw_value`, `normalized_value`
- `source_id`, `source_url`, `observed_at` (UTC)
- `extraction_method` (`deterministic_json_ld`, `structured_feed`, `ollama:qwen3-vl:4b-instruct`)
- `evidence_location` (e.g. `jsonld.brand`, `feed.price`, `quote:...`)
- `verification_status` (`verified_source`, `unverified_ocr`, `conflict`)
- `confidence` & `conflicts` array

**Conflict rule (`merge_field_evidence`):** When two sources report different normalized values for the same field, **both raw values and source IDs are preserved**, `verification_status` flips to `"conflict"`, and status returns **`CONFLICT_REVIEW_REQUIRED`**.
