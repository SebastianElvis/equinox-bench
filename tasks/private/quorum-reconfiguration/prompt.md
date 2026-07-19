# Epoch-fenced quorum reconfiguration

## Model

`Node` is a finite set with at least three distinct model values. `Value` is a
finite nonempty set. `NoValue` is distinct from every member of both `Node` and
`Value`. `MaxEpoch` is a nonnegative integer; epochs are `0..MaxEpoch`.
`InitialMembers` is a nonempty subset of `Node`. A quorum of a membership set
is any subset containing strictly more than half of that membership.

The protocol is a one-decree decision protocol: many attempts and membership
changes may occur, but every successful attempt must preserve the single value
chosen by any earlier attempt.

## State

Expose the variables and exact TLA+ types listed below. The
`acceptedEpoch` and `acceptedValue` entries are persistent storage. All other
per-attempt bookkeeping is coordinator state. Initially the committed epoch is
zero, the membership is `InitialMembers`, every node is up, every persistent
accepted value is `NoValue`, `decided` is `NoValue`, and the phase is idle.

| Variable | Exact TLA+ type |
|---|---|
| `epoch` | `0..MaxEpoch` |
| `members` | `SUBSET Node` |
| `phase` | `{"idle", "preparing", "writing"}` |
| `pendingEpoch` | `0..MaxEpoch` |
| `pendingMembers` | `SUBSET Node` |
| `requested` | `Value \cup {NoValue}` |
| `proposal` | `Value \cup {NoValue}` |
| `oldAcks` | `SUBSET Node` |
| `newAcks` | `SUBSET Node` |
| `up` | `SUBSET Node` |
| `acceptedEpoch` | `[Node -> 0..MaxEpoch]` |
| `acceptedValue` | `[Node -> (Value \cup {NoValue})]` |
| `decided` | `Value \cup {NoValue}` |

## Communication

Communication is abstracted as nondeterministic receipt of acknowledgements.
Only an up node in the relevant membership may acknowledge. An acknowledgement
already collected by the coordinator remains collected if that node later
crashes. Duplicate acknowledgements have no additional effect.

## Transitions

- `Begin(v, newMembers)` is enabled only while idle, before `MaxEpoch`, for
  `v` in `Value` and a nonempty `newMembers` subset of `Node`. It starts
  `epoch + 1`, records the request and pending membership, clears both
  acknowledgement sets, clears the selected proposal, and enters preparing.
- `PrepareAck(n)` is enabled for an up node in the committed membership while
  preparing. It adds that node to `oldAcks` without changing persistent state.
- `InstallView` requires `oldAcks` to be a quorum of the committed membership.
  Examine the persistent accepted pairs of exactly those responders. If any
  responder has a non-`NoValue` accepted value, select the value at the highest
  accepted epoch represented by the responders. All nonempty values tied at
  that highest epoch must agree. If no responder has an accepted value, select
  the requested value. Enter writing. Do not yet change the committed epoch or
  membership.
- `WriteAck(n)` is enabled while writing for an up node in the pending
  membership. The node persistently accepts the selected proposal at
  `pendingEpoch`, and is added to `newAcks`. It may not overwrite a different
  value already accepted at the same epoch or overwrite a higher epoch.
- `Commit` requires `newAcks` to be a quorum of `pendingMembers`. Atomically
  install `pendingEpoch` and `pendingMembers`, set `decided` to the proposal if
  it was previously empty (otherwise it must already equal the proposal),
  and return to idle.
- `Crash(n)` removes an up node from `up`. It changes no persistent state and
  removes no acknowledgement already collected.
- `Recover(n)` adds a crashed node to `up`, preserving all persistent state.

Every transition must leave all state not mentioned above unchanged.

## Faults

Nodes are crash-recovery. Crashes and recoveries may happen at any time.
Persistent accepted epochs and values survive. There are no Byzantine faults.

## Fairness

For every node, `PrepareAck(n)` and `WriteAck(n)` are weakly fair.
`InstallView` and `Commit` are weakly fair. Crashes, recoveries, and `Begin`
have no fairness requirement.

## Properties

`TypeOK` must assert the exact public types and constant assumptions above.
`Safety` includes `TypeOK`, agreement of all nonempty accepted values at the
same epoch, and the following certificate condition: when
`decided` is nonempty, a quorum of the currently committed membership
persistently stores that value.

`Liveness` is conditional. For any active attempt and any fixed set of nodes,
if from some point onward that same set remains up and is a quorum of the
phase's relevant membership—committed membership while preparing, pending
membership while writing—the attempt eventually returns to idle. Thus a set
that spans a phase change must be a quorum of both the old and pending
memberships. Merely having a different majority available at every instant is
not sufficient.

## Observable Interface

Use every variable and the following exact action signatures:
`Begin(v, newMembers)`, `PrepareAck(n)`, `InstallView`,
`WriteAck(n)`, `Commit`, `Crash(n)`, and `Recover(n)`. Expose `Init`, `Next`,
`Spec`, `TypeOK`, `Safety`, and `Liveness` exactly. Auxiliary state is allowed.

## Deliverables

Submit the standard direct-TLA+ or PlusCal package.
