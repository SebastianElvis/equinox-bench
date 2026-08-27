# Natural-language formalization task

## Model

Model nodes `Node` maintaining a replicated log and coordinating exclusive
checkpoint leases. `Majority` identifies quorums. Nodes and directed network
paths can fail/recover; local execution rates and adaptive timeouts vary.

## State

`V4` records whether each node is up, and `V9` records each directed network
path. `V8` is the leader. `V10`, `V3`, and `V6` are each node's replicated
log, next execution index, and last vote payload. `V2`, `V1`, and `V5` are
each node's lease, permission flag, and active-checkpoint flag. `V11` is the
oldest lease index that has not timed out. `V7` is the latest checkpoint. A
lease identifies a node and log index. A checkpoint contains a log prefix and
the exclusive upper index of that prefix.

Initially every node and path is live, there is no leader, every log and
checkpoint log is blank, and every counter is the first log index. No node has
a lease, permission, or active checkpoint.

## Communication

The leader writes replicated requests into an open log index, propagates them
over live links, and nodes process committed entries. Checkpoint permission is
itself replicated, separating grant, propagation, processing, start, and
finish.

## Transitions

Node failure resets that node's volatile counters, lease, and checkpoint
flags. Recovery rebuilds its checkpoint prefix and retains its local log
suffix. An up, connected quorum can elect a noncheckpointing node only when
its execution index is the first open log index. The leader writes a lease at
that open index to every node with a live outgoing path. The proposed node
must differ from the leader and have a two-way connection to it. A current
lease can be replaced only after timeout or after its connected holder reports
a later completed index. Requests propagate by filling only missing log
entries and are processed in index order.

A permitted node starts one checkpoint. Finish records the prefix before its
execution index, reports that index, and clears its local lease and flags. A
timeout step increments `V11` only when some log has an entry at that index.
It clears permission and active-checkpoint flags whose lease index is not
greater than the old `V11`. `Next` schedules these actions and the node and
link failure or recovery actions.

## Faults

Crash/recovery, asymmetric network failure/recovery, leader failover, and
clock/execution-rate variation are modeled. Logs merge on recovery; there are
no Byzantine nodes.

## Fairness

The behavior permits stuttering. It applies weak fairness to each node and
link recovery. It applies strong fairness to each election, request,
propagation, processing, checkpoint-start, and checkpoint-finish action.

## Properties

The type invariant checks all state. The safety invariant ensures exclusive
checkpointing, valid leases, and nonconflicting logs. The temporal invariant
requires some permission and completed checkpoint eventually. It also
requires each permission or active checkpoint eventually to start, finish,
fail, or time out.

`O2` is `1..MaxLog`, and `O3` is `0..MaxNat`. `O4` is the union of all
permutations of `Node`. `O5` requires at least one unused log index.
`O1(currentLease)` is the deliberately incorrect replacement predicate. It
uses the correct timeout-or-reported-completion test, but also returns true
when the current lease holder is the leader.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Majority`, `MaxLog`, `MaxNat`, `Node`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: none
- Operators: `Init`, `Next`, `O1(currentLease)`, `O2`, `O3`, `O4`, `O5`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
