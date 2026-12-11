# KE5.1 — Module 4 Knowledge Handoff

Status: coordination note only. Module 4 implementations are owned by Founder B
and were not touched. No Module 4 code, evaluator, fixture or contract was
changed.

## 1. Boundary

| Concern | Owner |
|---|---|
| Face/hair/beard/skin/eyewear **personal attributes** | Module 2 User Model (`facial_profile`, `style_profile`, `analysis_runs`) |
| Reusable **descriptive knowledge** (visible zones, construction, effects, conditions) | Module 3 (KE5–KE7 corpus; staged proposals until governed) |
| **Suitability, compatibility, ranking, personalization** | Module 4 D2/D4/D6/D7 |
| Experience/history and corrections | Module 2 (`analysis_runs`, saved looks, `user_attribute_history` disabled) |

KE5 does not produce "best for this face" rules. Face-shape suitability claims
that exist in staging are held or explicitly unsupported (`B3-C7`, `B-C2`,
`B-C5`); they are not promoted by this work.

## 2. What Module 4 may rely on now

1. **Read-only User Model inputs** already consumed today: canonical
   `faceShape`, `hairType`, `hairDensity`, `skinTone`, 8-subject facial profile,
   evidence/status/uncertainty fields, journey-gated reuse
   (`journey='hairstyle'|'beard'|'grooming'`).
2. **Existing draft corpus text** for hairstyle/grooming, only as retrieved
   knowledge — no claim of reviewed guidance. Existing D0 findings still apply:
   hair/beard corpus payloads are largely not consumed (M4-1/M4-2).
3. **Conditional rule text** from `rule when/effect` may be read as descriptive
   conditions (e.g. visible brow coverage, beard boundaries, eyewear rim/bridge
   visibility). It must be treated as draft, unreviewed text.
4. **Staged proposals are not production knowledge.** D2/D4 fixtures may use a
   staged snapshot only in isolated tests, as already agreed in D0 Cycle 1.

## 3. What is not available

- No standalone face-characteristic entity or retrieval (RG-01/AD-1); no
  `face_shape`/`jawline`/`cheekbone` records to fetch.
- No reviewed claims, no eligibility, no release authorization; 0 reviewed
  claims remain 0.
- No visual dataset or VisualManifest; rights policy open (DEC-035/KE3).
- No canonical fringe/growth-direction/top-side-back or eyewear frame geometry
  payload (RG-06). These remain claim text only.
- No skin health/medical knowledge and no facial-hair personal record.

## 4. Consumption shape (recommended)

- **D1 DecisionContext**: carry UM attributes as typed values plus
  `unknown/insufficient/outdated` states; never synthesize missing face data.
- **D2 appearance intelligence**: evaluate compatibility as a Module 4 decision
  using UM inputs + reviewed/conditional knowledge; do not query KE5 for a
  "face rule" per shape. If only draft text exists, mark the finding
  provisional and keep explanation traceable to claim conditions.
- **D7 explanations**: cite the visible-zone condition and its limitation;
  never present subjective appearance judgments as facts.
- **D8 quality**: compare baseline vs candidate only on reviewed knowledge;
  expected result for KE5.2 staged drafts is R4 (no demonstrated field
  consumption).

## 5. Contracts to agree (joint)

1. Attribute keys and states consumed from `SharedFacialProfile` stay stable
   (Module 2 contract), including experimental flags and public-projection
   omissions (`forehead` dict values may be absent).
2. If face linked completions are approved, Module 4 reads only the rule/claim
   condition text; no new decision contract is required until a schema/retrieval
   decision (X1) exists.
3. Hair/beard payload keys used by D2 must match KE4.2 supported fields;
   fringe/growth/zones stay out until RG-06 resolves.
4. Any shared file (schema, `corpus.py`, access module, evaluator contract)
   requires joint approval; KE5.1 changes none.

## 6. Known dependencies for later cycles

- X1 face representation/retrieval approval; AD-1 route first, entity only if
  proven necessary.
- RG-06 attribute-detail schema/transform decision (hair zones, fringe, growth,
  eyewear geometry) — joint Module 3/4.
- Reviewer register + professional review before any customer-facing use.
- Visual rights policy + VisualManifest conversion before visuals.
- Identity governance for longer hairstyles/colors/formulas (cycles 2+).

## 7. Handoff statement

Module 4 can proceed with D1/D2 using existing User Model contracts and
read-only draft corpus text with explicit uncertainty. It must not wait for a
face entity, must not treat staged proposals as knowledge, and must not expect
KE5 to supply suitability judgments.
