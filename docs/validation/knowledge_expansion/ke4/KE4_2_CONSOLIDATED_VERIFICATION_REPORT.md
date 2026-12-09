# KE4.2 — Consolidated Excel Ingestion Verification Report

Status: **Verification complete with corrections. Importer hardened; pilot
collection NOT yet authorized (see §9).** Companions: `KE4_2_acceptance_test_register.csv`
(T1–T22), `KE4_2_field_coverage_matrix.csv` (144), `KE4_2_pilot_readiness_matrix.csv`
(37), `KE4_2_REMAINING_BLOCKERS.md`, `KE4_2_PILOT_EXECUTION_HANDOFF.md`.

## 1. Contract deviations found & fixed (Tasks A–N)

| # | Deviation (KE4.1) | Correction (KE4.2) | Test |
|---|---|---|---|
| D1 | Updates version-checked but digest-unbound | **Base-binding manifest** (`build_base_manifest`/`load_base_manifest`, tamper-evident `manifest_digest`): update requires binding entry with matching version + per-doc SHA-256 digest; missing → hold, mismatch → hold, tampered manifest → reject | missing-binding/tampered/digest-mismatch tests |
| D2 | Staging blocked only on `reject` | Blocks on **any** non-{create,update,noop} outcome (hold/conflict/reject) | hold-blocks-staging test |
| D3 | Batch id keyed by workbook hash only | Binds workbook + mapping CSV + base corpus digest + binding manifest digest | deterministic-plan test |
| D4 | Unknown evidence refs only warned | Unknown EV refs **hold** the record; explicit `doc#claim` refs attach evidence deterministically (no inferred attachment) | evidence hold + claim-attach tests |
| D5 | No cross-document validation | `validate_snapshot`: duplicate canonical (terms only — alias docs legitimately repeat), relationship endpoint resolution (modernism/hip-hop baseline-exempt) | snapshot unit test |
| D6 | Excel-resaved workbooks rejected (`theme1.xml`) | Allowlist widened to inert standard parts (theme/docProps/calcChain); macros/external/drawings still rejected | Excel-real resave + synthetic parts test |
| D7 | Hair transforms wrote into closed `profile` (invalid) | texture/volume/length → payload-root string props per `hair.schema.json`; density/target/hairline sidecar-only with warnings | hair transform test (values asserted) |
| D8 | Color-class updates misrouted to palette grouping | Grouping only for `record_class=palette`; color updates proceed as term updates | color/footwear/occasion test |
| D9 | Multiple rows → same document silently overwrote in staging | Same-document multiple proposals → conflict (grouped palette/formula merges are single proposals) | multi-proposal conflict test |
| D10 | Duplicate ZIP members accepted silently | Duplicate archive members hard-reject | duplicate-zip test |
| D11 | review_date Excel serials unhandled | Serial → ISO conversion in normalization | date unit test |

## 2. Excel compatibility (Task C) — actual execution

Blank KE2 workbook re-saved by **MS Excel COM** (34,623 bytes, sharedStrings
layout) → importer dry-run **exit 0, summary {}** after D6 fix (before fix:
rejected on theme part — the defect that prompted D6). Synthetic sharedStrings
and inlineStr variants both exercised in tests. Sparse cells, blanks, unicode
paste-paths covered by builder variants; numeric version cells coerce correctly.

## 3. Field coverage (Tasks E–F)

144 fields: **37 tested** (values asserted post-transform), 53 implemented-untested,
21 collection-only (+1 visual row reclassified by test), 12 held-insufficient,
3 held-architecture, 18 deferred. Domain paths newly value-verified: hair
(texture/volume/construction), garment (category), color (semantic_family),
footwear (sole_type/comfort), occasion (dress_requirements), rule (when/effect),
relationship (patch outcome). Beard/accessory/aesthetic transforms remain
implemented-but-untested — stated plainly, not rounded up.

## 4. Identity/create-update (Task G)

Exact canonical/doc resolution; alias collisions and duplicate proposals conflict;
approximate concepts never promoted (no fuzzy path exists); synthetic-prefix gate
for creates remains (real identities hold). Published/reviewed targets demote to
draft proposals; corpus files byte-untouched in all tests.

## 5. Palette/formula (Task H)

Grouping merges multiple rows into one payload proposal; duplicate
formula_id/palette entries conflict; unresolved member colors hold; existing
entries preserved (deepcopy base). Deterministic ordering by workbook row order.

## 6. Evidence/visuals (Tasks I–J)

Evidence: registry resolution + explicit claim attachment implemented;
unresolved required refs hold. Visuals: rows attempt `VisualAsset` model
validation; metadata-only rows surface validation errors as holds/warnings and
remain sidecar — full manifest conversion still blocked (§8 blockers). Unknown
permissions stay unknown; nothing auto-authorizes.

## 7. Governance (Task K)

AD-7 verified across paths: authority-claiming values warn + never affect
status/eligibility; proposals always draft; changed-claim evidence attachments
carry no review inheritance (claims keep prior support fields except appended
evidence entries; reviewers must re-review — recorded in sidecar warnings).
No receipts/trust/gates touched.

## 8. T1–T22 results (Task Q)

Register: `KE4_2_acceptance_test_register.csv` — **22/22 pass** (T1–T22 mapped to
test functions; T19/T20 partially by construction: digest stability + isolated
load exercised, full staged-corpus evaluator pass remains KE4.2-partial — see
register notes). Consolidated runs: importer suite **42 passed**; digest suite
**7 passed**; regressions (ffo_corpus/retrieval/semantic/bridge/visual_references/
evidence_content) **181 passed**. No overlapping totals combined.

## 9. Pilot readiness verdict (Tasks P/R)

32/37 entries are on technically supported paths (26 update + 5 formula + 1
palette) **as structures**; of those, test-executed domains: KE5-hold, KE6, KE8,
KE9A, KE9B, KE10, KE12 paths exercised with synthetic values. KE7/KE9C/KE11
paths implemented but **not yet test-executed** — pilot collection in those
domains should follow a one-batch synthetic dry-run each (handoff doc).
3 face entries remain blocked (RG-01); 2 TO-CREATE await identity decisions.
**Pilot collection is technically ready to authorize for the 32 supported
entries' domains KE6/KE8/KE9A/KE9B/KE10/KE12 first; KE7/KE9C/KE11 after their
first synthetic dry-run batch.** Founder workflow demonstrated end-to-end
(emit binding → dry-run conflict → fix → dry-run clean → stage → digests unchanged).

## 10. Integrity

Digests re-verified matching (489 docs) after all runs; backend diff = importer
module + CLI + tests only (KE4.1 files, hardened in place); `git diff --check` clean.
