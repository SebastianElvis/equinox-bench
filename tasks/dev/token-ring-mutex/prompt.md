# Anonymous token mutual exclusion

## Model

There is a finite, nonempty set `Proc` of processes. Each process is in exactly
one of three local states: `idle`, `waiting`, or `critical`. Exactly one process
holds a unique transferable token.

## State

Expose `pc`, a total function from `Proc` to the three local states, and
`token`, the process currently holding the token.

## Communication

Token transfer is atomic. This bounded abstraction does not model a channel.

## Transitions

- `Request(p)`: an idle process becomes waiting.
- `Enter(p)`: a waiting process that holds the token becomes critical.
- `Exit(p)`: a critical process becomes idle and retains the token.
- `Pass(p)`: an idle process that holds the token transfers it to a different
  process. The receiver is chosen nondeterministically.

No other transition changes the observable state.

## Faults

There are no failures.

## Fairness

Use weak fairness for every process's enter and exit actions. Use strong fairness
for every process's pass action, because an idle token holder may repeatedly
request and temporarily disable passing.

## Properties

`TypeOK` states the exact state type. `Safety` requires that at most one process
is critical and that every critical process holds the token. `Liveness` requires
that every waiting process eventually becomes critical.

## Observable interface

The variables and parameterized action names are exactly those described above.
Also expose `Init`, `Next`, `Spec`, `TypeOK`, `Safety`, and `Liveness`.

## Deliverables

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. You may use direct
TLA+ or PlusCal and may add auxiliary state.
