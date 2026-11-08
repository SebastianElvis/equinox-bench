# Natural-language formalization task

## Model

For positive `N`, use nodes 1 through `N` and nondeterministically choose any
connected loop-free undirected graph during initialization. Run the pruning
two-phase election on that hidden topology.

## State

Expose `V1`, `V5`, oriented `V2`/`V4`, and set `V3`.
Each `V5` value is exactly `"down"` or `"up"`. The derived `O12(n)` value
is exactly one of `"leader"`, `"source"`, `"sink"`, and `"internal"`. The
observable orientation itself encodes the chosen graph.

## Communication

Down messages have phase string `"down"` and carry sender/candidate; up
messages have phase string `"up"` and carry reply string `"yes"` or `"no"`
plus a Boolean prune flag. At most one message per phase/neighbor is pending.

Each message in `V3` is a record. Its `"phase"` field holds `"down"` or
`"up"`, and its `"sndr"` field holds the sending node.

- A `"down"` message has the fields `"phase"`, `"sndr"`, and `"val"`. The
  `"val"` field holds the candidate value.
- An `"up"` message has the fields `"phase"`, `"sndr"`, `"reply"`, and
  `"prune"`. The `"reply"` field holds `"yes"` or `"no"`, and the `"prune"`
  field holds the prune flag.

## Transitions

Propagate minimum identities down. During up, preserve one path per distinct
value, prune duplicates and one-input sinks, and reverse negative unpruned
edges. Sources apply replies and begin new rounds until the minimum node is
the isolated leader and all others inactive. `A3`, `A2`, and `A1` are the
source, nonsource, and combined down actions. `A6`, `A5`, and `A4` are the
source, nonsource, and combined up actions.

## Faults

No faults; topology is chosen only in `Init`.

## Fairness

Weak fairness applies to `Next`.

## Properties

`O10` gives the state domains and requires each pending down or up message
to correspond to the source orientation, with at most one message of that
phase from a given neighbor. Diagnostic `O6` says that two
distinct nodes are both classified as sources. `O7` says that an
outgoing relation is matched by the reverse incoming relation, except while a
negative unpruned reply witnesses edge reversal or a pruned reply witnesses
edge removal. `O9` requires the minimum-identity node to be the
isolated leader, every other node to be inactive, and every mailbox to be
empty. `O3` requires eventual `O9`.
`O2` says that `Next` is disabled exactly in a termination
state. `O8` is `1..N`. `O1` is the set of all two-node subsets of `O8`.
`O5(S)` chooses a least member of `S`. `O11(s, v)` constructs a down record.
`O13(s, r, p)` constructs an up record. `O4` is the union of the two message
record sets.

## Observable Interface

Expose exactly:

- Constant: `N`
- Variables: `V1`, `V5`, `V2`, `V4`, `V3`
- Actions: `A3(n)`, `A2(n)`, `A1(n)`, `A6(n)`,
  `A5(n)`, `A4(n)`
- Message and classification helpers: `O12(n)`, `O4`, `O11(s, v)`,
  `O13(s, r, p)`
- Other operators: `O8`, `O1`, `O5(S)`, `Init`, `Next`, `Spec`,
  `O10`, `O6`, `O7`, `O9`, `O3`,
  `O2`

Names, capitalization, and parameter order are exact.

## Deliverables

Write an executable module named `Solution` in direct TLA+.
