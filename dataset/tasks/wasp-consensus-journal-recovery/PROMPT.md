# Natural-language formalization task

## Model

Model recovery of lagging consensus-journal replicas. `AN` is a finite,
nonempty set of all nodes. `F` is the maximum fault count. The total node count
is at least three times `F` plus one. `LogIndex` is a finite index domain that
contains every lower natural number for each index it contains.

## State

Expose `CN`, `nodes`, and `msgs`. `CN` is the current set of correct nodes.
`nodes` maps every node to its current log index. `msgs` is a set of published
log-index reports. Each report has tag `LI`, a source node, and a log index.

Initially every node is correct, every node is at index zero, and there are no
reports.

## Communication

Publishing adds an immutable log-index report to a set. Reports are not
consumed. A node can use reports from `F+1` distinct sources to catch up to a
higher index.

## Transitions

`PublishLogIndex` lets a correct node publish its current index when that exact
report is not already present.

`CatchUpLogIndex` lets a correct lagging node move to a higher index when one
quorum of exactly `F+1` nodes has published that higher index.

`AdvanceLogIndex` chooses an index and a quorum of exactly `N-F` correct nodes
that are all at that index. If the next index exists, all nodes in that quorum
advance by one.

`FailureChanged` replaces the correct-node set with any subset that still
contains some quorum of exactly `N-F` nodes. `Next` is the choice of these four
actions.

## Faults

The correct-node set may change nondeterministically, but it always contains at
least `N-F` nodes. The model does not include Byzantine message contents,
equivocation, or crashes with persistent recovery state.

## Fairness

Use weak fairness for the combined publish, catch-up, and advance actions.
Changing the correct-node set is not fair. `Spec` combines `Init`, stuttering
steps over `Next`, and this fairness condition.

## Properties

`TypeOK` checks the types of all state variables. `SomeNodesReachMaxLogIndex`
requires that eventually some `N-F` quorum is at a maximum element of
`LogIndex`. The exact config uses four nodes, one fault, and indexes 0, 1, and
2. It checks both properties.

## Observable Interface

Expose exactly these source names:

- Constants: `AN`, `F`, `LogIndex`
- Quorum and type operators: `N`, `Q1F`, `QNF`, `Msg`, `TypeOK`
- Variables: `CN`, `nodes`, `msgs`
- State and actions: `Init`, `PublishLogIndex`, `CatchUpLogIndex`,
  `AdvanceLogIndex`, `FailureChanged`, `Next`
- Temporal operators: `Fairness`, `Spec`, `IsMaxLogIndex`,
  `SomeNodesReachMaxLogIndex`

Do not rename or omit a listed variable, action, or operator. You may add
helpers and auxiliary variables.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. It must
support the exact four-node checker and temporal property described above.

## Source record
This prompt paraphrases the pinned [model](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal.tla)
and [config](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal_N4F1.cfg).
