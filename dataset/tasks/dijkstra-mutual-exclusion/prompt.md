# Natural-language formalization task

## Model

Model Dijkstra's first mutual-exclusion algorithm over finite process set
`Proc`. The official liveness checker uses three processes. Processes
coordinate with Boolean intent arrays `b` and `c` and shared favored process
`k`.

## State

`b[i]` and `c[i]` are shared Boolean flags; `k` is a process identity.
`pc[i]` records each control location. Local `temp[i]` stores either a sampled
favored process or the remaining competitors to scan.

Initially all flags are true, `k` is chosen from `Proc`, every process starts
at `Li0`, and each local temporary value is `defaultInitValue`.

## Communication

There are no messages. Shared reads and writes are atomic and sequentially
consistent, with arbitrary interleaving between control locations.

## Transitions

- `Li0(self)` lowers `b[self]`. `Li1(self)` sends a nonfavored process through
  contention and a favored process to the competitor scan.
- `Li2(self)` restores `c[self]`; `Li3a(self)` samples `k`;
  `Li3b(self)` checks the sampled process's `b`; `Li3c(self)` may favor
  `self`; and `Li3d(self)` retries.
- `Li4a(self)` lowers `c[self]` and initializes the competitor set.
  `Li4b(self)` removes competitors in arbitrary order, retrying if it finds a
  lowered `c` flag and entering `cs` after a complete clear scan.
- `cs(self)` proceeds to cleanup; `Li5(self)` and `Li6(self)` restore
  `c[self]` and `b[self]`; `ncs(self)` returns to `Li0`. `P(self)` combines
  one process's steps and `Next` interleaves all processes.

## Faults

There are no crashes, weak-memory effects, or torn shared accesses.

## Fairness

`Spec` weakly fairly schedules every process everywhere. The scored `LSpec`
instead requires weak fairness of `P(self)` only while that process is not in
`ncs`, allowing it to remain forever in its noncritical section.

## Properties

`MutualExclusion` forbids two distinct processes at `cs`. `DeadlockFree` is
the progress formulation for `Spec`. `StarvationFree` is deliberately false:
the algorithm can starve an individual process. For `LSpec`,
`DeadlockFreedom` requires that whenever a process is anywhere in its entry
protocol, some process eventually reaches `cs`.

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
[liveness checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/LSpec-model/MC.tla),
[algorithm and liveness discussion](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/DijkstraMutex.toolbox/LSpec-model/DijkstraMutex.tla),
and [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dijkstra-mutex/manifest.json).
