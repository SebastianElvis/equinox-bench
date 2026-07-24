# Natural-language formalization task

## Model

Model gossip among a finite set of processes. Each process knows a subset of
the finite data set. The union of initial knowledge across all processes is
all data. Communication uses one explicit directed channel for every ordered
pair of processes.

## State

Expose `knowledge` and `network`. `knowledge` maps each process to the data it
currently knows. `network` maps each sender and receiver to the data currently
in that directed channel. Initially every channel is empty, while initial
knowledge is any distribution whose union equals `Data`.

## Communication

A process can send its complete nonempty knowledge set to a different process
only when that directed channel is empty. A receiver unions the channel data
into its knowledge and empties that channel. Knowledge never shrinks.

## Transitions

- `Send(p, t)` fills the empty directed channel from `p` to `t` with `p`'s
  current nonempty knowledge.
- `Receive(p, t)` unions a nonempty channel from `p` into `t`'s knowledge and
  then empties that channel.
- `Next` chooses one send or receive over an ordered process pair.

## Faults

Do not add crashes, message loss, duplication, corruption, dynamic membership,
or channel bounds beyond the single set stored per directed pair.

## Fairness

`Spec` permits stuttering and applies weak fairness separately to every
parameterized `Send(p, t)` and `Receive(p, t)` action.

## Properties

`TypeInvariant` checks that knowledge and every directed channel contain only
members of `Data`. `Convergence` requires that eventually every process knows
all data.

## Observable Interface

Expose exactly:

- Constants: `Proc`, `Data`
- Variables: `knowledge`, `network`
- Actions: `Send(p, t)`, `Receive(p, t)`
- Operators: `vars`, `Init`, `Next`, `Spec`, `TypeInvariant`, `Convergence`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.

## Source record
This task is grounded in Paulo Duarte's pinned
[refined gossip model](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol/model-2-refined-gossip/RefinedGossip.tla),
[finite configuration](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol/model-2-refined-gossip/RefinedGossip.cfg),
and [gossip documentation](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/gossip-protocol/README.md).
