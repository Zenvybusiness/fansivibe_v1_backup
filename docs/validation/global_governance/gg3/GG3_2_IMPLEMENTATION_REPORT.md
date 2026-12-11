# GG3.2 implementation report

DEC-040 records the approval communicated on 2026-12-10 by the user on behalf of both founders and the applicable shared-contract owners. It covers the fixture implementation and executable verification defined by the GG3.1 authorization contract and handoff. Operational staging and real identity allocation require completed GG3.3 verification and separate domain authorization.

## Import and authority

The existing Excel importer accepts a Python-only fixture authority that binds the registry and revision, steward, simulated operator, decision and revocation references, validity window, exclusions, exact row scopes, base manifest and temporary output root. The CLI retains the legacy path. The fixture scope accepts synthetic document and canonical IDs and can overlay exact existing records as drafts without changing the base. Workbook labels and review fields carry no staging authority.

An authorized grant can provide a bulk register of exact allocations. A create must match the grant's domain, sheet, class, kind and allocation label. The importer reuses corpus identity resolution for scoped names and aliases and also checks authoritative and selected document and canonical IDs, reserved IDs and labels, and same-batch duplicate rows and proposals. Selected candidates are explicitly injected as byte snapshots. Replacement of an already selected candidate requires the future supersession protocol. Reserved aliases participate in collision checks and stay in the sidecar pending a separately governed alias operation.

## Mappings and validation

The hairstyle fixture uses its allocated name for the existing style field and maps workbook construction to construction notes. The fixture allocation supplies an existing schema-shaped profile with a controlled family, construction values and exact rule claim pins. The named variation binds to a same-family canonical parent and revision. The color fixture uses the existing name and semantic-family mapping. The mixed workbook also stages an exact version and digest-bound color update and a relationship to the newly created hair term. Scoped claims use the existing claims CSV and evidence registry, with locator and essential evidence checks. Unsupported populated fields and unresolved links block the batch. Explicit claim holds remain in the report and are omitted from the draft.

## Commit protocol

The plan binds captured workbook and claims bytes, explicit claims absence, contract and schema hashes, relationship and alias registries, the authoritative base manifest and the trusted authorization and selection snapshot. Its full SHA-256 identifies the fixture batch. The writer validates the overlay before serialization, hashes the draft records, report and sidecar, then renames the completed directory on the same volume. An identical retry repeats authorization and validation and checks the complete inventory and bytes. Different input yields a different plan. Staged batches remain isolated from normal corpus loading and customer serving.

See the acceptance results, lifecycle verification and GG3.3 handoff for executable coverage and operational blockers.

## Executable validation

172 passed and zero failed across the importer, lifecycle isolation, corpus, hairstyle profile and color knowledge suites. The intentional duplicate workbook member test emitted one ZIP warning. Python syntax, CSV structure, acceptance matrix alignment and git diff whitespace checks passed. No skills were needed for this Python importer change.
