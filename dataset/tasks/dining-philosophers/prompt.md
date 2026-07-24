# Natural-language formalization task

## Model

Model the Chandy-Misra dining-philosophers solution on a ring of `NP` positive
numbered philosophers and forks.

## State

`forks` maps each fork to a holder and a cleanliness Boolean. Fork 2 initially
belongs to philosopher 1; every other fork initially belongs to the
same-numbered philosopher. All forks begin dirty. `hungry` maps every
philosopher to true initially. `pc` starts every process at `"Loop"` and may
also be `"Eat"` or `"Think"`.

## Shared-memory interaction

Philosopher p's left fork is p and its right fork wraps to p+1. A dirty held
fork is handed to the adjacent philosopher and becomes clean. Eating requires
holding both adjacent forks clean; eating dirties both atomically.

## Transitions

`Loop(self)` first hands away a dirty left fork if possible, otherwise a dirty
right fork. A hungry philosopher able to eat advances to Eat; a hungry one
unable stays in Loop; a nonhungry one advances to Think. `Eat(self)` marks the
philosopher nonhungry, dirties both held forks, and returns to Loop.
`Think(self)` makes it hungry and returns to Loop. `Philosopher(self)` combines
these actions and `Next` chooses a philosopher.

## Faults

There are no crashes, lost forks, dynamic philosophers, or weak-memory effects.

## Fairness

Require weak fairness of each philosopher's combined action.

## Properties

`TypeOK` checks fork records, hunger, and controls. `ExclusiveAccess` prohibits
two philosophers sharing a fork from eating simultaneously.
`NobodyStarves` requires every philosopher to become nonhungry infinitely often.

## Observable Interface

Expose exactly:

- Constant: `NP`
- Variables: `forks`, `pc`, `hungry`
- Actions: `Loop(self)`, `Think(self)`, `Eat(self)`, `Philosopher(self)`
- Operators: `LeftFork(p)`, `RightFork(p)`, `LeftPhilosopher(p)`,
  `RightPhilosopher(p)`, `IsHoldingBothForks(p)`, `BothForksAreClean(p)`,
  `CanEat(p)`, `ProcSet`, `Init`, `Next`, `Spec`, `ShareFork(p, q)`, `TypeOK`,
  `ExclusiveAccess`, `NobodyStarves`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[Dining Philosophers model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/DiningPhilosophers/DiningPhilosophers.tla)
and [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/DiningPhilosophers/manifest.json).
