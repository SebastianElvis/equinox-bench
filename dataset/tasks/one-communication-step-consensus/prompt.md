# Natural-language formalization task

## Model

Model the fast path of a crash-fault consensus algorithm among processes 1
through `N`, where `3*T < N` and `0 <= F <= T`. Each process has an initial
proposal from the finite set `Values`; `Bottom` denotes no decision. The
underlying fallback consensus invoked by some executions is outside scope.

## State

For each process, record a control location among propose, fast-path decision,
fallback call, crashed, and done; its current preferred value; its decision
value; and its set of received messages. Also record the global append-only
set of broadcast messages. Initially every process is at propose with an
arbitrary value, every decision is `Bottom`, and all message sets are empty.

## Communication

Messages are records carrying a type (proposal or decision), a value, and a
sender. A live process may receive one previously broadcast message not
already in its local received set. Proposal and decision broadcasts are
retained permanently in the global set.

## Transitions

- At propose, a process broadcasts its current preferred value and advances
  to the fast-path decision location.
- At the fast-path location, after receiving at least `N-T` proposal
  messages, it examines the received proposals. If all received proposals
  have one value, it decides a value supported by at least `N-T` proposals,
  broadcasts that decision, and finishes. Otherwise it moves to the fallback
  location; before doing so, if some value has at least `N-2*T` received
  proposals, it adopts such a value as its fallback preference.
- A noncrashed, unfinished process that has received a decision message may
  copy that value, rebroadcast the decision under its own identity, and
  finish.
- A process at fallback or done may stutter.
- Preserve the source model's crash guard exactly: a noncrashed process may
  move to crashed only when the cardinality of the set of currently
  noncrashed processes is strictly less than `F`.

`Next` chooses one process and one enabled transition.

## Faults

Only clean process crashes are represented. There is no Byzantine behavior.
Delivery is asynchronous and nondeterministic but only previously broadcast
messages can be received.

## Fairness

Require weak fairness of the aggregate receive, propose, fast-path, and
decision-forwarding actions. Do not require crash or explicit stutter actions
to occur.

## Properties

`TypeOK` gives all state domains. `Validity` requires every decided value to
equal some process's proposal/preference. `WeakAgreement` prohibits two
decided values from differing. `Agreement` additionally requires every
process entering fallback to carry the same value as any completed decision.
`Termination` requires every process eventually to be crashed, done, or in
the fallback call.

## Observable Interface

Expose the following names exactly:

- Constants: `N`, `F`, `T`, `Values`, `Bottom`
- Variables: `pc`, `v`, `dValue`, `bcastMsg`, `rcvdMsg`
- Required operators: `Init`, `Next`, `Spec`, `TypeOK`, `Validity`,
  `Agreement`, `WeakAgreement`, `Termination`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It may
introduce helpers and auxiliary state, but the required observable state and
operators must retain the behavior above.

## Source record
This prompt paraphrases the model and action comments in the pinned
[one-communication-step consensus module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/c1cs/c1cs.tla)
and its
[paper-linked README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/c1cs/README.md).
The unusual crash guard is stated explicitly because it is present in the
pinned executable artifact.
