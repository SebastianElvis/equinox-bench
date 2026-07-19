# Authenticated Byzantine broadcast

## Model

`Node` is a finite nonempty set. `Faulty` is a subset of `Node`, `Sender` is
in `Node`, and `T` is a nonnegative integer. Let `Correct` denote
`Node \ Faulty`. The constants satisfy:

- `Cardinality(Faulty) <= T`;
- `3 * T < Cardinality(Node)`.

Nodes have authenticated identities: a faulty node may send its own echo
selectively, but it cannot forge an echo attributed to another node. Correct
nodes follow the protocol. The designated sender may itself be faulty.

This is one broadcast instance for one abstract value. Value selection and
digital signatures are out of scope: authenticated point-to-point identities
are the only authentication mechanism.

## State

- `started` records whether the designated sender has performed its unique
  initial dissemination.
- `initSeen` is the set of correct nodes that received that initial message.
- `sentEcho` is the set of correct nodes that have sent their one echo.
- `received[p]` is the set of authenticated echo-sender identities received by
  node `p`.
- `delivered` is the set of correct nodes that have delivered.

Initially `started` is false, all three sets are empty, and every
`received[p]` is empty.

## Communication

Messages are represented by their authenticated sender identity. Once a
correct node sends an echo, that echo remains available for delivery to every
correct receiver. A faulty identity may independently supply its own echo to
any correct receiver, whether or not it supplied one elsewhere. Receipt is
idempotent at the state level but `ReceiveEcho` is enabled only for a
previously unseen sender identity.

## Transitions

`Broadcast(recipients)` is enabled only before `started`. `recipients` must be
a subset of `Correct`. If `Sender` is correct, `recipients` must equal
`Correct`; if `Sender` is faulty, any subset is permitted. The action sets
`started` and adds exactly those recipients to `initSeen`.

`SendEcho(p)` requires a correct node that has not previously sent an echo.
It is enabled when either `p` is in `initSeen`, or `p` has received echoes from
at least `Cardinality(Node) - 2*T` distinct identities. It adds only `p` to
`sentEcho`.

`ReceiveEcho(receiver, sender)` requires a correct `receiver`, an identity
`sender` not already in `received[receiver]`, and one of:

- `sender` is in `sentEcho`; or
- `sender` is in `Faulty`.

It adds only `sender` to `received[receiver]`.

`Deliver(p)` requires a correct undelivered node with echoes from at least
`Cardinality(Node) - T` distinct identities. It adds only `p` to `delivered`.

`Next` is the disjunction of existentially quantified instances of these four
actions. Stuttering is supplied by the temporal specification, not by `Next`.

## Faults

Faulty nodes have no local protocol transitions. Their only modeled power is
that `ReceiveEcho` may deliver their own authenticated identity selectively.
They cannot modify state belonging to a correct node in any other way.

## Fairness

Use weak fairness for:

- every correct node's `SendEcho`;
- every delivery of an echo sent by a correct node to a correct receiver;
- every correct node's `Deliver`.

There is no fairness for `Broadcast` or for echoes attributed to faulty nodes.
Thus termination is not promised for every behavior of a faulty designated
sender. Correct-sender validity and relay are conditional on the listed weak
fairness and reliable correct-message delivery assumptions.

## Properties

`Safety` requires all observable values to remain well typed and requires that
only correct nodes appear in `initSeen`, `sentEcho`, or `delivered`.

`Liveness` is the conjunction of:

- validity: once a correct designated sender has broadcast, eventually every
  correct node delivers;
- relay: whenever any correct node delivers, eventually every correct node
  delivers.

## Observable interface

Declare exactly the five observable variables and the four parameterized
actions listed in the task manifest. Auxiliary state and helper operators are
allowed.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. Define `Init`,
`Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and `StateConstraint`.
