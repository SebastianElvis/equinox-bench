# Natural-language formalization task

## Model

Model global server universe `Server` with initial voting configuration
`InitServer`. Logs distinguish `ValueEntry` from `ConfigEntry`. Servers are
followers, candidates, or leaders and support learners, simple and joint
configuration changes, snapshots, ready/persist separation, and crash
recovery.

## State

`messages` is the sent-message bag and `pendingMessages` holds messages staged
locally before `Ready`. Per server maintain `currentTerm`, `state`,
`votedFor`, `log`, `commitIndex`, `votesResponded`, `votesGranted`,
`matchIndex`, and `pendingConfChangeIndex`. `config` contains a sequence
representing incoming/outgoing voter sets plus learners; `reconfigCount`
bounds changes. `durableState` stores exactly the term, vote, log, commit, and
configuration data that survives restart.

## Communication

Vote and append request/response records use an unreliable duplicating bag.
Protocol code first places messages in `pendingMessages`; `Ready(i)` persists
the relevant state and exposes pending output to the network. Append entries
may carry ranges or heartbeats. Snapshot sending installs a compacted prefix
at a lagging peer.

## Transitions

`Timeout(i)` increments term, self-votes, and starts an election.
`RequestVote(i,j)` and its handlers enforce one vote per term and log
freshness. A quorum in the current incoming and, when joint, outgoing voter
set permits `BecomeLeader(i)`.

Leaders replicate value or configuration entries, send append ranges and
heartbeats, update `matchIndex`, and advance `commitIndex` only for a
current-term entry accepted by the required quorum sets. Followers reject a
bad prefix, discard already-installed entries, truncate the first conflict,
or append a conflict-free suffix. `AddLearner`, `AddNewServer`, and
`DeleteServer` append configuration changes, with only one pending change;
`ApplySimpleConfChange` applies the committed transition.

`PersistState(i)`/`Ready(i)` determine durable visibility. `Restart(i)`
restores from `durableState`, losing unpersisted state and pending output.
Network variants independently allow asynchronous delivery, crashes,
duplication, and drops. `Next`, `NextDynamic`, and the specialized
`NextAsync`, `NextCrash`, `NextAsyncCrash`, and `NextUnreliable` expose these
environments.

## Faults

Servers may crash and recover from durable state. Messages may be delayed,
reordered, duplicated, and dropped. Learners do not vote. There are no
Byzantine faults.

## Fairness

`Spec` permits stuttering and imposes no fairness.

## Properties

`LogInv` protects committed-prefix agreement; `ElectionSafetyInv`,
`LogMatchingInv`, `QuorumLogInv`, and `LeaderCompletenessInv` enforce
consensus safety. `CommittedIsDurableInv` requires committed information to
be represented durably. Configuration invariants cover incoming/outgoing
quorums, learners, and pending-change serialization.

## Observable Interface

Expose constants `InitServer`, `Server`, `ValueEntry`, `ConfigEntry`,
`Follower`, `Candidate`, `Leader`, `Nil`, and four message-type constants;
all variables listed in State; and `Quorum(c)`, `PersistState(i)`, `Init`,
`Restart(i)`, `Timeout(i)`, `RequestVote(i,j)`,
`AppendEntriesInRangeToPeer(subtype,i,j,range)`, `AppendEntriesToSelf(i)`,
`AppendEntries(i,j,range)`, `Heartbeat(i,j)`, `SendSnapshot(i,j,index)`,
`BecomeLeader(i)`, `Replicate(i,v,t)`, `ClientRequest(i,v)`,
`AdvanceCommitIndex(i)`, `AddNewServer(i,j)`, `AddLearner(i,j)`,
`DeleteServer(i,j)`, `ApplySimpleConfChange(i)`, `Ready(i)`, all source
message handlers, `Receive(m)`, `DuplicateMessage(m)`, `DropMessage(m)`,
all `Next*` operators named in Transitions, `Spec`, and every property named
in Properties.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the
pending-versus-durable boundary and joint-configuration quorum semantics.

## Source record
Grounded in etcd's pinned
[production-oriented consensus model](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/etcdraft.tla),
its [finite checker](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/MCetcdraft.tla),
and [model documentation](https://github.com/etcd-io/raft/blob/26647d57a34382bc60457ad508cea835ed9b52da/tla/README.md).
