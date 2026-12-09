# KE4.1 — Remaining Blockers and Limitations

## Representation blockers (unchanged from KE4.0, importer honors them)

- **RG-01 / AD-1 Face**: all `01_Face` rows hold. Linked-completion ingestion
  route needs AD-1 approval + UM attribute mapping design (KE4.2 or later).
- **RG-04 / AD-4 Scenario**: scenario identity deferred; occasion rows ingest
  as term completions only.
- **RG-06 remainder (12 insufficient fields)**: waist_rise, garment volume,
  collar split from neckline, hair zone/fringe/growth fields, heel split from
  sole_type, practical_care, styling effort/products/barber instructions,
  aesthetic characteristic_* — populated values hold the record with reasons.
  Narrow schema-extension proposals required; none made in KE4.1.
- **RG-09 / AD-6 Evidence registry**: registry is staging-sidecar only; claim
  attachment of new evidence entries is not implemented (evidence_refs are
  validated/carried, not attached to claims — attaching without claim-level
  workbook structure would fabricate claim linkage).
- **RG-10 / AD-7 Review**: workflow-only by design; authority boundary enforced.
- **RG-11 / AD-8 modernism/hip-hop**: untouched; EXTERNAL-flagged objects warn.
- **Identity approval**: non-synthetic creates hold (`identity-approval-required`).
  Canonical ID minting is governance-side, post-KE4.1 by design.

## Implementation limitations (honest scope of KE4.1)

- Visuals (16) validate + sidecar as manifest-shaped dicts; conversion through
  `visual_references.VisualManifest` model validation is **not** wired (KE4.2).
- Hair/beard maintenance, instructions, adaptations fields (class-3 in KE4.0
  resolution) have no transform path yet → matrix status Deferred (18 fields
  incl. trends-sheet metadata fields, which are sidecar-only by design).
- Trend sheet (11) is sidecar-only: no trend docs are proposed from it.
- Digest binding: workbook carries version but no content digest → updates are
  `version-checked; digest-unbound` (warning emitted; never claimed otherwise).
- Reader supports the KE2 field types (text/enum/lists/dates in review_date);
  rich Excel features (merged cells in data area, rich text runs beyond plain
  `<t>`, data-only tables) are out of scope and will surface as contract errors.
- Garment creates require `subcategory` (schema-required) which the KE2 garment
  sheet does not collect → garment creates will hold at validation until a
  subcategory field/transform is approved (documented KE2 gap, not patched over).

## Verification remaining (KE4.2)

Consolidated T1–T22 suite per `KE4_0_IMPLEMENTATION_AND_TEST_PLAN.md`, incl.
Excel-resaved workbook variant, VisualManifest conversion, and pilot-structure
dry-runs per domain. KE4.1 passing tests are focused implementation tests only.
