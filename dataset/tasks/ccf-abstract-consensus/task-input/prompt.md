# Natural-language formalization task

## Model

Model finite `Servers` maintaining abstract committed logs. Log entries are
elements of strictly totally ordered `Terms`, whose least element is
`StartTerm`. An action may atomically inspect every server's log.

## State

The sole variable `V1` maps each server to a finite term sequence. Each
initial log has length zero, two, or four and consists entirely of
`StartTerm`; servers choose such initial lengths independently.

## Communication

Communication is abstracted as atomic copying between logs. There are no
message buffers or intermediate states.

## Transitions

A copy step chooses a server with a longer log. It appends a nonempty prefix of
that server's missing suffix to the selected server. An extension step permits
a server whose log is at least as long as every other log to append any finite
term sequence. Preserve its equivalent prefix-based relation.

A combined copy-and-extension step chooses one of the globally longest logs.
It replaces the selected server's log by that log followed by any finite
sequence. Preserve its equivalent relational form. `Next` chooses one server
and applies the copy relation, the prefix-based extension relation, or the
relational form of the combined step.

## Faults

There are no crashes, Byzantine behavior, or communication faults. The model
is a behavioral abstraction whose atomic global inspection is intentional.

## Fairness

The behavior permits stuttering and imposes no fairness.

## Properties

The type invariant checks the server logs. The append-only property requires
each log to grow only by suffix extension. The conflict-freedom property
requires every pair of logs to be prefix-comparable. Two equivalence
properties compare each constructive action with its relational definition.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `NodeOne`, `NodeThree`, `NodeTwo`, `Servers`, `StartTerm`, `Terms`
- Variables: `V1`
- Actions: none
- Operators: `Init`, `Next`, `O1(S)`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the
nondeterministic choice of copied suffix length and appended term sequences.
