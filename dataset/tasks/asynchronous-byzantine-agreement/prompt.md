# Natural-language formalization task

## Model

Model `N` asynchronous processes numbered from 1 through `N`. At most `F`
processes may become Byzantine, and `T` is the configured fault threshold.
Assume `N > 3*T`, `0 <= F <= T`, and all three parameters are natural
numbers. Abstract messages by counts rather than identities: every correct
process sends each message kind at most once, while each Byzantine process may
contribute one apparent message of either kind to every receiver.

## State

Each process is at one of six control locations: initially proposing zero,
initially proposing one, echo sent, ready sent, accepted, or Byzantine. Keep
global counts of correct ECHO and READY sends, per-process counts of received
ECHO and READY messages, and the number of processes that have become
Byzantine.

Initially no message has been sent or received and no process is Byzantine.
`Init` permits each process to propose either value, `Init0` makes every
process propose zero, and `Init1` makes every process propose one.

## Communication

Delivery is asynchronous, incremental, and non-destructive. A receive step for
a process may increase exactly one of its receive counts by one, but never
beyond the number of corresponding correct sends plus the number of Byzantine
processes when Byzantine messages are included. It may also stutter. Correct
delivery excludes fabricated Byzantine contributions.

## Transitions

- An initially proposing process may become Byzantine while fewer than `F`
  processes are Byzantine. This is allowed only before it sends a message.
- A process proposing one sends ECHO immediately. A process proposing zero
  sends ECHO after receiving at least `(N+T+2) div 2` ECHOs or at least `T+1`
  READYs.
- After sending ECHO, a process sends READY upon the same ECHO threshold or
  after receiving at least `T+1` READYs.
- After sending READY, a process accepts after receiving at least `2*T+1`
  READYs.
- `Next` nondeterministically chooses one process and one enabled fault,
  receive, send, or decision step; stuttering is permitted.

## Faults

Byzantine processes do not follow the correct-process control flow. Their
effect on the abstraction is that each receiver may count a Byzantine ECHO or
READY even though it is not included in the global count of correct sends.
The number of Byzantine processes is monotone and bounded by `F`.

## Fairness

`Spec`, `Spec0`, and the corresponding all-one behavior must weakly fairly
schedule the disjunction of correct delivery, ECHO sending, READY sending, and
decision. Byzantine-inclusive receive steps are not required to be fair.

## Properties

Expose a type invariant for all control locations and counter bounds.
Unforgeability says that if all initial proposals are zero then no process
accepts. Correctness says that if all initial proposals are one then some
process eventually accepts. Agreement says that once some process accepts,
eventually every process is either accepted or Byzantine.

## Observable Interface

- Constants: `N, T, F`
- Variables: `nSntE, nSntR, nRcvdE, nRcvdR, nByz, pc`
- Required operators: `Init, Init0, Init1, Next, Spec, Spec0, TypeOK,
  Unforg_Ltl, Corr_Ltl, Agreement_Ltl`
- Required parameterized actions: `BecomeByzantine(i), Receive(i, includeByz),
  SendEcho(i), SendReady(i), Decide(i)`

Names and parameter order are exact. Auxiliary state and helper operators are
allowed.

## Deliverables

Write an executable `Solution.tla` module, directly in TLA+ or as translatable
PlusCal, implementing this state machine and observable interface.

## Source record
This task is reconstructed from the pinned TLA+ Examples implementation of the
Bracha-Toueg asynchronous Byzantine broadcast protocol and its accompanying
README:

- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/aba_asyn_byz.tla
- https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/aba-asyn-byz/README.md
