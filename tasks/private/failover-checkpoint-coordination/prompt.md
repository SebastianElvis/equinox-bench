# Bounded failover checkpoint coordination

## Model

Model a replicated service that periodically creates checkpoints while normal
requests continue to use a majority-replicated durable log. `Node` is a
nonempty finite set, `MaxLease` and `MaxFaults` are positive bounds, and
`Majority` is the configured quorum size. The supplied configurations satisfy
`1 <= Majority <= Cardinality(Node)`. `None` is distinct from every node and
natural number.

The log contains only special checkpoint-lease requests. Each such request
names exactly one replica that may create a checkpoint. A request's one-based
log index is its lease identifier. The model abstracts agreement: `log` is the
single chosen sequence, while `replicas[n]` is node `n`'s durable prefix of it.

`reachable[n]` means that `n` belongs to the current mutually connected
component. A quorum exists exactly when at least `Majority` nodes are both up
and reachable. This finite abstraction deliberately does not model asymmetric
links.

Use the exact public type alias:

```tla
MaybeNode == Node \cup {None}
```

Thus `leader` has type `MaybeNode` and `leaseTarget` has type
`[Node -> MaybeNode]`. `None` is the supplied distinguished model value, not
the string `"None"`.

## Initial state

Initially all nodes are up and reachable, there is no leader, and the chosen
log and every replica log are empty. All execution counts, lease identifiers,
completion payloads, the latest checkpoint boundary, and the fault counter are
zero. Every lease target is `None`; no node may or is taking a checkpoint; and
no lease has timed out.

## Leader election and replication

`Elect(n)` requires no current leader, a connected quorum, and an up,
reachable candidate. The candidate must be completely caught up:
`replicas[n] = log` and `executed[n] = Len(log)`. A node currently taking a
checkpoint cannot be elected. Election makes it leader and revokes any
checkpoint permission it held; other state is unchanged.

`IssueLease(target)` requires a live, reachable leader, a connected quorum,
an up and reachable nonleader target, and room below `MaxLease`. The leader's
previous lease is replaceable only if:

- it has no previous lease;
- that lease index has timed out; or
- the previous target is up and reachable and its durable completion payload
  is strictly greater than the old lease index.

In particular, becoming leader does not by itself make a lease naming that
same node replaceable.

Issuance appends `target` to `log`. Every up, reachable node whose replica was
exactly the old chosen log atomically receives the appended entry; lagging,
down, and unreachable nodes retain their durable prefix. The issuing leader
records the new lease index and target immediately.

`Propagate(src,dst)` requires distinct, up, reachable nodes and a destination
with a shorter replica prefix. It appends exactly the next entry known by the
source to the destination. It cannot skip, reorder, overwrite, or invent an
entry.

## Execution and checkpointing

`Execute(n)` requires an up node that is not taking a checkpoint and has an
unexecuted entry in its local replica. It executes exactly the next index.
For a nonleader it replaces local lease metadata with that index and target.
Its `canCheckpoint[n]` becomes true exactly when the request names `n` and the
index has not timed out. Otherwise it becomes false.

Executing a log entry at the current leader never grants checkpoint
permission and does not overwrite the leader's lease metadata, which may
already describe a later request issued before local execution catches up.
Every execution advances `executed[n]` by exactly one.

`StartCheckpoint(n)` requires an up nonleader whose permission is true and
which is not already taking a checkpoint. It changes only
`takingCheckpoint[n]` to true.

`FinishCheckpoint(n)` requires an up nonleader that is taking a checkpoint.
It ends the checkpoint and revokes permission, clears that node's lease
identifier and target, and publishes `executed[n] + 1` as its durable
completion payload. The global checkpoint boundary becomes the maximum of its
old value and `executed[n]`.

`ExpireLease(k)` requires a chosen, not-yet-timed-out lease index. It adds the
index to `timedOut` and revokes both permission and in-progress checkpoint
status at every node whose current lease has that index. It does not clear
lease metadata or change log execution.

## Crash, recovery, and communication faults

`Fail(n)` requires an up node and remaining fault budget. It marks the node
down and increments `faultsUsed`. If it was leader, leadership becomes
`None`. Its execution count, volatile lease identifier and target, permission,
and checkpoint-in-progress flag reset to their initial values. Its durable
replica log, completion payload, connectivity bit, and all global durable
state survive.

`Recover(n)` is enabled for a down node. It marks the node up, reconstructs
its replica as the complete chosen log, and sets its execution count to the
latest checkpoint boundary. Volatile lease state and checkpoint flags are
cleared. Recovery consumes no additional fault budget and does not elect the
node.

`BreakLink(n)` requires a reachable node and remaining fault budget. It marks
that node unreachable and increments `faultsUsed`; it does not automatically
remove an existing leader. `RestoreLink(n)` marks an unreachable node
reachable and consumes no budget.

## Fairness

`Spec` is `Init /\ [][Next]_vars` with weak fairness, for each node, of
recovery, connectivity restoration, next-entry execution, receiving a next
entry from some source, starting a permitted checkpoint, and finishing an
in-progress checkpoint. It also weakly fairly schedules the disjunction of
all enabled elections. Lease issuance, failure, partition, and timeout are not
forced.

## Properties

`TypeOK` checks all declared finite types and bounds.

`Safety` includes `TypeOK` and requires:

- every durable replica is a prefix of the chosen log;
- no execution count exceeds its local durable prefix;
- at most one node is permitted to checkpoint or is taking one;
- the leader is neither permitted nor taking a checkpoint;
- checkpoint permission implies a current unexpired self-targeting lease; and
- taking a checkpoint implies permission.

`Liveness` says that every in-progress checkpoint eventually stops, and every
permission to checkpoint eventually either starts a checkpoint or is revoked.

## Observable interface

Declare exactly the observable variables and parameterized actions listed in
`task.yaml`. Auxiliary state and helper operators are allowed, but required
actions must remain reachable and their observable effects must match this
description.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. Direct TLA+ and
PlusCal are accepted; PlusCal is translated before scoring.
