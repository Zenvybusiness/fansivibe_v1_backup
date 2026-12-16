# KE6 consolidated ingestion closure

## Verified inputs

| Artifact | SHA-256 |
| --- | --- |
| KE6_FINAL_KNOWLEDGE_COLLECTION.xlsx | `de09e04ef1a0bffbdb7a10706fed4e73ceb3e99ff49a809d901de7e114239b1b` |
| KE6_FINAL_CLAIMS_INPUT.csv | `97fd060c02fc079fe23106cf64fa6ff8ec1d013cf023eda535dd5c7bd6b54166` |
| KE6_FINAL_UPDATE_ONLY.xlsx | `d3bdf5a07de7499744cfa2e0ab0a2daf2f90077abebd01e98a48d6ee32b7cfc5` |
| KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv | `a8ea531f9788e2359dc7c00d633a237fccd2818d2c49e3784044c901420fd1b6` |

Base manifest digest `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30`. The corpus remains at 489 documents, 431 claims and 28 schemas. Full digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`. Published digest `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083`.

The evidence register contains 24 importable records and one excluded Milady catalog lead, `LEAD-6209`. Every workbook evidence ID matched the register. The replay confirmed one evidence-linked claim added on each of the 21 existing records, unchanged version pins, and one structured change to brush-cut construction notes. The other 20 payloads stayed identical. The separately derived update-only workbook drops exactly the ten create rows and retains the accepted claims CSV. Its no-write diagnostic returned 21 updates, 24 evidence no-ops, 21 attached claims and four holds with zero contract, row or snapshot errors. The original still reproduces ten expected create holds. The replay verified all 16 historical staged hashes and the 15-record KE5 selection. No update target overlaps that selection, including its staged Caesar record. The customer projection stayed unchanged with both candidate groups in memory. The coverage register retains 101 dispositions, including all 42 holds and 20 exclusions.

## Approval and execution checklist

1. **Technical preparation complete.** Use the 21 exact update scopes in the accompanying unsigned CSV. Each row names the canonical ID, document ID, source revision and content digest. The grant envelope is KE6 / 02_Hairstyles / term / update / term / hair, with empty allocations. Bind the full base digest above, registry ID and revision, grant ID and revision, steward and operator SIDs, decision and revocation references, UTC validity and isolated root. Keep review, publication, eligibility, release and schema expansion excluded.
2. **Founder decision.** Approve the 21-row update scope as one grant, the named steward, separate writer and approved operator, and the live staging action. Approve the deployment configuration and authority to complete the O3 preparation fixes. DEC-042 covers implementation and isolated tests. The current host has neither visible bootstrap key.
3. **Package and signing.** Recover `scripts/gg3_o3_windows`. Its Python registry tool accepts `--expect-scope-count 21`. The PowerShell wrappers still enforce 22 through the shared scope assertion and explicit signing and verification arguments. Parameterize or revise those checks for the exact approved 21-row file before invoking the wrappers. Do not add a 22nd identity. The signing wrapper also prints a command that omits the broker's domain prefix and passes a raw body where the operation expects a digest. Use a vetted steward signer and verify the exact installed packet. An isolated .NET RSA test passed using RSA PKCS#1 v1.5 SHA-256 over ASCII `Fansivibe GG3-O2 registry` plus NUL plus the canonical body bytes. Supply a `0x`-prefixed ASCII hex signature to `make-packet`. Bare 512-character hex was misread as binary by the helper. No live signing key or signature was verified.
4. **Administrator.** Provision approved separate principals, protected interpreter/code, local NTFS registry and staging paths, private signer storage, and a writer-only receipt key. Reconcile the O3 ACL installer against the actual launcher before use. The broker file requires a protected leaf ACL and the broker checks replacement rights on ancestors. The stock script grants the steward Modify on the registry parent, which includes deletion rights rejected by the broker ancestor check. Use an administrator-controlled parent and grant the steward only the approved file-level publication access or have the administrator install steward-signed packets. Use a protected ACL on the broker file itself. Verify owner and effective access under each distinct account, including operator read access to the writer token pin and inability to rewrite any trust path. Verify the installed packet as well as its delivery copy. Use the existing bootstrap/task scripts only after these checks and their required approvals.
5. **Actual update staging.** Under the approved operator token, request the protected dry run with the exact derivative, claims and base. Require 21 updates, 21 attachments and the four declared holds. Commit only with the protected plan ID returned by that dry run and repeat the exact request for verified retry. Check accepted receipts, the authoritative and candidate overlays, Caesar preservation and the customer projection. The legacy diagnostic IDs are not commit tokens.
6. **Actual create staging.** Approve a separate bulk allocation schedule only for the ten exact identities below whose candidate evidence and profiles pass intake. Keep this path independent of update execution. Review and customer release remain separate decisions after isolated draft verification.

## Exact command sequence

Run from the repository root with `$b` the administrator-installed backend root, `$cfg` the approved PSD1, `$out` an approved preparation directory, and `$grant` the live approved grant ID. Use placeholders only after approval. The first script is usable after the 21-row wrapper correction. The private key stays with the signer.

```powershell
$o3 = 'scripts/gg3_o3_windows'
$ke = 'docs/validation/knowledge_expansion/ke6'
$scope = "$ke/KE6_FINAL_PROPOSED_UPDATE_SCOPE.csv"
$base = Join-Path $out 'base.json'
python "$b/scripts/knowledge_ingest.py" --emit-base-manifest $base
& "$o3/prepare_windows_package.ps1" -ConfigPath $cfg -OutDir $out
python "$o3/gg3_registry_tool.py" make-packet --body "$out/unsigned_registry_body.json" --signature $stewardSignatureHexFile --out $installedRegistry
python "$o3/gg3_registry_tool.py" verify --packet $installedRegistry --modulus-hex $stewardPublicModulus --expect-scope-count 21 --expect-scope-csv $scope --expect-base-digest e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30 --expect-root $protectedRoot --expect-registry-id $registryId --expect-revision $registryRevision --expect-grant-id $grant
# Administrator only, after reconciling the ACL and count checks
& "$o3/install-acls.ps1" -ConfigPath $cfg
& "$o3/install-bootstrap.ps1" -ConfigPath $cfg -ReceiptKeyFile $protectedReceiptKeyFile
& "$o3/install-writer-task.ps1" -ConfigPath $cfg
& "$o3/verify-install.ps1" -ConfigPath $cfg
Start-ScheduledTask -TaskName $approvedWriterTask
# Approved operator only
$inputs = @('--grant',$grant,'--workbook',"$ke/KE6_FINAL_UPDATE_ONLY.xlsx",'--claims',"$ke/KE6_FINAL_CLAIMS_INPUT.csv",'--base',$base)
python "$b/scripts/knowledge_ingest_operational.py" dry-run @inputs
python "$b/scripts/knowledge_ingest_operational.py" commit @inputs --plan $approvedDryRunPlanId
python "$b/scripts/knowledge_ingest_operational.py" commit @inputs --plan $approvedDryRunPlanId
```

## Bulk create candidates

All ten are provisional independent hair terms. No parent or graph edge is required for that classification. The relationships below are comparison or profile-evidence references only. A reclassification as a named variant requires a same-family parent ID, revision and digest. All IDs, display names and proposed aliases were checked against the current authoritative corpus and selected KE5 overlay, with no collisions found. Recheck under the live registry lock against reservations and committed drafts. All ten fit the existing family vocabulary. None has a candidate claim attachment or completed profile validation in the final no-write run. Approve exact allocation bytes, a validated closed profile with pinned rule claims, and at least one scoped, locator-backed claim per candidate before staging. The last column records the remaining evidence distinction for each.

| Display name | Canonical ID / document ID | Family | Relationship or evidence requirement |
| --- | --- | --- | --- |
| Classic side part | hair-classic-side-part / term-hair-classic-side-part | parted | Compare Ivy League and natural-part terminology. Pin side-part construction and qualify the tapered example. |
| Middle-part curtains | hair-middle-part-curtains / term-hair-middle-part-curtains | parted | Pin curtain-fringe construction. Distinguish two falling panels from a generic center part. French crop is comparative only. |
| Classic slick-back | hair-classic-slick-back / term-hair-classic-slick-back | swept | Pin front-to-crown reach. Separate backward arrangement from pompadour elevation and disconnected transitions. |
| Rounded Afro | hair-rounded-afro / term-hair-rounded-afro | natural_texture | Pin dry perimeter construction. Distinguish taper and high-top variants from the rounded baseline. |
| Rounded curly cut | hair-rounded-curly-cut / term-hair-rounded-curly-cut | natural_texture | Pin rounded regional layering. Document dry release and local bounce compared with forward curly crop. |
| Classic pixie | hair-classic-pixie / term-hair-classic-pixie | pixie | Pin head-following regional connection. Distinguish the connected example from long pixie and other short layers. |
| Blunt bob | hair-blunt-bob / term-hair-blunt-bob | bob_and_lob | Compare graduated bob. A continuous perimeter alone does not establish one-length interior construction. |
| Long layered cut | hair-long-layered / term-hair-long-layered | medium_and_long_layered | Pin long-perimeter and interior guide evidence. Preserve the PILOT-08/K5-D12 hold until explicitly cleared. Reserve Long layers only if approved. |
| Box braids | hair-box-braids / term-hair-box-braids | braids | Pin individual parting-grid construction and record root method. Cornrows, knotless and feed-in terms are comparisons. |
| Classic bun | hair-classic-bun / term-hair-classic-bun | tied_and_arranged | Pin the anchored classic wrap. Compare ponytail, top knot and chignon without inferring a parent. |

The smallest create extension is a separately approved exact KE6 term-create grant branch in the existing operational authority and signed packet tooling. The launcher currently rejects allocations, while the shared fixture planner accepts exact allocations and validates their payload under fixture IDs. Admit real IDs only for the independently verified create authority and the exact reserved records, while keeping the fixture prefix checks intact. Reuse the same locked replay, collision and reservation checks, claim/profile validation, plan binding, receipts and retry. Test live-format separation, wrong or revoked allocations, duplicate and alias collisions, supported profiles and evidence, and draft-only lifecycle with isolated verification before authorizing actual create staging.
## Staging execution record (2026-12-12)

- Approved plan: `2d7660b160ccdf099524f0781c8d04fde346e8193aced2a5ddb517793a2dd811` (KE6-HAIR-STAGING-G1 r1, KE6-HAIR-STAGING r1, DEC-043).
- Operator command: `.\gg3o3.ps1 -Role Operator -Action Commit -PlanId 2d7660b160ccdf099524f0781c8d04fde346e8193aced2a5ddb517793a2dd811` (non-elevated, exit 0).
- Stored batch: `C:\ProgramData\Fansivibe\KnowledgeIngestion\staging\root\2d7660b1...d811` (status `staged`; retry status `existing`).
- Records: 21 hairstyle updates with 21 proposal records; 21 claims attached (one per updated document); 4 declared optional holds; 24 evidence no-ops; 0 contract, governance or snapshot errors.
- Base manifest `e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30` unchanged after commit; corpus 489 documents; published digest `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083` unchanged.
- Receipt and manifest are HMAC-sealed with the writer-only receipt key; the batch id equals the SHA-256 of the canonical plan and the plan bytes match the approved dry run. A repeat commit returned the existing batch with no duplicates.
- Not done: no publication, no customer eligibility, no Git commit.
