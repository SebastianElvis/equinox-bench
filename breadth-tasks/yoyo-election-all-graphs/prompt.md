# Natural-language formalization task

## Model

For positive `N`, use nodes 1 through `N` and nondeterministically choose any
connected loop-free undirected graph during initialization. Run the pruning
two-phase election on that hidden topology.

## State

Expose `active`, `phase`, oriented `incoming`/`outgoing`, and set `mailbox`.
The observable orientation itself encodes the chosen graph.

## Communication

Down messages carry sender/candidate; up messages carry yes/no and prune.
At most one message per phase/neighbor is pending.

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

Require `TypeOK`, `NeighborInv`, `Termination`, `Liveness`,
`FinishIffTerminated`, and diagnostic `MoreThanOneSource`.

## Observable Interface

Expose constant `N`; derived `Nodes`, `Edges`; variables `active`, `phase`,
`incoming`, `outgoing`, `mailbox`; every message helper and `Down*`/`Up*`
action; `Init`, `Next`, `Spec`, and all Properties operators.

## Deliverables

Write executable `Solution.tla`, retaining nondeterministic topology choice.

## Provenance

Grounded in the pinned [all-connected-graphs checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/YoYo/YoYoAllGraphs.tla).
