# Chase–Lev deque executable refreeze

The task is executably refrozen at task digest
`sha256:8e0aca3c4c09a6df1e6c3ea2ffa7e48196d66853e11f35a60f9bca770dae16c2`.
The canonical direct oracle was restored byte-for-byte after all controlled
property checks.

## Contract and evaluator

- Contract lint passes for 3 aliases, 17 observable variables, and 14 required
  actions.
- The hidden evaluator API audit loads `Check.tla` through all 15 distinct
  private configurations without relying on oracle-only helpers.
- The direct oracle passes all ten gate families locally and in the pinned
  Docker evaluator.
- Execution reaches every required action. The direct and PlusCal packages
  each explore 60,161 aggregate distinct TLC states.

## Evidence

- 20/20 positive traces and 20/20 negative traces are machine validated.
- All 12 retained protocol mutants are killed at the common evaluated task
  digest
  `sha256:3909cbaec1b430f956c5650d347973b86d8acbe0e3c52b25fadaf9bada0f6c2d`.
- The normalized retained-mutant manifest and audit point to the final task
  digest above.
- The fairness suite includes fair progress, candidate-declared fairness,
  candidate liveness, unfair stuttering, missing owner-claim fairness, and
  missing thief-claim fairness.
- A controlled `Safety == FALSE` package fails only the safety gate.
- A controlled `Liveness == FALSE` package fails only the liveness gate.

## Mode parity

The genuine PlusCal model uses one translator-generated atomic action per
required action and has no generated program counter. Direct TLA+ and PlusCal
have identical all-pass verdicts and state counts locally and in Docker. See
`PLUSCAL-MAPPING.md` for the exact mapping.

