# AC-01 — Content Studio UX Specification (`DEC-082` Preserved)

**Date:** 2026-12-30  
**Design Constraint:** Do **not** redesign the approved `DEC-082` Combined Content Studio (`#142337` sidebar, `#344b65` active nav, `#233e58` primary action, `#f5f6f9` workspace, white rounded panels, sticky action bar).

## 1. Entry Point
Add **Assisted Product Collector** as a tab/mode inside the existing **Bulk Import** view (keeping the 11-item primary sidebar intact). No unrelated screens change.

## 2. Ten-Screen / Panel Flow

```mermaid
flowchart TD
    S1["1. Collection Input (URL / Screenshot / Supplier File)"] --> S2["2. Source Capability Status (Enabled vs Blocked)"]
    S2 --> S3["3. Collection Progress (Sequential per item/screenshot)"]
    S3 --> S4["4. Extracted Product Information (Editable + Source Badge)"]
    S4 --> S5["5. Missing & Conflicting Fields (Red/Amber Callouts)"]
    S5 --> S6["6. Variant & Image Review (Rights Gate + Variant Dropdown)"]
    S6 --> S7["7. Product Matching Results (WP-01 5-State Check)"]
    S7 --> S8["8. M3 Fashion Knowledge Suggestions (Read-Only)"]
    S8 --> S9["9. JSON v1.0 Package Validation (Dry-Run)"]
    S9 --> S10["10. Draft Import & Existing Customer Preview"]
```

| # | Screen / Panel | Purpose | Key Controls & Rules |
|---|---|---|---|
| 1 | **Collection Input** | Choose Mode A (1..N HTTPS URLs), Mode B (1..N screenshots), or Mode C (`.xlsx` / `.csv` / `.json`). | Drag-and-drop file box; multi-line URL textarea; clear banner: *"Zero API keys required. Screenshots are evidence only, never published."* |
| 2 | **Source Capability Status** | Reuse existing WP-03 table. | Shows `ENABLED` vs `BLOCKED_AUTH` / `NOT_CONFIGURED`; explains why Amazon/Myntra may fall back to Mode B. |
| 3 | **Collection Progress** | Honest per-item status. | States: `QUEUED`, `FETCHING`, `OCR_LOCAL` (shows `qwen3-vl:4b-instruct`), `BLOCKED_ACCESS`, `COMPLETE`, `FAILED`. Never fake progress. |
| 4 | **Extracted Product Information** | Side-by-side field editor. | Displays `value`, `source_type` chip, `verification_status` badge (`verified_source`, `unverified_ocr`, `needs_manual_confirm`), and original `raw_text_quote` tooltip. |
| 5 | **Missing & Conflicting Fields** | Highlight gaps honestly. | Lists `missing_fields` (blank inputs, never prefilled with guesses) and `conflicts` (shows both raw values; founder picks winner). |
| 6 | **Variant & Image Review** | Reuse WP-02 controls. | Inline color/size/SKU rows; CDN `visual_refs` shown as URLs only with `rights_check_required` lock; screenshots tagged `internal_evidence_only`; upload box for authorized R2 images. |
| 7 | **Product Matching Results** | Reuse WP-01 + WP-04. | Shows `NO_MATCH`, `POSSIBLE_MATCH`, `SIMILAR_PRODUCT`, `EXACT_MATCH`, or `CONFLICT` with hard-conflict reasons. Link opens **Advanced Management → Match Review Queue**. |
| 8 | **M3 Knowledge Suggestions** | Read-only mapping chips. | Suggests existing `doc_id`s (e.g., `term-oxford-shirt`) with overlay drift warning badge where applicable. |
| 9 | **JSON v1.0 Package Validation** | Reuse WP-03 dry-run. | Shows `errors` (blocking) vs `warnings` (non-blocking) + downloadable JSON v1.0 artifact. |
| 10 | **Draft Import & Preview** | Reuse existing Studio preview. | Imports strictly as `not_published` draft; opens existing live Customer Detail Preview; never auto-publishes. |

## 3. Sticky Action Bar
`Back` · `Download JSON v1.0` · `Dry-Run Validate` · `Import as Draft` *(disabled when validation has errors or unresolved hard conflicts)*.
