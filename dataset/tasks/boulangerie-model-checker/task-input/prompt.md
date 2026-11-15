# Natural-language formalization task

## Model

Model a ticket-based mutual-exclusion algorithm for `N`
processes, sequentializing its examination of peers. Safe registers permit
arbitrary intermediate values during a write. The processes are the
integers 1 through `N`. `O1` is the set of integers from 0 through `MaxNat`.
`O1` is the finite domain of every arbitrary ticket write.

## State

`V3` maps each process to its integer ticket. `V1` maps each process to its
Boolean choosing flag. `V5` maps each process to its control label. The
other variables hold per-process locals. `V7` maps each process to the set
of peers that it still must examine. `V2` maps each process to the largest
ticket that it observed. `V4` maps each process to the peer that it
currently examines. `V6` maps each process to the last ticket that it
observed while it waits on a peer, or -1 before the first observation.

Initially, `V3` is 0 and `V1` is `FALSE` for every process. `V7` is the
empty set, `V2` is 0, `V4` is 1, and `V6` is -1 for every process. `V5` is
`"ncs"` for every process.

`V5` maps each process to one of nine control labels. `"ncs"` is the
noncritical control. `"e1"` is the arbitrary flag writes before the flag
settles to true. `"e2"` is the ticket scan that computes the maximum. `"e3"`
is the arbitrary ticket writes before the ticket settles. `"e4"` is the
arbitrary flag writes before the flag settles to false. `"w1"` selects a
peer and waits for its choosing flag to clear. `"w2"` waits on that peer's
ticket. `"cs"` is the critical section. `"exit"` is the arbitrary ticket
writes before the ticket settles to zero.

## Shared-memory interaction

Entry chooses the largest observed ticket plus one. A process with ticket 1
checks only smaller process ids. Otherwise, it checks every peer. While
waiting, a process may dismiss a peer if the peer's ticket is zero, if the
process has lexicographic priority, or if two successive reads observe a
change. This last rule captures the safe-register argument.

## Transitions

Each step of a process `x` changes only the variables that its description
names. Every other variable keeps its value.

- At `"ncs"`, the step only moves `x` to `"e1"`.
- At `"e1"`, `x` has two choices. The first choice flips `V1` of `x` and
  keeps `x` at `"e1"`. The second choice sets `V1` of `x` to `TRUE`, sets
  `V7` of `x` to the set of all processes other than `x`, sets `V2` of `x`
  to 0, and moves `x` to `"e2"`.
- At `"e2"`, if `V7` of `x` is not empty, `x` chooses any peer `i` in `V7`
  of `x`. The step removes `i` from `V7` of `x`. If `V3` of `i` is greater
  than `V2` of `x`, the step sets `V2` of `x` to `V3` of `i`. The process
  stays at `"e2"`. If `V7` of `x` is empty, the step only moves `x` to
  `"e3"`.
- At `"e3"`, `x` has two choices. The first choice sets `V3` of `x` to any
  value in `O1` and keeps `x` at `"e3"`. The second choice sets `V3` of `x`
  to `V2` of `x` plus 1 and moves `x` to `"e4"`.
- At `"e4"`, `x` has two choices. The first choice flips `V1` of `x` and
  keeps `x` at `"e4"`. The second choice sets `V1` of `x` to `FALSE` and
  moves `x` to `"w1"`. If `V3` of `x` is 1, it sets `V7` of `x` to the
  integers 1 through `x - 1`. Otherwise, it sets `V7` of `x` to the set of
  all processes other than `x`.
- At `"w1"`, if `V7` of `x` is not empty, `x` chooses a peer `i` in `V7` of
  `x` whose `V1` is `FALSE`. The step sets `V4` of `x` to `i`, sets `V6` of
  `x` to -1, and moves `x` to `"w2"`. If every peer in `V7` of `x` has `V1`
  set to `TRUE`, this step is not enabled. If `V7` of `x` is empty, the step
  only moves `x` to `"cs"`.
- At `"w2"`, let `q` be `V4` of `x`. The process dismisses `q` if one of
  three conditions holds. First, `V3` of `q` is 0. Second, the pair of `V3`
  of `x` and `x` is lexicographically less than the pair of `V3` of `q` and
  `q`. Third, `V6` of `x` is not -1 and `V3` of `q` differs from `V6` of
  `x`. A dismissal removes `q` from `V7` of `x`. It then moves `x` to `"cs"`
  if `V7` of `x` becomes empty, and to `"w1"` otherwise. If no condition
  holds, the step sets `V6` of `x` to `V3` of `q` and keeps `x` at `"w2"`.
- At `"cs"`, the step only moves `x` to `"exit"`.
- At `"exit"`, `x` has two choices. The first choice sets `V3` of `x` to any
  value in `O1` and keeps `x` at `"exit"`. The second choice sets `V3` of
  `x` to 0 and moves `x` to `"ncs"`.

The pair `<<a, b>>` is lexicographically less than `<<c, d>>` when `a < c`,
or when `a = c` and `b < d`. One per-process action combines all these
steps. `Next` lets any process take its action.

## Faults

There are no crashes or weak-memory effects. Arbitrary intermediate safe-
register values are the only nondeterminism beyond scheduling.

## Fairness

For each process, require weak fairness, over all variables, of the
conjunction of two conditions: the process is not at `"ncs"`, and the process
takes its combined action.

## Properties

Require the standard type invariant and mutual-exclusion property. Also
require the source inductive invariant, deadlock freedom, and starvation
freedom.
`O2` bounds tickets for checking. `O2` holds when `V3` of every process is
less than `MaxNat`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxNat`, `N`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
