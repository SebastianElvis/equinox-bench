# Natural-language formalization task

## Model

Model a fixed `Server` set replicating client `Value`s with majority quorums,
term-based elections, and a single leader per term. Bound elections and
restarts by `MaxElections` and `MaxRestarts`.

## State

`messages` is a bag. Per server maintain `currentTerm`, `state`, `votedFor`,
`log`, `commitIndex`, candidate `votesGranted`, and leader `nextIndex`,
`matchIndex`, and `pendingResponse`. Auxiliary `acked`, `electionCtr`, and
`restartCtr` track acknowledged values and bound the model. Initially all
servers are term-one followers with empty logs, no vote, and no messages.

## Communication

Vote and append request/response records may be delayed, reordered,
duplicated, or dropped. Append responses can be pending while a leader
continues replication.

## Transitions

`RequestVote(i)` begins an election and self-votes. Vote handlers update
newer terms, grant at most one vote to an up-to-date candidate, and collect
responses. `BecomeLeader(i)` requires a majority and initializes follower
indices. `ClientRequest(i,v)` appends a term-tagged value. `AppendEntries(i,j)`
sends a prefix-consistent suffix; followers reject a bad prefix, truncate the
first conflict, or append entries. Responses update next/match indices.
`AdvanceCommitIndex(i)` commits a current-term entry on a majority and may
acknowledge client values. `Restart(i)` resets volatile state without erasing
the log. `Next` also permits message duplication and loss.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the source
`Next`.

## Faults

Servers may restart and messages may be lost or duplicated. Stable logs
survive restart; there are no Byzantine failures.

## Fairness

`Spec` has no fairness. `LivenessSpec` adds `NoStuttering`, forcing each step
to make progress for diagnostic liveness runs.

## Properties

`NoLogDivergence` compares committed prefixes. `LeaderHasAllAckedValues`
prevents acknowledged-value loss. `CommittedEntriesReachMajority` checks
replication of committed entries. `ValuesNotStuck` and `ValueAllOrNothing`
are liveness diagnostics; `TestInv` combines safety checks.

## Observable Interface

Expose all source constants; variables `messages`, `acked`, `electionCtr`,
`restartCtr`, `currentTerm`, `state`, `votedFor`, `log`, `commitIndex`,
`votesGranted`, `nextIndex`, `matchIndex`, `pendingResponse`; candidate behavior
entry points `Init`, `Next`; and `Quorum`, `Restart(i)`, `RequestVote(i)`,
`AppendEntries(i,j)`,
`BecomeLeader(i)`, `ClientRequest(i,v)`, `AdvanceCommitIndex(i)`,
`UpdateTerm`, `HandleRequestVoteRequest`, `HandleRequestVoteResponse`,
`RejectAppendEntriesRequest`, `AcceptAppendEntriesRequest`,
`HandleAppendEntriesResponse`, `DuplicateMessage(m)`, `DropMessage(m)`,
`NoStuttering`, `Spec`, `LivenessSpec`, and every property named above.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned [standard replication model](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/Raft.tla)
and its [source notes](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/README.md).
