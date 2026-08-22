# Natural-language formalization task

## Model

Model Lamport's atomic bakery algorithm for `N` processes using safe-register
behavior. Process identities are 1 through `N`. `MaxNat` bounds naturals only
in the checker wrapper. The state constraint bounds every ticket below it.

## State

`V3` is each process's ticket and `V1` says it is choosing. `V5` is the
control location. Per-process locals are `V6`, the set still to inspect;
`V2`, the largest observed ticket; and `V4`, the currently inspected process.
Initially tickets and flags are zero/false, locals are empty or zero, and all
processes are noncritical.

## Shared-memory interaction

A safe-register write is represented by any number of arbitrary type-correct
writes followed by the intended value. A process chooses a ticket greater than
the maximum it observed, then waits for every other process to finish choosing
and for its `(ticket, id)` pair to precede theirs lexicographically.

## Transitions

Entry starts with arbitrary flag writes. The flag then settles to true and the
process initializes its scan. The process inspects ticket values in any order
and computes a maximum. It performs arbitrary ticket writes before the ticket
settles on a value greater than that maximum. It then performs arbitrary flag
writes before the flag settles to false and it initializes the wait set. A
wait step selects another process and waits for its choosing flag to clear. The
next wait step removes that process after its ticket is zero or the current
process has lexicographic priority. The critical step enters the critical
section. The exit step performs arbitrary ticket writes before the ticket
settles to zero. One per-process action combines all these steps.

## Faults

There are no crashes or weak-memory effects. Nondeterministic intermediate
writes model safe, non-atomic registers.

## Fairness

For every process, require weak fairness of its combined action whenever it is
outside the noncritical control.

## Properties

The type invariant checks all domains. The mutual-exclusion invariant forbids
two distinct critical controls. The inductive invariant combines this typing
with the source invariant. The progress properties state deadlock freedom and
starvation freedom from trying to critical entry.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxNat`, `N`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
