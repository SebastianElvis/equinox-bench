# Natural-language formalization task

## Model

Model dynamically reconfigurable follower-pull replication over composite
host/disk server identities. Voters and observers may be unattached, voted,
prospective, candidate, follower, leader, resigned, or dead. The finite
constants bound topology perturbations, crashes, reconfigurations, values,
and spontaneous pre-votes.

## State

Expose all source state vectors: server identities, roles and states, current
epoch, known leader, vote and pre-vote evidence, logs, high watermarks,
configuration, follower match/fetch state, pending client acknowledgments,
network connectivity/messages, and liveness/invariant auxiliary counters.

## Communication

Pre-vote/vote messages precede epoch change. Begin-quorum establishes a new
leader. Followers and observers pull entries with fetch messages; rejection
can identify the leader, while divergence responses identify a truncation
point. Connectivity is an explicit undirected relation changed by an action.

## Transitions

A causal or permitted spontaneous timeout moves a voter into `Prospective`
without incrementing the epoch. Pre-vote grants use log freshness and do not
persist a vote. `ConcludePreVote(s)` begins a real election only after
majority pre-vote support; ordinary vote handling then advances epoch and can
elect a leader. Higher-epoch evidence can cancel prospective/candidate state.

Leader, fetch, truncation, high-watermark, crash/recovery, composite-identity,
and one-at-a-time add/remove behavior follow the supplied dynamic membership
model. A leader removed by its own command remains long enough to commit it,
then `AdvanceHwmAndResign` changes state. `ChangeNetworkConnectivity` is
restricted under liveness testing to preserve a potentially functioning
majority. `Next` schedules all source actions.

## Faults

Bounded network partitions and state-losing crashes occur. Messages are
asynchronous. There are no Byzantine faults; fresh disk identities prevent
incarnation reuse.

## Fairness

`Spec` omits fairness. `LivenessSpec` includes `Fairness`, weakly fair across
timeouts, pre-vote completion, elections, begin-quorum, fetches, and response
handling. With `TestLiveness`, additional guards rule out perturbation cycles.

## Properties

Safety: `LogMatching`, `ElectionSafety`, `LeaderCompleteness`, `Durability`,
`NoIllegalState`, and `ValidRolesAndStates`. Liveness:
`ValuesEventuallyAcked`, `ReconfigurationNotStuck`,
`EventuallyLeaderElected`, and `NotStuckInProspective`.

## Observable Interface

Expose every source type/configuration constant and every state vector named
above. Require `ChangeNetworkConnectivity`, `RestartWithState(s)`,
`CrashLoseState(s)`, `CheckQuorumResign(s)`, all voter/resigned timeout
actions, `SendPreVoteRequests(s)`, `GrantPreVote`, `GrantVote`,
`HandleVoteRequest(s,peer)`, `HandleVoteResponse(s,peer)`,
`ConcludePreVote(s)`, `BecomeLeader(s)`, client, begin-quorum, fetch,
divergence, high-watermark, add/remove-voter and start-server actions,
`Init`, `Next`, `Fairness`, `Spec`, `LivenessSpec`, and every property named
above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Pre-vote must not
increment epoch or persist a real vote.

## Source record
Grounded in the pinned [KIP-996/KIP-853 artifact](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kraft/kip_996/kraft_kip_996.tla)
and [liveness guide](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kraft/kip_996/README.md).
