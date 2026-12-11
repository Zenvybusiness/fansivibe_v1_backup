# D1.2 — Remaining Policies and Limitations

1. **Unresolved Decision Policies Preserved Inactive:**
   - `POL-01`..`POL-06` (attribute history): `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False` remains enforced; no history records read or reconstructed.
   - `POL-09` / `POL-17` / `POL-18` (request budget/weather/activity vs persistent lifestyle precedence): kept separate without combining or converting currencies.
   - `POL-11`..`POL-14` / `APP-01`..`APP-08` (detailed face/hair/beard/skin/body scoring and size conversion): not activated.
   - `POL-15` / `POL-19` (G4 goals, pattern/garment-category enforcement, boundaries): preserved as-is and flagged in `ResolutionTrace.unresolved_policies`.
   - `POL-20` (behavioral learning retention/erasure/provenance): E7C cutoff enforced; undated signals excluded under cutoff.
2. **Knowledge Retrieval Deferred (D1.3):** `ContextBuilder` preserves `KnowledgeMetadataSnapshot` as non-authoritative descriptive metadata; all K8–K14 production gates remain `None` (`dormant_fail_closed`).
3. **Consumer Migration Deferred (D1.4+):** Existing evaluators (`analysis_rules`, `grooming_rules`, `occasion_practical_guidance`, `engine`) are unchanged.
