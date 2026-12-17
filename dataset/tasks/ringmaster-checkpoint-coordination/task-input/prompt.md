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
oldest lease index that has not timed out. `V7` is the latest checkpoint.

The configuration file assigns two model values. The first model value is
outside `Node`. It is the no-node value. The no-node value means no leader
and an empty log entry. The second model value is the no-lease value. It
means no lease. Use the two names that the configuration file gives for
these values. In the checked configuration, the set of log indices is `O2`.

`V9` is a function on every ordered pair `<<src, dst>>` of nodes. The pairs
include each node with itself. Each `V10` entry is a function that maps every
log index to a node or to the no-node value. A lease is a record with exactly the
fields `"node"` and `"counter"`. The field `"node"` holds the node, and the
field `"counter"` holds the log index. `V2` maps each node to a lease or to
the no-lease value. `V7` is a record with exactly the fields `"log"` and
`"counter"`. The field `"log"` holds a sequence of log entries. The field
`"counter"` holds the exclusive upper index of that prefix.

Initially every node is up and every path in `V9` is `TRUE`. `V8` is the no-node value.
Every `V10` entry maps every log index to the no-node value. `V3`, `V6`, and `V11` are
1 everywhere. `V7` has the full blank log, which maps every log index to
the no-node value, and the counter 1. Every `V2` entry is the no-lease value. Every
`V1` and `V5` entry is `FALSE`.

A path from `src` to `dst` is live when `src` and `dst` are up and `V9` is
`TRUE` for `<<src, dst>>`. Two nodes are connected when the paths in both
directions are live. The first open index is the smallest log index whose
entry is the no-node value in every node's log. A node has a quorum when it is up and
at least `Majority` nodes are connected to it. The node counts itself through
its own path.

## Communication

The leader writes replicated requests into an open log index, propagates them
over live links, and nodes process committed entries. Checkpoint permission is
itself replicated, separating grant, propagation, processing, start, and
finish.

## Transitions

Each step changes only the variables and entries that its description
names.

Node failure has no enabling condition. It sets the node's `V4` to `FALSE`.
It sets `V8` to the no-node value when the failed node is the leader. It sets the
node's `V3` and `V6` to 1, its `V2` to the no-lease value, and its `V1` and
`V5` to `FALSE`. It keeps the node's `V10`, `V11`, and `V7`.

Recovery needs a down node. It sets the node's `V4` to `TRUE`. It replaces
the node's log with the first `c - 1` entries of the `V7` log, followed by the
node's own entries from index `c` to the end. Here `c` is the `V7` counter.
It sets the node's `V3` to `c` and its `V6` to 1. It sets the node's `V2` to
the no-lease value and its `V1` and `V5` to `FALSE`. It keeps `V8`.

A path failure needs two distinct nodes. It sets `V9` to `FALSE` for that
ordered pair. A path recovery has no enabling condition. It sets `V9` to
`TRUE` for any ordered pair.

An election needs `V8` equal to the no-node value. The candidate must be up, must not
be taking a checkpoint, and must have a quorum. Its `V3` must equal the first
open index. The election sets `V8` to the candidate and sets the candidate's
`V1` to `FALSE`.

A request needs a leader that has a quorum. The proposed node must differ from
the leader and must be connected to the leader. When the leader's `V2` entry
is a lease, the lease must be replaceable. A lease is replaceable when its
`"counter"` is below `V11`. A lease is also replaceable when its holder is
connected to the leader and its `"counter"` is below the holder's `V6`. The
request writes the proposed node at the first open index. It writes into the
log of every node that has a live path from the leader, the leader included.
Other logs do not change. The request sets only the leader's `V2` entry to the
lease for the proposed node at the first open index.

Propagation from `src` to `dst` needs a live path from `src` to `dst`. At
every index where the `dst` log is the no-node value, it copies the `src` entry. Other
`dst` entries do not change.

Processing needs an up node that is not taking a checkpoint. The entry at the
node's `V3` index must not be the no-node value. Processing increases the node's `V3`
by one. It sets the node's `V1` to `TRUE` exactly when the node is not the
leader, the entry names the node, and the index is not below `V11`.
Otherwise it sets the node's `V1` to `FALSE`. When the node is the leader,
`V2` does not change. Otherwise the node's `V2` becomes the no-lease value
if the index is below `V11`. Otherwise the node's `V2` becomes the lease for
the entry node at that index.

A checkpoint start needs only the node's `V1`. It sets the node's `V5` to
`TRUE`. A checkpoint finish needs the node's `V5`. It sets the node's `V6` to
the node's `V3`. It sets `V7` to the record whose `"log"` holds the first
`V3 - 1` entries of the node's log and whose `"counter"` is the node's `V3`.
It sets the node's `V2` to the no-lease value and its `V1` and `V5` to
`FALSE`.

A timeout step needs some log with an entry other than the no-node value at the index
`V11`. It increments `V11`. It clears each permission and active-checkpoint
flag whose lease index is not greater than the old `V11`. `Next` schedules
these actions and the node and link failure or recovery actions.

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

`O2` is `1..MaxLog`, and `O3` is `0..MaxNat`. `O4` is the set of all
permutations of `Node`. `O5` requires at least one unused log index.
The configuration replaces the natural numbers with `O3`. It uses `O5` as the state constraint and `O4` as the symmetry set.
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
