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

The source defines committed-prefix `NoLogDivergence`,
`CommittedEntriesReachMajority`, `LeaderHasAllAckedValues`, and `TestInv`.
The unchanged upstream finite configuration checks `NoLogDivergence` and
`LeaderHasAllAckedValues`.

## Observable Interface

Expose constants `Server`, `Value`, `Follower`, `Candidate`, `Leader`, `Nil`,
`RequestVoteRequest`, `RequestVoteResponse`, `PullEntriesRequest`,
`PullEntriesResponse`, `LeaderNotifyRequest`, `EqualTerm`, `LessOrEqualTerm`,
`MaxElections`, and `MaxRestarts`.

Expose variables `messages`, `acked`, `electionCtr`, `restartCtr`,
`currentTerm`, `state`, `leader`, `votedFor`, `log`, `commitIndex`,
`votesGranted`, `votesLastEntry`, and `matchIndex`.

Expose source operators and actions `Quorum`, `LastTerm(xlog)`, `Send(m)`,
`SendMultiple(msgs)`, `Duplicate(m)`, `Discard(m)`,
`Reply(response,request)`, `ReceivableMessage(m,mtype,term_match)`, `Min(s)`,
`Max(s)`, `NeedsTruncation(i,m)`, `TruncateLog(i,m)`,
`ValidPullPosition(i,m)`, `CompareEntries(index1,term1,index2,term2)`,
`LastCommonEntry(i,lastIndex,lastTerm)`, `InitServerVars`,
`InitCandidateVars`, `InitLeaderVars`, `InitLogVars`, `InitAuxVars`, `Init`,
`Restart(i)`, `UpdateTerm`, `RequestVote(i)`, `HandleRequestVoteRequest`,
`HandleRequestVoteResponse`, `BecomeLeader(i)`, `ClientRequest(i,v)`,
`LearnOfLeader`, `SendPullEntriesRequest(i,j)`, `RejectPullEntriesRequest`,
`NewCommitIndex(i,iMatchIndex)`, `AcceptPullEntriesRequest`,
`HandleSuccessPullEntriesResponse`, `HandleFailPullEntriesResponse`,
`DuplicateMessage(m)`, `DropMessage(m)`, `Next`, `Spec`,
`MinCommitIndex(s1,s2)`, `NoLogDivergence`, `TestInv`,
`LeaderHasAllAckedValues`, and `CommittedEntriesReachMajority`.

## Deliverables

Write executable `Solution.tla`; do not replace pull with push replication.

## Source record
Grounded in the pinned [second pull variant](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/pull-raft/PullRaftVariant2.tla).
