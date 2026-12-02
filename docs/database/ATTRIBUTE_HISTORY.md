# Scalar attribute history foundation

Migration `0042` adds `user_attribute_history`. `user_state.style_profile`
remains the authoritative current state. The migration does not backfill
observations or modify existing profile or run data. The wired history path
defaults to disabled and can only be enabled in the test environment.
An empty timeline means no lifecycle events have been recorded.

## Record

| Field | PostgreSQL type | Meaning |
|---|---|---|
| `id`, `user_id` | UUID, required | Database-generated event ID and account owner. Account deletion cascades. |
| `attribute_key` | Text, required | One of the six canonical scalar keys. Both face-shape paths share `face_shape`. |
| `event_kind`, `outcome` | Text, required | Observation, submission, correction, confirmation, clear, or reprocessing. Outcomes are accepted or rejected. |
| `reason_code` | Nullable text | Controlled explanation, when known. |
| `previous_value`, `candidate_value`, `accepted_value` | Nullable text | Prior accepted scalar, submitted or observed scalar, and resulting accepted scalar. |
| `evidence` | Nullable JSONB | Allowlisted evidence for the candidate or observation. |
| `source_run_id` | Nullable UUID | Same-owner analysis run reference when available. |
| `profile_version_before`, `profile_version_after` | Integer, required | Actual nonnegative versions in nondecreasing order. |
| `operation_key`, `event_ordinal` | UUID and integer, required | Caller-supplied opaque operation ID and nonnegative ordinal, unique per owner. |
| `recorded_at` | Timezone-aware database timestamp | Recording time, independent of observation, analysis, or confirmation time. |

For a clear, `candidate_value` is null. An accepted clear has a prior value
and a null accepted value. A rejected observation can also have a null
candidate when evidence is insufficient. Its kind is still observation
and its accepted value and profile version remain unchanged. Other accepted
events require a candidate matching the resulting accepted value. An
accepted value change requires a version increase. Same-value observations
remain distinguishable by operation identity. A different value alone
does not establish a change in the person, and a submission does not
establish correction or confirmation intent.

Evidence supports source, status, nullable confidence from 0 to 1,
observation and analysis timestamps, confirmation and confirmation time,
model and algorithm identifiers, quality, and controlled limitation codes.
The validator and database reject unsupported keys, nested objects, malformed
typed evidence, arbitrary limitation text, and path-like identifiers.
Images, coordinates, raw measurements, matrices, provider payloads, storage
keys, and credentials belong outside this table. Candidate evidence never
asserts that a rejected value became accepted.

## Ownership and transaction boundaries

A composite foreign key from `(user_id, source_run_id)` enforces run ownership.
It uses a supporting unique constraint on `analysis_runs(user_id, id)`.
Deleting a run nulls only `source_run_id`, leaving the owner, history and
allowlisted evidence intact. The migration uses PostgreSQL 16 or newer for
the evidence checks. Timeline lookup is indexed by owner, attribute, recording
time, and ID. A partial owner/run index supports run unlinking.

`AttributeHistoryRepositorySQL.append` stages the insert in the caller's
transaction. Equivalent owner/operation/ordinal replays return the existing
record. Conflicts raise `AttributeHistoryCollision`. Content comparison
uses the stored fields, including the run reference. The verification
boundary described below explicitly rejects pruned-run operations.
Concurrent duplicates are resolved by PostgreSQL's uniqueness constraint
at READ COMMITTED. Stronger isolation
can require retrying the caller's transaction. The repository never updates
`UserState` or commits independently. Reads require the owner.
Callers must supply the authenticated or otherwise verified owner.

### Owner-scoped read access

Reads are owner-scoped and never mutate `UserState`, never increment profile
version, and never emit history events. Two bounded reads exist:

- `AttributeHistoryRepository.list_for_attribute(user_id, attribute_key, limit)`
  — one canonical attribute, `1 <= limit <= 100`, newest-first.
- `AttributeHistoryRepository.list_for_owner(user_id, attribute_key=None,
  limit=50, offset=0)` — optional canonical attribute filter, `1 <= limit <=
  100`, nonnegative offset; deterministic newest-first ordering by
  `recorded_at DESC, id DESC`; no unbounded retrieval.

A canonical-attribute filter rejects unsupported keys. An empty timeline
returns `[]`. `AttributeHistoryRepositorySQL` issues `WHERE user_id = :owner`
and never crosses accounts. Account deletion cascades; history access must not
continue through stale authentication or cached responses after deletion.

### Safe typed projection

`AttributeHistoryView` (`app.domain.attribute_history`) is an allowlisted
internal projection. It preserves previous vs candidate vs accepted value,
event kind (observation/submission/correction/confirmation/clear/reprocessing),
outcome (accepted/rejected), reason, profile versions, `recorded_at`, optional
`source_run_id`, and allowlisted `AttributeHistoryEvidence`. It excludes raw
images, landmarks, measurements, transformation matrices, provider payloads,
arbitrary provenance, internal diagnostics, `operation_key`, `event_ordinal`,
and owner `user_id`. It never fabricates missing timestamps, confidence, or
confirmation intent; historical confirmation ambiguity (confirmed flag without
confirmation method/timestamp) is preserved as unknown.

`project_attribute_history(record, cleared_attribute_keys=())` projects one
record; `query_owner_history(records, user_id=..., attribute_key=None,
limit=50, offset=0, cleared_attribute_keys=())` applies owner scoping,
filtering, newest-first stable ordering, bounded pagination, and projection
over in-memory records (database-independent). History is never a competing
recommendation input and never restores cleared/superseded values.

`list_for_owner` paginates stored rows, while `query_owner_history` paginates
after applying visibility filters. Applying the projection to one raw SQL page
can produce a short or empty page even when more visible events exist. Passing
the same offset to both layers can also skip visible events. Any approved
public read must apply rejected and clear-state visibility filters to the full
owner-scoped query before applying the visible-page offset and limit once.

### Rejected candidates

Rejected-candidate recording has no enabled path and production rejected-
observation recording stays disabled. The safe projection excludes rejected
records by default; rejected candidates are not exposed to owner-facing reads.

### Ordinary clear vs permanent erasure

Ordinary clear removes the active accepted value and active evidence, preserves
unrelated information, and prevents old analysis/history from restoring it. It
is distinct from permanent history erasure. Whether ordinary clear hides,
retains, or erases historical values, and whether a separate permanent
history-erasure action exists, is **unapproved**; any future public projection
fails closed for cleared-attribute history pending that policy.
`query_owner_history`/`project_attribute_history` accept `cleared_attribute_keys`
and withhold records for the supplied keys. Omission, an empty set, or an
incorrect set can expose prior values to the internal caller. Before any
approved public integration, require verified current visibility from the
authoritative `UserState` of the authenticated owner, in a read consistent with
the history page. Withhold results if this context is missing, stale, invalid,
or cannot establish visibility. Request-supplied keys and a raw page's clear
events cannot establish current visibility. Account deletion
cascade-erases history independently of ordinary clear. No irreversible
deletion is implemented based on an unapproved assumption.

### Retention safeguards

No approved retention duration or scheduled retention deletion exists. No
retention job is registered. `retention_eligible(record, now, duration_days)`
is a pure eligibility check returning `False` unless `duration_days` is a
positive configured value; it never deletes and never touches current
`UserState`. Retention is separate from analysis-run pruning; existing
pruned-run replay protection (`AttributeHistoryRunUnavailable`) is preserved.
No automatic retention deletion occurs without explicit policy approval.

No public history endpoint or Flutter history screen is exposed.

Retention, ordinary-clear visibility, public history exposure and production
activation require owner review. Downgrade removes the history table and its data.
It is not a lossless production rollback.

## Drafting and replay verification

`build_attribute_history_events` projects final scalar decisions supplied by
a caller. The existing scalar analysis filter and isolated tests share the
same user-protection and confidence checks. An outcome is explicit. Equal
values alone cannot distinguish a rejected candidate from a new accepted
observation. Capture decisions against the latest locked owner row and use
the actual profile version from the decision or successful write. For a
rejection, record the unchanged version at that decision boundary. A later
unrelated write can advance the row independently.

Ordinals are fixed by registry position, from face shape at 0 to style
type at 5. Duplicated scalar and facial representations produce one face
shape row when they describe the same final decision. Different decisions
for that slot must be reconciled first. The Initial Scan and full Hairstyle
Scan can both supply scalar vision and shared facial candidates within one
run. Profile-only hairstyle, Beard and Grooming reuse evidence and can mark
journey completion. Reuse and completion do not draft an observation.

A verified live analysis run supplies the opaque operation UUID and source
run ID. Resolve it against the owner and hold a key-share lock for the caller's
transaction. A pruned or foreign run is ineligible. An otherwise exact
low-level replay with a cleared link and unavailable run raises
`AttributeHistoryRunUnavailable`. A different live run, changed candidate,
or changed evidence remains a content collision. There is no stored immutable
original run ID after pruning, so a cleared link never matches an arbitrary
non-null reference, and the repository never restores it.

Manual submission and reprocessing callers supply a distinct opaque UUID
allocated once per logical operation, before internal retries. No PATCH
key was added. Separate HTTP PATCH requests cannot be identified as retries.
A distinct run can record the same observed value. Multiple valid decisions
for one scalar within one run need a separate operation design before
production integration.

A submitted scalar, a new observation, or reprocessing with an actual
scalar decision can draft an event even when the value repeats. A
metadata-only evidentiary change is eligible only when it comes from a
new explicit observation or submission. Accepted clears of present scalar
values emit a clear event. Clearing an absent scalar emits none. Preferences,
settings, hydration, and journey completion alone supply no scalar decisions.
These drafting rules do not change profile version behavior.

Facial projection copies only recognized source and version identifiers,
status, confidence, an available timezone-aware analysis timestamp,
confirmation flag, and quality. Model-reported uncalibrated confidence and
the experimental marker map to controlled limitation codes. Other free-form
limitations, raw diagnostics, capture metadata, and malformed identifiers or
timestamps are omitted. Insufficient evidence remains representable as a
status or rejection reason. Run identity comes from the verified operation.

## Writer integration and test-only activation

`FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED` defaults to false. Settings reject
enabling it outside `FANSIVIBE_ENV=test`. Disabled writers use their
existing SQL paths without accessing history. The isolated verification
database must be at revision `0042` for required history writes. A required
history error aborts the associated profile transaction.

Authenticated scalar PATCH allocates one operation UUID for the submission.
It records accepted scalars and clears of present values in registry order,
using the locked pre-write and actual resulting row versions. A separate
PATCH allocates a different operation ID. Preferences, settings, GET, and
clears of absent scalars produce no events. Ordinary submissions remain
submissions.

With recording enabled, Initial Scan and image-based Hairstyle submit their
scalar and shared-facial candidates to one owner-row transaction. The selected
face shape is written once, along with any other supported scalars produced by
the adapter. The verified owner run supplies operation identity. The analysis
request's existing replay path returns the stored run. A second attempt to
apply an already recorded writer operation fails before reconciling again.
Missing or foreign run IDs are rejected. Reprocessing uses a separate opaque
operation identity, records only a newly accepted interpretation, and cannot
revive a cleared shape from stale measurements.

The repository stages accepted history before its existing profile commit.
A combined scan write advances the profile version once. Run completion and
learning writes remain separate. Reuse in profile-only Hairstyle, Beard and
Grooming, journey completion, guest analysis, and authenticated Save produce
no appearance history. Rejected-candidate recording has no enabled path.

Production activation, retention of rejected observations, ordinary-clear
visibility, and public history exposure remain for owner review.
