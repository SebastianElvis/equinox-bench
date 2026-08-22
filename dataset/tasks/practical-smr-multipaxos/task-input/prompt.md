# Natural-language formalization task

## Model

Model finite `Replicas` implementing state-machine replication for distinct
write commands `Writes` and read commands `Reads`, using ballots bounded by
`MaxBallot`, majority quorums, and numbered command slots.
For the supplied small configuration, define `ConstMaxBallot` as 2.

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

The behavior permits stuttering and applies no additional fairness.

## Properties

`TypeOK` types messages, node state, pending commands, observations, and
control state. The termination property requires all replicas to finish.
`Linearizability` requires an order of issued commands that respects
real-time request/ack order and returns reads from the latest preceding write.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxBallot`, `Reads`, `Replicas`, `Writes`
- Variables: `msgs`, `node`, `observed`, `pc`, `pending`
- Actions: none
- Operators: `AckPosOfCmd(c)`, `ConditionalPerm(set)`, `ConstMaxBallot`, `Init`, `IsLinearOrder(order)`, `LastWriteBefore(order, j)`, `Linearizability`, `Next`, `ObeysRealTime(order)`, `OrderIdxOfCmd(order, c)`, `ReqPosOfCmd(c)`, `ResultOfCmd(c)`, `SymmetricPerms`, `TypeOK`

## Deliverables

Write executable `Solution.tla` in direct TLA+, retaining separate
quorum, commit, execution, and reply steps.
