# DA-02 FFO Receipt Issuance

`backend/scripts/issue_knowledge_receipt_bundle.py` attests an already assembled
FFO receipt bundle. It does not create approval decisions, establish reviewer
qualifications, publish knowledge, or configure production trust.

## Preconditions

- Obtain genuine review, usage, release, and (for withdrawal) withdrawal
  decisions through the authorized governance process.
- Bind every receipt to the exact published document ID and version, purpose,
  claim IDs, source references, decision events, and current corpus digest.
- Keep input decisions and the trust configuration outside the repository.
  Protect the trust configuration with host access controls. It contains the
  HMAC material required by the existing verifier; never put it in source,
  ordinary fashion records, command arguments, or logs.
- The production trust configuration must contain `test_only: false`, an
  authority ID, non-empty trusted reviewer/usage/release lists, a non-empty
  allowed event list, and `hmac_secret_base64`. A withdrawal bundle also
  requires trusted withdrawers. Do not create a key with this tool.
  Provisioning or rotating signing material belongs to the authorized trust
  owner.

## Command

```powershell
python backend/scripts/issue_knowledge_receipt_bundle.py `
  --decisions C:\secure\pending\decisions.json `
  --trust-config C:\secure\ffo-trust.json `
  --output C:\secure\release\knowledge-receipts.json
```

The decisions file uses the existing bundle shape (`format_version`,
`bundle_id`, and `receipts`) without an attestation. Output must be a new path.
The tool signs with the externally supplied authority, then runs the existing
`verify_receipt_bundle_data` checks and emits a file only when every receipt
verifies or is a valid withdrawal tombstone. It fails closed for missing or
untrusted actors, role-separation violations, stale versions, incorrect claim
or source bindings, corpus digest mismatch, and invalid purposes. The output
can be loaded with existing `load_receipt_bundle` using the same trusted
authority. Publication remains a separate authorized operation.

## Descriptive terminology receipts

Receipt schema version 3 adds a document review binding for claim-less FFO
terms, aliases, and relationships. It uses the same `ApprovalReceipt`, trusted
roles, usage decision, release decision, corpus digest, bundle attestation,
verifier and Resolver. The document review binds a trusted reviewer and event
to a digest of the complete document, provenance, and any canonical term
dependencies. Usage sources must exactly match the document provenance source
and those dependencies.

These document receipts authorize `explanation` only. Resolver now requires a
matching document ID, version and purpose receipt for each term. Alias use
requires both the exact stored alias receipt and an explanation receipt for
its published canonical target in the same verified bundle. The existing
published relationship can be explained only with its own receipt and
explanation receipts for both published endpoint terms. No relationship or
term receipt grants ranking, conditional feasibility, exclusion, suitability
or alternative selection.

Schema versions 1 and 2 retain their existing qualitative rule behavior.
Version 3 also accepts claim-bound qualitative rule receipts. Test-only
attestations remain isolated and never become customer-eligible.

The CLI refuses test-only anchors. Isolated tests may call
`attest_approval_bundle(..., allow_test_only=True)` with synthetic fixtures;
that output remains test-only and cannot grant production customer eligibility.

## Remaining limits

Only published records with exact source/provenance and dependency bindings
that pass the existing verifier can be attested. The historical source labels
in the 66-record base still require actual authorized review; this mechanism
does not validate the underlying evidence or imply professional approval.
Ranking remains restricted to the existing `corpus.is_rankable` requirements.
Explanation and conditional guidance receipts do not authorize ranking or
suitability scoring.
