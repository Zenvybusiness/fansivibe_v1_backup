# KP1 Batch 01 → KP2 Handoff

KP2 (validation + draft staging + isolated evaluation) receives:

**Workbook**: `KP1_BATCH01_KNOWLEDGE_COLLECTION.xlsx` — 6 update rows
(B1 construction; B2 construction/sleeves/neckline/length; B3 length/volume +
UNKNOWN texture; B4 undertone link; B7 evidence-only corroboration;
B8 sole/comfort) + 10 evidence-registry rows (EV-9001…9010).
Dry-run verified: 6 update proposals, 10 noop sidecar, exit 0 vs KP0 binding.

**Evidence register**: `KP1_BATCH01_EVIDENCE_REGISTER.csv` — 3 full-fetched
sources, 7 search-inspected (labeled), 0 fabricated. **Claim matrix**:
`KP1_BATCH01_CLAIM_EVIDENCE_MATRIX.csv` — 15 collection claims
(B1×2, B2×3, B3×3 incl. 1 unsupported, B4×2, B7×2, B8×3), none attached to
authoritative claims (terms have none); attachment requires explicit
doc#claim refs at KP2 if claims are created through governance.

**Completeness**: `KP1_BATCH01_COMPLETENESS_MATRIX.csv` — collected vs existing
vs UNKNOWN vs RG-06-blocked per field. Known holds for KP2 review: B3 texture
(unsupported), B2/B7 formality (RG-06), B8 heel split note.

**KP2 steps**: (1) re-run dry-run with KP0 manifest, confirm identical plan;
(2) `--stage` to isolated dir; (3) isolated load + snapshot validation;
(4) evaluator baseline diff per `KP0_PILOT_EVALUATION_PLAN.md` (B1/B2 garment,
B3 hair profile resolution, B4 color relation, B7 occasion resolution,
B8 footwear resolution); (5) reviewer pass scheduling — **no reviewer register
exists yet** (KP0 D8), so KP2 stops at staged proposals pending review.
Corpus must remain byte-identical throughout (digests checked).
