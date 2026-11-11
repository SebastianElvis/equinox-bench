# Natural-language formalization task

## Model

Model recovery of lagging consensus-journal replicas. `AN` is a finite,
nonempty set of all nodes. `F` is the maximum fault count. The total node count
is at least three times `F` plus one. `LogIndex` is a finite index domain that
contains every lower natural number for each index it contains.

## State

Expose `V1`, `V3`, and `V2`. `V1` is the current set of correct nodes.
`V3` maps every node to its current log index. `V2` is a set of published
log-index reports. Each report in `V2` is a record with exactly the fields
`"t"`, `"src"`, and `"li"`. The `"t"` field holds the tag string `"LI"`. The
`"src"` field holds the publishing node. The `"li"` field holds the log index
of that node when it publishes.

Initially every node is correct, every node is at index zero, and there are no
reports.

## Communication

Publishing adds an immutable log-index report to a set. Reports are not
consumed. A node can use reports from `F+1` distinct sources to catch up to a
higher index.

## Transitions

`A4` lets a correct node publish its current index when that exact
report is not already present.

`A2` lets a correct lagging node move to a higher index when one
quorum of exactly `F+1` nodes has published that higher index.

`A1` chooses an index and a quorum of exactly `O4-F` correct nodes
that are all at that index. If the next index exists, all nodes in that quorum
advance by one.

`A3` replaces the correct-node set with any subset that still
contains some quorum of exactly `O4-F` nodes. `Next` is the choice of these four
actions.

## Faults

The correct-node set may change nondeterministically, but it always contains at
least `O4-F` nodes. The model does not include Byzantine message contents,
equivocation, or crashes with persistent recovery state.

## Fairness

Use weak fairness for the combined publish, catch-up, and advance actions.
Changing the correct-node set is not fair. `Spec` combines `Init`, stuttering
steps over `Next`, and this fairness condition.

## Properties

`O8` checks the types of all state variables. `O7`
requires that eventually some `O4-F` quorum is at a maximum element of
`LogIndex`. The exact config uses four nodes, one fault, and indexes 0, 1, and
2. It checks both properties.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `AN`, `F`, `LogIndex`
- Variables: `V1`, `V2`, `V3`
- Actions: `A1`, `A2`, `A3`, `A4`
- Operators: `Init`, `Next`, `O1`, `O2(li)`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+. It must
support the exact four-node checker and temporal property described above.
