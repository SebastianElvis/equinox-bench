# Natural-language formalization task

## Model

Model a finite set of potential acceptors and a finite set of candidate
owners. The current quorum configuration may change. Keep both the current
configuration and the immediately previous configuration because a live lease
may span one reconfiguration. A configuration contains at least `MinQuorum`
acceptors. One reconfiguration changes at most `ReconfigDelta` members.

Each acceptor stores an owner and a bounded fencing epoch. A separate set says
which stored leases are still valid. `NONE` is distinct from every owner.
`maxCommitted` records the highest epoch ever certified by an acquisition.

## State

Expose `acc`, `valid`, `config`, `prevConfig`, and `maxCommitted`. Initially,
all acceptors store `NONE` at epoch zero, no lease is valid, the two
configurations are the same minimum-size configuration, and the committed
high-water mark is zero.

## Communication

There is no explicit message network. An acquisition nondeterministically
chooses a subset of the current configuration. It succeeds only if the subset
is a majority and every chosen acceptor permits the requested owner and epoch.

An acceptor permits a request if it is empty, if the same owner renews at a
nondecreasing epoch, or if an expired lease is replaced at a strictly higher
epoch.

## Transitions

- `Acquire(o, e)` stores one owner and epoch at a permitted majority of the
  current configuration, makes those leases valid, and raises the committed
  high-water mark when needed.
- `Expire(n)` removes one acceptor from the valid set without clearing its
  stored lease.
- `Reconfigure` selects a different valid configuration within the configured
  change bound. In leader-driven mode, a currently certified owner must carry
  its current leader epoch to a permitted majority of the new configuration.
  Otherwise the acceptor state and valid set do not change. The old current
  configuration becomes the previous configuration.
- `Next` selects one of those actions.

## Faults

Lease expiration is nondeterministic. Do not add crashes, message loss,
recovery, authentication, or clock variables.

## Fairness

`Spec` permits stuttering and does not add fairness.

## Properties

`TypeOK` checks the exact bounded state domains. `AtMostOneLeader` states that
two different owners cannot both be majority-certified under the current or
previous configuration. `NoTokenRegression` states that every current leader
has an epoch at least as large as `maxCommitted`.

## Observable Interface

Expose exactly:

- Constants: `Nodes`, `Owners`, `NONE`, `MaxEpoch`, `MinQuorum`,
  `ReconfigDelta`, `LeaderDriven`
- Variables: `acc`, `valid`, `config`, `prevConfig`, `maxCommitted`
- Actions: `Acquire(o, e)`, `Expire(n)`, `Reconfigure`
- Operators: `vars`, `MajorityOf(c)`, `Configs`, `TypeOK`, `Init`,
  `Accept(n, o, e)`, `Backers(o)`, `CertifiedUnder(o, c)`, `LeaderEpoch(o)`,
  `Next`, `Spec`, `Leader(o)`, `AtMostOneLeader`, `NoTokenRegression`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.

## Source record
This task is grounded in the pinned Scalecube Prism
[dynamic quorum model](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/SelfElectingQuorum.tla),
[finite configuration](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/SelfElectingQuorum.cfg),
and [model documentation](https://github.com/scalecube/scalecube-prism/blob/8c78f56f1bae7b6876be7b8eb2d180306518ded9/prism-docs/spec/README.md).
