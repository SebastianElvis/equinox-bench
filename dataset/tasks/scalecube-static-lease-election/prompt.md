# Natural-language formalization task

## Model

Model lease election over a finite static set of acceptors and a finite set of
candidate owners. Each acceptor stores an owner, a bounded fencing epoch, and
its highest promised ballot. A separate set says which stored leases remain
valid. `NONE` is distinct from all owners.

## State

Expose `acc`, `valid`, and `promised`. Initially every acceptor stores `NONE`
at epoch zero, no lease is valid, and every promise is zero.

## Communication

There is no explicit network. Prepare and acquire actions choose arbitrary
acceptor subsets. This represents partial responses and adversarial
interleavings.

## Transitions

- `Prepare(b)` raises the stored promise to `b` at each chosen acceptor whose
  existing promise is lower.
- `Acquire(o, e)` succeeds at a majority only when every selected acceptor
  passes both the lease rule and promise guard. It stores the lease, marks it
  valid, and raises selected promises when needed.
- `Expire(n)` removes one acceptor from the valid set while retaining its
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

`TypeOK` checks the bounded state domains. `AtMostOneLeader` forbids two
different majority-backed owners. `AgreementPerEpoch` forbids two different
owners from each having a valid majority at the same epoch.

## Observable Interface

Expose exactly:

- Constants: `Nodes`, `Owners`, `NONE`, `MaxEpoch`
- Variables: `acc`, `valid`, `promised`
- Actions: `Prepare(b)`, `Acquire(o, e)`, `Expire(n)`
- Operators: `Majority`, `vars`, `TypeOK`, `Init`, `RuleOk(n, o, e)`,
  `PromiseOk(n, o, e)`, `Accept(n, o, e)`, `Next`, `Spec`, `Backers(o)`,
  `Leader(o)`, `AtMostOneLeader`, `BackersAt(o, e)`, `AgreementPerEpoch`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.

## Source record
This task is grounded in the pinned Scalecube Prism
[static lease model](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/LeaseElection.tla),
[finite configuration](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/LeaseElection.cfg),
and [model documentation](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/README.md).
