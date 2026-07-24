# Natural-language formalization task

## Model

Model the Bully leader-election protocol over peers with ordered numeric
identifiers. The peer with the largest live identifier must eventually become
the leader known by every live peer.

There are `PeersAmount` peers with identifiers from one through that amount.
The peer with the largest identifier is the failed old leader. One other peer
is chosen as the election initiator. A nondeterministically chosen subset of
the remaining peers may also be failed before execution starts.

## State

Expose `failed_leader`, `initiator`, `n`, `others_who_failed`, `channels`,
`leader`, and `pc`.

`channels` maps each sender to each different receiver and stores either the
empty string, `Election`, `OK`, or `Leader`. Each ordered pair has one message
slot. `leader[id]` stores the leader currently known by that peer. Initially
every peer still names the failed old leader, and every channel is empty.

`pc` uses these exact control values: `Initialize`,
`BecomeLeaderOrStartElection`, `CheckElectionTimeout`, `CheckOkTimeout`,
`AcceptNewLeader`, `NormalExecution`, `Failed`, and `Done`.

## Communication

Each ordered pair of different peers has one message slot. Sending replaces
the slot value. Handling a message resets its slot to the empty string.

## Transitions

Expose the source actions parameterized by peer identifier.

`Initialize(self)` sends failed peers to `Failed`, the initiator to
`BecomeLeaderOrStartElection`, and every other live peer to
`NormalExecution`.

`BecomeLeaderOrStartElection(self)` makes the peer leader when no higher peer
other than the failed old leader exists. It then announces `Leader` to lower
peers. Otherwise it sends `Election` to higher peers and proceeds to its
election-timeout check.

`CheckElectionTimeout(self)` declares the peer leader if every higher peer is
failed. Otherwise it proceeds to the OK-timeout stage.

`CheckOkTimeout(self)` either returns to normal execution under the source
timeout condition or proceeds to accept a new leader.

`AcceptNewLeader(self)` chooses a sender whose channel contains `Leader`,
records that sender as leader, clears that message, and checks the timeout
again.

`NormalExecution(self)` chooses any nonempty incoming channel. On `Election`,
it replies `OK`, consumes the request, and starts its own election. On
`Leader`, it records the sender, consumes the message, and remains in normal
execution. The source also consumes any other message and moves to `Failed`.

`Failed(self)` advances the failed peer to `Done`. `Peer(self)` is the choice
of all seven peer actions. `Terminating` permits stuttering after every peer is
done. `Next` chooses one peer action or `Terminating`.

## Faults

Failures are selected only during initialization. Failed peers take no
protocol steps. There is no recovery, Byzantine behavior, message queue, or
new failure after initialization.

## Fairness

`Spec` applies weak fairness to `Peer(self)` for every peer.

## Properties

`WorkingIDS` is the set of nonfailed peers.
`IDThatShouldBecomeNewLeader` is its maximum identifier.
`AllWorkingIDSAreCoordinatedByNewLeader` says every live peer records that
identifier. `EventuallySolved` says this condition recurs forever.

The upstream config uses five peers and checks `EventuallySolved`.

## Observable interface

Expose the exact source constant, state, helper, action, and property names:

- Constant and domains: `PeersAmount`, `IDS`, `ProcSet`
- Variables: `failed_leader`, `initiator`, `n`, `others_who_failed`,
  `channels`, `leader`, `pc`
- Actions: `Initialize(self)`, `BecomeLeaderOrStartElection(self)`,
  `CheckElectionTimeout(self)`, `CheckOkTimeout(self)`,
  `AcceptNewLeader(self)`, `NormalExecution(self)`, `Failed(self)`,
  `Peer(self)`, `Terminating`
- Operators: `FailedIDS`, `WorkingIDS`, `IDSBiggerThan`,
  `IDSSmallerThan`, `IDSBiggerThanExceptFailedLeader`,
  `DoesNotReceiveAnyResponse`, `NewLeaders`,
  `DoesNotReceiveOKResponseFromNewLeaders`, `ElectionInitiators`,
  `MessageSenders`, `Init`, `Next`, `vars`, `Spec`, `Termination`,
  `IDThatShouldBecomeNewLeader`,
  `AllWorkingIDSAreCoordinatedByNewLeader`, `EventuallySolved`

Do not rename or omit these names. You may add helper operators and auxiliary
variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact five-peer config and temporal property.

## Source record
This prompt paraphrases the pinned
[PlusCal and TLA+ model](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.tla),
[configuration](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.cfg),
and [protocol report](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.pdf).
