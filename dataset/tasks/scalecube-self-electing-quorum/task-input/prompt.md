# Natural-language formalization task

## Model

Model a finite set of potential acceptors and a finite set of candidate
owners. The current quorum configuration may change. Keep both the current
configuration and the immediately previous configuration because a live lease
may span one reconfiguration. A configuration contains at least `MinQuorum`
acceptors. One reconfiguration changes at most `ReconfigDelta` members.

Each acceptor stores an owner and a bounded fencing epoch. A separate set says
which stored leases are still valid. `NONE` is distinct from every owner.
`V3` records the highest epoch ever certified by an acquisition.

## State

Expose `V1`, `V5`, `V2`, `V4`, and `V3`. Initially,
all acceptors store `NONE` at epoch zero, no lease is valid, the two
configurations are the same minimum-size configuration, and the committed
high-water mark is zero.

`V1` maps each acceptor in `Nodes` to a record with exactly the fields
`"owner"` and `"epoch"`. The `"owner"` field holds an owner or `NONE`. The
`"epoch"` field holds a natural number from zero through `MaxEpoch`.
Initially every entry is `[owner |-> NONE, epoch |-> 0]`. `V5` is the set of
acceptors whose stored lease is valid. `V2` is the current configuration, as
a set of acceptors. `V4` is the previous configuration, as a set of
acceptors. `V3` is the committed high-water mark, as one natural number.
Every subset of `Nodes` with exactly `MinQuorum` members is an allowed
initial value of `V2`. `V4` initially equals `V2`.

## Communication

There is no explicit message network. An acquisition nondeterministically
chooses a subset of the current configuration. It succeeds only if the subset
is a majority and every chosen acceptor permits the requested owner and epoch.

An acceptor permits a request if it is empty, if the same owner renews at a
nondecreasing epoch, or if an expired lease is replaced at a strictly higher
epoch.

## Transitions

- `A1(o, e)` stores one owner and epoch at a permitted majority of the
  current configuration, makes those leases valid, and raises the committed
  high-water mark when needed.
- `A2(n)` removes one acceptor from the valid set without clearing its
  stored lease.
- `A3` selects a different valid configuration within the configured
  change bound. In leader-driven mode, a currently certified owner must carry
  its current leader epoch to a permitted majority of the new configuration.
  Otherwise the acceptor state and valid set do not change. The old current
  configuration becomes the previous configuration.
- `Next` selects one of those actions. `A1` uses an owner from `Owners` and
  an epoch from one through `MaxEpoch`. `A2` uses an acceptor from `Nodes`.

## Faults

Lease expiration is nondeterministic. Do not add crashes, message loss,
recovery, authentication, or clock variables.

## Fairness

`Spec` permits stuttering and does not add fairness.

## Properties

`O10` checks the exact bounded state domains. `O2` states that
two different owners cannot both be majority-certified under the current or
previous configuration. `O9` states that every current leader
has an epoch at least as large as `V3`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `LeaderDriven`, `MaxEpoch`, `MinQuorum`, `NONE`, `Nodes`, `Owners`, `ReconfigDelta`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: `A1(o, e)`, `A2(n)`, `A3`
- Operators: `Init`, `Next`, `O1(n, o, e)`, `O10`, `O2`, `O3(o)`, `O4(o, c)`, `O5`, `O6(o)`, `O7(o)`, `O8(c)`, `O9`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.
