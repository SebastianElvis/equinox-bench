# Natural-language formalization task

## Model

Model lease election over a finite static set of acceptors and a finite set of
candidate owners. Each acceptor stores an owner, a bounded fencing epoch, and
its highest promised ballot. A separate set says which stored leases remain
valid. `NONE` is distinct from all owners.

## State

Expose `V1`, `V2`, and `V3`. Initially every acceptor stores `NONE`
at epoch zero, no lease is valid, and every promise is zero.

## Communication

There is no explicit network. Prepare and acquire actions choose arbitrary
acceptor subsets. This represents partial responses and adversarial
interleavings.

## Transitions

- `A1(b)` raises the stored promise to `b` at each chosen acceptor whose
  existing promise is lower.
- `A2(o, e)` succeeds at a majority only when every selected acceptor
  passes both the lease rule and promise guard. It stores the lease, marks it
  valid, and raises selected promises when needed.
- `A3(n)` removes one acceptor from the valid set while retaining its
  stored owner, epoch, and promise.
- `Next` selects one of those actions.

The lease rule accepts an empty acceptor, a nondecreasing same-owner renewal,
or a strictly newer takeover of an expired lease. The promise guard normally
rejects epochs below the promise, but permits a still-valid same-owner renewal.

## Faults

Expiration is nondeterministic. Do not add crashes, message loss, recovery,
authentication, or explicit clocks.

## Fairness

`Spec` permits stuttering and adds no fairness.

## Properties

`O3` checks the bounded state domains. `O9` forbids two
different majority-backed owners. `O11` forbids two different
owners from each having a valid majority at the same epoch.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxEpoch`, `NONE`, `Nodes`, `Owners`
- Variables: `V1`, `V2`, `V3`
- Actions: `A1(b)`, `A2(o, e)`, `A3(n)`
- Operators: `Init`, `Next`, `O1`, `O10(o, e)`, `O11`, `O3`, `O4(n, o, e)`, `O5(n, o, e)`, `O6(n, o, e)`, `O7(o)`, `O8(o)`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.
