# AFC-03 to AFC-05 — Connected Live Pipeline Acceptance Plan

**Date:** 2026-12-30  
**Trigger instruction:** *"Collect five men's shirts across different styles and budgets."* (Zero founder-supplied individual product URLs.)

## Pre-Conditions (Must Be Met Before Execution)
1. ≥1 authorized live source enrolled & individually approved (recommended: **Admitad India** CSV/XML feed + 1–2 D2C Indian menswear brands with written MOU). *Per **`DEC-084`**, Amazon Creators API is NOT a prerequisite.*
2. Isolated disposable test directory + disposable test DB (never `fansivibe_catalogue_dev` during acceptance).
3. Live R2 remains **separately gated** (isolated local storage used first).

## 17-Step Live Execution Sequence
1. `AFC-02`: Generate 5-shirt objective & discovery tasks.
2. `AFC-03`: Run authorized adapter → discover real product-specific HTTPS URLs → dedup → emit `acquisition_tasks`.
3. `AFC-04`: Acquire real metadata, normalize, preserve `field_evidence` + conflicts, validate WP-03 JSON v1.0, emit `visual_handoff`.
4. `AFC-05`: Validate rights evidence (`approved_for_public` + contract/MOU ref), download authorized images to isolated local storage, validate magic/MIME/size/25 MP, SHA-256/aHash dedup, associate variants, generate WebP thumbnails, pick primary, preserve provenance.
5. Report attempted, discovered, acquired, rights-blocked, incomplete, and elapsed time/resource usage separately.
