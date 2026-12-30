# ADI-01/02 branch checkpoint

Baseline: `main` at `5b4f4d52`. Focused FFO verification reports 489 authoritative documents, 617 active development overlay documents and 1,011 merged unique documents. Prepared all 15 requested reference records: 14 resolve to existing draft canonical identities; “Buzz cut”, “Side part” and “Quiff” reconcile to existing identities. “Curly taper” remains unresolved and has a sourced research lead, not a new identity. Two internal synthetic concept sets (French crop and textured quiff) are reusable for internal reference only; publication and professional review remain pending. Customer eligibility was not changed.

Deliverables: `ADI01_EXISTING_DATA_AND_GAP_REGISTER.json`, `ADI02_PILOT_15_APPEARANCE_DATASET.json`, `ADI02_VISUAL_COLLECTION_MANIFEST.json`, and `ADI02_KNOWLEDGE_CATALOGUE_MAPPING.json` in this directory.

Remaining dependencies: real-photo acquisition and rights/review evidence for the 15 references; professional review; curly-taper canonical identity reconciliation; and a canonical knowledge join in the visual catalogue import contract. No production, R2, customer-content, or commercial Content Studio changes were made.


## ADI-03A continuation

Generated and split 3 four-view candidates (12 individual images). French crop and short boxed beard are linked to existing draft FFO concepts in `backend/scripts/adi03a_appearance_visual_manifest.json`; the beard’s top-right panel is an under-chin/neckline view per user direction. The classic side-part candidate is retained in the working assets but omitted from the validated manifest because `hair-classic-side-part` and `term-hair-classic-side-part` are absent from the merged FFO index. No identity was invented or substituted. All individual views are 617×617, below the existing visual target. Professional review and usage-rights review remain pending; nothing is publication-eligible.

A catalogue mapping prep file is included, but the workbook has no catalogue entry collection codes for these records, so importing mappings is blocked until those codes exist. Focused sheet-processing tests: 5 passed.


## ADI-03A.1 continuation

Generated v2 standalone views for French crop and short boxed beard. Each view has a 1254×1254 original PNG, an optimized 1024×1024 WebP, and thumbnail; originals and old v1 files are retained. French crop roles/order: front (primary), left, right, back. Beard: front (primary), left, right, neckline. A beard master sheet is included separately. The updated draft manifest contains these two FFO-linked sets and still gates internal access pending review.

Classic side part was checked against all merged terms, the alias index and variant links. No exact canonical identity or alias exists. Ivy League is only a partable crew-cut variation, not a synonym. The ADI-02 reconciliation claim was unsupported; the candidate remains outside the manifest and its correction is documented in `ADI03A1_SIDE_PART_IDENTITY_RECONCILIATION.json`.

Gallery prep follows existing `visual_assets` role/order/storage fields and the detail prototype's PageView gallery. ADI-03C needs machine-readable left/right/neckline `view_role` exposure in media metadata/API. Prefix suggestions are recorded, but final collection codes remain blank because the workbook has no entries and provides no allocator. No Flutter, commercial catalogue, Admin Studio, storage or FFO files were changed. All assets remain non-published pending professional and rights review.
