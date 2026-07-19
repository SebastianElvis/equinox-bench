# Single-candidate Bracha–Toueg Byzantine broadcast projection

## Model

`Node` is a finite nonempty set of authenticated identities. `Faulty` is a
subset of `Node`, `Sender` is in `Node`, and `T` is a nonnegative fault bound.
Let `Correct` be the set difference between `Node` and `Faulty`. Require:

- `Cardinality(Faulty) <= T`;
- `3*T < Cardinality(Node)`.

Use the exact public type alias:

```tla
Correct == Node \ Faulty
```

This task models one candidate value projected from the Bracha–Toueg
asynchronous Byzantine-agreement broadcast protocol. It is not by itself an
agreement problem: the symmetric instance for another value, cross-value
exclusivity and quorum intersection, randomized consensus rounds, signatures,
and payload representation are out of scope.

Point-to-point communication authenticates the immediate sender. A Byzantine
identity may selectively send ECHO or READY under its own identity to different
correct recipients, but cannot forge a correct identity. Correct messages,
once sent, remain available to all correct recipients.

## State

- `started` records the transmitter's unique initial send.
- `initSeen` contains correct identities that received the candidate value
  directly from the transmitter.
- `sentEcho` and `sentReady` contain correct identities that sent their unique
  ECHO and READY messages.
- `receivedEcho[p]` and `receivedReady[p]` contain the distinct authenticated
  identities whose corresponding messages correct identity `p` received.
- `decided` contains correct identities that accepted the candidate value.

All sets are initially empty and `started` is initially false.

## Thresholds

Define `GuardEcho` as the floor of half the sum of the number of nodes, the
fault bound, and two. Define `GuardReady` as one more than the fault bound,
and `GuardDecide` as one more than twice the fault bound.

The first threshold is the integer form of “strictly more than `(N+T)/2`.”
Every threshold counts distinct authenticated identities, never message
multiplicity.

## Transitions

`Broadcast(recipients)` occurs once. `recipients` is a subset of `Correct`. If
the transmitter is correct it must equal `Correct`; a Byzantine transmitter
may select any subset.

`SendEcho(p)` is enabled for a correct identity that has not sent ECHO when at
least one holds:

- `p` is in `initSeen`;
- `p` received at least `GuardEcho` ECHOs; or
- `p` received at least `GuardReady` READYs.

`ReceiveEcho(receiver, sender)` adds one previously unseen authenticated
identity to `receivedEcho[receiver]`. The receiver is correct. A correct
`sender` must already be in `sentEcho`; a Byzantine sender may act
selectively.

`SendReady(p)` requires a correct identity already in `sentEcho` and not in
`sentReady`. It is enabled after either `GuardEcho` ECHOs or `GuardReady`
READYs.

`ReceiveReady(receiver, sender)` is the READY analogue of `ReceiveEcho`: a
correct sender must already be in `sentReady`, while a Byzantine sender may
selectively expose its own identity.

`Decide(p)` requires a correct identity in `sentReady`, not already in
`decided`, with at least `GuardDecide` distinct READY identities. It adds only
`p` to `decided`.

`Next` is exactly the disjunction of existential instances of these six
actions. Stuttering comes from the temporal specification.

## Fairness and delivery assumptions

Use weak fairness separately for:

- each correct identity's `SendEcho`, `SendReady`, and `Decide`;
- every correct-to-correct `ReceiveEcho` instance; and
- every correct-to-correct `ReceiveReady` instance.

Do not make the transmitter action or Byzantine messages fair. Thus progress
is conditional on correct-message delivery and correct local scheduling; a
Byzantine transmitter may cause no correct process to decide.

This per-action, per-channel weak fairness is a deterministic benchmark
strengthening. It is stronger than the pinned artifact's aggregate weak
fairness and is not the probabilistic fair-scheduler definition from the
paper. It restricts the scored behaviors to executions where every
continuously enabled correct local action and correct-to-correct delivery
eventually occurs.

## Properties

`Safety` includes type correctness, authenticated evidence, exact threshold
provenance, correct-transmitter uniformity, and one-value unforgeability: if no
correct identity receives the initial candidate value, no correct identity
decides it.

`Liveness` is the conjunction of:

- correct-transmitter validity: after a correct transmitter broadcasts, every
  correct identity eventually decides; and
- relay: if any correct identity decides, every correct identity eventually
  decides.

These are single-candidate validity and relay properties projected from the
paper's asynchronous Byzantine Agreement theorem. Cross-value agreement is
not represented or evaluated. Do not claim full Byzantine agreement, binary
consensus, or unconditional termination.

## Observable interface and bounds

Keep the exact observable variables, action signatures, and required operators
from `task.yaml`. Auxiliary state is allowed. `StateConstraint` bounds the
total correct-receiver ECHO and READY receipt slots by `MaxEchoReceipts` and
`MaxReadyReceipts`.

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Direct TLA+ and
PlusCal are both supported.
