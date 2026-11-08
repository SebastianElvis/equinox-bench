# Natural-language formalization task

## Model

Model a finite connected, undirected, loop-free graph on `Node`, represented
by Boolean adjacency `R`, with one `initiator`. Nodes asynchronously construct
a rooted spanning tree.

## State

The checker uses the three nodes `"a"`, `"b"`, and `"c"`, and every pair of
distinct nodes is adjacent. Thus `V1` through `V6` map the node strings `"a"`,
`"b"`, and `"c"` to per-node values.

`V2[n]` is a set of messages with kind `"m"` or `"c"` and a sender. Each
message is a record with the fields `"kind"` and `"sndr"`. The `"kind"` field
holds `"m"` or `"c"`, and the `"sndr"` field holds the sending node. Per
node, record `V5`, `V4`, `V1`, received count `V6`, and immutable
neighbors `V3`. Initially inboxes and children are empty, counts are zero,
parents are an out-of-domain sentinel, and nodes are at `"n0"`.

## Communication

Sending adds a record to a receiver set; receiving removes a chosen record.
Multicast sends one kind with the sender identified to every destination.

## Transitions

At control value "n0", each node advances to "n1". The initiator first
multicasts `"m"`. At control value "n1", a node consumes messages until the
neighbor count is reached. A non-initiator's first message must be `"m"`. Its
sender becomes the parent, and the node multicasts `"m"` to all other
neighbors. A `"c"` sender is added to `V1`. At control value "n2", a
non-initiator sends `"c"` to its parent and finishes. The initiator finishes
without this send. `Next` schedules a node or uses a terminal stuttering step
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
