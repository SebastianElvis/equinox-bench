# Natural-language formalization task

## Model

Model clients `Clients`, a fixed topic/partition universe, and one group
coordinator implementing heartbeat-driven incremental assignment. Bound
external perturbations by `MaxPerturbations`.

## State

Coordinator state comprises group members, per-member epoch/status and
assignments, group epoch/status, target assignment, and partition epochs.
Client state contains identity/connection, member epoch/status,
subscriptions/assignments, reconciliation process, and leave process.
Network state carries heartbeat requests/responses. Auxiliary counters
generate unique member/connection IDs and count perturbations.

## Communication

Clients send heartbeats containing member identity/epoch, subscriptions, and
owned partitions. Responses may carry errors, new epoch, pending revocations,
and pending assignments. The supplied network can delay and disconnect.

## Transitions

An unsubscribed client joins with epoch zero and receives a unique member ID.
Regular heartbeat handling fences stale identities/epochs, updates
subscriptions, increments group epoch when membership changes, computes a
target assignment, and advances each member through revoking, assigning, and
stable. Clients revoke before acknowledging and only then acquire new
partitions; partition epochs prevent simultaneous ownership. Explicit leave
uses epoch -1 and removes the member. Crash, session expiry, and reconnect
actions perturb convergence. `Next` combines client, coordinator, expiry,
network, and reconciliation actions.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Clients crash/reconnect and heartbeats may be delayed. The coordinator may
expire live or dead members. There are no Byzantine clients.

## Fairness

`Spec` has no fairness; `LivenessSpec` adds weak fairness for heartbeat,
reconciliation, leave, expiry, and network actions.

## Properties

Require `TypeOK`, `LegalTargetAssignment`, `NoDoubleClientAssignment`,
`ValidMemberEpoch`, `ValidStableGroupState`, `ValidPartitionEpoch`, and
`TestInv`. Liveness includes `EventuallyConverges` and monotonic client and
coordinator member epochs.

## Observable Interface

Expose all constants and variables declared by the source; require
`Converged`, all client heartbeat/leave/reconciliation/crash actions, all
coordinator bad/leave/regular heartbeat handlers, assignment builders,
expiry actions, `Init`, `Next`, `Fairness`, `Spec`, `LivenessSpec`, and every
Properties operator.

The candidate behavior entry points are `Init`, `Next`; these names are exact.

## Deliverables

Write executable `Solution.tla`, preserving revoke-before-assign and
partition epochs.

## Source record
Grounded in the pinned [KIP-848 consumer-group model](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/groupprotocol/consumer_group_protocol_kip_848_v2.tla).
