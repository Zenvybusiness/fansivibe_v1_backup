# KP1.2 Batch 02 Research Report (8 records)

Status: **Research-stage collection complete for all 8 authorized records; not staged, not reviewed, not published.** Workbook:
`KP1_BATCH02_KNOWLEDGE_COLLECTION.xlsx`. Read-only dry-run (no staging): **8 update proposals, 15 evidence sidecar rows, 9 claims attached, 3 held, exit 0**. Batch 01 artifacts and staged batch `932a938a4d95f755` untouched.

## Per-record summary (existing → newly collected)

- **C1 fitted-top** (`term-fitted-top`, published v1): existing fit=“fitted”, category/subcategory preserved. Collected: construction (darts/seams/side panels, ease depends on stretch). Silhouette left UNKNOWN. Fit label explicitly not treated as physical fit.
- **C2 coat** (`term-coat`, draft v1): existing definition preserved. Collected: construction (sleeves, center-front closure, worn over clothes, subtype variation), length (may be long or short), sleeve. Material UNKNOWN; formality RG-06 blocked.
- **C3 blouse** (`term-blouse`, draft v1): existing definition preserved. Collected: construction (loose-fitting, gathered, collar/sleeves/ruffle possibilities, tailoring for closer fit). Neckline/collar and pattern UNKNOWN.
- **C4 black** (`term-black`, draft v1): existing neutral family/temperature/NEUTRAL relationship preserved unchanged. Collected (collection-only, sidecar): achromatic maximum-darkness descriptor with standard coordinate #000000. No suitability inference.
- **C5 charcoal** (`term-charcoal`, published v1): existing grey family preserved. Collected (sidecar): dark off-gray, blue-cast ISCC-NBS swatch #36454F recorded as a *swatch*, not a garment specification; shade variation acknowledged.
- **C6 commuting** (`term-occasion-commuting`, draft v1): rich existing practical payload **corroborated only** (mode-dependent layering, packable weather protection, secure pockets). No values replaced.
- **C7 date** (`term-occasion-date`, draft v1): existing payload **corroborated only** (venue/activity-dependent formality ladder). No values replaced.
- **C8 silk-tie** (`term-silk-tie`, published v1): existing material/subcategory/formality preserved; `materials` filled with the same existing value "silk". Construction knowledge (bias cut, interlining, 3/5/7-fold) recorded **in claims only** because no accessory construction transform is implemented — flagged for KP2.2 focused verification before any field ingestion.

## Claims

12 collection claims (`KP1_BATCH02_CLAIM_EVIDENCE_MATRIX.csv`): **9 attached** as provisional `draft-*` claims with registry-resolved evidence; **3 held**:
B2-C10 “all silk ties are formal” (weave-dependent, unsupported as universal),
B2-C11 “black suits everyone” (unsupported subjective),
B2-C12 “all coats are warm and waterproof” (explicitly contradicted by EV-9021).
No authoritative claim IDs assigned; no professional review claimed.

## Sources

15 evidence entries EV-9020…9034 (`KP1_BATCH02_EVIDENCE_REGISTER.csv`): dictionaries (Cambridge/Oxford/Collins), museum and vocabulary authorities (CAMEO/MFA, Getty AAT), tertiary encyclopedia excerpts, and clearly-labeled commercial/editorial industry sources. **All are search-indexed excerpts only** this session (Wikipedia direct fetch remained rate-limited; not retried per instructions). No source was promoted to full inspection; no access restriction was bypassed.

## Field/representation limitations

- RG-06 holds preserved: garment/occasion formality, accessory construction path, hair zones.
- Color payload fields beyond name/semantic_family remain sidecar-only.
- Existing evaluators do not consume the newly collected payload fields (KP3.1/KP3.1R findings unchanged); they are retained as Module 4 inputs (D2/D3/D5/D7).

## Review requirements

Every attached claim requires the domain reviewer from the matrix (garment ×4 classes, color ×2, occasion ×2, accessory/textile ×1). No reviewer is assumed available. Details: `KP1_BATCH02_REVIEW_REQUIREMENTS.md`.

## Binding

Reused `KP0_base_binding_manifest.json` (`e6319031…`, corpus `6836d8e7…`) without regeneration; no drift detected (`KP1_BATCH02_BASE_BINDING_REFERENCE.md`).
