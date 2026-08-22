# Natural-language formalization task

## Model

Model TiKV region-level resolved timestamps over a finite set `RM` of keys in
one region. A timestamp service increases monotonically. Region transaction
events are applied asynchronously to a resolver through one ordered channel.

## State

`V7` records each key's transaction state, prewrite and commit timestamps,
ordered event log, and applied offset. `V5` records each resolver key's
minimum active prewrite timestamp. `V3` is the timestamp service value. `V6`
holds resolved timestamps with output indices. `V4` is the output timestamp
queue. `V1` is the event channel, and `V2` is its handled offset.

Initially all keys are committed at timestamp zero with empty logs, resolver
minimums are zero, `V3` is 100, and all queues are empty.

## Communication

Prewrite, commit, and rollback events are appended to each key's local log.
An application action forwards them to the global channel in arbitrary
interleaving while it preserves each key's order. Fetch-timestamp requests
share that channel, and the resolver handles only its next message.

## Transitions

- A prewrite allocates a new start timestamp.
- Commit or rollback is enabled only after the key's latest prewrite event has
  been applied. Commit allocates a later commit timestamp; rollback clears the
  active prewrite.
- Applying advances one key's offset and forwards its next event.
- Handling prewrite installs that key's minimum active timestamp. Handling
  commit clears it and appends the commit timestamp. The selected `Next`
  relation does not handle rollback messages.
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

The behavior specification has no fairness condition.

## Properties

The type invariant constrains state. A committed key has either zero
timestamps or a prewrite timestamp strictly before its commit timestamp.
Every published resolved timestamp is less than all relevant later commit
outputs at and after its recorded index.

The source also checks that, when every active minimum is zero and a fetch has
been handled, a resolved timestamp is eventually published. `O1` is the
configured set `{k1, k2}`. `O2` constrains `V3` to be less than 106.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `RM`, `k1`, `k2`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
