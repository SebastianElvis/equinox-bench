# Natural-language formalization task

## Model

Model the Chandy-Misra dining-philosophers solution on a ring of `NP` positive
numbered philosophers and forks.

## State

`V1` maps each fork to a holder and a cleanliness Boolean. Fork 2 initially
belongs to philosopher 1; every other fork initially belongs to the
same-numbered philosopher. All forks begin dirty. `V2` maps every
philosopher to true initially. `V3` starts every process at `"Loop"` and may
also be `"Eat"` or `"Think"`.

## Shared-memory interaction

Philosopher p's left fork is p and its right fork wraps to p+1. A dirty held
fork is handed to the adjacent philosopher and becomes clean. Eating requires
holding both adjacent forks clean; eating dirties both atomically.

## Transitions

`A2(self)` first hands away a dirty left fork if possible, otherwise a dirty
right fork. A hungry philosopher able to eat advances to Eat; a hungry one
unable stays in Loop; a nonhungry one advances to Think. `A1(self)` marks the
philosopher nonhungry, dirties both held forks, and returns to Loop.
`A4(self)` makes it hungry and returns to Loop. `A3(self)` combines
these actions and `Next` chooses a philosopher.

## Faults

There are no crashes, lost forks, dynamic philosophers, or weak-memory effects.

## Fairness

Require weak fairness of each philosopher's combined action.

## Properties

`O12` checks fork records, hunger, and controls. `O3` prohibits
two philosophers sharing a fork from eating simultaneously.
`O7` requires every philosopher to become nonhungry infinitely often.

## Observable Interface

Expose exactly:

- Constant: `NP`
- Variables: `V1`, `V3`, `V2`
- Actions: `A2(self)`, `A4(self)`, `A1(self)`, `A3(self)`
- Operators: `O5(p)`, `O9(p)`, `O6(p)`,
  `O10(p)`, `O4(p)`, `O1(p)`,
  `O2(p)`, `O8`, `Init`, `Next`, `Spec`, `O11(p, q)`, `O12`,
  `O3`, `O7`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
