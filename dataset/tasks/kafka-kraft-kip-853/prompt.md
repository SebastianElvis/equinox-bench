# Natural-language formalization task

## Model

Model hosts `Hosts` whose server identity combines host and generated disk
identifier. Servers are voters or observers and occupy follower, candidate,
leader, unattached, voted, resigned, or dead-with-no-state states. The
initial cluster has `InitClusterSize`; constants bound epochs, crashes,
restarts, values, topology changes, spawned servers, and add/remove changes.

## State

Expose the source state vectors: generated `server_ids`; `role`, `state`,
`leader`, `current_epoch`, `voted_for`, received votes; per-server `log`,
high watermark `hwm`, derived `config`, follower end offsets and fetch state;
pending client acknowledgments; network connectivity/messages; and all source
invariant and auxiliary counters.

## Communication

Replication is follower-pull. Vote and begin-quorum requests establish an
epoch; fetch requests ask a leader for a suffix. Responses may reject an
incorrect leader/epoch, return a divergence point for truncation, or supply
entries and high watermark. Network connectivity changes are explicit.

## Transitions

Servers may restart from durable state or lose all state and later start with
a fresh composite identity. Voters time out, request votes, and become leader
after a majority. Observers discover leaders by fetching. Followers and
observers fetch, truncate divergent logs, append entries, and advance the
high watermark.

An observer catches up before `AcceptAddVoterRequest`; the leader appends one
add command and replies immediately. `AcceptRemoveVoterRequest` similarly
appends a remove command. Membership changes as soon as the command appears
in a log and reverts if truncated. A removed leader remains an observer
leader long enough to commit its own removal, excluding itself from quorum,
then resigns. Followers not yet seeing removal may still fetch so they can
help commit it. `Next` exposes every action listed by the source.

## Faults

Connectivity partitions, message delay, bounded crashes/restarts, and
permanent loss of local state occur. Fresh disk identity prevents a blank
restart from impersonating the prior incarnation.

## Fairness

`Spec` has no fairness. `LivenessSpec` adds per-server weak fairness for
election, begin-quorum, fetch, and response handling actions.

## Properties

Require `LeaderHasAllAckedValues`, `AckedValueNotLost`, `NoLogDivergence`,
`NeverTwoLeadersInSameEpoch`, `NoIllegalState`, and `StatesMatchRoles`, plus
the source liveness properties when `TestLiveness` is true.

## Observable Interface

Expose every constant from the supplied configuration and type module, every
state component named above, and actions `RestartWithState(s)`,
`CrashLoseState(s)`, `CheckQuorumResign(s)`, `ObserverFetchTimeout(s)`,
`SendRequestVote(s)`, `HandleVoteRequest(s,peer)`,
`HandleVoteResponse(s,peer)`, `BecomeLeader(s)`, `ClientRequest(s)`,
`AcceptBeginQuorumRequest(s,peer)`, `SendFetchRequest(s,peer)`,
`RejectFetchRequest(s,peer)`, `DivergingFetchRequest(s,peer)`,
`AcceptFetchRequestFromVoter(s,peer)`,
`AcceptFetchRequestFromObserver(s,peer)`, `HandleFetchResponse(s,peer)`,
`StartNewServer`, `AcceptAddVoterRequest(s)`, `AcceptRemoveVoterRequest(s)`,
`ChangeNetworkConnectivity`, `Init`, `Next`, `Fairness`, `Spec`,
`LivenessSpec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, retaining
follower-pull replication and composite identities.

## Source record
Grounded in the pinned [KIP-853 artifact](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kraft/kip_853/kraft_kip_853.tla)
and [detailed source guide](https://github.com/Vanlightly/kafka-tlaplus/blob/823615e8a0962d0160c11d9affb2576c56b7c054/kraft/kip_853/README.md).
