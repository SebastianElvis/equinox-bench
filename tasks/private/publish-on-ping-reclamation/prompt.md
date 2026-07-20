# Bounded publish-on-ping reclamation

## Model

Model a finite shared-memory reclamation subsystem. `Thread` and `Node` are
nonempty finite sets. `MaxCounter` is a positive natural-number bound. `None`
is distinct from every thread, node, and counter. Each thread has one private
reservation slot and one shared publication slot.

The exact phase strings are `idle`, `active`, and `scanning`. Counters range
over `0..MaxCounter`, are monotone, and never wrap. A ping scan may start only
when every counter can still be incremented.

## State

Initially all nodes are live, every thread is idle, both reservation slots are
`None`, every publication counter is zero, every retirement set and wait set
is empty, every owner is `None`, and no node is freed. Each reclaimer's
collected counter vector is initially all zero.

A node is exactly one of live, retired in one owner's set, or freed. Retirement
sets retain freed nodes as immutable history. Once a node has an owner, that
owner never changes. Freed nodes are never reused.

## Operations and retirement

`BeginOperation(t)` requires `t` to be idle. It enters `active` and clears its
private reservation.

`Protect(t,n)` requires an active thread and a live node. It writes `n` only to
`localReservation[t]`. It does not change shared publication state or execute
a publication acknowledgement. Replacing an earlier private reservation is
allowed.

`ClearReservation(t)` requires an active thread with a non-`None` private
reservation and clears only that private slot.

`EndOperation(t)` requires an active thread. It enters `idle` and clears the
private reservation. It does not need to clear the older shared publication:
stale shared reservations are conservative.

`Retire(t,n)` requires `t` to be active and `n` to be live. It removes `n`
from `live`, inserts it in `retired[t]`, and permanently records owner `t`.
A private reservation already acquired by any thread remains usable.

## Ping, publication, and acknowledgement

`BeginPingScan(t)` requires `t` to be active and its retirement set to contain
an unfreed node. It also reserves bounded counter capacity: for every thread
`u`, the current value of `publishCounter[u]`, plus the number of scanning
requesters that currently await `u`, plus one for the new scan, must be at
most `MaxCounter`. This prevents the finite bound from stranding an already
accepted scan. The action:

1. changes `t` to `scanning`;
2. copies the entire old `publishCounter` vector into
   `collectedCounter[t]`;
3. publishes `t`'s current private reservation to
   `sharedReservation[t]`;
4. increments `publishCounter[t]`; and
5. initializes `awaiting[t]` to every thread other than `t`.

The action neither changes another thread nor clears `t`'s private
reservation.

`PublishOnPing(target,requester)` requires distinct threads, a scanning
requester, and `target` in `awaiting[requester]`. The target copies its current
private reservation to its shared slot, increments its publication counter,
and is removed from that requester's wait set. The resulting counter must be
strictly greater than the value that requester collected. Signal handling
does not restart, quiesce, or clear the target.

Concurrent requesters have independent wait sets. One publication action
answers exactly the named requester's pending ping; coalescing is outside this
finite abstraction.

## Reclamation and scan completion

`Reclaim(t,n)` requires `t` to be scanning, its wait set empty, `n` to be an
unfreed member of `retired[t]`, and `n` absent from every shared reservation.
It adds `n` to `freed` without changing retirement history.

`FinishScan(t)` requires `t` to be scanning with an empty wait set and every
unfreed member of `retired[t]` to occur in the current shared-reservation set.
It returns `t` to `active` and clears only `awaiting[t]`. Thus all unprotected
owned nodes must be reclaimed before completion, while protected nodes remain
retired for a later scan.

## Fairness and properties

`Spec` adds weak fairness for each `PublishOnPing`, `Reclaim`, and
`FinishScan` instance. No operation is forced to begin, no node is forced to
retire, and an active thread is not forced to end.

`TypeOK` checks every exact finite type. `Safety` includes `TypeOK`, lifecycle
partition and unique ownership, stable retirement ownership, absence of a
freed private reservation, empty private reservations in idle threads, and
counter/wait-set consistency.

`Liveness` says that every scan eventually returns to `active`, and any
unprotected owned node in a scan whose acknowledgements have completed is
eventually freed.

## Observable interface

Declare exactly the observable variables and parameterized actions listed in
`task.yaml`. Auxiliary state is allowed, but every required action must be
reachable and have the observable behavior above.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. Direct TLA+ and
PlusCal are accepted; PlusCal is translated before scoring.
