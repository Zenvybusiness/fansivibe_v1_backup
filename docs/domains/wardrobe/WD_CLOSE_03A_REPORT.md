# WD-CLOSE-03A verification

## R1 reconciliation

The initial blocked results below are historical. Restricted-role access and
the isolated additive upgrade now succeeded at 0046. Guarded verification
passed 222 tests in the combined suite, with some tests using offline
fixtures. The downgrade remains unsafe and was not executed. See the
[R1 report](WD_CLOSE_03A_R1_REPORT.md) for corrections, current registers,
limitations and the proposed approval gate. GAP-23 is accepted as optional
visual refinement. Native and application-shell acceptance remain separate.


## Status

Verification remains open. The founder approved isolated migration and test
writes after guard verification. The founder also confirmed no approved
restricted-role credential source is available. The guard cannot be satisfied
as configured, so no migration or database test writes were executed.

## Environment

- Baseline `32a1bb842d910c1040fe158e39c5e3fd1015fe5a` on
  `codex/linux-wardrobe-sync`.
- `fansivibe-b03-postgres18` is PostgreSQL 18.6, revision 0045.
- Database `fansivibe_test` is owned by `fansivibe_test_admin`.
  `fansivibe_test_user` has no superuser, create database, create role,
  replication or bypass RLS privileges. It has schema CREATE permission.
- Network mode is none, with no host port binding. PostgreSQL listens on
  loopback port 55432 inside the container. A runner sharing its network
  namespace would be needed for the existing guard.
- Loopback authentication is trust. Password authentication for the restricted
  role has not been verified. No approved restricted-role secret source has
  been identified. The guard requires a nonempty password and a verified
  connection. Do not invent credentials or bypass the guard.
- Existing runner image `fansivibe-b03-runner:s3` is present.
- Local Ollama lists `qwen3-vl:4b-instruct`.

## Verification evidence

The focused Flutter batch covering receiver context, D5, Home foundation and
Discovery screens passed 32 tests. These are widget and fixture checks.
No native device acceptance was performed.

`pytest -q tests/test_wardrobe_close02a_r1.py` passed 26 tests with
`FANSIVIBE_TEST_DATABASE_URL` unset. The consolidated offline batch passed
79 tests with one Starlette deprecation warning and exit code 0. Its command
from `backend` was

```bash
env -u FANSIVIBE_TEST_DATABASE_URL timeout 90 .venv/bin/pytest -q tests/test_wardrobe_close02a.py tests/test_wardrobe_close02a_r1.py tests/test_wardrobe_d3_matching.py tests/test_wardrobe_d4.py tests/test_wardrobe_d5_integration.py tests/test_p1_1_outfit_swap.py
```

The first sandbox runs stalled at HTTP test client boundaries and ended
with exit codes 130 and 124. The rerun with localhost access completed.

The local vision adapter was called with in-memory synthetic illustrations.
A brown top returned tops and brown with review required. A separates
illustration returned tops and bottoms, with red and blue. A brown one-piece
illustration returned one_piece and red. The latter two results demonstrate
colour uncertainty. These checks do not establish real garment accuracy,
persisted corrections, segmentation or account isolation.

## Outstanding database verification

Migration 0045 to 0046, downgrade safety, reference row preservation,
concurrent edits, replay, deletion, wear history, ownership, media cleanup
and guest merge require the approved isolated target and guarded integration
fixtures. No historical records were modified.

The source downgrade deletes the brown and one_piece reference rows after
checking garment references. It does not record whether those rows existed
before upgrade. Pre-existing unreferenced rows could therefore be removed.
This is a source finding. A migration change requires separate approval.

## Reasoning boundary

The reported error matches the `validate_output` check in
`app/domain/services/ffo_reasoning.py`, which requires a nonempty answer.
The Ollama adapter separately checks transport, JSON and message content.
An independent live call using the existing synthetic denim evidence fixture
and local `qwen3-vl:4b-instruct` completed with a nonempty answer. The original
failure did not reproduce for this fixture. This does not establish that the
original request now succeeds. The reported error identifies the output
validation boundary, after JSON parsing, rather than proving a transport or
model fault.

The live calls used the existing `OllamaVisionGarmentAdapter.analyze` and
`OllamaFashionReasoner.reason` with synthetic input. The local host was
`http://127.0.0.1:11434`. No provider was installed or activated.

## Cross-tab status

Published Home and Discovery senders and the Linux Builder receiver are
present. The focused widget checks cover context transmission. Event and
reference identities remain metadata rather than dedicated scoring inputs.
The independent Stylist chat receiver needs separate evidence of mandatory
anchor consumption.

## Remaining release gates

WD-CLOSE-03B should cover native device acceptance and application-shell
journeys. WD-CLOSE-04 should reconcile release criteria and obtain founder
review of remaining governance and documentation gaps. These batches have not
started. See WD-CLOSE-01 for the original registers.

## Provisional closure matrix

| Dimension | Status | Remaining evidence |
|---|---|---|
| T01 | IMPLEMENTED — VERIFICATION PENDING | Native layout and shell acceptance |
| T02 | PARTIALLY IMPLEMENTED | Full cross-tab journeys |
| T03 | PARTIALLY IMPLEMENTED | Database and catalog checks |
| T04 | IMPLEMENTED — VERIFICATION PENDING | PostgreSQL API integration |
| T05 | PARTIALLY IMPLEMENTED | Migration, persistence and replay |
| T06 | PARTIALLY IMPLEMENTED | Live reasoning and governance |
| T07 | IMPLEMENTED — VERIFICATION PENDING | Ownership, lifecycle and concurrency |
| T08 | PARTIALLY IMPLEMENTED | Guarded integration and native checks |

| Gap | Status | Remaining evidence or dependency |
|---|---|---|
| 01 | IMPLEMENTED — VERIFICATION PENDING | Typed receiver context tests passed |
| 02 | UNDETERMINED | Independent chat receiver anchor consumption |
| 03 | IMPLEMENTED — VERIFICATION PENDING | One-piece database round trip |
| 04 | IMPLEMENTED — VERIFICATION PENDING | Brown reference migration |
| 05 | IMPLEMENTED — VERIFICATION PENDING | Concurrent classification persistence |
| 06 | IMPLEMENTED — VERIFICATION PENDING | Attribute correction and clearing in SQL |
| 07 | IMPLEMENTED — VERIFICATION PENDING | Deletion impact and history in SQL |
| 08 | BLOCKED | Live catalog authority and eligibility proof |
| 09 | PARTIALLY IMPLEMENTED | Physical-fit evidence policy remains binding |
| 10 | BLOCKED | Guarded concurrent saved-look replay |
| 11 | BLOCKED | Historical reference integrity in PostgreSQL |
| 12 | PARTIALLY IMPLEMENTED | Authenticated continuation runtime |
| 13 | PARTIALLY IMPLEMENTED | Live preference consumption |
| 14 | BLOCKED | Governed catalog authority |
| 15 | BLOCKED | Database authorization and approved credentials |
| 16 | PARTIALLY IMPLEMENTED | Synthetic local vision checks passed with colour discrepancies |
| 17 | BLOCKED | Native devices |
| 18 | PARTIALLY IMPLEMENTED | Prior regression evidence retained |
| 19 | IMPLEMENTED — VERIFICATION PENDING | Application-shell visual review |
| 20 | IMPLEMENTED — VERIFICATION PENDING | Home fixture tests passed |
| 21 | UNDETERMINED | Original acceptance criteria unavailable |
| 22 | UNDETERMINED | Missing original finding criteria |
| 23 | IMPLEMENTED — VERIFICATION PENDING | Founder visual review |

## Journey evidence

| Journey | Status | Evidence or outstanding check |
|---|---|---|
| J01 | PARTIALLY IMPLEMENTED | Home sender and receiver present, live journey pending |
| J02 | PARTIALLY IMPLEMENTED | First-add persistence and Home refresh pending |
| J03 | PARTIALLY IMPLEMENTED | Receiver fixture passed, ownership pending |
| J04 | PARTIALLY IMPLEMENTED | Durable generation and save pending |
| J05 | PARTIALLY IMPLEMENTED | Discovery reference fixture passed, catalog proof pending |
| J06 | PARTIALLY IMPLEMENTED | Studio SQL save pending |
| J07 | PARTIALLY IMPLEMENTED | Event and weather consumption pending |
| J08 | PARTIALLY IMPLEMENTED | Persisted correction propagation pending |
| J09 | PARTIALLY IMPLEMENTED | Live personalized guidance pending |
| J10 | PARTIALLY IMPLEMENTED | Historical hydration pending |
| J11 | PARTIALLY IMPLEMENTED | Wear replay and insights pending |
| J12 | PARTIALLY IMPLEMENTED | SQL deletion and history pending |
| J13 | PARTIALLY IMPLEMENTED | Guest merge and account isolation pending |
| J14 | PARTIALLY IMPLEMENTED | Live failure and retry pending |
