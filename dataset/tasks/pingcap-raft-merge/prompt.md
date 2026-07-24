# Natural-language formalization task

## Model

Model stores `Store` hosting two adjacent replicated regions `RegionA` and
`RegionB`, with distinguished leaders and quorum size. A source region can
prepare to merge into a target, commit the merge, or roll back.

## State

`messages` is a set of append requests/replies. `raft[i][r]` contains each
store/region log, replicated/commit/apply indices and leader metadata.
`region[i][r]` contains region epoch, status, merge metadata, and applied
key-range state. `client_requests_index` bounds client activity.

## Communication

Leaders send append messages independently for each region. Replies update
replication knowledge; messages may be delayed and reordered as set elements.

## Transitions

Normal/internal requests append region log records. A merge proposal appends
the prepare-merge record to the source. Application of that record freezes
the source at a minimum merge index. Target application occurs in two
observable steps: validate/record the source epoch and merge metadata, then
atomically incorporate the source range/state and tombstone the source.
If the target cannot complete, the source may append and apply rollback,
restoring normal status. Each region continues ordinary append/commit/apply
actions around these phases.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the source
`Next`.

## Faults

No Byzantine stores or explicit crashes are modeled. Nondeterministic
`WillPerformRollback` selects the rollback scenario.

## Fairness

`Spec` is the stuttering closure of `Next` without fairness.

## Properties

Require `TypeInvariant`, `OneLeaderInvariant`,
`AppendEntriesMessageInvariant`, `LogInvariant`, `ApplyIndexInvariant`,
`SimpliedRaftInvariant`, `RegionApplyInvariant`, `MergeLogInvariant`, and
their conjunction `RaftMergeInvariant`.

## Observable Interface

Expose these exact source constants: `Store`, `Region`, `RegionA`, `RegionB`,
`LeaderA`, `LeaderB`, `WillPerformRollback`, `QuorumSize`,
`MaxClientRequests`, `AppendEntriesRequest`, `AppendEntriesReply`,
`LogNormal`, `LogPreMerge`, `LogMerge`, `LogRollback`, `RegionNormal`,
`RegionTombStone`, and `RegionMerging`.

Expose the exact source variables `client_requests_index`, `messages`, `raft`,
and `region`. Expose `Init`, `Next`, `Spec`, and these source actions with their
original signatures: `AppendEntries(i, j, r)`, `AdvanceCommitIndex(i, r)`,
`HandleAppendEntriesRequest(i, j, r, m)`,
`HandleAppendEntriesReply(i, j, r, m)`, `Receive(m)`,
`ClientRequest(i, r, log)`, `InternalRequest(i, r, log)`,
`ProposeMergeRequest(i)`, `PerformRollbackRequest(i)`,
`ApplyPreMergeLog(i)`, `ApplyMergeLogStep1(i)`, `ApplyMergeLogStep2(i)`,
`ApplyMergeLog(i)`, `ApplyRollbackLog(i)`, `ApplyNormalLog(i, r)`, and
`ApplyLog(i)`.

Also expose the source property operators `TypeInvariant`,
`OneLeaderInvariant`, `AppendEntriesMessageInvariant`, `LogInvariant`,
`ApplyIndexInvariant`, `SimpliedRaftInvariant`, `RegionApplyInvariant`,
`MergeLogInvariant`, and `RaftMergeInvariant`.

## Deliverables

Write executable `Solution.tla`, preserving the two-step target merge.

## Source record
Grounded in TiKV's pinned [region-merge model](https://github.com/pingcap/tla-plus/blob/8ae629ddf9f5ad8efc763bff93e3e43ce0a3585d/RaftMerge/RaftMerge.tla).
