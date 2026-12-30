# AFC-05 — Visual Acquisition Contract

**Date:** 2026-12-30  
**Module:** [visual_acquisition.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/domain/services/visual_acquisition.py)  
**Migration impact:** **None** (`fansivibe_catalogue_dev` remains at `0054`).

## Pipeline
`AFC-04 visual_handoff` → `validate_visual_rights()` → DNS/SSRF URL check → WP-02 variant ownership check → authorized `byte_provider` → `validate_and_process_image()` (signature, MIME, 10 MB, 25 MP bomb cap, WebP thumb, EXIF strip, SHA-256 + aHash) → exact SHA-256 dedup → `classify_image_role()` → `select_primary_image()` (never picks `size_chart`/`lifestyle`) → isolated local storage (`visuals/{source_id}/{asset_id}/original|thumbnail.{ext}`) → **AFC-06 `visual_package`**.

## Explicit Statuses
`VISUAL_READY`, `PARTIAL_VISUALS`, `RIGHTS_BLOCKED`, `SOURCE_BLOCKED`, `INVALID_IMAGE`, `VARIANT_REVIEW_REQUIRED`, `DUPLICATE_ASSET`.
- `live_r2_written` is always `False` during isolated acceptance.
- `auto_publish_allowed` is always `False`.
