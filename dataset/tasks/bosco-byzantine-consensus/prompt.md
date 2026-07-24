# Natural-language formalization task

## Model

Model the one-step portion of Bosco asynchronous Byzantine consensus with `N`
processes, at most `T` Byzantine faults, and exactly `F` modeled faulty
processes. Assume `N > 3*T` and `0 <= F <= T`. Processes numbered 1 through
`N-F` are correct; the remaining `F` are faulty.

## State

For each correct process, record a control location and a monotonically growing
set of received vote messages. Record globally the vote messages sent by
correct processes. A message identifies its sender and carries either vote
zero or vote one. Initially each correct process nondeterministically proposes
zero or one, and both message sets are empty.

Control locations distinguish proposing zero or one, having sent either vote,
deciding either value in one step, and invoking an underlying consensus with
either value.

## Communication

A receive step chooses any set of messages consistent with the messages sent
by correct processes plus arbitrary zero and one votes from faulty processes.
The chosen set must contain everything that the receiver had already observed.
A Byzantine sender may therefore equivocate by supplying both vote values.
Correct senders contribute only their actual sent vote.

## Transitions

- A proposer broadcasts its proposed vote and enters the matching sent state.
- A process that has sent may decide value `v` after observing messages from
  at least `N-T` distinct senders and strictly more than `(N+3*T)/2` votes for
  `v`.
- Otherwise it invokes underlying consensus with value `v` when it has heard
  from at least `N-T` senders, has strictly more than `(N-T)/2` votes for `v`,
  and strictly fewer than that threshold for the other value. The one-step
  decision threshold has priority.
- If both values meet the lower threshold but neither meets the one-step
  threshold, the process invokes underlying consensus with its own proposal.
- A process step combines reception with one enabled local transition or with
  a receive-only transition. `Next` selects one correct process.

Use integer thresholds equal to the smallest integers strictly greater than
the two fractions above.

## Faults

Faulty processes have no local control state. They are represented only by
arbitrary, possibly equivocating vote messages. A correct process must never
invent a correct sender's vote.

## Fairness

No fairness obligation is imposed by the pinned finite safety model.
Stuttering is allowed.

## Properties

Expose the type invariant. No correct process may decide zero while another
decides one. A decision of zero must exclude any correct process from invoking
underlying consensus with one, and symmetrically. Also express the one-step
validity conditions for unanimous-zero and unanimous-one initial proposals.

## Observable Interface

- Constants: `N, T, F`
- Variables: `pc, rcvd, sent`
- Required operators: `Init, Next, Spec, TypeOK, Lemma3_0, Lemma3_1,
  Lemma4_0, Lemma4_1, OneStep0, OneStep1`
- Required parameterized actions: `Receive(self), UponV0(self),
  UponV1(self), UponOneStep0(self), UponOneStep1(self),
  UponUnderlying0(self), UponUnderlying1(self),
  UponUnderlyingUndecided(self), Step(self)`

Names and parameter order are exact. Auxiliary state and helpers are allowed.

## Deliverables

Write an executable `Solution.tla` module, directly in TLA+ or as translatable
PlusCal, implementing the protocol and observable interface.

## Source record
This task is reconstructed from the pinned TLA+ Examples model of Bosco, which
cites Song and van Renesse, “Bosco: One-step Byzantine asynchronous
consensus,” DISC 2008:

- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/bosco.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/README.md
