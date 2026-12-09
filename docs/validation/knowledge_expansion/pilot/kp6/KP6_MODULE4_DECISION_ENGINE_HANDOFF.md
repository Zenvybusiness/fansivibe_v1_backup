# KP6 Founder B Handoff — Module 4 Combined Decision Intelligence

Standalone handoff for a new conversation. Do not re-investigate KE0–KP6.

## Architecture (authoritative)

`docs/backend/DECISION_ENGINE_ARCHITECTURE.md` — five-module system; Module 4 owns combined
decisions. Eight-stage pipeline: ContextBuilder → CandidateGeneration → Filtering → Scoring
→ Ranking → Explanation → Recommendation → Feedback (pluggable per task).
Existing implementation seeds: `backend/app/application/` (assistant, outfits, today,
complete_looks, for_you, discovery, reasoning), `backend/app/domain/services/`
(personalization, candidate_retrieval, ffo_semantic), User Model via `backend/app/domain/`
and repository ports. Module 3 supplies: corpus access (`*_access.py`), evaluators
(`*_intelligence.py`), versioned guidance APIs (dormant).

## D0–D8 packages

D0 expected decision quality & architecture · D1 information resolution ·
D2 appearance intelligence · D3 fashion intelligence · D4 personalization ·
D5 contextual intelligence · D6 recommendation intelligence ·
D7 explanation intelligence · D8 shared decision quality.

For each: existing implementation = legacy pipeline stages above; limitations = pilot
consumption findings (below); inputs = User Model (Module 2), appearance observations,
Module 3 corpus; outputs = typed DecisionContext, candidates, findings, ranked
recommendations, explanations; integration deps = knowledge access contracts and the
dormant guidance DTOs; customer relevance = all recommendation surfaces; restrictions =
published-only knowledge (DEC-032), no synthetic trend evidence, no workbook authority.

## Pilot consumption gaps (M4-1…M4-8, supporting requirements, not the syllabus)

M4-1 garment/grooming construction payload unused → D3; M4-2 hair payload unused by K7
(code constants) → D2/D3; M4-3 footwear payload ignored by K11 subtypes → D3;
M4-4 term claims unconsumed by explanations → D7; M4-5 occasion claims redundant for
findings → D5/D7; M4-6 lifecycle-safe proposal channel → D8; M4-7 formula vs decision
principle split (evidence-graded, feedback-adaptive) → D4/D6/D7; M4-8 accessory
construction unrepresentable → D3 + schema decision.

## Non-negotiable preservation

User Model precedence and explicit corrections; known vs unknown attributes distinctly;
confidence/evidence restrictions (DEC-032/33/34); goals, preferences/exclusions, lifestyle,
budget and context feasibility; existing working customer features unchanged.

## Acceptance scenario pattern

Identical inputs, baseline vs candidate knowledge view (KP3.1R views): attribute each finding
change to an exact field; never credit lifecycle differences; R3 only with demonstrated
consumption; customer eligibility disabled throughout.

## First package after branching

**D0** (if not already completed in the Module 4 track): finalize expected decision quality
and architecture boundaries, then D1 information resolution contracts (typed DecisionContext
from User Model + appearance + knowledge snapshot). Do not pre-build scoring/ranking.

## Ownership boundary

Module 4 owner: resolution, appearance/fashion/personalization/context/recommendation/
explanation/shared decision behavior. Shared with Founder A: schema changes, canonical
identities, knowledge↔evaluator contracts, governance/release, integrated verification.
