# KE5.1 — Remaining Decisions

None of these decisions is made by KE5.1. Each lists the owner, why it matters,
and the default if no decision is taken (safe default = do not proceed on the
affected unit).

| ID | Decision | Owner | Blocks | Safe default |
|---|---|---|---|---|
| K5-D1 | Approve the linked-completion face route (AD-1: face rows as attribute completions on existing KE6/KE7 records + rule-condition refinements; no face entity) | Founders A + B / architecture | All linked face completions; KP4 R1 approval | Collection-only; no face-related proposal |
| K5-D2 | Decide RG-06 domain-attribute detail: fringe, growth direction, top/side/back zones, styling effort/products, eyewear frame/rim/bridge geometry | Joint Module 3/4 (schema/transform) | Payload paths beyond claim text; KE6/KE9C expansion | Claims/text only; keep fields out |
| K5-D3 | Approve the anchor-beard reconciliation pattern and merged proposal | Founder A (anchor owner) + KE4 reconciliation | First-batch anchor row; anchor claims | Batch 03 staging stays untouched; no new anchor proposal |
| K5-D4 | Confirm caesar/balbo reconciliation under the same pattern (KP5 Group B already staged) | Founder A + Module 3 | KE5-A11 | Defer; no competing proposals |
| K5-D5 | Decide whether a standalone face entity/retrieval is ever needed (X1) | Architecture + founders | Future standalone face queries | Keep linked completion; no entity |
| K5-D6 | Decide beard record-class split (style vs activity vs attribute) — RG-07/X3 | Architecture (X3) | Beard coverage counts and future schema | `record_class` stays collection-only |
| K5-D7 | Create a professional reviewer register and define review capacity | Founders / governance | Any review, publication or customer eligibility | 0 reviewed claims; drafts only |
| K5-D8 | Approve visual rights policy + VisualManifest conversion | Founders / governance | Any visual acquisition or display | No images collected, downloaded or generated |
| K5-D9 | Confirm suitability/compatibility ownership with Module 4 D2 | Founders A + B | Any face-shape "best" content | Exclude from Module 3; held claims stay held |
| K5-D10 | Confirm skin scope boundary: visible appearance + self-reported grooming comfort only; no health/medical/diagnosis/ethnicity | Founders / privacy | Skin appearance collection | Collection-only appearance; no medical content |
| K5-D11 | Decide a validated observation protocol for proportions/symmetry, or keep collection-only | Architecture + appearance reviewer | Any proportion/symmetry claims | Collection-only; no claims |
| K5-D12 | Resolve identity governance for `hair-long-layered`, `taupe`, `coastal_cool`, formulas (cycles 2+) | Founders / governance | New identities, palette/formula proposals | Identity gate stays closed; no IDs minted |
| K5-D13 | Decide policy for adding claims to already published records (e.g. `term-wayfarer-sunglasses`) | Governance / Module 3 | Eyewear term claim enrichment | Leave published term reference-only; use draft rules |
| K5-D14 | Approve the first KE5.2 batch as scoped (7 assignments / 12 proposal targets) | Founders | KE5.2 execution | Do not start KE5.2 |

## Related conditions already fixed by the repository

- No standalone face entity now (AD-1 recommendation, KP4 R1 route).
- No Module 4 compatibility implementation in Module 3; no evaluator changes.
- No customer eligibility, review receipt, release authorization or TrustAnchor.
- `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false`, `DEMAND_SIGNAL_AVAILABLE=False`,
  all K8–K14 guidance gates `None`, Flutter guidance factories `null`,
  `trendingRepository` uninjected, K7 internal-only.
- Migration baseline stays `0042`; K15.4R remains deferred.
- No visual collection and no scraping during KE5.
