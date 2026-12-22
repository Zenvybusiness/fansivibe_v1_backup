# WD-CLOSE-03A-R1 — Verification reconciliation

## Result

The isolated upgrade and restricted-role PostgreSQL tests ran successfully.
Closure remains partial. Migration 0046 has an unsafe downgrade for
pre-existing, unreferenced vocabulary rows. Its deployment history outside
the isolated environment remains unconfirmed. The founder instructed that
0046 remain unchanged and that no downgrade or new migration be executed.
WD-CLOSE-03B has not started.

## Database and migration

- FD-DB01 recovery succeeded for the dedicated restricted test role only.
  The credential is stored in a protected local file outside Git. No secret
  or connection URL is included here.
- The retained container was identity-checked. A database dump and original
  authentication configuration were preserved in a private recovery directory.
  The restricted role retained its original privileges. An incorrect password
  failed and the correct password succeeded with password authentication.
  Administrative recovery access remains available.
- The unchanged isolated-target guard passed in the existing runner network
  namespace. The retained database began at 0045 with no user rows.
- The authorized additive upgrade used the existing test database owner.
  Revision is now 0046. Both metadata columns are nullable JSONB and both
  reference codes exist. Existing tan values were not rewritten.
- Downgrade was not run. The source deletes both reference codes if no
  garment references them, even when the codes predated the upgrade.
  Metadata and secondary-classification data-loss guards remain intact.

### Proposed correction requiring approval

Keep published 0046 immutable until deployment history is established.
The smallest safe operational measure is to prohibit downgrades below 0046
and retain the reference rows. If a rollback is needed, use an explicitly
reviewed recovery procedure based on a verified pre-upgrade backup or
independently recorded row provenance. Never infer ownership from a code
or delete a pre-existing row. A later migration alone cannot make the old
0046 downgrade safe when invoked directly.

If the founder confirms 0046 was never deployed, an alternative is an
approved amendment that records which inserts actually succeeded and deletes
only those owned rows after the existing data-loss and reference checks.
Durable provenance requires an approved persistent store or equivalent
migration-owned mechanism. Until approved, neither approach is implemented.
Targeted upgrade/downgrade scenarios remain pending.

## Corrected defects

- Nullable wardrobe JSONB values were serialized as JSON null, violating
  the structural checks. The ORM now writes SQL NULL for absent attributes
  and secondary categories.
- Partial updates rejected existing AI attributes when a customer corrected
  a different attribute. Validation now rejects AI provenance in the incoming
  client update while preserving stored AI values.
- SQL partial edits now lock the owned garment before merging, preventing
  concurrent metadata updates from overwriting each other.
- Concurrent saved-look requests now serialize by owner and idempotency key
  using a transaction-scoped PostgreSQL advisory lock before the replay lookup.
- Older insight tests assumed five categories after the approved one-piece
  addition. Expectations and full-wardrobe fixtures now include the sixth.
  Saved-look signal test fixtures now create the owner state required for
  consent-aware signal writes.

## Verification

The first guarded suite reported 172 passed and 21 failed, exit 1.
After the initial corrections the same suite reported 193 passed, exit 0.
Three new real PostgreSQL regression tests cover SQL NULL, customer correction,
explicit clearing, concurrent partial updates with a demonstrated row lock,
and concurrent saved-look replay with a demonstrated advisory lock.
The final combined run passed 222 tests, with one Starlette deprecation
warning and exit 0. It includes database-backed API tests and offline
fixture tests, including the three new SQL tests and the 26-test metadata
suite. The offline tests do not establish PostgreSQL behavior.

The command ran in the existing runner with the guarded restricted-role
environment and `python -B -m pytest -q -p no:cacheprovider --tb=line`
against wardrobe API, wear API, wear summary API, media lifecycle, saved
looks, saved-look delete, saved-look hydration, M13 outfits, For You
personalization, the new SQL regression file, and the R1 metadata suite.
The focused guest Flutter run passed 30 tests, exit 0, using
`flutter test --no-pub --reporter expanded test/guest_step3_test.dart test/guest_auth_conversion_test.dart`.
The guest tests exercise widget continuation and choices, not a live
authenticated device journey.

The local qwen3-vl:4b-instruct adapter extracted a synthetic one-piece as
brown with review required. A separate rolled-back PostgreSQL transaction
recreated the previously observed red classification and verified a customer
correction to brown, confirmed attribute retrieval and protection against
later AI replacement. The current model output was brown, so the red case
was deliberately simulated. This does not establish general recognition
accuracy. The correction was retrieved in the transaction and rolled back.

Prior successful synthetic reasoning evidence is retained in the original
report. The original nonempty-answer failure remains unresolved because its
sanitized input and configuration are unavailable.

The Outfit Builder accepts required garment IDs and checks availability and
ownership. Independent Assistant chat accepts StylistRequest task, text and
occasion, and its chat payload has no typed WardrobeStylingContext or mandatory
ID list. It therefore cannot enforce anchors on that route. Context retained
as metadata is not evidence of scoring consumption. Protected Stylist changes
remain outside this batch. Governed catalog and physical-fit restrictions remain.

## T01–T08 closure matrix

| Dimension | Status | Remaining evidence |
|---|---|---|
| T01 | IMPLEMENTED — VERIFICATION PENDING | Native and application-shell acceptance |
| T02 | PARTIALLY IMPLEMENTED | Complete cross-tab journeys and live retry |
| T03 | PARTIALLY IMPLEMENTED | Independent chat anchors and governed catalog |
| T04 | IMPLEMENTED — VERIFICATION PENDING | Guarded API tests passed; remaining end-to-end checks |
| T05 | PARTIALLY IMPLEMENTED | SQL metadata and replay exercised; downgrade safety unresolved |
| T06 | PARTIALLY IMPLEMENTED | Synthetic vision and reasoning evidence; original failure unresolved |
| T07 | IMPLEMENTED — VERIFICATION PENDING | SQL ownership and lifecycle checks passed; native recovery pending |
| T08 | PARTIALLY IMPLEMENTED | Native and remaining journey acceptance |

## GAP-01–GAP-23 register

| Gap | Status | Evidence or remaining work |
|---|---|---|
| 01 | IMPLEMENTED — VERIFICATION PENDING | Builder typed handoff; independent chat separate |
| 02 | BLOCKED | Independent chat has no mandatory-anchor connection |
| 03 | IMPLEMENTED — VERIFICATION PENDING | One-piece SQL reference and persistence |
| 04 | IMPLEMENTED — VERIFICATION PENDING | Brown reference and correction exercised |
| 05 | IMPLEMENTED — VERIFICATION PENDING | Concurrent SQL classification and metadata test |
| 06 | IMPLEMENTED — VERIFICATION PENDING | SQL correction, clearing and provenance |
| 07 | IMPLEMENTED — VERIFICATION PENDING | SQL deletion impact and historical handling |
| 08 | BLOCKED | Governed live catalog authority |
| 09 | PARTIALLY IMPLEMENTED | Physical-fit evidence restrictions remain |
| 10 | IMPLEMENTED — VERIFICATION PENDING | SQL saved-look replay and concurrent lock test passed |
| 11 | IMPLEMENTED — VERIFICATION PENDING | SQL wear replay and history; full shell journey pending |
| 12 | PARTIALLY IMPLEMENTED | Guest widget checks passed; authenticated live continuation pending |
| 13 | PARTIALLY IMPLEMENTED | Live preference consumption pending |
| 14 | BLOCKED | Governed catalog authority |
| 15 | IMPLEMENTED — VERIFICATION PENDING | Restricted-role guard and SQL tests passed |
| 16 | PARTIALLY IMPLEMENTED | Synthetic vision review and correction checked |
| 17 | BLOCKED | Native device acceptance |
| 18 | PARTIALLY IMPLEMENTED | Prior regression evidence retained |
| 19 | IMPLEMENTED — VERIFICATION PENDING | Application-shell visual review |
| 20 | IMPLEMENTED — VERIFICATION PENDING | Home fixture evidence; live shell pending |
| 21 | UNDETERMINED | Original acceptance criteria unavailable |
| 22 | UNDETERMINED | Original finding criteria unavailable |
| 23 | OPTIONAL — FOUNDER ACCEPTED | Optional visual refinement accepted; native and shell acceptance tracked separately |

## J01–J14 journey register

| Journey | Status | Evidence or remaining work |
|---|---|---|
| J01 | PARTIALLY IMPLEMENTED | Home sender and Builder receiver; live journey pending |
| J02 | PARTIALLY IMPLEMENTED | SQL creation; Home refresh pending |
| J03 | PARTIALLY IMPLEMENTED | Builder anchors; independent chat incomplete |
| J04 | PARTIALLY IMPLEMENTED | SQL save and replay; full generation journey pending |
| J05 | PARTIALLY IMPLEMENTED | Reference checks; governed catalog proof pending |
| J06 | PARTIALLY IMPLEMENTED | SQL save and offline evaluation; full shell journey pending |
| J07 | PARTIALLY IMPLEMENTED | Event/weather fixtures; live consumption pending |
| J08 | PARTIALLY IMPLEMENTED | SQL correction verified; evaluation propagation pending |
| J09 | PARTIALLY IMPLEMENTED | Privacy gates tested; live personalized guidance pending |
| J10 | PARTIALLY IMPLEMENTED | Historical hydration fixtures; full SQL journey pending |
| J11 | PARTIALLY IMPLEMENTED | SQL wear replay and summary; shell journey pending |
| J12 | PARTIALLY IMPLEMENTED | SQL deletion and media tests; native confirmation pending |
| J13 | PARTIALLY IMPLEMENTED | Guest Merge, Keep and Discard widget tests; live account transition pending |
| J14 | PARTIALLY IMPLEMENTED | Prior retry fixtures; live failure injection pending |

## Remaining gates

Obtain a decision on downgrade protection and deployment history. Complete
independent chat integration only with protected-tab authorization. Native
and application-shell acceptance remain separate gates. WD-CLOSE-03B is
ready for founder consideration as a bounded acceptance batch, subject to
these limitations. No migration downgrade, new infrastructure, publication,
push or branch was created.

## Coverage boundaries

The guarded API suites exercised ownership, wardrobe CRUD, wear replay,
concurrent wear requests, summaries, media lifecycle and outfit saves against
PostgreSQL. The added SQL tests cover concurrent metadata edits and saved-look
replay. The saved-look hydration suite uses in-memory doubles, so historical
hydration through the complete PostgreSQL route remains unverified here.
Mandatory-anchor composition and guest isolation have offline evidence.
The guest Merge, Keep and Discard widget tests do not establish an actual
authenticated PostgreSQL continuation. Full live preference consumption,
governed catalog authority, native and shell journeys remain open.

The requested downgrade scenario tests remain pending the founder's decision.
No unsafe downgrade was executed, including on a disposable database.
