# Natural-language formalization task

## Model

Model a ZooKeeper ensemble through leader election and the discovery,
synchronization, and broadcast phases of atomic broadcast. Servers may be
online/offline and pairwise partitioned. `Parameters` bounds timeouts,
crashes, partitions, epochs, and transactions.

## State

Per server maintain election state, protocol phase `zabState`, epochs,
transaction history, last processed/committed/proposed/snapshot records,
accepted epoch and synchronization queues. Leader state tracks learners,
connections, election/ack sets, forwarding followers, and proposals.
Follower state tracks chosen leader, sync mode (`DIFF`, `TRUNC`, or `SNAP`),
and queued packets. FIFO protocol/election channels, online status,
partitions, recorded leaders, proposal audit log, violated-invariant flags,
and a parameter recorder are observable.

## Communication

Per-source/destination FIFO sequences carry election notifications and
discovery/sync/broadcast packets. Partition and crash actions can prevent
delivery; clean/discard actions model connection reset.

## Transitions

Fast election chooses a leader by epoch, transaction identifier, and server
identity with quorum support. The leader gathers follower-info and chooses a
new epoch. Followers acknowledge epochs, then synchronize by receiving a
diff, truncating to a common prefix, or installing a snapshot. A quorum of
new-leader acknowledgments lets the leader enter broadcast and send
up-to-date.

During broadcast, the leader assigns increasing transaction IDs, broadcasts
proposals, collects quorum acknowledgments, and broadcasts commit. Followers
append/apply proposals and commits in order. Crash/start and partition
start/recovery remove or restore learners, reset connections, and may trigger
a new election. `Next` schedules every election, environment, discovery,
synchronization, broadcast, and invalid-message filtering action.

## Faults

Servers crash/restart and links partition/recover within configured bounds.
Messages are asynchronous but FIFO per directed peer channel. No Byzantine
behavior occurs.

## Fairness

`Spec` is `Init` plus stuttering closure of `Next`, with no fairness.

## Properties

Require `TypeOK`, `CheckDuringAction`, both leadership properties,
`PrefixConsistency`, `Integrity`, `Agreement`, `TotalOrder`,
`LocalPrimaryOrder`, `GlobalPrimaryOrder`, and `PrimaryIntegrity`.

## Observable Interface

Expose every source constant and variable/state vector. Require `Init`, FLE
receive/timeout/handle/wait actions, cluster timeout, crash/start and
partition actions, follower-info/leader-info/ack-epoch actions, all sync-mode
and snapshot actions, new-leader/up-to-date actions, proposal/ack/commit
broadcast actions, `FilterNonexistentMessage`, `Next`, `Spec`, and every
Properties operator.

## Deliverables

Write executable `Solution.tla`, retaining FIFO channels and the distinct
election/discovery/synchronization/broadcast phases.

## Source record
Grounded in Apache ZooKeeper's pinned [3.7 system specification](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/system-spec/zk-3.7/ZkV3_7_0.tla).
