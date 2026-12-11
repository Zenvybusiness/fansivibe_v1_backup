# GG3.3 concurrency and recovery verification

## Lock

Windows uses a nonblocking byte-range lock with `msvcrt.locking` over a persistent file handle. POSIX uses `fcntl.flock`. This run exercised Windows. A bounded wait refuses contention or an unsupported platform. Closing the handle or terminating its process releases the operating-system lock. A subsequent writer opens the same lock file. The application never breaks a lock based on file age. Registry publication, planning and commit use the same lock. Consumers re-read the authoritative base and exact registry bytes before commit and retry.

The fixture trust model assumes cooperating writers and stewards and excludes replacement or deletion of the lock file by an actor with direct directory control. Testing real independent principals and a deployable ACL or signed public-verifier configuration is a separate activation condition. The Windows tests use local temporary directories and separate spawned processes.

## Acceptance and crash states

| On disk | Interpretation |
| --- | --- |
| Temporary root with missing files or unsigned/incomplete manifest | Incomplete or invalid. Ignored when rebuilding accepted state. |
| Temporary root with complete manifests and bytes | Complete but uncommitted. Kept separate from accepted state. |
| Final directory with authenticated commit, canonical manifest and all expected bytes | Accepted by verified replay. |
| Final directory with missing, altered, extra or contradictory contents | Integrity hold. The writer refuses staging without rewriting the directory. |
| A temporary root left empty after final rename | The independently verified final directory determines acceptance. |

The writer flushes staged files and renames the fully written package on the same volume. There is no separate acceptance index to finalize after rename. Recovery reconstructs effective state by replaying accepted packages and leaves interrupted output untouched. The tests use process termination before writing, during record or manifest creation, before and after rename, and during replay. Machine power-loss durability and storage or network filesystem behavior are outside this Windows process-termination verification.

## Executable race outcomes

Competing identity creates and incompatible existing-version updates each accepted one writer. The conflicting normalized alias reservations blocked both competing attempts before commitment. Identical inputs produced one accepted batch and one verified retry. Both non-conflicting batches were accepted. Registry changes while waiting on the lock were visible after acquisition, revocation during staging blocked rename, and lock timeout left the existing lock intact. All process interruption cases completed recovery as expected.
