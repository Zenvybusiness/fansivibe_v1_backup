# KE5.2 Batch 01 Research Report

Generated: 2026-12-09  
Stage: research/collection only. Nothing approved, staged, published or customer-eligible.

## Scope

Executed the seven assignments frozen in `KE5_1_FIRST_COLLECTION_BATCH.md`: A01, A03, A04, A05, A06, A09 and A12. Produced 12 existing-record update proposals (11 rules, 1 term) and collection-only work (6 face-shape descriptors, 11 landmarks, held `B3-C7`).

## Method

- Read the KE5.1 batch definition, assignments, anchor plan, representation matrix and evidence requirements.
- Inspected all 12 existing draft v1 records and their claims in `backend/app/data/ffo/knowledge/documents/`.
- Reused the KE5.1 source plan; downloaded the five PDFs and extracted full text with pypdf, and fetched the HTML sources in full.
- Wrote claim statements that describe observable construction, styling or component facts only. Excluded suitability, health, ethnicity, personality, weight and attractiveness claims.
- Bound every proposal to the current corpus with the importer base manifest and attached one provisional draft claim per target.

## Sources and inspection

All 14 evidence rows are registered in `15_Evidence` and in `KE5_BATCH01_EVIDENCE_REGISTER.csv`. Every source used for a claim was inspected as full text or full page on 2026-12-09:

- Professional/textbook: Milady Ch. 14 and Ch. 16, BCcampus barbering text, ABDO OA Corner Parts 6 and 7, The Vision Council dispensing handbook, Mirage anatomy guide.
- Authoritative: NZQA unit standard 27644, University of Malta SEAC08 syllabus, PMC anthropometry article.
- Industry: The Beard Club, Markcutit, Sam Villa (two tutorials).

Key locations: Milady Ch. 14 face-shape definitions and bang guidance; UM Malta finishing/natural-fall lines; Vision Council bridge types, frame materials and frame-selection text; ABDO Part 6/7 fitting and frame-factor text; PMC landmark definitions; Beard Club and Markcutit anchor construction; Sam Villa centre-part and face-framing steps.

## Assignment findings

- **A03 fringe/brows:** fringe length, density and dry position control how much forehead/brow is visible; brow observation stays descriptive and does not judge shape.
- **A04 anchor:** reconciled exactly to the staged KP2 construction note and carried forward `draft-b3-c6` (EV-9046/EV-9047, support limited). Held `B3-C7` remains out.
- **A04 beard edges:** edged versus natural cheek lines, separate neckline, and shaved-skin contrast are describable without face-shape suitability.
- **A05 beard volume:** chin length versus side bulk changes the visible lower outline; no jawbone, weight or face-shape inference.
- **A09 part/crown/framing:** part placement and natural growth pattern; crown lift versus side fullness; shortest face-framing endpoint on released dry hair.
- **A12 eyewear:** rim contour, rim prominence, visible bridge lines and qualitative dispensing checks. Fit statements stay qualitative; no measurements or prescription advice.
- **A01/A06 collection-only:** six face-shape descriptors and 11 landmark definitions kept outside the FFO workbook pending the AD-1 linked-completion route. Held anchor suitability claim `B3-C7` remains out and is recorded as held, not attached.

## Limitations

- No professional review, no customer testing, no visual assets acquired.
- Sources are training, trade or industry material; support levels are honest (`supported` 9, `limited` 3).
- Suitability and subjective appearance judgments remain Module 4 D2 concerns and are not included.
- K5-D1 (AD-1 route) and K5-D3 (anchor approval) remain unresolved, so all output is draft/research-stage only.

## Verification

- Workbook: 12 update rows, 14 evidence rows; 15_Evidence rows are registry-only and correctly dry-run as noop.
- Importer dry run: `{'update': 12, 'noop': 14}`; 12 claims attached; no contract errors, holds, conflicts or rejects; exit 0.
- Corpus unchanged: 489 documents; full digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`; published digest unchanged.
- Importer tests: 48 passed with a writable `--basetemp`; the default pytest temp directory was ACL-blocked.
- No staging directory created; no production code, schema or test changes.
