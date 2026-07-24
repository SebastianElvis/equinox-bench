# Natural-language formalization task

## Model

Model ZooKeeper Atomic Broadcast over a finite set `Server`. A server has a
role—looking, following, or leading—and a protocol phase—election, discovery,
synchronization, or broadcast. Epoch-qualified transaction identifiers order
transactions. A quorum is any strict majority of servers.

## State

For every server, maintain `state`, `zabState`, `acceptedEpoch`,
`currentEpoch`, `history`, and `lastCommitted`. A leader additionally records
`learners`, received current-epoch reports in `cepochRecv`, received
acknowledged-epoch/history reports in `ackeRecv`, received new-leader
acknowledgments in `ackldRecv`, and `sendCounter`. Followers record their
leader in `connectInfo`; `leaderOracle` supplies the current election result.

`msgs` is a matrix of FIFO point-to-point input queues. Verification history
is kept in `epochLeader`, `proposalMsgsLog`, and `violatedInvariants`.
`recorder` bounds timeouts, restarts, requests, transactions, and epochs using
`Parameters`. Initially every server is looking in election, epochs and
histories are empty, no leader or connection exists, and all queues and
verification logs are empty.

## Communication

Use the message kinds `CEPOCH`, `NEWEPOCH`, `ACKEPOCH`, `NEWLEADER`, `ACKLD`,
`COMMITLD`, `PROPOSE`, `ACK`, and `COMMIT`. Point-to-point sends append to a
FIFO queue and receives remove its head. Leaders broadcast only to the
connected learners admitted by the relevant phase quorum.

## Transitions

- `UpdateLeader(i)` and `FollowLeader(i)` apply the election oracle and move
  the elected server to leading/discovery while others become followers.
- `ConnectAndFollowerSendCEPOCH(i, j)` connects follower `i` to leader `j` and
  reports its accepted epoch. `LeaderProcessCEPOCH(i, j)` gathers a quorum,
  selects a new epoch, and sends `NEWEPOCH`.
- `FollowerProcessNEWEPOCH(i, j)` accepts a sufficiently new epoch and replies
  with its current epoch and history. `LeaderProcessACKEPOCH(i, j)` gathers a
  quorum, chooses the most recent history, initializes acknowledgment data,
  and sends `NEWLEADER`.
- `FollowerProcessNEWLEADER(i, j)` installs the proposed history and
  acknowledges it. `LeaderProcessACKLD(i, j)` enters broadcast after a
  quorum, commits the synchronized prefix, and sends `COMMITLD`.
  `FollowerProcessCOMMITLD(i, j)` commits that prefix and enters broadcast.
- `LeaderProcessRequest(i)` appends a new epoch-qualified transaction.
  `LeaderBroadcastPROPOSE(i)` proposes it to synchronized learners.
  `FollowerProcessPROPOSE(i, j)` appends an in-order proposal and acknowledges
  it. `LeaderProcessACK(i, j)` commits after a quorum of acknowledgments and
  broadcasts `COMMIT`; `FollowerProcessCOMMIT(i, j)` advances its committed
  prefix.
- `Timeout(i, j)` disconnects a leader/follower pair and returns the affected
  server to election. `Restart(i)` resets volatile protocol state while
  preserving the modeled durable history and epoch information.
  `FilterNonexistentMessage(i)` discards a role-inappropriate queued message
  and records that the illegal-message condition occurred. `Next` is the
  disjunction of these actions.

## Faults

Model bounded connection timeouts and server restarts. Messages may be
delayed but each point-to-point queue is FIFO. Servers are not Byzantine.
Epoch and connection guards must prevent stale messages from changing a
newer protocol instance.

## Fairness

`Spec` permits stuttering and imposes no explicit fairness condition.

## Properties

Expose the source properties: `ShouldNotBeTriggered`, two leader-uniqueness
checks `Leadership1` and `Leadership2`, `PrefixConsistency`, `Integrity`,
`Agreement`, `TotalOrder`, `LocalPrimaryOrder`, `GlobalPrimaryOrder`, and
`PrimaryIntegrity`.

## Observable Interface

- Constants: `Server, LOOKING, FOLLOWING, LEADING, ELECTION, DISCOVERY,
  SYNCHRONIZATION, BROADCAST, CEPOCH, NEWEPOCH, ACKEPOCH, NEWLEADER, ACKLD,
  COMMITLD, PROPOSE, ACK, COMMIT, Parameters`
- Variables: `state, zabState, acceptedEpoch, currentEpoch, history,
  lastCommitted, learners, cepochRecv, ackeRecv, ackldRecv, sendCounter,
  connectInfo, leaderOracle, msgs, epochLeader, proposalMsgsLog,
  violatedInvariants, recorder`
- Required actions: `UpdateLeader(i), FollowLeader(i), Timeout(i, j),
  Restart(i), ConnectAndFollowerSendCEPOCH(i, j),
  LeaderProcessCEPOCH(i, j), FollowerProcessNEWEPOCH(i, j),
  LeaderProcessACKEPOCH(i, j), FollowerProcessNEWLEADER(i, j),
  LeaderProcessACKLD(i, j), FollowerProcessCOMMITLD(i, j),
  LeaderProcessRequest(i), LeaderBroadcastPROPOSE(i),
  FollowerProcessPROPOSE(i, j), LeaderProcessACK(i, j),
  FollowerProcessCOMMIT(i, j), FilterNonexistentMessage(i)`
- Required operators: `Init, Next, Spec, ShouldNotBeTriggered, Leadership1,
  Leadership2, PrefixConsistency, Integrity, Agreement, TotalOrder,
  LocalPrimaryOrder, GlobalPrimaryOrder, PrimaryIntegrity`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in Apache ZooKeeper's pinned
[Zab specification](https://github.com/apache/zookeeper/blob/53a78e36f99602162643303ab330377fc383b41f/zookeeper-specifications/protocol-spec/Zab.tla)
and the [ZooKeeper protocol documentation](https://zookeeper.apache.org/doc/current/zookeeperInternals.html).
