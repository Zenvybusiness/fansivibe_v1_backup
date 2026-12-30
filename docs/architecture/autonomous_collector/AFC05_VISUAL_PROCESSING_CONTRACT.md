# AFC-05 — Visual Processing Contract

**Date:** 2026-12-30

- Uses existing Pillow (`PIL.Image`, `ImageOps`) — zero new dependencies.
- Checks: magic bytes (`JPEG`/`PNG`/`WEBP`), Pillow format == magic bytes, `10 MB` max size, `25 MP` max decoded pixels (decompression-bomb guard), animation rejection, corruption load check.
- Customer derivative: `ImageOps.exif_transpose()` → RGB (strips EXIF/sensitive metadata) → `480×480` WebP thumbnail (`quality=82`).
- Object key layout preserved: `visuals/{source_id}/{provider_asset_id}/original.{ext}` and `thumbnail.webp`.
- Exact duplicate check via SHA-256; near-duplicate signal preserved via 64-bit `ahash` (never deletes distinct views).
