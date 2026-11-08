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

- At "Li0", a process lowers `V1[self]`. At "Li1", a nonfavored process
  enters contention. A favored process enters the competitor scan.
- At "Li2", a process restores `V2[self]`. At `"Li3a"`, it samples `V3`
  into `V5[self]`. At `"Li3b"`, it checks the sampled process's `V1`. It goes
  to `"Li3c"` if that flag is true, and to `"Li3d"` otherwise. At `"Li3c"`,
  it sets `V3` to itself. At `"Li3d"`, it returns to "Li1".
- At "Li4a", a process lowers `V2[self]` and initializes the competitor set.
  At "Li4b", it removes competitors in arbitrary order. It retries if it
  finds a lowered `V2` flag. It enters "cs" after a complete clear scan.
- At "cs", a process proceeds to cleanup. The "Li5" and "Li6" steps restore
  `V2[self]` and `V1[self]`. The "ncs" step returns to "Li0". One
  per-process action combines these steps. `Next` interleaves all processes.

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

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Proc`, `defaultInitValue`, `p1`, `p2`, `p3`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
