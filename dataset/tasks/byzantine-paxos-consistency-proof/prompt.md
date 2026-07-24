# Natural-language formalization task

## Model

Model Byzantine Paxos as an asynchronous ballot protocol. `Acceptor` contains
correct acceptors, `FakeAcceptor` malicious acceptors, and `Value` candidate
values. `ByzQuorum` sets intersect one another in at least one correct
acceptor; every `WeakQuorum` contains a correct acceptor. Ballots are natural
numbers. Leaders may be malicious and send any well-formed leader message.

## State

Each correct acceptor records its highest promised ballot, highest accepted
ballot/value, the latest relayed value/ballot record for each value, and the
set of phase-one reports it has learned. `bmsgs` is the grow-only set of all
protocol messages.

Initially all ballot records are absent, learned and relayed sets are empty,
and no message exists.

## Communication

Messages comprise phase 1a requests; phase 1b reports containing promise,
prior vote, and relayed-value summaries; phase 1c safe-value proposals; phase
2av relays signed by acceptors; and phase 2b votes. Correct acceptors only add
messages justified by their state. Fake acceptors may add any well-formed
phase 1b, 2av, or 2b message under their own identity.

## Transitions

- Any leader/ballot may issue phase 1a or arbitrary syntactically valid phase
  1c proposals.
- A correct acceptor receiving a higher phase 1a promises that ballot and
  reports its prior accepted state plus highest relays per value.
- It may learn any subset of available phase 1b reports.
- It relays a phase 1c value in phase 2av only once per ballot and only after
  its learned reports establish `KnowsSafeAt`: either one Byzantine quorum
  reports no prior vote, or a Byzantine quorum plus weak quorum jointly
  justify the same maximal earlier value.
- After a Byzantine quorum of matching phase 2av relays, it sends phase 2b and
  records that accepted ballot/value.

## Faults

Malicious acceptors and leaders may equivocate and fabricate any well-typed
message permitted above. Correct acceptors preserve promises and accept only
locally justified values.

## Fairness

`Spec` is safety-only; no liveness fairness is imposed.

## Properties

Expose `TypeOK` and the inductive invariant `Inv`. The implementation must
refine the non-Byzantine Paxos consistency specification under the source
mapping, exposed as `AbstractSpec`; Byzantine quorum intersection must prevent
two values from becoming chosen.

## Observable Interface

- Constants: `Value, Acceptor, FakeAcceptor, ByzQuorum, WeakQuorum`
- Variables: `maxBal, maxVBal, maxVVal, 2avSent, knowsSent, bmsgs`
- Required operators: `Init, Next, Spec, TypeOK, Inv, KnowsSafeAt(ac,b,v),
  AbstractSpec`
- Required actions: `Phase1b(self,b), Phase2av(self,b), Phase2b(self,b),
  LearnsSent(self,b), Phase1a(self), Phase1c(self), FakingAcceptor(self)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol and
refinement interface.

## Source record
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/BPConProof.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/byzpaxos/README.md
