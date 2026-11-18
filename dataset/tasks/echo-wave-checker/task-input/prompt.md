# Natural-language formalization task

## Model

Model a finite connected, undirected, loop-free graph on `Node`, represented
by Boolean adjacency `R`, with one `initiator`. Nodes asynchronously construct
a rooted spanning tree.
`R` maps each two-element tuple over `Node` to one Boolean.

## State

The checker uses the three nodes `"a"`, `"b"`, and `"c"`, and every pair of
distinct nodes is adjacent. Thus `V1` through `V6` map the node strings `"a"`,
`"b"`, and `"c"` to per-node values.

`V2[n]` is a set of messages with kind `"m"` or `"c"` and a sender. Each
message is a record with the fields `"kind"` and `"sndr"`. The `"kind"` field
holds `"m"` or `"c"`, and the `"sndr"` field holds the sending node. `V5`
maps each node to its control value. `V4` maps each node to its parent.
`V1` maps each node to its set of children. `V6` maps each node to its
received count. `V3` maps each node to its immutable set of neighbors.
Initially inboxes and children are empty, counts are zero, and nodes are at
`"n0"`. Initially every parent is the parent sentinel. The supplied configuration
assigns a model value outside `Node` to one name for this sentinel. Define
that name as one nullary operator, and use it as the sentinel.

## Communication

Sending adds a record to a receiver set; receiving removes a chosen record.
Multicast sends one kind with the sender identified to every destination.

## Transitions

At control value "n0", each node advances to "n1". The initiator first
multicasts `"m"` to its neighbors in the same step. At control value "n1", a
node consumes messages until the neighbor count is reached. Each receive
step removes one message, increments `V6`, and keeps `V5` at "n1". A
non-initiator's first message must be `"m"`. Its sender becomes the parent,
and the node multicasts `"m"` to all other neighbors. A `"c"` sender is added
to `V1`. When `V6` of a node at "n1" equals its neighbor count, the node takes
a separate step. That step only sets `V5` to "n2". At control value "n2", a
non-initiator sends `"c"` to its parent and sets `V5` to `"Done"`. The
initiator sets `V5` to `"Done"` without this send. `Next` schedules a node or uses a terminal stuttering step
after completion.

## Faults

There are no faults, loss, duplication, or forged senders.

## Fairness

The behavior allows stuttering but imposes no additional fairness.

## Properties

The type invariant checks the state and neighbor messages. The local
consistency properties require the initiator to have no parent, each parent to
be a neighbor, and parent-child records to agree. The completed-tree property
requires reachability and acyclicity. The termination property says that every
control location eventually becomes `"Done"`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Node`, `R`, `initiator`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
