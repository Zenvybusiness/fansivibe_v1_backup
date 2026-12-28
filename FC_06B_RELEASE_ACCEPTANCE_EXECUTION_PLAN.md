# FC-06B — Release Acceptance Execution Plan (Ordered Dependencies)

Date: 2026-12-28 | **Do NOT execute until founder authorizes each external gate.**

1. **Founder scope/infra decisions:** `FDR-10` (hosting/DB/budget/SLOs), `FDR-06` (prod AI model), `FDR-09` (Linux-only vs Windows), `FDR-11` (entity/jurisdiction/legal review).
2. **Git consolidation & publication:** Execute [FINAL_GIT_PUBLICATION_PLAN.md](file:///home/tony/projects/fansivibe_v1_backup/FINAL_GIT_PUBLICATION_PLAN.md) (`git fetch`, branch, secret scan, 5 logical commits, PR review, merge).
3. **Environment config:** Sanitize staging env (`tryon=off`, `enabled=false`, strip R2 endpoint whitespace, explicit `qwen3-vl:4b-instruct`), provision prod secret manager & TLS/DNS/WAF.
4. **Isolated live R2 acceptance:** Run [R2_STAGING_ACCEPTANCE_REGISTER.md](file:///home/tony/projects/fansivibe_v1_backup/R2_STAGING_ACCEPTANCE_REGISTER.md) on isolated staging bucket.
5. **Production AI model acceptance:** Run approved reasoning/vision smoke & latency checks on target prod hardware/provider.
6. **Authorized staging deployment & monitoring:** Deploy canary stack, verify Prometheus alerts, on-call owner, and staging load test.
7. **Encrypted backup & recovery rehearsal:** Execute `FD-P04D-01` daily off-site backup + restore verification with deletion reconciliation.
8. **Mounted browser & physical device QA:** Run headless browser E2E, physical Android/iOS camera (`J23`), TalkBack, VoiceOver, and macOS/Xcode iOS build & signing.
9. **Legal & store submission prep:** Publish Privacy Policy, Terms, account-deletion web URL, Play Data Safety, App Store Privacy labels, `PrivacyInfo.xcprivacy`.
10. **Final gate sign-off & launch:** Reconcile `PG01–PG16`, obtain explicit `FDR-02` / `PG16` production deployment & public release approval.
