# Snapshot-based hazard reclamation

## Model

`Thread` and `Node` are finite nonempty sets. `Null` is distinct from every
node, and `InitialHead` is a node. There is one shared pointer and one hazard
slot per thread. Nodes are never reused in this bounded protocol; reclamation
is permanent.

## State

Use these exact public type aliases:

```tla
Control == {"idle", "reading", "validating", "using", "retiring", "scanning"}
MaybeNode == Node \cup {Null}
```

All control values are the exact quoted TLA+ strings shown above. `Null` is the
distinguished constant and is not the string `"Null"`. Expose the exact
variables and types in the interface. Initially `head` is
`InitialHead`; every thread is idle; all observed pointers and hazard slots are
`Null`; the retired and freed sets and every scan snapshot are empty.

## Communication and memory

Each transition is atomic and the model is sequentially consistent. Reading
the shared pointer and publishing a hazard are deliberately separate. A hazard
slot protects a node only after publication. A scan uses a fixed snapshot:
later hazard changes do not modify `scanProtected`.

## Transitions

- `BeginRead(t)` requires an idle thread and a non-null head. It copies `head`
  into `observed[t]` and enters reading.
- `Publish(t)` requires reading. It copies `observed[t]` to `hazard[t]` and
  enters validating. Publication is allowed even if the node was retired or
  reclaimed in the intervening window; publication itself does not dereference
  the node.
- `ValidateSuccess(t)` requires validating and equality of `head` and
  `observed[t]`. It enters using without changing protection.
- `ValidateRetry(t)` requires validating and inequality of those pointers. It
  clears both the hazard and observed pointer and returns to idle.
- `FinishUse(t)` requires using. It clears protection and observation and
  returns to idle.
- `Retire(t)` requires an idle thread and a non-null head. Atomically set the
  head to `Null`, add the removed node to `retired`, record it in
  `observed[t]`, and enter retiring.
- `BeginScan(t)` requires retiring. Snapshot the set of all non-null values
  currently present in any hazard slot into `scanProtected[t]`, then enter
  scanning.
- `Reclaim(t,n)` requires `t` to be scanning, `n` to be retired but not yet
  freed, and `n` to be absent from that thread's fixed scan snapshot. Add `n`
  to `freed`. Do not consult current hazard slots in place of the snapshot.
- `FinishScan(t)` requires scanning and that every retired, non-freed node
  absent from this scan's snapshot has already been freed. Clear the thread's
  snapshot. Return to idle if all retired nodes are now freed; otherwise return
  to retiring so that a later scan can reconsider nodes protected by this
  snapshot. Clear the observation only when returning to idle.

Every transition leaves unmentioned state unchanged. Retired and freed nodes
never leave their sets.

## Fairness

For each thread, `BeginScan(t)` and `FinishScan(t)` are weakly fair. For every
thread and node, `Reclaim(t,n)` is weakly fair. Reader-side steps and `Retire`
have no fairness requirement.

## Properties

`Safety` includes `TypeOK`, monotonic/containment discipline for retirement,
and memory safety: a thread in `using` has a non-null observed node that is
not freed and equals its published hazard.

`Liveness` has two parts. If all remaining retired nodes are absent from every
hazard slot from some point onward, a thread in retiring or scanning eventually
returns to idle. Also, each retired node that is absent from all hazard slots
from some point onward is eventually freed.

## Observable Interface

Use every variable, action signature, and required operator exactly as declared
in the supplied interface. Auxiliary state is allowed.

## Deliverables

Submit the standard direct-TLA+ or PlusCal package. The fully reclaimed state
with a null head and all threads idle is legitimate quiescence, not an error;
disable TLC deadlock checking when validating this finite terminating model.
