# KE6 operational create workflow

Reusable, governed path for staging new knowledge records through the existing
GG3-O3 broker. It adds no new infrastructure: the same signed registry, protected
lock, planner, reservations, receipt and idempotent retry are reused.

## Guardrails

- Real record IDs are admitted only from an exact allocation inside a signed
  operational create grant. Fixture authority still requires `test-`/`synthetic-`
  IDs, so test and production paths cannot be mixed.
- A grant is either update-only (no allocations) or create-only (one exact
  allocation per create scope). Mixed grants are rejected.
- Create proposals must be drafts with a supported/limited, scoped,
  locator-backed essential claim. Nothing is published or made customer-eligible.
- The protected staging root is unreadable to the operator; verification is by
  broker result, plan binding and authenticated retry, not by reading the batch.

## Inputs

1. A scope CSV with columns
   `domain,sheet,record_class,operation,doc_type,entity_kind,doc_id`
   (`operation=create`, `doc_id=term-<domain>-<name>` for hair terms).
2. An allocation manifest (JSON list) with one entry per create scope:
   `doc_id, canonical_id, name, proposed_label, aliases, family,
   hair_profile_json` (optional `status` default `reserved`, `parent` default
   `null`). `hair_profile_json` is the canonical profile object for the record.
3. A prepared `gg3o3_config.psd1` with the base digest, grant ID/revision,
   decision and revocation refs, validity window, registry ID/revision and root.

Candidate identity, alias, family, rule-claim and evidence readiness is recorded
in `KE6_CREATE_READINESS.md`; ready inputs are `KE6_CREATE_SCOPE_READY.csv` and
`KE6_CREATE_ALLOCATIONS_READY.json`.

## Commands

```powershell
# 1. Build the unsigned create body (repo tools)
python scripts\gg3_o3_windows\gg3_registry_tool.py build-body `
  --config <prepared-config.json> `
  --scope-csv <create-scope.csv> `
  --allocation-json <create-allocations.json> `
  --out-body <create-body.json> --out-meta <create-meta.json> `
  --expect-scope-count <N> --kind create `
  --expect-base-digest e631903138b436e212c247b65843456b868de11a849ad082dfe34dcc72ad1e30

# 2. Steward signs; Admin installs the packet (existing steps, separate approval)
.\gg3o3.ps1 -Role Steward -Action Sign -Thumbprint <thumbprint>
.\gg3o3.ps1 -Role Admin -Action Install

# 3. Non-elevated operator dry run, then commit with the returned plan ID
.\gg3o3.ps1 -Role Operator -Action DryRun
.\gg3o3.ps1 -Role Operator -Action Commit -PlanId <batch_id>
```

`build-body --kind update` rejects allocations and create scopes; `--kind create`
requires an allocation manifest. `verify --kind create` checks that allocations
exactly cover the packet scopes.

## What the runtime enforces

- `OperationalUpdateAuthority.verify`: exact `KE6/02_Hairstyles/term/create/term/hair`
  shape, allocation scopes equal to grant scopes, reserved status, real
  `term-hair-*` / `hair-*` IDs, profile and family present.
- `prepare`: real IDs are accepted only under the operational authority; every
  allocated ID and label is checked against the authoritative corpus, the selected
  overlay, other reservations, and the hair schema family/profile.
- `_candidate_commit`: reservations, predecessor pins, collision checks and
  overlay validation; `commit_fixture`: atomic seal, manifest and plan-id binding.
- Retry returns `existing` after verifying the full sealed batch, so repeats
  create no duplicates.

## Reuse for another domain

Keep the mechanism; change only the domain constants: the operational shape in
`OperationalUpdateAuthority.verify`, the `CREATE_SHAPES` entry in
`staging_governance.py`, the allocation family/profile schema used by
`verify_hair_family` (generalize per entity kind if a new kind is added), and the
scope/allocation inputs. Fixture-prefix separation and the receipt/lock/plan
protocol stay unchanged.

## Verification in this change

- Unit: operational create authority accepts one exact allocation and rejects
  fixture IDs, missing/mixed/duplicate allocations, wrong shape, consumed status
  and missing profile.
- Prepare: real allocation IDs pass only under the operational authority; the same
  allocation under fixture authority is rejected.
- End to end (isolated temp root): create dry run, commit, sealed audit with the
  reserved label, and an `existing` retry.
- Regression: operational 27, GG3.3 protected staging 39, FFO excel import 80.
- Male-customer scope: low-relevance candidates are deferred, not renamed or reclassified; retain unisex styles only where they matter to male customers.
