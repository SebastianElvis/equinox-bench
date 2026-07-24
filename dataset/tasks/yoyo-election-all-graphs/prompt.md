# Natural-language formalization task

## Model

For positive `N`, use nodes 1 through `N` and nondeterministically choose any
connected loop-free undirected graph during initialization. Run the pruning
two-phase election on that hidden topology.

## State

Expose `active`, `phase`, oriented `incoming`/`outgoing`, and set `mailbox`.
Each `phase` value is exactly `"down"` or `"up"`. The derived `kind(n)` value
is exactly one of `"leader"`, `"source"`, `"sink"`, and `"internal"`. The
observable orientation itself encodes the chosen graph.

## Communication

Down messages have phase string `"down"` and carry sender/candidate; up
messages have phase string `"up"` and carry reply string `"yes"` or `"no"`
plus a Boolean prune flag. At most one message per phase/neighbor is pending.

## Transitions

Propagate minimum identities down. During up, preserve one path per distinct
value, prune duplicates and one-input sinks, and reverse negative unpruned
edges. Sources apply replies and begin new rounds until the minimum node is
the isolated leader and all others inactive.

## Faults

No faults; topology is chosen only in `Init`.

## Fairness

Weak fairness applies to `Next`.

## Properties

`TypeOK` gives the state domains and requires each pending down or up message
to correspond to the source orientation, with at most one message of that
phase from a given neighbor. Diagnostic `MoreThanOneSource` says that two
distinct nodes are both classified as sources. `NeighborInv` says that an
outgoing relation is matched by the reverse incoming relation, except while a
negative unpruned reply witnesses edge reversal or a pruned reply witnesses
edge removal. `Termination` requires the minimum-identity node to be the
isolated leader, every other node to be inactive, and every mailbox to be
empty. `Liveness` requires eventual `Termination`.
`FinishIffTerminated` says that `Next` is disabled exactly in a termination
state.

## Observable Interface

Expose exactly:

- Constant: `N`
- Variables: `active`, `phase`, `incoming`, `outgoing`, `mailbox`
- Actions: `DownSource(n)`, `DownOther(n)`, `Down(n)`, `UpSource(n)`,
  `UpOther(n)`, `Up(n)`
- Message and classification helpers: `kind(n)`, `Messages`, `downMsg(s, v)`,
  `upMsg(s, r, p)`
- Other operators: `Nodes`, `Edges`, `Min(S)`, `Init`, `Next`, `Spec`,
  `TypeOK`, `MoreThanOneSource`, `NeighborInv`, `Termination`, `Liveness`,
  `FinishIffTerminated`

Names, capitalization, and parameter order are exact.

## Deliverables

Write executable `Solution.tla`, retaining nondeterministic topology choice.

## Source record
Grounded in the pinned [all-connected-graphs checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/YoYo/YoYoAllGraphs.tla).
