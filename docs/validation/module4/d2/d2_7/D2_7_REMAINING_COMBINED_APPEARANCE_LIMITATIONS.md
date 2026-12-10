# D2.7 — Remaining Combined Appearance Limitations

1. **Real Cross-Domain Knowledge Blocked:** All K6/KE5/KE6/KE7/KE8/KE9A knowledge documents remain `draft` (`provenance.confidence: null`, 0 K4 reviews), and all 7 K8–K14 production gates remain `None`.
2. **No Hair–Beard Harmony Formula:** `rule-general-grooming-combined-appearance` is `draft` and qualitative-only; no executable hair–beard balancing rule exists.
3. **Unresolved Policies:** `APP-01` through `APP-08` and `POL-13`, `POL-14`, `POL-15`, `POL-17`, `POL-18`, `POL-19` remain inactive/blocked.
4. **Non-Additive Maintenance:** Hairstyle and beard maintenance durations cannot be summed without supported unit/overlap semantics (`POL-18`).
5. **No Production TrustAnchor or Customer Activation:** `evaluate_combined_appearance_internal` is internal/test-only and not wired to any FastAPI router, production ranking, or Flutter screen.
6. **Database-Dependent Tests Skipped:** 31 pre-existing DB-fixture tests skip when `FANSIVIBE_TEST_DATABASE_URL` is not set.
