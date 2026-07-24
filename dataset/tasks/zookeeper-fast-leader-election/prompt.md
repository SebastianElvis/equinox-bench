# Natural-language formalization task

## Model

Model a finite ensemble `Server`. Each member is `LOOKING`, `FOLLOWING`, or
`LEADING`; observers are excluded. A majority subset is a quorum. Server
identities, last processed transaction identifiers, proposed epochs, and
election rounds jointly order election proposals.

## State

Per server, `state`, persistent transaction `history`, `currentEpoch`, and
`lastProcessed` describe replicated state. Election-local state consists of
`currentVote`, `logicalClock`, vote tables `receiveVotes` and
`outOfElection`, local `recvQueue`, and `waitNotmsg`. `leadingVoteSet`
records followers of each leader. `electionMsgs[i][j]` is the FIFO input
buffer at `j` from `i`. Initially all servers look for a leader, vote for
themselves using their latest transaction and epoch, and have empty queues
and channel buffers.

## Communication

Notifications are broadcast into per-source/per-destination FIFO sequences.
They contain sender state, proposal, and election round. Delivery places the
head notification in the destination queue; reply and discard actions modify
the appropriate channel. `NONE` is a local timeout signal.

## Transitions

`ZabTimeout(i)` starts a new election round, clears vote tables, self-votes,
and broadcasts a notification. `ReceiveNotmsg(i,j)` transfers one channel
head to `i`'s queue. `NotmsgTimeout(i)` places a timeout signal locally.

`HandleNotmsg(i)` processes one queued item. A newer-round looking
notification advances the local round and resets current-round votes. Within
a round, proposals are replaced only by a greater tuple ordered first by
proposed epoch, then transaction identifier, then server identity, and the
new proposal is rebroadcast. Looking votes are stored separately from
following/leading notifications. A server leaves `LOOKING` only when a
quorum supports the same vote and `CheckLeader` confirms the proposed leader;
it becomes `LEADING` if elected itself and otherwise `FOLLOWING`.
`WaitNewNotmsg(i)` delays finalization to detect a superior queued proposal.

After election, `LeaderAdvanceEpoch`, `FollowerUpdateEpoch`,
`LeaderAdvanceZxid`, and `FollowerUpdateZxid` abstract subsequent epoch and
transaction progress. `NextL` schedules these election, delivery, timeout,
and progress actions.

## Faults

There are no Byzantine servers. The asynchronous model permits arbitrary
delay and timeout scheduling but does not model message corruption.

## Fairness

`SpecL` is `InitL` plus the stuttering closure of `NextL`; it includes no
fairness.

## Properties

`ShouldBeTriggered1` and `ShouldBeTriggered2` are diagnostic predicates that
negate the existence of a coherent following/leading quorum under two
agreement formulations. Type and safety checks must also enforce valid vote,
round, history, and channel structures.

## Observable Interface

Expose constants `Server`, `LOOKING`, `FOLLOWING`, `LEADING`, `NOTIFICATION`,
`NONE`; variables `state`, `history`, `currentEpoch`, `lastProcessed`,
`currentVote`, `logicalClock`, `receiveVotes`, `outOfElection`, `recvQueue`,
`waitNotmsg`, `leadingVoteSet`, `electionMsgs`; and operators/actions
`Quorums`, `BroadcastNotmsg(i,m)`, `DiscardNotmsg(i,j)`,
`ReplyNotmsg(i,j,m)`, `IdCompare(id1,id2)`, `ZxidCompare(z1,z2)`,
`TotalOrderPredicate(vote1,vote2)`, `VoteEqual(vote1,round1,vote2,round2)`,
`VoteSet(i,msource,rcvset,thisvote,thisround)`,
`HasQuorums(i,msource,rcvset,thisvote,thisround)`,
`CheckLeader(i,votes,thisleader,thisround)`, `InitL`, `ZabTimeout(i)`,
`ReceiveNotmsg(i,j)`, `NotmsgTimeout(i)`,
`ReceivedFollowingAndLeadingNotification(i,n)`, `HandleNotmsg(i)`,
`WaitNewNotmsg(i)`, `LeaderAdvanceEpoch(i)`, `FollowerUpdateEpoch(i,j)`,
`LeaderAdvanceZxid(i)`, `FollowerUpdateZxid(i,j)`, `NextL`, `SpecL`,
`ShouldBeTriggered1`, `ShouldBeTriggered2`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, retaining FIFO
per-peer notification channels and the exact proposal ordering.

## Source record
This prompt paraphrases Apache ZooKeeper's pinned
[FastLeaderElection formal specification](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/system-spec/zk-3.7/FastLeaderElection.tla),
which cross-references the production Java implementation.
