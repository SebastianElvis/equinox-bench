# Natural-language formalization task

## Model

Model Bosco's one-step asynchronous Byzantine consensus core with `N`
processes, Byzantine threshold `T`, and exactly `F` modeled faulty processes.
Assume `N > 3*T` and `0 <= F <= T`. Processes 1 through `N-F` are correct.

## State

Each correct process has a control location and a grow-only set of received
votes. A vote identifies a sender and carries zero or one. A global set records
votes sent by correct processes. Initially each correct process independently
proposes zero or one, and no message is sent or received.

## Communication

A receive action replaces one receiver's observations by any superset
consistent with correct sends and arbitrary votes from faulty senders. A
faulty sender may equivocate by supplying both values. Thresholds count
distinct senders.

## Transitions

- A proposer broadcasts its value and enters the corresponding sent state.
- After hearing from at least `N-T` senders, a process decides value `v` in
  one step if strictly more than `(N+3*T)/2` votes support `v`.
- If exactly one value has strictly more than `(N-T)/2` support and neither
  reaches the one-step threshold, invoke underlying consensus with that value.
- If both reach the lower threshold but neither reaches the higher one, invoke
  underlying consensus with the process's own proposal.
- One-step decisions take priority over underlying-consensus transitions.
  A process step combines reception with one local transition or receive-only
  progress.

## Faults

Faulty processes have no local state and are represented entirely by
arbitrary, possibly conflicting votes. Correct senders cannot equivocate.

## Fairness

No fairness is imposed; this is a safety-focused finite model.

## Properties

No two correct processes decide different values. If one decides a value, no
correct process invokes underlying consensus with the opposite value. Under
unanimous input, correct processes neither decide the opposite value nor
invoke underlying consensus.

## Observable Interface

- Constants: `N, T, F`
- Variables: `pc, rcvd, sent`
- Required operators: `Init, Next, Spec, TypeOK, Lemma3_0, Lemma3_1,
  Lemma4_0, Lemma4_1, OneStep0, OneStep1`
- Required actions: `Receive(self), UponV0(self), UponV1(self),
  UponOneStep0(self), UponOneStep1(self), UponUnderlying0(self),
  UponUnderlying1(self), UponUnderlyingUndecided(self), Step(self)`

Names and parameter order are exact.

## Deliverables

Write an executable `Solution.tla` module implementing this protocol.

## Source record
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/bosco.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/README.md
