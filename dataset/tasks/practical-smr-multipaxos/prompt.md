# Natural-language formalization task

## Model

Model finite `Replicas` implementing state-machine replication for distinct
write commands `Writes` and read commands `Reads`, using ballots bounded by
`MaxBallot`, majority quorums, and numbered command slots.

## State

`msgs` is a set of prepare, prepare-reply, accept, accept-reply, and commit
notice records. `node` stores each replica's leader/ballot state and per-slot
instance status, command, and accepted vote. `pending` is the finite client
command order, `observed` is a sequence of request/acknowledgment events, and
`pc` is each replica's control location.

## Communication

Protocol messages are persistent set records. Client issue and reply are
separate observable events. Prepare and accept acknowledgments from distinct
replicas form majorities.

## Transitions

A replica starts a ballot, sends prepare, and gathers complete prior-vote
summaries. For each slot it adopts the highest-ballot reported command or a
previously unseen pending command. It sends accepts, gathers a majority,
marks consecutive slots committed, and broadcasts a commit notice. Replicas
learn committed prefixes, execute writes/reads in slot order, and append
client acknowledgments to `observed`. Commands are issued separately from
execution, and replicas finish only when all commands are acknowledged.

## Faults

There are no Byzantine replicas or message corruption. Asynchrony is modeled
by arbitrary action scheduling.

## Fairness

`Spec` permits stuttering and applies no additional fairness.

## Properties

`TypeOK` types messages, node state, pending commands, observations, and
control state. `Termination` requires all replicas to finish.
`Linearizability` requires an order of issued commands that respects
real-time request/ack order and returns reads from the latest preceding write.

## Observable Interface

Expose exactly:

- Constants: `Replicas`, `Writes`, `Reads`, `MaxBallot`
- Variables: `msgs`, `node`, `pending`, `observed`, `pc`
- Actions: `rloop(self)`, `Replica(self)`
- Operators: `InitPending`, `Init`, `Terminating`, `Next`, `Spec`,
  `Termination`, `TypeOK`, `ReqPosOfCmd(c)`, `AckPosOfCmd(c)`,
  `ResultOfCmd(c)`, `IsLinearOrder(order)`, `ObeysRealTime(order)`,
  `Linearizability`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal, retaining separate
quorum, commit, execution, and reply steps.

## Source record
Grounded in the pinned [MultiPaxos SMR model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos-SMR/MultiPaxos.tla),
[checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos-SMR/MultiPaxos_MC.tla),
and [README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/MultiPaxos-SMR/README.md).
