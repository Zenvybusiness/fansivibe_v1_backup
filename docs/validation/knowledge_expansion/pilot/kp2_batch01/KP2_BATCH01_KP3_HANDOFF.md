# KP2.1 Batch 01 → KP3.1 Handoff (evaluator outcome assessment)

KP3.1 assesses actual decision outcomes. Inputs ready from KP2.1:

- **Staged proposals**: `staging/932a938a4d95f755/records/` (6 draft docs:
  term-dark-denim-jeans, term-jacket, term-hair-buzz, term-beige,
  term-occasion-daily-work, term-chelsea-boots), sidecar + report.json.
- **Structural status**: snapshot errors {} ; per-doc validation clean;
  canonical resolution exact. Baseline (pre-batch) = authoritative corpus.

Suggested KP3.1 method (per `KP0_PILOT_EVALUATION_PLAN.md` ladder):
1. Baseline evaluator outputs on synthetic inputs against the corpus.
2. Candidate outputs with the staged snapshot (isolated load of staging records
   merged in memory; never into production corpus).
3. Diff findings per domain: K10 garment (B1, B2), K7 hairstyle profile
   resolution (B3), K9 color (B4), K13 occasion (B7), K11/K9 footwear (B8).
4. Report consumed-field vs finding-changed honestly; B7/B4 expected no
   finding change (payload unchanged) unless claims are consumed.
5. Attribute any finding change to the exact staged field. Customer eligibility
   stays disabled throughout.

Caveats carried: 3 held claims absent from staged docs; 12 attached claims
unreviewed (findings based on unreviewed drafts are provisional by definition).
