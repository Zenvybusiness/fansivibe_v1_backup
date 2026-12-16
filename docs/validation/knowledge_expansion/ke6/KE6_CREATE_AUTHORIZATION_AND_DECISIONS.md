# KE6 create authorization, procedure and open decisions

Male-customer scope. Nothing here has been created, signed, installed or published.
The seven-candidate inputs were validated end to end in an isolated protected root
(batch `4cd294d238ffdd8c338e17e2901215aa4dfdb92f24e48187c13cf5b358f40ac3`):
7 creates, 7 attached claims, commit `staged`, retry `existing`.

## 1. Exact create authorization proposal

| Field | Proposed value |
| --- | --- |
| Registry | `KE6-HAIR-STAGING`, revision **2** (advance from 1) |
| Grant | `KE6-HAIR-STAGING-CREATE-G1`, revision 1 |
| Decision ref | `DEC-044` (number to be assigned by founder/governance) |
| Revocation ref | `REV-KE6-HAIR-STAGING-CREATE-G1` |
| Base digest | `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30` |
| Root | `C:\ProgramData\Fansivibe\KnowledgeIngestion\staging\root` |
| Validity (proposed) | `2026-12-12T00:00:00+00:00` .. `2027-01-12T00:00:00+00:00` |
| Steward / operator / writer | `...-1008` / `...-1002` / `...-1007` |

Seven exact create scopes and allocations (`02_Hairstyles`, term, hair):
`term-hair-classic-side-part`, `term-hair-middle-part-curtains`,
`term-hair-classic-slick-back`, `term-hair-rounded-afro`,
`term-hair-rounded-curly-cut`, `term-hair-box-braids`, `term-hair-classic-bun`.

Artifacts: `KE6_CREATE_SCOPE_READY.csv`, `KE6_CREATE_ALLOCATIONS_READY.json`,
`KE6_CREATE_CONFIG_PROPOSED.psd1`, and the create branch body
`KE6_CREATE_REGISTRY_BODY_UNSIGNED.json` (SHA-256
`aee7adec14772f87d7cbf7c675a8b76beaef07972c1204465db2c0e1f3b0d013`). The body is the create
branch only; the final r2 body merges the rebuilt update grant and is re-hashed at signing.

## 2. Registry revision transition and previous grant

- The installed registry r1 holds the 21-update grant. r2 must keep it usable, so
  the admin extracts that grant object from the installed registry (protected
  read), rebuilds it with `registry_revision = 2`, and merges it with the create
  grant before signing. Both grants then verify at r2.
- Verified by `test_registry_revision_transition_keeps_update_grant_and_receipts`:
  both grants authorize at r2, the existing sealed batch is still readable with
  the same receipt key, and replaying the old plan under the changed authority is
  refused with no second batch directory (no duplicates).
- Receipt compatibility: the writer-only receipt key is unchanged, so existing
  batches remain verifiable and the new batch seals with the same key.

Operator input selection verified: `KE6_CREATE_CONFIG_PROPOSED.psd1` now points
`UpdateWorkbookPath` at `create_package\KE6_CREATE_WORKBOOK.xlsx` and
`ClaimsCsvPath` at `create_package\KE6_CREATE_CLAIMS_INPUT.csv`, so the live
wrapper selects the seven-record create inputs, not the update-only ones.

Final r2 bodies prepared:

| Body | SHA-256 | Grants | Use |
| --- | --- | --- | --- |
| Create-only r2 (`KE6_CREATE_REGISTRY_BODY_UNSIGNED.json`) | `aee7adec14772f87d7cbf7c675a8b76beaef07972c1204465db2c0e1f3b0d013` | create | Recommended install under the current single-grant wrapper |
| Merged r2 (`KE6_REGISTRY_R2_MERGED_UNSIGNED.json`) | `39320d61b9206f23964c8955f48803133fa54fd5f330c67f869243c8455e0435` | update + create | Retains the update grant; needs grant-by-ID selection in `Assert-SignedRegistry`/`verify` before install |

Either body preserves the existing sealed batch, because batches are verified
with the receipt key, not the registry. Under "stop infrastructure development"
the recommended install is the create-only r2; retaining the update grant is an
optional governance choice that needs the small selection change.

## 3. Consolidated signing and installation procedure

The steward certificate, writer account, receipt key and broker are reused. The
wrapper now supports both kinds; verified with a disposable fixture key:
`PASS update: scopes=21 allocations=0 revision=1` and
`PASS create: scopes=7 allocations=7 revision=2`.

```powershell
# Steward (approved steward principal, existing certificate):
# merge the rebuilt update grant (registry_revision = 2) with the create branch
# into the canonical r2 body, then:
.\gg3o3.ps1 -Role Steward -Action Sign -Thumbprint <thumbprint>
# -> writes registry.packet.json from the r2 body

# Admin: set SignedRegistryPacketPath to the packet in KE6_CREATE_CONFIG_PROPOSED.psd1
.\gg3o3.ps1 -Role Admin -Action Install
.\gg3o3.ps1 -Role Admin -Action StartTask

# Operator (non-elevated):
.\gg3o3.ps1 -Role Operator -Action DryRun
.\gg3o3.ps1 -Role Operator -Action Commit -PlanId <batch_id>
```

`prepare_windows_package.ps1`, `Assert-SignedRegistry`, `Assert-ScopeCsv`,
`install-acls.ps1`, `verify-install.ps1` and the `Admin -Action Install` path all
read `CreateKind` from the config, so the same install workflow handles the create
packet without a second code path.

## 4. Blunt bob evidence resolution

One focused search found strong professional/educational sources that blunt is
the one-length/solid form: Milady Standard Cosmetology ("blunt, also one-length,
stationary guide, zero elevation"), Pivot Point International (solid form = one
length/bob/blunt, 0 degree), training.gov.au SHBHCUT002 (one length or solid
structures), plus Sam Villa and American Salon one-length bob tutorials.

Resolution: evidence exists, but the candidate is deferred for male-customer
scope (conventionally a women's bob silhouette). No claim is added now. If it is
ever re-scoped, build a `limited` claim from Milady/Pivot Point with the exact
locators and keep the limit "bob length and fringe vary; a blunt line may coexist
with graduation".

## 5. Long layered cut identity decision

- Original hold: PILOT-08 was a TO-CREATE "representative longer style" with no
  canonical longer-style identity, so creation required governance ID assignment.
  K5-D12 closed that identity gate for KE5 (A16 excluded, no IDs minted); KE6 owns
  identities separately and retains the earlier proposal for review. A10 linkage
  is not a substitute for independent identity evidence.
- Smallest decision: approve or reject an independent KE6 term create
  `hair-long-layered` / `term-hair-long-layered` (family
  `medium_and_long_layered`) with an exact allocation after steward claim review.
- Alternatives/consequences: approve -> one new draft term; classify as a variant
  of `hair-graduated-bob` -> requires exact parent ID, revision and digest and a
  different claim/profile; defer -> no change. Given male scope (unisex, relevant
  to men with long hair) the recommendation is to defer to a later decision while
  keeping it in the future male-hairstyle coverage backlog. It is not excluded.

## 6. Required approvals (consolidated)

1. Steward: accept/amend the seven essential claims and profiles, and confirm evidence metadata.
2. Founder/governance: assign the decision ref and approve registry r2 + create grant.
3. Steward: sign the merged r2 body with the existing certificate.
4. Admin: install the packet, update the bootstrap revision, restart the task.
5. Operator: approve the create dry-run plan before commit.
6. Optional scope decisions: keep the deferrals for classic pixie and blunt bob, and the long-layered identity decision.

## Minimum execution commands

`Admin -Action Install` and `-Action StartTask`, then `Operator -Action DryRun`
and `Operator -Action Commit -PlanId <batch_id>` (full block in section 3).
