# Natural-language formalization task

## Model

Model a classic shared-variable mutual-exclusion algorithm over finite process set
`Proc`. The official liveness checker uses three processes. Processes
coordinate with Boolean intent arrays `V1` and `V2` and shared favored process
`V3`.

## State

`V1[i]` and `V2[i]` are shared Boolean flags; `V3` is a process identity.
`V4[i]` records each control location. Local `V5[i]` stores either a sampled
favored process or the remaining competitors to scan.

Initially all flags are true, `V3` is chosen from `Proc`, every process starts
at "Li0", and each local temporary value is `defaultInitValue`.

## Communication

There are no messages. Shared reads and writes are atomic and sequentially
consistent, with arbitrary interleaving between control locations.

## Transitions

Each step below is one atomic step of one process. Each step changes only the
named values and `V4[self]`.

- At "Li0", a process sets `V1[self]` to false and moves to "Li1".
- At "Li1", a process whose identity differs from `V3` moves to "Li2". A
  process equal to `V3` moves to "Li4a".
- At "Li2", a process sets `V2[self]` to true and moves to `"Li3a"`.
- At `"Li3a"`, a process copies `V3` into `V5[self]` and moves to `"Li3b"`.
- At `"Li3b"`, a process reads `V1[V5[self]]`. It moves to `"Li3c"` if that
  flag is true. It moves to `"Li3d"` if that flag is false.
- At `"Li3c"`, a process sets `V3` to itself and moves to `"Li3d"`.
- At `"Li3d"`, a process moves to "Li1".
- At "Li4a", a process sets `V2[self]` to false, sets `V5[self]` to the set of
  all other processes, and moves to "Li4b".
- At "Li4b", when `V5[self]` is not empty, one step removes exactly one
  competitor `j`, in arbitrary order, from `V5[self]`. If `V2[j]` is true, the
  process stays at "Li4b". If `V2[j]` is false, the process moves to "Li1",
  and `j` stays removed from `V5[self]`.
- At "Li4b", when `V5[self]` is empty, a separate step moves the process to
  "cs". This step does not change `V5[self]`.
- At "cs", a process moves to "Li5".
- At "Li5", a process sets `V2[self]` to true and moves to "Li6".
- At "Li6", a process sets `V1[self]` to true and moves to "ncs".
- At "ncs", a process moves to "Li0".
- One per-process action combines these steps. `Next` interleaves all
  processes.

## Faults

There are no crashes, weak-memory effects, or torn shared accesses.

## Fairness

The general behavior weakly fairly schedules every process everywhere. The
scored behavior instead requires weak fairness of each process action only
while that process is not at "ncs". Thus, a process can remain forever in its
noncritical section.

## Properties

The mutual-exclusion property forbids two distinct processes at "cs". One
progress property applies to the general behavior. The starvation-freedom
property is deliberately false because the algorithm can starve one process.
For the scored behavior, deadlock freedom requires that if a process is in its
entry protocol, some process eventually reaches "cs".

`O1` is the set `{p1, p2, p3}`, the configured value of `Proc`.
`O2` is the mutual-exclusion property. `O3` is the deadlock-freedom property.
`O4` is the scored behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Proc`, `defaultInitValue`, `p1`, `p2`, `p3`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
