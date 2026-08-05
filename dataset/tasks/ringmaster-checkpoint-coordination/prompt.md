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

Nodes/links fail and recover; a reachable quorum elects a leader. The leader
proposes checkpoint permission according to `ShouldReplaceLease`, which must
not replace a still-valid lease merely because another node appears eligible.
Requests propagate and are processed in log order. A permitted live node
starts one checkpoint, finishes it at its execution position, and releases
eligibility for later rotation. `TriggerTimeout` advances/adapts timeout
counters under varying execution rates. `Next` schedules every environment,
replication, lease, and checkpoint action.

## Faults

Crash/recovery, asymmetric network failure/recovery, leader failover, and
clock/execution-rate variation are modeled. Logs merge on recovery; there are
no Byzantine nodes.

## Fairness

`Spec` includes `TemporalAssumptions`, the source fairness/environment
conditions needed for progress.

## Properties

`TypeInvariant` types all state. `SafetyInvariant` ensures exclusive
checkpointing, valid leases, monotonic log/checkpoint positions, and correct
coordination. `TemporalInvariant` covers rotation/progress. The checker also
exposes `O5` and deliberately incorrect optimized lease
replacement for mutant discrimination.

## Observable Interface

Expose constants `Node`, `Majority`, `MaxLog`, `MaxNat`; variables
`V4`, `V9`, `V8`, `V10`, `V3`,
`V6`, `V2`, `V1`,
`V5`, `V11`, `V7`; and
`ReadLog`, `WriteLog`, `MergeLogs`, `OpenIndices`, `TypeInvariant`,
`SafetyInvariant`, `TemporalInvariant`, `NodeFailure`, `NodeRecovery`,
`NetworkFailure`, `NetworkRecovery`, `ElectLeader`, `ShouldReplaceLease`,
all replicated-request actions, `StartCheckpoint`, `FinishCheckpoint`,
`TriggerTimeout`, `Init`, `Next`, `TemporalAssumptions`, `Spec`.

## Deliverables

Write executable `Solution.tla`, preserving replicated lease grants.
