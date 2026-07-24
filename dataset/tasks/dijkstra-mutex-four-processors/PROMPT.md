# Natural-language formalization task

## Model

Model Dijkstra's first mutual-exclusion algorithm for finite process set
`Proc`; the official checker instantiates four processes. Processes interact
through Boolean intent arrays `b` and `c` and a shared favored process `k`.

## State

`b[i]` and `c[i]` are shared Boolean flags. `k` is a member of `Proc`.
`pc[i]` records process `i`'s control location. `temp[i]` is process-local:
it stores a sampled `k` during contention and later the set of competitors
still to inspect.

Initially all flags are true, `k` is any process, each process starts at
`Li0`, and local temporary state has `defaultInitValue`.

## Communication

There are no messages. Reads and writes of shared flags and `k` are atomic
and sequentially consistent; individual control locations are interleaved.

## Transitions

- `Li0(self)` lowers `b[self]`. At `Li1(self)`, a process whose identity is
  not `k` enters the contention path; a process equal to `k` proceeds to scan
  competitors.
- `Li2(self)` restores `c[self]`. `Li3a(self)` samples `k`;
  `Li3b(self)` tests the sampled process's `b` flag; `Li3c(self)` may assign
  `k` to itself; and `Li3d(self)` retries at `Li1`.
- `Li4a(self)` lowers `c[self]` and initializes `temp[self]` to all other
  processes. `Li4b(self)` checks those processes in nondeterministic order.
  Discovering another lowered `c` flag causes a retry; exhausting the set
  permits entry to `cs`.
- `cs(self)` leaves the critical section for cleanup. `Li5(self)` restores
  `c[self]`, `Li6(self)` restores `b[self]`, and `ncs(self)` returns from the
  noncritical section to `Li0`. `P(self)` and `Next` compose these steps.

## Faults

There are no failures, weak-memory effects, or non-atomic shared accesses.
Scheduling is nondeterministic.

## Fairness

`Spec` permits stuttering and weakly fairly schedules `P(self)` for every
process.

## Properties

`MutualExclusion` requires that no two distinct processes are simultaneously
at `cs`. `DeadlockFree` expresses the source progress condition from `Li0`,
while `StarvationFree` is intentionally not guaranteed. `LSpec` and
`DeadlockFreedom` expose the source's alternative noncritical-section
fairness treatment, although the official four-process checker scores
`Spec` and `MutualExclusion`.

## Observable Interface

- Constants: `Proc, defaultInitValue`
- Variables: `b, c, k, pc, temp`
- Required actions: `Li0(self), Li1(self), Li2(self), Li3a(self),
  Li3b(self), Li3c(self), Li3d(self), Li4a(self), Li4b(self), cs(self),
  Li5(self), Li6(self), ncs(self), P(self)`
- Required operators: `ProcSet, Init, Next, Spec, MutualExclusion,
  DeadlockFree, StarvationFree, LSpec, DeadlockFreedom`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned TLA+ Examples
[four-process checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/Safety-4-processors/MC.tla),
[algorithm module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/Safety-4-processors/DijkstraMutex.tla),
and [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/manifest.json).
