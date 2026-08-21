# Natural-language formalization task

## Model

Model TiKV region-level resolved timestamps over a finite set `RM` of keys in
one region. A timestamp service increases monotonically. Region transaction
events are applied asynchronously to a resolver through one ordered channel.

## State

For each key record whether its transaction is prewritten or committed,
prewrite and commit timestamps, its ordered event log, and the applied offset.
For each resolver key record the minimum active prewrite timestamp. Maintain
the timestamp service value, a queue of published resolved timestamps paired with output
indices, a queue of committed timestamps, the event channel, and its handled
offset.

Initially all keys are committed at timestamp zero with empty logs, resolver
minimums are zero, the timestamp service has a positive seed, and all queues are empty.

## Communication

Prewrite, commit, and rollback events are appended to each key's local log.
An application action forwards them to the global channel in arbitrary
interleaving while it preserves each key's order. Fetch-timestamp requests
share that channel, and the resolver handles only its next message.

## Transitions

- An ordinary prewrite allocates a new start timestamp. A pessimistic
  prewrite may deliberately use a stale start timestamp.
- Commit or rollback is enabled only after the key's latest prewrite event has
  been applied. Commit allocates a later commit timestamp; rollback clears the
  active prewrite.
- Applying advances one key's offset and forwards its next event.
- Handling prewrite installs that key's minimum active timestamp; commit
  clears it and appends the commit timestamp; rollback clears it.
- Fetch obtains a possibly stale current timestamp. Resolution publishes the
  nondecreasing maximum of the prior resolved timestamp and the minimum of
  active prewrites plus the fetched timestamp, recording the corresponding
  future output index.

## Faults

Cross-key events may be arbitrarily reordered by application. Fetch timestamps
may be stale, and pessimistic starts may precede the current timestamp service
value. Per-key
event order is reliable.

## Fairness

When no active minimum remains and a fetch was handled, a resolved timestamp
must eventually be published. The base behavior specifications do not add
unrelated fairness.

## Properties

The type invariant constrains state. A committed key has either zero
timestamps or a prewrite timestamp strictly before its commit timestamp.
Every published resolved timestamp is less than all relevant later commit
outputs at and after its recorded index.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `RM`, `k1`, `k2`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.
