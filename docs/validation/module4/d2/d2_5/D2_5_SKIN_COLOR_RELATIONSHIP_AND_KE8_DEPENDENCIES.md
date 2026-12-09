# D2.5 — Skin-to-Color Relationship and KE8 Dependencies

## 1. Actual K9 Color Knowledge Availability in Current Branch

Inspection of `backend/app/data/ffo/knowledge/documents/` (51 color-related documents):
- **Published (7):** 6 color terms (`term-navy`, `term-beige`, `term-burgundy`, `term-charcoal`, `term-olive`, `term-indigo`) + 1 alias.
- **Draft (44, `provenance.confidence: null`, 0 K4 reviews):**
  - 12 color terms (`term-black`, `term-blush`, `term-cream`, `term-gold`, `term-grey`, `term-indigo`? — 12 draft terms total, 1 draft alias `alias-gray`),
  - 17 color relationships (`rel-color-*`),
  - 14 color rules (`rule-color-*`, including `rule-color-appearance-coordination`, `rule-color-personal-harmony`, `rule-color-palette-vocabulary`, `rule-k11-outfit-color-coordination`).
- **Missing Representation:** Zero reviewed or published skin-to-color or undertone-to-palette compatibility rules exist. `color_intelligence.py` explicitly withholds `personal_harmony` and forbids skin-tone, undertone, or seasonal classifications.

## 2. Shared Interface & Future KE8 / D3 Dependencies

- `ColorCandidateQuery` preserves separate inputs: `candidate_id`, `color_label`, `canonical_color_id`, `semantic_family`, `temperature`, `saturation`, `brightness`, `finish`, `palette_id`, `applicable_principle`, and `requested_scope`.
- Real-mode `skin_color_relationship` fails closed (`INELIGIBLE_KNOWLEDGE` when draft K9 docs are resolved; `UNSUPPORTED_KNOWLEDGE` when no rule exists; `POLICY_BLOCKED` under `APP-08`).
- Full color harmony, palette coordination, and outfit color scoring remain deferred to **KE8** (Module 3) and **D3** (Module 4).
