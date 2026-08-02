# Natural-language formalization task

## Model

Model Dijkstra's first mutual-exclusion algorithm over finite process set
`Proc`. The official liveness checker uses three processes. Processes
coordinate with Boolean intent arrays `V1` and `V2` and shared favored process
`V3`.

## State

`V1[i]` and `V2[i]` are shared Boolean flags; `V3` is a process identity.
`V4[i]` records each control location. Local `V5[i]` stores either a sampled
favored process or the remaining competitors to scan.

Initially all flags are true, `V3` is chosen from `Proc`, every process starts
at `Li0`, and each local temporary value is `defaultInitValue`.

## Communication

There are no messages. Shared reads and writes are atomic and sequentially
consistent, with arbitrary interleaving between control locations.

## Transitions

- `Li0(self)` lowers `V1[self]`. `Li1(self)` sends a nonfavored process through
  contention and a favored process to the competitor scan.
- `Li2(self)` restores `V2[self]`; `Li3a(self)` samples `V3`;
  `Li3b(self)` checks the sampled process's `V1`; `Li3c(self)` may favor
  `self`; and `Li3d(self)` retries.
- `Li4a(self)` lowers `V2[self]` and initializes the competitor set.
  `Li4b(self)` removes competitors in arbitrary order, retrying if it finds a
  lowered `V2` flag and entering `cs` after a complete clear scan.
- `cs(self)` proceeds to cleanup; `Li5(self)` and `Li6(self)` restore
  `V2[self]` and `V1[self]`; `ncs(self)` returns to `Li0`. `P(self)` combines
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
- Variables: `V1, V2, V3, V4, V5`
- Required actions: `Li0(self), Li1(self), Li2(self), Li3a(self),
  Li3b(self), Li3c(self), Li3d(self), Li4a(self), Li4b(self), cs(self),
  Li5(self), Li6(self), ncs(self), P(self)`
- Required operators: `ProcSet, Init, Next, Spec, MutualExclusion,
  DeadlockFree, StarvationFree, LSpec, DeadlockFreedom`

Names and parameter order are exact. Auxiliary helper operators are allowed.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
