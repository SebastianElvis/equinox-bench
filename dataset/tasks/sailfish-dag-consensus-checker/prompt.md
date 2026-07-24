# Natural-language formalization task

## Model

Model nodes `N`, Byzantine subset `F`, finite rounds `R`, quorum predicate
`IsQuorum`, blocking predicate `IsBlocking`, round leader `Leader(r)`, and
stabilization round `GST`. Each block vertex is a node/round pair; `Genesis`
is the empty vertex.

## State

`vs` and `es` are the current block-DAG vertices and directed edges. Per node,
`round` records progress and `log` is the deterministic linearization derived
from committed leader vertices. Initially only genesis exists, edges are
empty, rounds are zero, and logs are empty.

## Communication

Communication is abstracted into DAG visibility: a correct node creates its
round vertex only with the required quorum of prior-round parents. Byzantine
nodes may add protocol-permitted vertices/edges nondeterministically.

## Transitions

`correctNode(self)` advances a correct node through rounds, adds its block and
quorum-parent edges, observes leader support/blocking evidence, and extends
its log by the deterministic ancestry linearization when a leader becomes
committable. `byzantineNode(self)` may add a Byzantine block for a selected
round with admissible parents. `Next` schedules either. The checker adds
`Terminate` stuttering after all correct nodes reach the maximum round.

## Faults

Nodes in `F` are Byzantine. Before `GST`, leaders and message visibility need
not enable progress; after `GST`, a correct scheduled leader must eventually
be incorporated as specified.

## Fairness

`Spec` permits stuttering without extra fairness. `TerminatingSpec` explicitly
allows a terminal stutter action for exhaustive checking.

## Properties

`TypeOK` constrains DAG, rounds, and logs. `Agreement` requires every pair of
correct logs to be prefix-compatible. `Liveness` requires progress for
post-GST rounds led by correct nodes.

## Observable Interface

Expose constants `N`, `F`, `R`, `IsQuorum(_)`, `IsBlocking(_)`, `Leader(_)`,
`GST`; variables `vs`, `es`, `round`, `log`; and `dag`, `Genesis`,
`LeaderVertex(r)`, `NoLeaderVoteQuorum(r,vertices,add)`, `Init`,
`correctNode(self)`, `byzantineNode(self)`, `Next`, `Spec`, `TypeOK`,
`Agreement`, `Liveness`, plus checker `StateConstraint`, `Done`, `Terminate`,
`TerminatingSpec`.

## Deliverables

Write executable `Solution.tla`, preserving Byzantine DAG construction and
deterministic linearization.

## Source record
Grounded in the pinned [Sailfish DAG model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dag-consensus/Sailfish.tla),
[block-DAG rules](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dag-consensus/BlockDag.tla),
and [finite checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/dag-consensus/TLCSailfish2.tla).
