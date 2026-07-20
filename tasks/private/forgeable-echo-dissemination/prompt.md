# Forgeable-identity threshold dissemination

## Model

`Node` is a finite nonempty set. `Faulty` is a subset of `Node`, `Sender` is
in `Node`, and `T` is a nonnegative integer. Let `Correct` denote
`Node \ Faulty`. The constants satisfy `Cardinality(Faulty) <= T` and
`3 * T < Cardinality(Node)`.

Echoes are unauthenticated. A correct source can send only its own identity,
but an actually faulty source may attach any `Node` identity to a message and
may do so selectively for each receiver. Correct nodes follow the protocol.
The designated sender may itself be faulty.

## State

- `started` records whether the designated sender performed its unique initial
  dissemination.
- `initSeen` is the set of correct initial recipients.
- `sentEcho` is the set of correct nodes that sent their one echo.
- `received[p]` is the set of claimed identities received by `p`.
- `forged[p]` is the subset of those claims injected by a faulty source.
- `delivered` is the set of correct nodes that delivered.

Initially `started` is false, all plain sets are empty, and every entry of
`received` and `forged` is empty.

## Communication

Messages expose a claimed identity and an actual source at the action
boundary. Once a correct source sends, its own claim remains available to
every correct receiver. A faulty source may inject any claimed identity,
independently at each correct receiver. Receipt is enabled only for a
previously unseen claim.

## Transitions

`Broadcast(recipients)` occurs at most once. `recipients` is a subset of
`Correct`. A correct `Sender` must choose all of `Correct`; a faulty sender may
choose any subset. It sets `started` and `initSeen`.

`SendEcho(p)` requires an unsent correct node. It is enabled if `p` is in
`initSeen` or has at least `Cardinality(Node) - 2*T` distinct received claims.
It adds only `p` to `sentEcho`.

`ReceiveEcho(receiver, claimed, source)` requires a correct `receiver`,
`claimed` and `source` in `Node`, and a claim not already in
`received[receiver]`. It also requires either:

- `source` is correct, `source = claimed`, and `source` is in `sentEcho`; or
- `source` is faulty, in which case it may choose any `claimed` identity.

The action adds `claimed` to `received[receiver]`. Exactly when `source` is
faulty, it also adds `claimed` to `forged[receiver]`.

`Deliver(p)` requires a correct undelivered node with at least
`Cardinality(Node) - T` distinct received claims and adds only `p` to
`delivered`.

`Next` existentially quantifies instances of these four actions. Temporal
stuttering is supplied by `Spec`, not `Next`.

## Faults

Faulty nodes have no local protocol steps. Their only modeled power is the
selective, arbitrary claimed identity in `ReceiveEcho`.

## Fairness

Use weak fairness for every correct node's `SendEcho`, every correctly claimed
correct-source delivery to every correct receiver, and every correct node's
`Deliver`. There is no fairness for `Broadcast` or faulty-source injections.

## Properties

`Safety` requires well-typed state, only correct nodes in `initSeen`,
`sentEcho`, and `delivered`, and `forged[p] \subseteq received[p]`.

`Liveness` is correct-sender validity: after a correct designated sender
broadcasts, every correct node eventually delivers. Relay after an arbitrary
delivery is intentionally absent: selective forgeries can make one correct
node deliver without making enough evidence available elsewhere.

`StateConstraint` bounds the number of forged receiver/claim pairs to at most
two. This is a finite-scope exploration bound, not a protocol guard; one faulty
source may still forge two distinct identities at the same receiver.

## Observable interface

Declare exactly the six observable variables and four parameterized actions
listed in the task manifest. Auxiliary state and helper operators are allowed.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`. Define `Init`,
`Next`, `Spec`, `TypeOK`, `Safety`, `Liveness`, and `StateConstraint`.
