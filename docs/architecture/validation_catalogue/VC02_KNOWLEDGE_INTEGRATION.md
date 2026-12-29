# VC-02E — Knowledge and Intelligence Integration Contract

**Programme:** Fansivibe Unified Content & Catalogue Architecture V1
**Invariant:** Preserve existing M2 → M3 → M4 → M5 pipeline and D01–D08 production requirements. Do not introduce a competing decision engine.

---

## 1. Integration Flow Across Existing Modules

```mermaid
flowchart LR
    CAT["Published Catalogue\n(Families A-E, rights approved)"]
    M2["M2 User Model\n(goals, prefs, appearance, constraints)"]
    M3["M3 Knowledge System\n(1,013 merged docs: 61 published, 9 reviewed, 943 draft)"]
    M4["M4 Decision Engine\n(retrieval, compatibility, feasibility, ranking, explanation)"]
    M5["M5 Quality System\n(gates, groundedness, honesty checks)"]
    UI["Home / Discover / AI Stylist / Wardrobe / Profile"]

    CAT -->|"read-only published adapter"| M4
    CAT -.->|"catalogue_knowledge_mappings\n(never alters M3 status)"| M3
    M2 --> M4
    M3 -->|"only is_published / is_customer_evidence"| M4
    M4 --> M5
    M5 --> UI
```

---

## 2. Field-to-Decision-Engine Mapping

| Catalogue Data | Target Module | Existing Service / Contract | Use in Intelligence | Status |
|---|---|---|---|---|
| `primary_category`, `primary_subcategory`, `prod_colors`, `prod_materials`, `prod_fit`, `prod_pattern`, `prod_formality`, `prod_seasonality` | M4 Candidate Retrieval | `backend/app/application/candidate_retrieval.py`, `ProductFilterCriteria` | Hard filtering, neutrality on missing attributes, attribute matching | READY (existing) |
| `off_price`, `off_currency`, `off_in_stock`, `off_last_checked_at` | M4 Feasibility & Budget | `backend/app/domain/services/candidate_filters.py` | Strict budget enforcement; stale/missing prices treated as unverified (never assumed affordable) | READY (existing) |
| `canonical_doc_ids` via `catalogue_knowledge_mappings` | M3 Resolution | `backend/app/data/ffo/corpus.py`, `catalog_concept_matcher.py`, `ffo_bridge.py` | Grounds concepts, rules, and explanations in existing M3 docs | PARTIAL (needs mapping table) |
| `app_length_band`, `app_texture_compat`, `app_density_req`, `app_maintenance_level`, `app_change_level` | M4 Hair/Beard Suitability | `hairstyle_evaluation.py`, `grooming_evaluation.py` | Matches against M2 appearance context & maintenance tolerance | PARTIAL (needs published Family B adapter) |
| `look_occasion_context`, `look_climate_suitability`, `look_component_refs` | M4 Complete Looks | `complete_looks.py`, `outfit_compatibility.py` | Surfaces curated outfits alongside dynamically assembled looks | PARTIAL (needs `look_components` join) |
| `edu_steps`, `edu_do_list`, `edu_dont_list`, `edu_frequency` | M4 / AI Stylist Grounding | `*_guidance.py` routers, `grounded_explanations.py` | Provides practical checklists & routines when user asks AI Stylist | MISSING (needs Family D retrieval adapter) |
| `trd_scope`, `trd_season_window`, `trd_stage`, `trd_evidence_confidence` | M4 Trends | `trends.py`, `DEMAND_SIGNAL_AVAILABLE = False` | Supplies qualitative, cited observations without fake virality/popularity | PARTIAL (needs Family E adapter) |
| `m4_personal_fit_score` | M5 Output Only | `recommendation_intelligence.py` | Computed live per user; **never** stored on catalogue entries | READY (existing) |

---

## 3. Preserved Non-Negotiable Governance Rules

1. **Evidence eligibility:** M4 only consumes M3 documents satisfying `corpus.is_customer_evidence(doc)` and `corpus.is_published(doc)`. Draft M3 docs (currently 943 in merged overlay) are strictly invisible to customer-facing ranking and explanations.
2. **Publication isolation:** Publishing a catalogue entry in Families A–E **never** auto-publishes, approves, or upgrades any linked M3 document.
3. **Overlay status drift:** Five docs (`term-fitted-top`, `term-oxford-shirt`, `term-pleated-trousers`, `term-trench-coat`, `term-wide-leg-jeans`) are `published` in the authoritative archive (489 docs) but `draft` in the `dev_knowledge` overlay (1,013 merged docs). Until reconciled by founders, treat them conservatively per the active environment's M3 root.
4. **POL-14 physical-fit restrictions:** No catalogue entry or editorial copy may assert guaranteed physical fit, body-shaping promises, or fabricated garment measurements.
5. **Explicit exclusions:** User dislikes, allergies/sensitivities, religious/cultural exclusions, and avoided categories in M2 always override catalogue promotion.
6. **Strict budget constraints:** Items with `off_price` above the user's strict budget are excluded from budget-constrained answers. Items with missing/stale prices are excluded from "under ₹X" guarantees.
7. **Unknown-information handling:** Missing material, ingredient, density, or hair-texture compatibility stays `unknown` (neutral) — never guessed or defaulted optimistically.
8. **Privacy & ownership isolation:** `wardrobe_items`, `saved_looks`, and `user_attribute_history` remain strictly owner-scoped (`OW-1`). Public catalogue entries never contain customer data.
9. **Consent & learning policies:** `feedback_events` and `discovery_events` respect existing user learning/privacy controls (`learning_controls.py`, `privacy_controls.py`).

---

## 4. Unsupported / Incomplete Connections (Explicit)

- No automated ingestion from `catalogue_knowledge_mappings` to `ffo_bridge` runtime cache yet.
- Family D (Educational Guides) and Family E (Manual Trend Observations) are not yet indexed by `candidate_retrieval.py`.
- `m4` personalized scoring for **Color Palettes** (Family B) currently relies on general undertone rules (`color_intelligence.py`) because curated palette entries do not yet exist in PostgreSQL.
