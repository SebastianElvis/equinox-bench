# Natural-language formalization task

## Model

Model a finite connected, undirected, loop-free graph on `Node`, represented
by Boolean adjacency `R`, with one `initiator`. Nodes asynchronously construct
a rooted spanning tree.

## State

`inbox[n]` is a set of messages with kind `"m"` or `"c"` and a sender. Per
node, record `pc`, `parent`, `children`, received count `rcvd`, and immutable
neighbors `nbrs`. Initially inboxes and children are empty, counts are zero,
parents are an out-of-domain sentinel, and nodes are at `"n0"`.

## Communication

Sending adds a record to a receiver set; receiving removes a chosen record.
Multicast sends one kind with the sender identified to every destination.

## Transitions

At `n0(self)`, only the initiator multicasts `"m"`. At `n1(self)`, consume
messages until the neighbor count is reached. A non-initiator's first message
must be `"m"`; its sender becomes parent and it multicasts `"m"` to all other
neighbors. A `"c"` sender is added to `children`. At `n2(self)`, a
non-initiator sends `"c"` to its parent and finishes; the initiator finishes.
`Next` schedules a node or stutters through `Terminating` after completion.

## Faults

There are no faults, loss, duplication, or forged senders.

## Fairness

`Spec` allows stuttering but imposes no additional fairness.

## Properties

`TypeOK` types state and neighbor messages. `InitiatorNoParent`,
`ParentIsNeighbor`, and `ParentChild` give local consistency.
`AncestorProperties` gives completed-tree reachability and acyclicity.
`Termination` says every control location eventually becomes `"Done"`.

## Observable Interface

Expose constants `Node`, `initiator`, `R`; variables `inbox`, `pc`, `parent`,
`children`, `rcvd`, `nbrs`; and `neighbors(n)`, `send(net,p,q,knd)`,
`receive(net,p,msg)`, `multicast(net,p,dest,knd)`, `Init`, `n0(self)`,
`n1(self)`, `n2(self)`, `node(self)`, `Terminating`, `Next`, `Spec`,
`Termination`, `TypeOK`, `InitiatorNoParent`, `ParentIsNeighbor`,
`ParentChild`, `AncestorProperties`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal.

## Source record
Grounded in the pinned [Echo module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/echo/Echo.tla)
and [checker](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/echo/MCEcho.tla).
