# Natural-language formalization task

## Model

Model reliable broadcast among a finite nonempty set `CN` of correct nodes and
a finite set `FN` of faulty nodes. The sets are disjoint. Let `AN` be all
nodes, `N` its size, and `F` the number of faulty nodes. Require `N` to be
greater than three times `F`. `Value` is a nonempty set of values.

Define four quorum families over `AN`. `Q1F` contains sets of size `F+1`.
`Q2F` contains sets of size `2*F+1`. `QNF` contains sets of size `N-F`.
`QXF` contains sets of size `floor((N+F)/2)+1`.

## State

Use the exact variables `bcNode`, `bcValue`, `predicate`, `output`, and `msgs`.
The broadcaster `bcNode` is any node. If it is correct, `bcValue` is in
`Value`. If it is faulty, `bcValue` is the distinguished value `NotValue`,
which is outside `Value`.

`predicate` maps every correct node to a Boolean. `output` maps every correct
node to either a value or `NotValue`. `msgs` is a set of message records. Each
message has a type in `PROPOSE`, `ECHO`, or `READY`, a source in `AN`, and a
value in `Value`.

Initially, predicates are chosen independently, every correct output is
`NotValue`, and `msgs` contains every possible message of every type and value
from every faulty node. This initial message set models arbitrary Byzantine
messages. Do not replace it with an initially empty network.

## Communication

Messages are persistent facts in a set. Adding an existing message may
stutter. Correct nodes send at most one ECHO and at most one READY because the
corresponding actions require that no such message from the node exists.

Provide `HaveProposeMsg(n, vs)`, `HaveEchoMsg(n, vs)`, and
`HaveReadyMsg(n, vs)` to test whether a matching message exists from node `n`
with a value in `vs`.

## Transitions

`Broadcast` is enabled only when the broadcaster is correct and has not sent a
proposal. It adds its proposal for `bcValue`.

`UpdatePredicate` chooses a correct node and a Boolean. A false predicate may
stay false or become true. A true predicate must remain true. No other state
changes.

`RecvPropose(pm)` chooses a correct node. When that node's predicate is true,
the broadcaster has proposed `pm`'s value, and the node has not sent an ECHO,
the action adds its ECHO for that value.

`RecvEcho(eq)` requires `eq` to be in `QXF`. It chooses a correct node and a
value such that every member of `eq` has sent an ECHO for the value. If the
chosen node has not sent READY, add its READY for that value.

`RecvReadySupport(rq)` is the same relay step using an `F+1` quorum from
`Q1F` of READY senders.

`RecvReadyOutput(rq)` requires a `2*F+1` quorum from `Q2F` of READY senders for
one value. It chooses a correct node whose output is still `NotValue` and sets
that output to the value.

`Next` is the disjunction of these actions, with the same existential choices
as the source model.

## Faults

The faulty set is fixed. Faulty nodes do not execute transitions. Their full
range of possible PROPOSE, ECHO, and READY messages is already present in the
initial state. Correct nodes follow the protocol. There are no crashes,
recovery steps, message removal, or cryptographic state.

## Fairness

Allow stuttering. `Spec` applies weak fairness to `Broadcast`,
`UpdatePredicate`, correct-source proposal receipt, ECHO quorums made only of
correct nodes, and both READY quorum actions when their witness quorums contain
only correct nodes. Do not require fairness for Byzantine-message witnesses.

## Properties

`TypeOK` checks the exact state types. `Agreement` says that any two correct
nodes that output values output the same value. `Validity` says that a correct
broadcaster leads every correct node to permanently output its broadcast
value. `Totality` says that if one correct node outputs a value, every correct
node eventually and permanently outputs that value.

`SingleValueFromPeerPerMsgType` says that two messages with the same correct
source and message type must carry the same value.

## Observable Interface

Expose constants `CN`, `FN`, and `Value`; variables `bcNode`, `bcValue`,
`predicate`, `output`, and `msgs`; and operators `AN`, `N`, `F`, `Q1F`, `Q2F`,
`QNF`, `QXF`, `NotValue`, `Msg`, `vars`, `HaveProposeMsg`, `HaveEchoMsg`,
`HaveReadyMsg`, `Init`, `Broadcast`, `UpdatePredicate`, `RecvPropose(pm)`,
`RecvEcho(eq)`, `RecvReadySupport(rq)`, `RecvReadyOutput(rq)`, `Next`,
`Fairness`, `Spec`, `HaveOutput(n)`, `TypeOK`, `Agreement`, `Validity`,
`Totality`, and `SingleValueFromPeerPerMsgType`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters above. Auxiliary definitions are
allowed, but do not strengthen or weaken the described transition system.

## Source record
Grounded in the pinned [executable model](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha/BrachaRBC.tla),
[TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/gpa/rbc/bracha/BrachaRBC_N4F1.cfg),
[Bracha paper](https://doi.org/10.1016/0890-5401(87)90054-X), and
[data-dissemination paper](https://doi.org/10.1145/3460120.3484808).
