# KE6 founder approval record · Bulk update activation

**Status: operational preparation recorded 2026-12-12 (DEC-043); live installation pending elevated administrator and steward actions.** The founder authorized execution of the approved GG3-O3 protected KE6 bulk-update installation and protected dry-run. Approvals are recorded under the DEC-039/040/041/042 convention (founder-communicated approvals, no individual signatures attributed). This record authorizes installation, the 21-update protected dry-run and the review of its exact plan only. Staging, publication, customer eligibility, release and schema or identity changes remain separately gated; the exact protected dry-run plan requires separate approval before commit.

> **Amendment A1 (joint approval recorded 2026-12-12; effective).** Replaces the steward `DESKTOP-44O4PBE\shankar` (Windows error 1326) with `DESKTOP-44O4PBE\fansivibe_steward`. Both founders and the applicable shared-contract owners approved on 2026-12-12 (recorded under the DEC-039/040/041/042 convention). See `KE6_STEWARD_APPOINTMENT_AMENDMENT_A1.md`.

| Field | Approved value |
| --- | --- |
| Decision reference and effective approval timestamp | `DEC-043`, accepted 2026-12-12 |
| Founder A and Founder B sign-off and applicable shared-contract owner | The founder communicated that the required Founder A, Founder B and applicable shared-contract owner approvals were obtained for the exact 21-document KE6 bulk-update scope. Recorded without attributing individual signatures, dates or professional review (DEC-039/040/041/042 convention). |
| Steward Windows account, SID and approved certificate thumbprint/public modulus | Originally `DESKTOP-44O4PBE\shankar`, SID `S-1-5-21-3572715991-871206363-73740502-1003`; superseded by Amendment A1. Certificate thumbprint and RSA public modulus are generated in the steward session and pinned into the config before signing (not stored here). |
| Steward appointment amendment A1 (joint approval recorded 2026-12-12; effective) | Effective steward `DESKTOP-44O4PBE\fansivibe_steward` (SID assigned at creation). Joint approval from both founders and the applicable shared-contract owners communicated 2026-12-12. Writer, operator, scope and hashes unchanged. See `KE6_STEWARD_APPOINTMENT_AMENDMENT_A1.md`. |
| Dedicated writer Windows account and SID | `DESKTOP-44O4PBE\fansivibe_writer`; SID assigned at creation by the elevated administrator and recorded in the installation receipt. Least privilege; no administrative group. |
| Operator Windows account and SID | `DESKTOP-44O4PBE\user`, SID `S-1-5-21-3572715991-871206363-73740502-1002`. |
| Registry ID and revision, grant ID and revision, revocation reference | Registry `KE6-HAIR-STAGING` revision 1; grant `KE6-HAIR-STAGING-G1` revision 1; revocation reference `REV-KE6-HAIR-STAGING-G1`. |
| UTC validity start and end | `2026-12-12T00:00:00Z` to `2026-12-19T00:00:00Z` (7 days). |
| Protected installation, registry packet, staging root and runtime paths | InstallRoot `C:\ProgramData\Fansivibe\KnowledgeIngestion`; CodeRoot `<InstallRoot>\code\backend`; RegistryPath `<InstallRoot>\registry\ke6_hair_staging.registry.json`; RootPath `<InstallRoot>\staging\root`; ConfigPath `<InstallRoot>\config\bootstrap.json`; shared prep root `C:\ProgramData\Fansivibe\gg3o3_prep` with `tools\`, `inputs\`, `signing\`, `admin\`; prepared config `C:\ProgramData\Fansivibe\gg3o3_prep\signing\gg3o3_config.psd1`; signed packet `C:\ProgramData\Fansivibe\gg3o3_prep\signing\registry.packet.json`; scope CSV shared copy `C:\ProgramData\Fansivibe\gg3o3_prep\inputs\KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv`; Python `C:\Program Files\Python313\python.exe`. |
| Approval to stage the exact protected dry-run plan | Pending the exact protected dry-run plan ID; separate explicit approval required before `commit`. |

Scope is the exact 21 document IDs in `KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv`, all existing KE6 terms from `02_Hairstyles`. Scope CSV SHA-256 is `a8ea531f9788e2359dc7c00d633a237fccd2818d2c49e3784044c901420fd1b6`. The update-only workbook SHA-256 is `d3bdf5a07de7499744cfa2e0ab0a2daf2f90077abebd01e98a48d6ee32b7cfc5`. The claims CSV SHA-256 is `97fd060c02fc079fe23106cf64fa6ff8ec1d013cf023eda535dd5c7bd6b54166`. The base manifest's internal digest is `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`.

The steward signs and revokes the exact grant. The administrator installs authenticated registry bytes and trust pins. The dedicated writer reads the registry and code, reads its protected receipt key, and writes only isolated staging output. The operator may read the public writer pin, submit the pinned inputs and request the approved commit and identical retry. All three SIDs must differ. The grant has no allocations. Review, publication, eligibility, release and schema changes are excluded. The founder record pins the input file hashes, and the operator checks them before submitting. The launcher binds the actual input bytes to the protected plan.

## Administrator, steward and operator commands (wrapper runbook)

All roles use one orchestrator, `scripts/gg3_o3_windows/gg3o3.ps1`, with `-Role` and `-Action`. It reuses the existing GG3-O3 scripts; it does not add a second ingestion path. Shared prep lives under `C:\ProgramData\Fansivibe\gg3o3_prep` (`tools\`, `inputs\`, `signing\`, `admin\`); the prepared config is `signing\gg3o3_config.psd1`.

1. Elevated Administrator, from the repository's `scripts/gg3_o3_windows`:
   ```powershell
   .\gg3o3.ps1 -Role Admin -Action Provision
   ```
   Creates the writer account if absent (never resets it), grants `SeBatchLogonRight`, copies trusted tools and pinned inputs, seeds the prepared config, sets prep ACLs, and creates the receipt key once (reused on retries). Pass `-DatasetDir <dir>` to override the default KE6 source folder; `-ResetConfig` reseeds the config.

2. Steward, in the approved steward session (from `C:\ProgramData\Fansivibe\gg3o3_prep\tools`):
   ```powershell
   .\gg3o3.ps1 -Role Steward -Action Sign -Thumbprint <approved certificate thumbprint>
   ```
   Seals the certificate modulus into the prepared config, then signs and writes `signing\registry.packet.json`. The signing procedure refuses if the grant window is inactive. Amendment A1 (effective) sets the steward principal to `fansivibe_steward`; run this in the `fansivibe_steward` session.

3. Elevated Administrator, from the repository:
   ```powershell
   .\gg3o3.ps1 -Role Admin -Action Install
   .\gg3o3.ps1 -Role Admin -Action StartTask
   ```
   `Install` compares the prepared config against the trusted repo baseline (except the steward modulus), checks the grant window, verifies the signed packet, copies code and packet, runs `install-acls.ps1` and `install-bootstrap.ps1`, re-registers the writer task (retry-safe), runs `verify-install.ps1`, and checks live ACLs. `StartTask` re-checks live ACLs before starting the on-demand task.

4. Operator, in the non-elevated operator session:
   ```powershell
   .\gg3o3.ps1 -Role Operator -Action DryRun
   .\gg3o3.ps1 -Role Operator -Action Commit -PlanId <explicitly approved plan id>
   ```
   Verifies the pinned input bytes, emits the base manifest and checks its digest, then calls the protected launcher. `Commit` is refused without `-PlanId`.

No credential, private key or signature is stored in the repository; the writer credential is requested interactively only for task registration. Nothing stages data until the exact protected dry-run plan is separately approved.

After an authorized commit, require exactly 21 isolated draft records and authenticated receipt/manifest files. Require retry status `existing` for the same plan. Compare Views A/B/C and verify the prior KE5 staged Caesar, corpus and customer digests. Stop on any disagreement. This record contains no credential, private key, signature or live grant.

Recorded 2026-12-12 under DEC-043. Repository-side verification: the four frozen inputs match their pinned SHA-256 hashes, the base manifest reproduces digest `e6319031…1e30`, the canonical unsigned grant body binds 21 scopes and grant `KE6-HAIR-STAGING-G1`, and the GG3-O2/GG3.3 launcher suites pass 50/50. Installation and the protected dry-run remain unexecuted pending the elevated administrator and steward sessions above.
