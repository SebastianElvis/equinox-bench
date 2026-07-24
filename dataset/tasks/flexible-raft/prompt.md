# Natural-language formalization task

## Model

Model servers `Server` that replicate values `Value` through terms and
leader election. Election requires `ElectionQuorumSize` votes; commitment
requires `ReplicationQuorumSize` copies. Require every election quorum to
intersect every replication quorum, but neither family must itself be a
majority. `MaxElections` and `MaxRestarts` bound the finite model.

## State

`messages` is a bag of request/response records. Per server record
`currentTerm`, role `state`, `votedFor`, sequence `log`, `commitIndex`,
`votesGranted`, and leader-only `nextIndex` and `matchIndex`. Auxiliary
`acked` tracks client values and acknowledgment status; `electionCtr` and
`restartCtr` bound exploration. Initially terms are one, roles are followers,
votes are `Nil`, logs empty, commit indices zero, and the message bag empty.

## Communication

The network may delay, reorder, duplicate, or drop messages. Message types
are vote requests/responses and append requests/responses. Each carries source,
destination, and the fields needed for its handler.

## Transitions

`Restart(i)` resets volatile election/leader state within the restart bound.
`RequestVote(i)` advances a candidate election and broadcasts vote requests.
Handlers update newer terms, grant at most one suitably up-to-date vote, and
collect responses. `BecomeLeader(i)` requires the configured election quorum.

`ClientRequest(i,v)` appends a term-tagged value at a leader.
`AppendEntries(i,j)` sends the suffix expected for follower `j`. Followers
reject inconsistent prefixes or truncate conflicts before accepting; leaders
update `nextIndex`/`matchIndex` from responses. `AdvanceCommitIndex(i)` commits
a current-term entry replicated on the configured replication quorum.
Independent actions duplicate or discard a chosen message. `Next` is the
disjunction of these local, receive, and network actions.

## Faults

Servers may restart, bounded by `MaxRestarts`; messages may be lost or
duplicated. There are no Byzantine faults or persistent-log loss.

## Fairness

`Spec` is `Init` plus the stuttering closure of `Next`, without fairness.

## Properties

`NoLogDivergence` compares committed prefixes. `LeaderHasAllAckedValues`
prevents acknowledged client values from disappearing from leaders.
`CommittedEntriesReachMajority` (retaining its upstream name) checks that
each committed entry reaches a replication quorum, which may be smaller than
a majority. `TestInv` combines the principal safety diagnostics.

## Observable Interface

Expose constants `Server`, `ElectionQuorumSize`, `ReplicationQuorumSize`,
`Value`, `Follower`, `Candidate`, `Leader`, `Nil`, `RequestVoteRequest`,
`RequestVoteResponse`, `AppendEntriesRequest`, `AppendEntriesResponse`,
`EqualTerm`, `LessOrEqualTerm`, `MaxElections`, `MaxRestarts`; variables
`messages`, `acked`, `electionCtr`, `restartCtr`, `currentTerm`, `state`,
`votedFor`, `log`, `commitIndex`, `votesGranted`, `nextIndex`, `matchIndex`;
and actions/operators `Init`, `Restart(i)`, `RequestVote(i)`,
`AppendEntries(i,j)`, `BecomeLeader(i)`, `ClientRequest(i,v)`,
`AdvanceCommitIndex(i)`, `UpdateTerm`, `HandleRequestVoteRequest`,
`HandleRequestVoteResponse`, `RejectAppendEntriesRequest`,
`AcceptAppendEntriesRequest`, `HandleAppendEntriesResponse`,
`DuplicateMessage(m)`, `DropMessage(m)`, `Next`, `Spec`,
`NoLogDivergence`, `TestInv`, `LeaderHasAllAckedValues`,
`CommittedEntriesReachMajority`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, preserving the two
independent quorum thresholds and bag-network semantics.

## Source record
This prompt paraphrases the pinned
[flexible-quorum replication specification](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/flexible-raft/FlexibleRaft.tla)
and its cited flexible-quorum research model.
