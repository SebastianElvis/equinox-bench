# Natural-language formalization task

## Model

Model fixed `Server` voters replicating `Value`s with epoch-based,
follower-pull consensus. Roles include follower, candidate, leader,
unattached, and voted. Elections/restarts are bounded.

## State

`messages` is an unreliable bag. Per server maintain `currentEpoch`, `state`,
`votedFor`, known `leader`, pending-fetch flag, `log`, `highWatermark`,
candidate votes, and leader follower-end offsets. Auxiliary acknowledged
values and counters bound the model.

## Communication

Vote and begin-quorum messages establish leadership. Fetch request/response
messages pull suffixes. A response can reject with leader/epoch information,
report divergence with an epoch/offset truncation point, or return entries and
high watermark. Messages may be lost or duplicated.

## Transitions

Timeout begins an election; vote handlers enforce epoch and log freshness.
`BecomeLeader` requires majority votes and begin-quorum notifies peers.
Leaders append client values. Followers send fetches, leaders validate their
position, and either reject, report divergence, or return a suffix. Followers
truncate on divergence, append successful results, and advance high
watermark. Restart preserves replicated state but resets volatile role.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Messages may be delayed, lost, or duplicated; servers restart without losing
logs. No Byzantine faults.

## Fairness

`Spec` has no fairness; `LivenessSpec` adds `NoStuttering`.

## Properties

Require `NoIllegalState`, `NeverTwoLeadersInSameEpoch`, committed-prefix
`NoLogDivergence`, majority durability, and acknowledged-value preservation.

## Observable Interface

Expose all source constants; variables `messages`, `acked`, `electionCtr`,
`restartCtr`, `currentEpoch`, `state`, `votedFor`, `leader`, `pendingFetch`,
`log`, `highWatermark`, `votesGranted`, `endOffset`; and `Init`, `Restart(i)`,
`RequestVote(i)`, vote handlers, `BecomeLeader(i)`,
`HandleBeginQuorumRequest`, `ClientRequest(i,v)`, `SendFetchRequest(i,j)`,
all reject/diverge/accept fetch actions and response handlers,
`DuplicateMessage(m)`, `DropMessage(m)`, `Next`, `Spec`, `LivenessSpec`, and
all Properties operators.

The candidate semantic entry points are `Init`, `Next`; these names are exact.

## Deliverables

Write executable `Solution.tla`, retaining follower-pull behavior.

## Source record
Grounded in the pinned [KRaft pull model](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/pull-raft/KRaft.tla).
