# Natural-language formalization task

## Model

Model region-level resolved timestamps over a finite set `RM` of keys in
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

Each `V7` entry is a record with fields `"state"`, `"pTS"`, `"cTS"`,
`"msgs"`, and `"appliedOffset"`. The `"state"` field is `"prewrited"` while
the key has an active prewrite and `"committed"` otherwise. The `"pTS"` and
`"cTS"` fields hold the prewrite and commit timestamps. The `"msgs"` field
holds the key's event log, and `"appliedOffset"` holds the number of applied
log events. Each `V5` entry is a record with the single field `"minPTS"`.

Each element of `V6` is a record with fields `"ts"` and `"index"`. The
`"ts"` field holds the resolved timestamp, and `"index"` holds the output
index. `V4` is a sequence of timestamps.

## Communication

Prewrite, commit, and rollback events are appended to each key's local log.
An application action forwards them to the global channel in arbitrary
interleaving while it preserves each key's order. Fetch-timestamp requests
share that channel, and the resolver handles only its next message.

Each event is a record. Its `"type"` field holds the event kind: `"Prewrite"`,
`"Commit"`, `"Rollback"`, or `"FetchTS"`.

- A `"Prewrite"`, `"Commit"`, or `"Rollback"` event has the fields `"type"`,
  `"rm"`, and `"ts"`. The `"rm"` field holds the key. The `"ts"` field holds
  the prewrite or commit timestamp, and it is zero for a rollback.
- A `"FetchTS"` event has the fields `"type"` and `"ts"`. The `"ts"` field
  holds the fetched timestamp.

## Transitions

- A prewrite on a key is enabled only when the key's `"state"` field in `V7`
  is `"committed"`. The new start timestamp is `V3` plus one, and `V3`
  increases by one. The prewrite sets `"state"` to `"prewrited"`, sets
  `"pTS"` to the new timestamp, and appends a `"Prewrite"` event to the key's
  log.
- Commit or rollback on a key is enabled only when the key's `"state"` field
  is `"prewrited"`, every event in the key's log has been applied, and the
  last event in the log is a `"Prewrite"` event.
- Commit sets `"state"` to `"committed"`, sets `"cTS"` to `V3` plus one,
  appends a `"Commit"` event with that timestamp, and increases `V3` by one.
  Commit keeps the `"pTS"` field unchanged.
- Rollback sets `"state"` to `"committed"`, sets `"pTS"` to zero, and appends
  a `"Rollback"` event. Rollback keeps the `"cTS"` field unchanged. Rollback
  does not change `V3`.
- Fetch appends a `"FetchTS"` event with the current `V3` value to `V1`, and
  then `V3` increases by one. Fetch has no guard.
- Apply selects one key with an unapplied log event. It increases that key's
  `"appliedOffset"` by one and appends that next event to `V1`.
- The resolver handles only the next unhandled message in `V1`, at position
  `V2` plus one. Each handling step increases `V2` by one.
- Handling a `"Prewrite"` event sets that key's `"minPTS"` in `V5` to the
  event timestamp. Handling a `"Commit"` event sets that key's `"minPTS"` to
  zero and appends the commit timestamp to `V4`.
- The selected `Next` relation does not handle `"Rollback"` events. When the
  next unhandled message is a `"Rollback"` event, the resolver handles no
  further message.
- Handling a `"FetchTS"` event tries a resolution with the event timestamp.
  The resolution takes the minimum over the set of nonzero `"minPTS"` values
  in `V5` together with the fetched timestamp. The resolution then takes the
  larger of that minimum and the prior resolved timestamp. The prior resolved
  timestamp is the `"ts"` field of the last element of `V6`, and it is zero
  when `V6` is empty.
- Resolution publishes only when the new resolved timestamp differs from the
  prior one. It then appends the new timestamp to `V4`. It also appends to
  `V6` a record whose `"index"` is the new length of `V4` plus one. When the
  value does not change, the step changes only `V2`.

## Faults

Cross-key events may be arbitrarily reordered by application. Fetch timestamps
may be stale. The selected `Next` relation has no pessimistic prewrite. Per-key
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
