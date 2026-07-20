# Natural-language formalization task

## Model

Model fixed `Server` replicas and client `Value`s using term elections and
leader-driven log replication. Two Boolean constants independently select
whether a leader must fsync before sending append entries and whether a
follower must fsync before acknowledging them.

## State

Maintain unreliable message bag, acknowledged values and bounded
election/restart counters. Per server maintain term, role, vote, log,
`commitIndex`, durable-prefix `fsyncIndex`, votes, and leader
`nextIndex`/`matchIndex`. Initially logs are empty and both indices are zero.

## Communication

Vote and append messages may be lost or duplicated. An append response
acknowledges only according to the selected follower fsync policy.

## Transitions

Election, append, conflict truncation, and commit follow standard quorum
rules. `AdvanceFsyncIndex(i)` independently makes a chosen volatile log
prefix durable. A leader may send only entries permitted by
`LeaderFsyncBeforeAppendEntries`; follower success responses obey the
follower policy. `Restart(i)` truncates `log[i]` to `fsyncIndex[i]`, resets
volatile role state, and preserves durable contents. Commitment and client
acknowledgment remain separate from fsync.

The candidate `Init` must admit the same initial states as the source `Init`.
The candidate `Next` must implement the same transition relation as the source
`Next`.

## Faults

Messages may be lost/duplicated and servers restart, losing every entry past
their fsync index. No Byzantine behavior occurs.

## Fairness

`Spec` permits stuttering and has no fairness.

## Properties

Require `NoLogDivergence`, `LeaderHasAllAckedValues`,
`CommittedEntriesReachMajority`, and `TestInv`; hidden tests vary both fsync
policy constants.

## Observable Interface

Expose every source constant; variables `messages`, `acked`, `electionCtr`,
`restartCtr`, `currentTerm`, `state`, `votedFor`, `log`, `commitIndex`,
`fsyncIndex`, `votesGranted`, `nextIndex`, `matchIndex`; candidate semantic
entry points `Init`, `Next`; and
`Restart(i)`, `Timeout(i)`, `RequestVote(i,j)`, `AppendEntries(i,j)`,
`BecomeLeader(i)`, `ClientRequest(i,v)`, `AdvanceCommitIndex(i)`,
`AdvanceFsyncIndex(i)`, all source handlers, duplicate/drop actions,
`Spec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla`, preserving volatile/durable separation.

## Provenance

Grounded in the pinned [fsync-sensitive Raft model](https://github.com/Vanlightly/raft-tlaplus/blob/69ad9d6092f1ff32536726e4dd945e306bc1b73d/specifications/raft-and-fsync/RaftFsync.tla).
