# Natural-language formalization task

## Model

For positive `N`, use nodes 1 through `N`. Initialization nondeterministically
chooses any connected loop-free undirected graph on these nodes. Run the
pruning two-phase election on that hidden topology.

## State

- `V1` maps each node to a Boolean activity flag. Initially every node is
  active, so `V1` is `TRUE` for every node.
- `V5` maps each node to its phase. Each `V5` value is exactly `"down"` or
  `"up"`. Initially `V5` is `"down"` for every node.
- `V2` maps each node to its set of incoming neighbours.
- `V4` maps each node to its set of outgoing neighbours.
- Initially every edge of the chosen graph points from the smaller node
  identity to the larger node identity. Thus, for an edge between `m` and `n`
  with `m < n`, `m` is in `V2[n]` and `n` is in `V4[m]`. The observable
  orientation itself encodes the chosen graph.
- `V3` maps each node to the set of messages delivered to that node. Initially
  every node has an empty set.

`O12(n)` classifies a node from its current neighbour sets:

- `"leader"` when both `V2[n]` and `V4[n]` are empty.
- `"source"` when `V2[n]` is empty and `V4[n]` is not empty.
- `"sink"` when `V4[n]` is empty and `V2[n]` is not empty.
- `"internal"` otherwise.

## Communication

A sender adds a message to the `V3` set of each receiver. A receiver keeps a
message in its set until one of its own steps removes it.

Each message in `V3` is a record. Its `"phase"` field holds `"down"` or
`"up"`, and its `"sndr"` field holds the sending node.

- A `"down"` message has the fields `"phase"`, `"sndr"`, and `"val"`. The
  `"val"` field holds the candidate value.
- An `"up"` message has the fields `"phase"`, `"sndr"`, `"reply"`, and
  `"prune"`. The `"reply"` field holds `"yes"` or `"no"`, and the `"prune"`
  field holds the Boolean prune flag.

## Transitions

Every action of node `n` requires `V1[n]` to be `TRUE`. A node never sends a
message to itself. A step changes only the variables that its description
names. Other entries stay unchanged.

Down phase:

- `A3(n)`, the source down step, requires `O12(n) = "source"` and
  `V5[n] = "down"`. It adds a down message with sender `n` and value `n` to
  the `V3` set of every node in `V4[n]`. It sets `V5[n]` to `"up"`.
- `A2(n)`, the nonsource down step, requires `O12(n)` to be `"internal"` or
  `"sink"` and `V5[n] = "down"`. Let the down set be all down messages in
  `V3[n]`. The step requires the set of senders of the down set to equal
  `V2[n]`. It adds a down message with sender `n` and the least value in the
  down set to the `V3` set of every node in `V4[n]`. It sets `V5[n]` to
  `"up"`. It does not remove down messages from `V3[n]`.
- `A1(n)` is `A3(n)` or `A2(n)`.

Up phase. For node `n`, let the up set be all up messages in `V3[n]`. Let the
"no" senders be the senders of up messages in the up set with reply `"no"`.
Let the pruned senders be the senders of up messages in the up set with a
`TRUE` prune flag.

- `A6(n)`, the source up step, requires `O12(n) = "source"`,
  `V5[n] = "up"`, and the set of senders of the up set to equal `V4[n]`. It
  removes the up set from `V3[n]` and keeps the down messages in `V3[n]`. It
  sets `V2[n]` to the "no" senders minus the pruned senders. It removes the
  "no" senders and the pruned senders from `V4[n]`. It sets `V5[n]` to
  `"down"`. It does not change `V1`.
- `A5(n)`, the nonsource up step, requires `O12(n)` to be `"internal"` or
  `"sink"`, `V5[n] = "up"`, and the set of senders of the up set to equal
  `V4[n]`. For this step:
  - Let the received set be the down messages in `V3[n]` whose sender is in
    `V2[n]`. Let the received values be the values of these messages.
  - For each incoming neighbour `m`, let the value of `m` be the value of the
    down message from `m` in the received set.
  - The node is a lone sink when `O12(n) = "sink"` and `V2[n]` has exactly
    one member.
  - The step nondeterministically chooses one kept sender for each received
    value `v`. The kept sender of `v` is a member of `V2[n]` that sent a
    down message with value `v` in the received set. Each choice gives a
    separate successor.
  - The prune flag for incoming neighbour `m` is `TRUE` when `m` is not the
    kept sender of the value of `m`, or when the node is a lone sink.
    Otherwise the flag is `FALSE`.
  - When the "no" senders are empty, let `min` be the least received value.
    The step sends to every node `m` in `V2[n]` one up message with sender
    `n`, the prune flag for `m`, and reply `"yes"` when `m` sent a down
    message with value `min` in the received set, else reply `"no"`. It sets
    `V2[n]` to the empty set for a lone sink, else to the set that contains
    only the kept sender of `min`. It sets `V4[n]` to `V4[n]` minus the
    pruned senders, plus the kept senders of every received value other
    than `min`.
  - When the "no" senders are not empty, the step sends to every node `m` in
    `V2[n]` one up message with sender `n`, reply `"no"`, and a prune flag
    that is `TRUE` exactly when `m` is not the kept sender of the value of
    `m`. It sets `V2[n]` to the "no" senders minus the pruned senders. It
    sets `V4[n]` to `V4[n]` minus the "no" senders and minus the pruned
    senders, plus the kept senders of every received value.
  - In both cases the step removes the up set and the received set from
    `V3[n]`. Down messages in `V3[n]` from other senders stay. The step sets
    `V1[n]` to `FALSE` for a lone sink and to `TRUE` otherwise. It sets
    `V5[n]` to `"down"`.
- `A4(n)` is `A6(n)` or `A5(n)`.

`Next` is the disjunction, over all nodes `n`, of `A1(n)` and `A4(n)`. A
node with `O12(n) = "leader"` has no enabled step. The rounds continue until
the minimum node is the isolated leader and all other nodes are inactive.

## Faults

No faults; topology is chosen only in `Init`.

## Fairness

`Spec` is `Init`, every step a `Next` step or a stuttering step on all five
variables, and weak fairness of `Next` over all five variables.

## Properties

`O10` requires these domains: `V1` maps nodes to Booleans, `V5` maps nodes to
`"down"` or `"up"`, `V2` and `V4` map nodes to node sets, and `V3` maps
nodes to sets of `O4` records. It also requires, for every message `msg` in
`V3[n]`:

- When `msg` is a down message, `n` is in `V4` of its sender, and no other
  down message in `V3[n]` has the same sender.
- When `msg` is an up message, its sender is in `V4[n]`, and no other up
  message in `V3[n]` has the same sender.

Diagnostic `O6` says that two distinct nodes are both classified as
`"source"`. `O7` says, for all nodes `m` and `n`, that `m` is in `V4[n]`
exactly when one of these holds:

- `n` is in `V2[m]`.
- `n` is in `V4[m]`, and either `O13(n, "no", FALSE)` is in `V3[m]` or
  `O13(m, "no", FALSE)` is in `V3[n]`.
- `n` is in neither `V2[m]` nor `V4[m]`, and `O13(m, r, TRUE)` is in `V3[n]`
  for some reply `r` in `{"yes", "no"}`.

`O9` requires, for every node, an empty `V3` set, and requires the
minimum-identity node to have `O12` equal to `"leader"` and every other node
to have `V1` equal to `FALSE`. `O3` requires eventual `O9`. `O2` says that
`Next` is disabled exactly in an `O9` state. `O8` is `1..N`. `O1` is the set
of all two-node subsets of `O8`. `O5(S)` chooses a least member of `S`.
`O11(s, v)` is the down record with `"phase"` field `"down"`, `"sndr"` field
`s`, and `"val"` field `v`. `O13(s, r, p)` is the up record with `"phase"`
field `"up"`, `"sndr"` field `s`, `"reply"` field `r`, and `"prune"` field
`p`. `O4` is the union of
the set of all down records with sender and value in `O8` and the set of all
up records with sender in `O8`, reply in `{"yes", "no"}`, and a Boolean prune
flag.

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
