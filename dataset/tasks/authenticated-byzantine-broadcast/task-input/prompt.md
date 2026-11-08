# Natural-language formalization task

## Model

Model one round of asynchronous authenticated reliable broadcast among
processes 1 through `N`. At most `T` processes may be Byzantine and exactly
`F` are selected as faulty in each initial state, with `N > 3*T` and
`T >= F >= 0`. Rather than model the broadcaster, each correct process starts
in a local state saying whether it received the broadcaster's initial value.

## State

Partition the processes into immutable correct and faulty sets. `V1` is the
set of correct processes, and `V2` is the set of faulty processes. `V3` maps
every process to its local state. The local state is one of four strings:
`"V0"` (did not receive the initial value), `"V1"` (received the initial
value), `"SE"` (echoed but not accepted), or `"AC"` (accepted). These strings
are values; they are not the variables. An echo message is a pair of the
sender process and the string `"ECHO"`. `V4` maps every process to its set of
received authenticated echo messages. `V5` is the global set of echo messages
sent by correct processes. Initially no echo is sent or received; the local
initial-receipt state is chosen independently for every process. Also provide
the restricted initialization in which every process starts without the
initial value.

## Communication

An echo message identifies its authenticated sender. In a receive step, a
correct process nondeterministically enlarges its received set with any subset
of echoes already sent by correct processes plus any subset of all echoes
that faulty identities could forge on their own behalf. Faulty processes
cannot forge a correct sender's identity. Messages already received are never
removed.

## Transitions

A step for a correct process first performs such a receive and then performs
exactly one applicable local reaction:

- A process that initially received the value and has not echoed adds its own
  echo and enters the echoed state.
- A process that has not echoed and has received at least `N - 2*T` but fewer
  than `N - T` distinct echoes adds its own echo and enters the echoed state.
- A process that has not echoed and has received at least `N - T` distinct
  echoes adds its own echo and accepts.
- A process that already echoed accepts after receiving at least `N - T`
  distinct echoes, without sending another echo.

`Next` chooses one correct process or stutters.
`O20(self)`, `O19(self)`, `O17(self)`, and `O18(self)` are the four
reaction branches in the order above. `O9(self, includeByz)` is the receive
step. `O10(self)` includes faulty echoes, and `O11(self)` excludes them.
`A1(self)` combines `O10(self)` with one reaction branch.

## Faults

Faulty identities may contribute arbitrary authenticated echoes bearing only
their own identities. Correct processes follow the protocol. Process sets do
not change after initialization, and channels do not lose correct echoes.

## Fairness

For the ordinary behavior, require weak fairness of the aggregate correct-
process step when receiving only messages from correct senders. The
no-broadcast safety behavior needs no fairness.

## Properties

`O8` is the process set, `O7` is the singleton echo-kind set, and `O1` is
the set of echoes with faulty sender identities. `O14` gives the state
domains. `O3` records the partition and cardinality assumptions. `O6` is
the restricted initialization. `O13` combines it with the safety behavior.
`O4` is its inductive invariant, and `O5` is the reordered TLC form.

`O2` requires that if all correct processes initially receive the value,
eventually all accept. `O12` requires that once one correct process accepts,
eventually all correct processes accept. `O16` requires that when no correct
process initially receives the value, no correct process ever accepts.
`O15` is the corresponding state predicate.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `F`, `N`, `T`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1(self)`
- Operators: `Init`, `Next`, `O1`, `O10(self)`, `O11(self)`, `O12`, `O13`, `O14`, `O15`, `O16`, `O17(self)`, `O18(self)`, `O19(self)`, `O2`, `O20(self)`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9(self, includeByz)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
