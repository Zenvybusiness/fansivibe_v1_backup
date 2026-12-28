# Final Git Publication Plan (Pending Founder Authorization)

Date: 2026-12-28 | Local `main` & locally known `origin/main`: `ae20b747e5019e227e066a2de7958303c04d5953` | **Zero commits/pushes executed.**

1. **Pre-publish safety:** Verify external backup `scratch/backup_fc06a/` (`SHA256SUMS.txt` OK). Run `git fetch origin` (read-only) to confirm remote `origin/main` has not advanced before creating any branch.
2. **Branch strategy:** Create release-candidate branch `rc/v1-consolidation` from `ae20b747` (or current `origin/main` if unchanged). Never force-push.
3. **Secret scan:** Confirm `git diff --staged` excludes `.env`, `.env.staging`, `*.jks`, `*.keystore`, `secrets/`, tokens, and real credentials.
4. **Stage & commit** the 5 logical groups in [FINAL_SOURCE_CONSOLIDATION_MANIFEST.md](file:///home/tony/projects/fansivibe_v1_backup/FINAL_SOURCE_CONSOLIDATION_MANIFEST.md).
5. **Re-verify** CI/local regression on the committed tree, open PR for review, merge to `main` with explicit founder approval (`FC-06B`).
6. **Rollback:** `git revert` on PR merge commit (never force-push or rewrite shared history).
