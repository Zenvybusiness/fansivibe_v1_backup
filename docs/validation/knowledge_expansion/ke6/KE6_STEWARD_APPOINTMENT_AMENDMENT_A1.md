# KE6 GG3-O3 steward appointment amendment A1 (approved)

**Status: APPROVED AND EFFECTIVE 2026-12-12.** On 2026-12-12 the founder communicated joint approval of Amendment A1 from both founders and the applicable shared-contract owners. Recorded under the DEC-039/040/041/042 convention, without attributing individual signatures, dates or professional review. The effective steward is `DESKTOP-44O4PBE\fansivibe_steward` (SID assigned at creation). Execution remains limited to the steps below; staging, publication, customer eligibility, release and Git commits stay separately gated. The former `shankar` account is not reset or modified.

## Reason

Interactive and standalone Command Prompt authentication to the appointed steward `DESKTOP-44O4PBE\shankar` (SID `S-1-5-21-3572715991-871206363-73740502-1003`) repeatedly fails with Windows error 1326. The existing `shankar` account is not reset, modified or investigated further. The approved replacement is a dedicated, least-privilege local steward account.

## Approved replacement

| Field | Effective value |
| --- | --- |
| Steward account | `DESKTOP-44O4PBE\fansivibe_steward` |
| SID | Assigned at creation by the elevated administrator; recorded after creation |
| Privilege | Standard local user, member of `Users` only; must not be a member of `Administrators` |
| Certificate | Self-signed RSA-3072/SHA-256 in `Cert:\CurrentUser\My` of the steward session; thumbprint and modulus pinned by the signing step |
| Writer | `DESKTOP-44O4PBE\fansivibe_writer` unchanged (account, password and receipt key preserved) |
| Operator | `DESKTOP-44O4PBE\user` unchanged |

The three principals remain distinct SIDs; `Read-Config` enforces steward != writer, steward != operator and writer != operator.

## Unchanged frozen inputs and grant

- Exact scope: 21 existing hairstyle updates from `KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv`.
- Scope CSV `a8ea531f9788e2359dc7c00d633a237fccd2818d2c49e3784044c901420fd1b6` (21 rows).
- Update workbook `d3bdf5a07de7499744cfa2e0ab0a2daf2f90077abebd01e98a48d6ee32b7cfc5`.
- Claims CSV `97fd060c02fc079fe23106cf64fa6ff8ec1d013cf023eda535dd5c7bd6b54166` (21 attached / 4 held).
- Collection workbook `de09e04ef1a0bffbdb7a10706fed4e73ceb3e99ff49a809d901de7e114239b1b`.
- Base digest `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`.
- Registry `KE6-HAIR-STAGING` r1; grant `KE6-HAIR-STAGING-G1` r1; revocation `REV-KE6-HAIR-STAGING-G1`; validity `2026-12-12T00:00:00Z` to `2026-12-19T00:00:00Z`.

The signed grant body binds the steward SID as `steward` and grant `authority`, so its digest changes solely because the appointment changes. That body is regenerated at signing and is not a frozen dataset hash. No research, dataset revalidation, infrastructure rebuild, canonical identity/profile creation, publication, eligibility, commit or staging is included.

## Required approvals

1. Founder A â€” recorded 2026-12-12.
2. Founder B â€” recorded 2026-12-12 (joint approval communicated).
3. The applicable shared-contract owner â€” recorded 2026-12-12 (joint approval communicated).

The amendment is effective. Execution is limited to the authorized installation and protected dry-run; staging, publication, eligibility, release and commits remain separately gated.

## Commands after approval

### A. Create the restricted steward account (elevated Administrator)

```powershell
$name = 'fansivibe_steward'
$pw = Read-Host -AsSecureString "New password for $name"
New-LocalUser -Name $name -Password $pw -AccountNeverExpires -PasswordNeverExpires -Description 'Fansivibe GG3-O3 restricted steward' | Out-Null
if (-not (Get-LocalGroupMember -Group 'Users' -ErrorAction SilentlyContinue | Where-Object { $_.Name -like "*\$name" })) {
  Add-LocalGroupMember -Group 'Users' -Member $name
}
Get-LocalUser $name | Select-Object Name,Enabled,SID
if (Get-LocalGroupMember -Group 'Administrators' | Where-Object { $_.Name -like "*\$name" }) { throw "$name must not be an administrator" }
```

`shankar` is not touched. Writer account, password and receipt key are not touched.

### B. Reseed the prepared config and reconcile prep ACLs (elevated, repository `scripts\gg3_o3_windows`)

```powershell
.\gg3o3.ps1 -Role Admin -Action Provision -ResetConfig
```

`-ResetConfig` is required because the prepared config still names `shankar`. Provision keeps the existing writer and receipt key, verifies the batch-logon right, re-applies prep ACLs to `fansivibe_steward`, and copies the trusted tools and pinned inputs.

### C. Create the steward certificate (in the `fansivibe_steward` session, non-elevated)

```powershell
$cert = New-SelfSignedCertificate -Subject 'CN=Fansivibe GG3-O3 Steward' -CertStoreLocation 'Cert:\CurrentUser\My' -KeyExportPolicy NonExportable -KeySpec Signature -KeyLength 3072 -HashAlgorithm SHA256 -NotAfter (Get-Date).AddDays(30)
$cert | Format-List Subject,Thumbprint,NotAfter
```

### D. Sign (in the `fansivibe_steward` session, from `C:\ProgramData\Fansivibe\gg3o3_prep\tools`)

```powershell
.\gg3o3.ps1 -Role Steward -Action Sign -Thumbprint <thumbprint>
```

The signing procedure refuses if the current SID is not the configured steward or if the grant validity window is not active.

### E. Install, start and dry-run

```powershell
# Elevated, repository scripts\gg3_o3_windows
.\gg3o3.ps1 -Role Admin -Action Install
.\gg3o3.ps1 -Role Admin -Action StartTask

# Non-elevated operator, C:\ProgramData\Fansivibe\gg3o3_prep\tools
.\gg3o3.ps1 -Role Operator -Action DryRun
```

Stop at the returned protected plan ID and return for separate approval. No commit without that approval.

If `StartTask` reports that the broker did not become ready, the configured system Python must import the installed runner under isolated mode. From the elevated session, install the pinned broker dependencies into the system interpreter and retry:

```powershell
& 'C:\Program Files\Python313\python.exe' -m pip install --no-user --upgrade fastapi==0.141.1 pydantic==2.13.4 jsonschema==4.26.0
# Sync corrected tools, re-register with the existing writer credential, and start.
.\gg3o3.ps1 -Role Admin -Action Install
.\gg3o3.ps1 -Role Admin -Action StartTask
```

`Install` now syncs corrected tools to `gg3o3_prep\tools`, grants/verifies the writer batch-logon right, runs a one-time writer-identity broker startup probe, and registers the on-demand task. `StartTask` stops a stale broker, waits for the broker pipe, verifies the running process owner is the writer, and reports task state, last result (hex) and a result-code hint if startup fails. The operator runs the installed runner directly under `-I`; read/execute on `CodeRoot` is the permitted client path and needs no registry/staging write access.

