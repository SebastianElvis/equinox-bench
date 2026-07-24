# Natural-language formalization task

## Model

Model one stage of optimistic lock coupling in an adaptive radix tree. One
upserter finds an existing key, lets an update function observe its value, and
receives a request to erase it. The upserter must release its optimistic read
state, traverse again, validate the version, and erase only if the observed
value is still current. One concurrent writer may update, remove, or reinsert
the same key.

Use a finite nonempty set `Values` and a distinct `Empty` marker. A natural
number version is even while the node is unlocked and odd while one writer
holds its write lock.

## State

The shared state is `value` and `version`. `value` is a member of `Values` or
the `Empty` marker.

The upserter state contains its phase `upc`, the value observed by its update
function in `u_observed`, and that observation's version in `u_obs_ver`. The
concurrent writer has phase `wpc` and its selected replacement value in
`w_new_val`.

Initially the key exists with any value, the version is zero, both processes
are idle, the upserter's saved observation is empty at version zero, and the
writer has selected any allowed value.

## Shared-memory interaction

The upserter first observes an existing value only while the version is even.
It saves the value and version, releases its read state, and traverses again.
If the key is still present and the version still matches, it acquires the
write lock by making the version odd. A version mismatch restarts the
operation. Encountering a write-locked node also restarts it. If the key was
removed, it restarts and then follows the absent-key insert path. That path
locks the node, inserts a selected value, unlocks, and completes.

After successful validation, the upserter erases the value while holding the
write lock, then increments the version to unlock. It later returns to idle.

The writer may acquire the write lock from idle. While holding it, the writer
either installs its selected value or erases the key. It then increments the
version to unlock, chooses a value for a later operation, and returns to idle.

## Transitions

Keep the following upstream action boundaries:

- Upserter: `UObserve`, `UObserveAbsent`, `UInsertOnAbsent`,
  `UInsertUnlock`, `URelease`, `URetraverse`, `UValidate`,
  `URestartOnLocked`, `UKeyGone`, `UErase`, `UUnlock`, and `UDone`.
- Writer: `WLock`, `WWrite`, `WErase`, `WUnlockWrite`, `WUnlockErase`, and
  `WDone`.

`Step` is their disjunction. `Spec` starts with `Init`, permits stuttering, and
applies weak fairness to `Step`.

## Faults

There are no crashes, memory reclamation failures, malformed values, or weak
memory effects. Interference comes only from the two modeled operations.

## Fairness

Weak fairness applies to the complete `Step` relation. The finite config also
uses a version state constraint. Therefore, the configured progress property
is diagnostic when this bounded config is used; the safety results are the
authoritative source evidence.

## Properties

`TypeOK` checks all state domains. `CASSafety` requires the value at a
successful erase to equal the upserter's saved observation. `MutualExclusion`
forbids the upserter and writer from both holding the write lock.
`VersionConsistency` relates odd versions to exactly one write-lock owner.
`NoEraseOfEmpty` forbids the upserter from reaching its erase point with an
empty slot. `UpsertProgress` says the upserter eventually completes.

## Observable Interface

Expose exactly:

- Constants: `Values`, `Empty`
- Variables: `value`, `version`, `upc`, `u_observed`, `u_obs_ver`, `wpc`,
  `w_new_val`
- Actions: `UObserve`, `UObserveAbsent`, `UInsertOnAbsent`, `UInsertUnlock`,
  `URelease`, `URetraverse`, `UValidate`, `URestartOnLocked`, `UKeyGone`,
  `UErase`, `UUnlock`, `UDone`, `WLock`, `WWrite`, `WErase`,
  `WUnlockWrite`, `WUnlockErase`, `WDone`
- Operators: `Init`, `Step`, `Spec`, `TypeOK`, `CASSafety`,
  `MutualExclusion`, `VersionConsistency`, `NoEraseOfEmpty`,
  `UpsertProgress`, `StateConstraint`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. Keep
the required names and action boundaries. The supplied finite configuration
uses two values and bounds the version counter at ten through the exact
upstream constraint.

## Source record
This task is grounded only in the pinned UNOdb
[TLA+ root](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/OLCUpsertErase.tla),
[finite config](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/OLCUpsertErase.cfg),
and [verification README](https://github.com/unodb-dev/unodb/blob/7f2e05b3a1d14b9fd2742a92b86778c1a5bf04f8/spec/tla/README.md).
