# Natural-language formalization task

## Model

Model fixed `Server` replicas and `Value`s using term elections but
follower-initiated log pulling. Servers are follower, candidate, or leader.

## State

Maintain message bag, acknowledged values and bounded counters; per server
maintain term, role, known leader, vote, log, commit index, votes granted,
the last entry reported with votes, and pairwise `matchIndex`.

## Communication

Vote and pull-entry request/response messages may be reordered, lost, or
duplicated. Pull requests carry a proposed common log position. Responses
return a suffix on success or information used to back up on failure.

## Transitions

Candidates collect votes plus each voter's last entry. On election,
`BecomeLeader(i)` uses that evidence to initialize agreement knowledge rather
than conventional next indices. Followers learn the leader and send pull
requests. A leader validates the position, returns its suffix and commit
bound, or rejects. Success truncates conflicts, appends entries, and advances
commit; failure uses `LastCommonEntry` to retry earlier. Leaders append client
values; restart preserves logs.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the source
`Next`.

## Faults

Messages may be lost/duplicated and servers restart. No Byzantine behavior.

## Fairness

`Spec` allows stuttering and has no fairness.

## Properties

Require committed-prefix `NoLogDivergence`, majority replication, and
`LeaderHasAllAckedValues`; `TestInv` combines source safety checks.

## Observable Interface

Expose all source constants and variables, including `leader`,
`votesLastEntry`, and `matchIndex`; require candidate semantic entry points
`Init`, `Next`; `Restart(i)`,
`UpdateTerm`, `RequestVote(i)`, vote handlers, `BecomeLeader(i)`,
`ClientRequest(i,v)`, `LearnOfLeader`, `SendPullEntriesRequest(i,j)`,
`RejectPullEntriesRequest`, `AcceptPullEntriesRequest`, success/failure
response handlers, duplicate/drop actions, `Spec`, and all Properties
operators.

## Deliverables

Write executable `Solution.tla`; do not replace pull with push replication.

## Provenance

Grounded in the pinned [second pull variant](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/pull-raft/PullRaftVariant2.tla).
