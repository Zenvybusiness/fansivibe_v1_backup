# INT-SYNC-01 preparation

## Repository state

Local main is dafe77e8f737cbd327955ad69ce4aee8ec1b4967. Upstream origin/main was fetched and remains c11adc3559e04911619b0ae252df3e444f7ae18e. Local is zero ahead and five behind. No merge or rebase is active. The index is clean. There are 51 modified tracked files and untracked development files, reports, screenshots, logs, archives and a Windows shortcut. Existing registrations include the original project, the Wardrobe worktree and a prunable detached Profile worktree. All were preserved.

## Recovery

The local recovery directory is C:\Users\user\AppData\Local\Temp\fansivibe_int_sync_01_ww1jlk6q. Keep it protected and local. recovery.zip contains 152 manifest entries including working bytes, separate staged and unstaged binary patches, Git index, status and commit IDs. SHA-256 is 2f0c360a1adf30300749e036bf298e36394e5b97be77d1dea6d4d69408c6d59b. ZIP integrity, every manifest hash and working-file byte equality were verified. A separate approved_references.zip contains six approved Wardrobe reference files and verified SHA-256 hashes. The machine shortcut was excluded. The archive requires the existing Git object database for the committed baseline. Existing checkpoints remain in place.

## Remote inventory

The following commits are remote only. [Remote commit file inventory](REMOTE_COMMIT_FILES.md) lists every changed path and both parent comparisons for the merge.

- 2b514ed changes Try-On screen composition and adds three step widgets, with journey, flow, compatibility and pagination tests. Review consent and job recovery.
- fc3d7d7 merges Profile and Try-On work with broad changes to backend analysis, outfits, user context, privacy, Wardrobe, Profile, Home, Discovery and shared services. Review both parents using git show -m. Much of this work already exists locally.
- 719a005 resolves conflict regions in backend imports, outfit composition, saved looks and Wardrobe, and changes Wardrobe tests. Local fixes include additional guarded enrichment and test interactions.
- 39cbcfc changes app configuration, Discovery and two tests. Coordinate environment settings with Linux.
- c11adc3 rebuilds Outfit Builder screens and widgets, adds a reference image and changes Builder, generation and swap tests. Preserve mandatory anchors and numeric progress semantics.

## Overlapping files

Flutter paths below are relative to newproject/flutter_application_1. Each row compares local HEAD, working bytes and origin/main. The recommendations require review during the future integration. No implementation files were changed in this stage.

| File | Local and remote changes | Classification and preservation | Verification |
| --- | --- | --- | --- |
| CURRENT_STATE.md | Local INT-02A and Wardrobe records, remote integration records | Manual. Append both histories with actual results. | Marker scan and state review |
| backend/app/api/routers/outfits.py | Both retain draft request and score semantics imports | Automatically compatible. Keep both imports. | Wardrobe API and outfit tests |
| backend/app/application/analysis.py | Both retain shared facial profile and privacy imports | Automatically compatible. Deduplicate imports and preserve owner gate. | Analysis and privacy tests |
| backend/app/application/outfits.py | Local guarded enrichment and confirmed preferences, remote deterministic conflict resolution | Cross-developer coordination. Preserve mandatory anchors and deterministic reasons, review optional enrichment. | D3–D5, swap and consumer tests |
| lib/features/outfit_builder/presentation/widgets/outfit_builder_widgets.dart | Local numeric progress semantics, remote new Builder components | Manual. Carry numeric semantics into new components. | Builder, event and swap tests |
| lib/features/profile/presentation/saved_look_details_screen.dart | Local planning and grooming share, remote saved-look action resolution | Cross-developer coordination. Retain both actions and eligibility. | Saved-look hydration, planning and grooming tests |
| lib/features/wardrobe/presentation/wardrobe_screen.dart | Local adaptive screens, remote cleanup of conflict code | Manual. Preserve WD-UI-03 sections, ownership and refresh. | D2, lifecycle and auth isolation |
| lib/features/wardrobe/presentation/widgets/wardrobe_widgets.dart | Local cards and full wear summary, remote helper and card changes | Manual. Preserve approved proportions and truthful summary. | Wardrobe render and wear summary |
| test/assistant_screen_test.dart | Both update Wardrobe navigation expectations | Automatically compatible. Retain route and duplicate key checks. | Assistant navigation |
| test/clothes_test.dart | Both update illustration and Add interactions | Automatically compatible. Retain reload and no fabricated photo checks. | Clothes suite |
| test/guest_phase2_test.dart | Local Wardrobe labels, remote guest test updates | Manual. Preserve local persistence and zero network calls. | Guest phase 2 |
| test/outfit_builder_screens_test.dart | Local anchored test double, remote redesigned screens and expectations | Manual. Preserve required garment IDs across the new flow. | Builder and anchor handoff |
| test/p5_2f_digital_wardrobe_test.dart | Corresponding Wardrobe expectation changes | Automatically compatible. Confirm equivalent assertions. | Digital Wardrobe P5.2F |
| test/wardrobe_insight_test.dart | Local header and card checks, remote wider test changes | Manual. Retain nonblocking and no fabricated insight checks. | Insight suite |
| test/wardrobe_screen_test.dart | Local header, filters and counts, remote test rewrites | Manual. Retain count, filter and navigation checks. | Wardrobe screen |
| test/wardrobe_wear_capture_test.dart | Both scroll to controls and adjust timing | Automatically compatible. Preserve idempotency and failure checks. | Wear capture |
| test/wardrobe_wear_summary_test.dart | Local heading changes, remote summary test changes | Manual. Keep pending, null and populated checks. | Wear summary |

No new product decision is identified for the automatic rows. Escalate any behavior change discovered in manual review. Cross-developer rows require coordination before choosing behavior. The automatic classification means compatible intent, with final content verification still required.

Git-normalized working contents are identical to origin/main for the outfits router and analysis application file. The other 15 overlapping files differ. Identical content requires no reconciliation. No founder product decision is currently identified, provided the approved behaviors in the matrix are retained. Escalate any incompatible product or architecture choice to the founder.

## Preservation and risks

Retain Wardrobe F01–F14 and J01–J14, D1–D5 and WD-UI-03, Profile and Style DNA, Home, Discovery, AI Stylist and Try-On. Retain shared user context, learning, fashion knowledge, decision engine, authentication, ownership, privacy, mandatory garment selection and existing API and persistence contracts. Preserve INT-01 combined implementations and INT-02A navigation, numeric progress semantics and backend guards. These requirements need verification after integration. Remote-only files and local-only files should also be reviewed for dependencies.

## Proposed operations after separate approval

Coordinate a short integration window with the Linux developer and pin the remote SHA. Verify the recovery archives and pause competing edits. Recheck git status and git fetch origin, then compare git rev-parse origin/main with the pinned SHA. Stop and refresh the comparison if it changed.

After approval for a local checkpoint commit, review git diff and git diff --cached, stage only reviewed development paths with git add -- <paths>, and commit the checkpoint. Exclude secrets and review generated artifacts separately. Integrate the pinned SHA with git merge --no-commit <pinned-sha>. Resolve overlaps using the matrix. Review git diff --cached, git diff --check and git status before committing the merge. These commands are proposed only.

If a merge is active and must be abandoned, verify the checkpoint and use git merge --abort after approval. Recover archived files and patches into a separate recovery location for comparison. If already committed, coordinate a reviewed revert. Avoid overwriting working files. Recheck the remote before any separately authorized push.

### Command sequence for a separately approved integration

Run from the original repository in PowerShell. These commands are proposed only. Before staging, create and review a UTF-8 path list outside the repository named reviewed-paths.txt in the recovery directory, containing only individually approved paths. Exclude secrets, machine shortcuts and unnecessary generated artifacts. Preserve excluded files in the recovery archive. Do not proceed with remaining dirty files that would be overwritten by the merge.

```powershell
git status --short --branch
git fetch origin
git rev-parse HEAD
git rev-parse origin/main
Get-FileHash 'C:\Users\user\AppData\Local\Temp\fansivibe_int_sync_01_ww1jlk6q\recovery.zip' -Algorithm SHA256
git diff --check
git diff --cached --stat
```

Stop unless HEAD and the fetched remote match the recorded SHAs, the backup hash matches, the index is understood and both developers agree on the integration window. Review all working changes and the proposed checkpoint contents before authorizing a local commit.

```powershell
$ReviewedPaths = Get-Content -LiteralPath 'C:\Users\user\AppData\Local\Temp\fansivibe_int_sync_01_ww1jlk6q\reviewed-paths.txt'
git add -- $ReviewedPaths
git diff --cached --stat
git diff --cached --check
git diff --cached
git status --short
```

Only after reviewing the staged content and obtaining approval for the checkpoint commit

```powershell
git commit -m "Checkpoint reviewed Windows development before synchronization"
git status --short
git fetch origin
git rev-parse origin/main
```

If the working tree is safe for integration and the remote still equals the pinned SHA, the proposed merge is

```powershell
git merge --no-ff --no-commit c11adc3559e04911619b0ae252df3e444f7ae18e
git status --short
git diff --name-only --diff-filter=U
```

Resolve and review each overlap against the matrix with the Linux developer. Stage only reviewed resolutions using git add with their explicit paths. Then inspect

```powershell
git diff --cached --stat
git diff --cached --check
git diff --cached
git status --short
```

Complete targeted verification and obtain approval before the merge commit. If integration must be abandoned while the merge is active, confirm the checkpoint and obtain approval before running git merge --abort. Retain the external archive for recovery. No push is proposed without separate authorization.

## Verification and readiness

The last full Flutter run had 2,565 passed, 60 failed and four skipped before narrow outfit corrections. Focused backend tests passed 89 with two skipped and 11 consumer tests passed. The full backend run collected 5,390 and stopped at 45%. PostgreSQL, live Ollama and native acceptance remain open. No full regressions were rerun for this preparation.

After integration, run targeted Profile navigation and saved-look tests, Wardrobe D1–D5 and UI tests, Builder anchor and semantics tests, Try-On journeys, Home and Discovery tests, and backend analysis, outfit and privacy tests. Then analyze, build web and run consolidated offline regressions. Review results with the Linux developer.

Ready for founder review of INT-SYNC-02. Actual synchronization and INT-02B remain pending.
