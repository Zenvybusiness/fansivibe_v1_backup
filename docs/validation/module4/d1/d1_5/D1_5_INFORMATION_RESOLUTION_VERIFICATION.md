# D1.5 Information Resolution Verification

## Verified Resolution Rules (`ContextBuilder` in `context_builder.py`)

1. **Confirmed vs Explicit Correction Separation:** `explicit_corrections` records only actual correction events (`entry_method == "explicit_correction"`, `source == "manual_correction"`, or `event_kind == "correction"`). Pure user confirmations remain `confirmed` without being conflated into corrections.
2. **User-Protected Precedence:** Manual/confirmed stored values (`_PROTECTED_SOURCES = {"user", "manual_correction"}`, `confirmed_by_user=True`) override conflicting `FacialAttributeEvidence` / `HairBeardObservations` / `SkinBodyObservations`, while recording `has_conflict=True` and `alternate_value`/`alternate_source` in `FieldResolutionTrace`.
3. **Inferred Observation Boundaries:** Unconfirmed usable observations retain their non-confirmed status (`usable_observation_selected_unconfirmed`) and are never auto-promoted to `confirmed`. Outdated or insufficient-evidence observations are not selected.
4. **Unknown, False, Zero, and Empty Collections:**
   - Missing/unknown confidence stays `None` (never fabricated).
   - `False` (`beard_present=False`, `cowlick_present=False`) and `0` (`min_budget=0.0`, `daily_styling_minutes=0`) remain valid values.
   - Explicit empty collections `()` remain distinct from `None` (unset) and suppress legacy fallback.
5. **Beard Absence Atomic Clearing:** `beard_present=False` atomically clears all 7 `BEARD_DETAILS` in `BeardGroomingSnapshot` and records `is_explicitly_cleared=True` in `ResolutionTrace.fields`, preventing stale `legacy_appearance` revival.
6. **Derived Body Proportions:** `compute_body_proportions` derives proportions solely from resolved measurements, preserving input provenance without fabricating missing measurements.
7. **Legacy Source Contract Difference (Task L Finding):** `ContextBuilder` normalizes `skin_tone` and `body_type` against canonical `_STYLE_SCALARS` (`w00..w05`/`c00..c05` and `slim`/`average`/`curvy`/`plus`). Legacy `UserContext.face` / `AppearanceProfile` free-text strings such as `"warm"` or `"athletic"` are rejected as invalid scalar codes and become `None` — classified as a **legacy source contract difference**, not a `ContextBuilder` mapping defect.
