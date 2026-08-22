# Natural-language formalization task

## Model

Model nodes `Node` maintaining a replicated log and coordinating exclusive
checkpoint leases. `Majority` identifies quorums. Nodes and directed network
paths can fail/recover; local execution rates and adaptive timeouts vary.

## State

Environment state: `V4`, `V9`. Replication state: `V8`,
`V10`, `V3`, and `V6`. Checkpoint state:
`V2`, `V1`, `V5`,
`V11`, and `V7`. A lease identifies holder, log
position, and timeout evidence; a checkpoint records node/log position.

## Communication

The leader writes replicated requests into an open log index, propagates them
over live links, and nodes process committed entries. Checkpoint permission is
itself replicated, separating grant, propagation, processing, start, and
finish.

## Transitions

Nodes and links fail and recover. A reachable quorum elects a leader. The
leader proposes checkpoint permission according to a lease-replacement
predicate. This predicate must not replace a still-valid lease merely because
another node appears eligible. Requests propagate and are processed in log
order. A permitted live node starts one checkpoint, finishes it at its
execution position, and releases eligibility for later rotation. A timeout
action advances and adapts timeout counters under varying execution rates.
`Next` schedules every environment, replication, lease, and checkpoint action.

## Faults

Crash/recovery, asymmetric network failure/recovery, leader failover, and
clock/execution-rate variation are modeled. Logs merge on recovery; there are
no Byzantine nodes.

## Fairness

The behavior specification includes the source fairness and environment
conditions needed for progress.

## Properties

The type invariant checks all state. The safety invariant ensures exclusive
checkpointing, valid leases, monotonic log and checkpoint positions, and
correct coordination. The temporal invariant covers rotation and progress.
The checker also exposes `O5` and a deliberately incorrect optimized lease
replacement for mutant discrimination.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Majority`, `MaxLog`, `MaxNat`, `Node`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: none
- Operators: `Init`, `Next`, `NoCheckpointLease`, `NoNode`, `O1(currentLease)`, `O2`, `O3`, `O4`, `O5`, `Spec`

## Deliverables

Write executable `Solution.tla`, preserving replicated lease grants.
