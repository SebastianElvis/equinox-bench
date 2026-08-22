# Natural-language formalization task

## Model

Model `N` nodes with asynchronous messages. A computation is terminated when
every node is inactive and every pending-message count is zero.

## State

`V1` maps nodes to Booleans, `V2` maps nodes to natural counts, and
`V3` is Boolean. Initially activity is arbitrary, counts are
zero, and detection is false or already true exactly when terminated.

## Communication

An active node atomically increments any destination's pending count.
Receiving decrements one pending count and activates the receiver.

## Transitions

`A4(i)` deactivates active `i` and may detect newly reached
termination. `A3(i,j)` adds pending work. `A2(i)` consumes work and
activates `i`. `A1` sets the flag only in a terminated state.
`Next` is their disjunction; `O3` explicitly adds stuttering.

## Faults

There are no faults or message loss.

## Fairness

`Spec` requires weak fairness only of `A1`.

## Properties

`O4` is the node set, and `O12` is the terminated-state predicate. `O11`
checks the state domains. `O10` bounds every pending count by three for
finite checking. `O8` says detection implies termination. `O5` says a
terminated computation stays terminated. `O2` says termination leads to
detection. `O1` combines `O11` and `O8`.

`O6` and `O9` both state that termination is stable across one action.
`O7(hist)` states the same rule over every ordered pair of states in a
history. `O3` is `Next` or an unchanged state.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `N`
- Variables: `V1`, `V2`, `V3`
- Actions: `A1`, `A2(i)`, `A3(i, j)`, `A4(i)`
- Operators: `Init`, `Next`, `O1`, `O10`, `O11`, `O12`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7(hist)`, `O8`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
