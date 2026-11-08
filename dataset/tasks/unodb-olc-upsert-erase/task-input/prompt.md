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

The shared state is `V4` and `V5`. `V4` is a member of `Values` or
the `Empty` marker.

The upserter state contains its phase `V3`, the value observed by its update
function in `V2`, and that observation's version in `V1`. The
concurrent writer has phase `V7` and its selected replacement value in
`V6`.

`V3` is one of these strings. `"idle"` means the upserter has no operation in
progress. `"observed"` means it saved an observation. `"released"` means it
released its read state. `"retraversing"` means it arrived at the node again.
`"write_locked"` means validation succeeded and it holds the write lock.
`"erased"` means it erased the value and still holds the lock. `"key_absent"`
means it found the key absent and takes the insert path. `"insert_unlock"`
means it inserted a value and still holds the lock. `"done"` means it
unlocked after an erase or an insert. Every restart sets `V3` to `"idle"`.

`V7` is one of these strings. `"idle"` means the writer has no operation in
progress. `"locked"` means it holds the write lock. `"written"` means it
installed its selected value. `"erased_w"` means it erased the key. `"done"`
means it unlocked. The writer chooses its next value when it moves from
`"done"` to `"idle"`.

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

Keep the following source action boundaries:

- Upserter: `O12`, `O13`, `O9`,
  `O10`, `O14`, `O16`, `O18`,
  `O15`, `O11`, `O8`, `O17`, and `O7`.
- Writer: `O23`, `O26`, `O22`, `O25`, `O24`, and
  `O21`.

`O5` is their disjunction, and `Next` is the same relation. `Spec` starts with
`Init`, permits stuttering, and applies weak fairness to `O5`.

## Faults

There are no crashes, memory reclamation failures, malformed values, or weak
memory effects. Interference comes only from the two modeled operations.

## Fairness

Weak fairness applies to the complete `O5` relation. The finite config also
uses a version state constraint. Therefore, the configured progress property
is diagnostic when this bounded config is used; the safety results are the
authoritative source evidence.

## Properties

`O6` checks all state domains. `O1` requires the value at a
successful erase to equal the upserter's saved observation. `O2`
forbids the upserter and writer from both holding the write lock.
`O20` relates odd versions to exactly one write-lock owner.
`O3` forbids the upserter from reaching its erase point with an
empty slot. `O19` says the upserter eventually completes. `O4` bounds `V5`
at ten.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Empty`, `Values`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17`, `O18`, `O19`, `O2`, `O20`, `O21`, `O22`, `O23`, `O24`, `O25`, `O26`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
