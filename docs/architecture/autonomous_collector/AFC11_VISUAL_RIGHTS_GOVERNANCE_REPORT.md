# AFC-11 — Visual Rights Governance Report

**Date:** 2026-12-31

- `can_transform_image("admitad_myntra")` → **`False`** (disables thumbnail generation, resize, format conversion, crop, background removal, AI image edit, and virtual try-on).
- `can_transform_image("amazon_in_assisted")` → **`False`** (no Amazon image rehosting).
- Unknown sources fail closed (`False`). Live R2 writes remain **`0`**.
