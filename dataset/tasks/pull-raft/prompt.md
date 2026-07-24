# Natural-language formalization task

## Model

Model a finite set `Server` replicating values `Value` in term-tagged logs.
Servers occupy the distinct roles `Follower`, `Candidate`, and `Leader`;
`Nil` is a reserved non-server value. Elections and restarts are bounded by
`MaxElections` and `MaxRestarts`.

## State

`messages` is a bag of protocol records. Per server maintain `currentTerm`,
`state`, presumed `leader`, `log`, `commitIndex`, candidate
`votesGranted`, and leader/follower agreement matrix `matchIndex`.
`acked` tracks client values and acknowledgment status, while `electionCtr`
and `restartCtr` bound exploration. Initially terms are one, servers are
followers, leaders are `Nil`, logs are empty, commit indices and match indices
are zero, and no message exists.

## Communication

The network can delay, reorder, duplicate, and drop messages. Vote
requests/responses establish a leader. A leader-notification request tells
followers whom to pull from. Pull requests ask the leader for entries after a
follower-supplied matching position; pull responses either provide a suffix
and commit index or reject the proposed position.

## Transitions

`RequestVote(i)` starts a bounded election; vote handlers update terms, apply
the log-freshness comparison, and collect a majority. `BecomeLeader(i)` sets
the winner and initializes agreement tracking. `LearnOfLeader` processes a
leader notification. `ClientRequest(i,v)` appends at a leader.

A follower uses `SendPullEntriesRequest(i,j)` to request entries from its
presumed leader. The leader accepts only a valid common position and responds
with the remaining suffix and committed bound, otherwise rejects. On success,
the follower truncates conflicts, appends the supplied suffix, advances its
commit index safely, and sends a new request if still behind. On failure it
backs up using `LastCommonEntry`. Duplicate/drop actions model the network;
`Restart(i)` resets volatile state without erasing the log.

## Faults

Messages may be lost or duplicated and servers may restart within the bound.
There is no Byzantine behavior or persistent-log loss.

## Fairness

`Spec` permits stuttering and adds no fairness.

## Properties

`NoLogDivergence` requires compatible committed prefixes.
`LeaderHasAllAckedValues` prevents acknowledged-value loss.
`CommittedEntriesReachMajority` requires committed entries on a majority.
`TestInv` combines principal safety checks.

## Observable Interface

Expose constants `Server`, `Value`, `Follower`, `Candidate`, `Leader`, `Nil`,
`RequestVoteRequest`, `RequestVoteResponse`, `PullEntriesRequest`,
`PullEntriesResponse`, `LeaderNotifyRequest`, `EqualTerm`,
`LessOrEqualTerm`, `MaxElections`, `MaxRestarts`; variables `messages`,
`acked`, `electionCtr`, `restartCtr`, `currentTerm`, `state`, `leader`, `log`,
`commitIndex`, `votesGranted`, `matchIndex`; and operators/actions `Quorum`,
`NeedsTruncation(i,m)`, `TruncateLog(i,m)`, `ValidPullPosition(i,m)`,
`LastCommonEntry(i,lastIndex,lastTerm)`, `Init`, `Restart(i)`, `UpdateTerm`,
`RequestVote(i)`, `HandleRequestVoteRequest`,
`HandleRequestVoteResponse`, `BecomeLeader(i)`, `ClientRequest(i,v)`,
`LearnOfLeader`, `SendPullEntriesRequest(i,j)`,
`RejectPullEntriesRequest`, `AcceptPullEntriesRequest`,
`HandleSuccessPullEntriesResponse`, `HandleFailPullEntriesResponse`,
`DuplicateMessage(m)`, `DropMessage(m)`, `Next`, `Spec`,
`NoLogDivergence`, `TestInv`, `LeaderHasAllAckedValues`,
`CommittedEntriesReachMajority`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. The data flow must
remain follower-pull rather than leader-push.

## Source record
This prompt paraphrases the pinned
[follower-pull replication specification](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/pull-raft/PullRaft.tla).
