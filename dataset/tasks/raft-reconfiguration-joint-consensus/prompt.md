# Natural-language formalization task

## Model

Model a bounded `Server` universe whose initial cluster has
`InitClusterSize` members. Membership transitions use an old/new joint
configuration entry followed by a new-only configuration entry.

## State

Maintain unreliable message bag, acknowledged values and bounded counters;
per server maintain current configuration, term, role including `NotMember`,
vote, log, commit index, election votes, next/match indices, and pending
response. Configurations are derived from log entries and can roll back with
log truncation.

## Communication

Vote, append, and snapshot messages may be lost or duplicated. Snapshots
carry enough committed state and configuration to initialize lagging members.

## Transitions

Normal election and replication use the configuration at the relevant log
position. `AppendOldNewConfigToLog(i)` begins a valid bounded add/remove
change. While joint, election and commitment require a majority of both old
and new member sets. Only after the joint entry commits may
`AppendNewConfigToLog(i)` append the new-only entry, whose commitment uses
the new set. At most one change is pending. Restart and guarded
same-identity blank reset actions expose the source's documented stale
configuration hazard. Snapshot actions repair servers outside append range.

The candidate `Init` must admit the same initial states as the source `Init`;
the candidate `Next` must implement the source `Next` transition relation.

## Faults

Restarts, loss/duplication, and guarded blank resets occur; no Byzantine
behavior occurs.

## Fairness

`Spec` has no fairness; `LivenessSpec` adds non-stuttering progress.

## Properties

`OldNewCommitted(i,index)` and `NewConfigReachesMajority(i,index)` capture
the two stages. Also require `ReconfigurationCompletes`,
`MaxOneReconfigurationAtATime`, `NoLogDivergence`,
`LeaderHasAllAckedValues`, and `CommittedEntriesReachMajority`.

## Observable Interface

Expose every source constant. Expose variables `messages`, `acked`,
`electionCtr`, `restartCtr`, `reconfigCtr`, `valueCtr`, `config`,
`currentTerm`, `state`, `votedFor`, `log`, `commitIndex`, `votesGranted`,
`nextIndex`, `matchIndex`, and `pendingResponse`. Require `Init`, `Restart(i)`,
`ResetWithSameIdentity(i)`, `UpdateTerm`, `RequestVote(i)`,
`HandleRequestVoteRequest`, `HandleRequestVoteResponse`, `BecomeLeader(i)`,
`ClientRequest(i,v)`, `AppendEntries(i,j)`, `RejectAppendEntriesRequest`,
`AcceptAppendEntriesRequest`, `HandleAppendEntriesResponse`,
`AdvanceCommitIndex(i)`, `IsValidReconfiguration`,
`AppendOldNewConfigToLog(i)`, `AppendNewConfigToLog(i)`,
`SendSnapshot(i,j)`, `HandleSnapshotRequest`, `HandleSnapshotResponse`,
`DuplicateMessage(m)`, `DropMessage(m)`, `Next`, `Spec`, `LivenessSpec`, and
all property operators named above.

The candidate semantic entry points are `Init`, `Next`; these names are exact.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, preserving the
two-stage joint-quorum transition.

## Source record
Grounded in the pinned [joint-consensus model](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/RaftWithReconfigJointConsensus.tla)
and its [source analysis](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/standard-raft/README.md).
