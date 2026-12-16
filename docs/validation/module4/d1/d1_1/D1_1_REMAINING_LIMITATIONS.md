# D1.1 — Remaining Limitations

1. **No Precedence Resolution (Deferred to D1.2):** D1.1 represents existing User Model, evidence, and request fields in an immutable snapshot; it does not resolve conflicts between manual corrections, vision estimates, stale observations, or durable vs temporary request overrides.
2. **No Consumer Migration (Deferred):** Existing evaluators (`analysis_rules`, `grooming_rules`, `personalization`, `outfits`, `today`, `engine`) still read their existing task-specific inputs. Compatibility adapters are provided, but consumers are not migrated in D1.1.
3. **Open Policy Restrictions Preserved:**
   - `POL-15` / `POL-19` (G4 goals, pattern/garment-category enforcement, boundaries) remain un-enforced.
   - `POL-09` / `POL-17` / `POL-18` (lifestyle/budget/weather/activity request precedence) remain open.
   - `POL-11`..`POL-14` / `APP-01`..`APP-08` (detailed face/hair/beard/skin/body scoring/size conversion) remain open.
   - `POL-20` (behavioral learning retention/erasure/provenance) remains partial.
4. **Disabled Attribute History:** `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False` remains enforced; `HistoryAndLearningSnapshot` strips history records when disabled.
5. **Dormant Knowledge Guidance:** K8–K14 production gates remain `None` / dormant; `KnowledgeMetadataSnapshot` enforces `published_only_enforced=True` and `customer_guidance_eligible=False` without verified approval receipts.
