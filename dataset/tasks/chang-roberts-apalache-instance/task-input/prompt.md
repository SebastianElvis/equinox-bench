# Natural-language formalization task

## Model

Model a nonempty unidirectional ring of `N` positions with distinct natural
identities. Any subset may initiate election; the smallest initiating identity
must win.

## State

The nodes are the integers 1 through `N`. `Id[n]` is the identity of node
`n`. `V2` maps each node to a set inbox of identities. `V3` maps each node to
control label "n0", "n1", or "Done". `V1` maps each node to `TRUE` or
`FALSE`. The value `TRUE` means that the node is an initiator. `V4` maps
each node to "cand", "lost", or "won". Initially, every inbox is empty and
every control label is "n0". `Init` allows every function from the nodes to
`TRUE` and `FALSE` as the initial `V1`. Initially, each initiator has `V4`
entry "cand", and each other node has `V4` entry "lost". `V1` never changes.

## Communication

Identity messages move to the successor and inboxes are sets.

## Transitions

`A2(self)` is enabled for every node whose `V3` entry is "n0". If the node
is an initiator, `A2` adds the node's identity to the successor's `V2`
entry. If the node is not an initiator, `A2` leaves `V2` unchanged. `A2`
sets the node's `V3` entry to "n1".

`A3(self)` is enabled only when the node's `V3` entry is "n1" and its `V2`
entry is nonempty. `A3` chooses one identity in the node's `V2` entry and
removes it from that entry. A node with `V4` entry "lost" forwards the
identity: it adds the identity to the successor's `V2` entry. Any other
node, including a node with `V4` entry "won", compares the identity with its
own identity. If the received identity is smaller, the node sets its `V4`
entry to "lost" and forwards the identity. If the received identity is not
smaller, the node discards it and does not forward it. If the received
identity is equal to its own identity, the node also sets its `V4` entry to
"won". `A3` keeps the node's `V3` entry at "n1".

`A4(self)` is `A2(self)` or `A3(self)`. `A1` is enabled only when every
control label is "Done", and it leaves all state unchanged. No action ever
sets a `V3` entry to "Done". A node stays at "n1" after `A2`, so `A1` is
never enabled. `Next` chooses `A4` for one node or chooses `A1`.

## Faults

No faults; identities are unique.

## Fairness

`Spec` is `Init`, then `Next` steps or stuttering steps on all variables.
`Spec` requires weak fairness of `A4(self)` for each node.

## Properties

`O8` says that `V3` maps the nodes to "n0", "n1", or "Done", `V2` maps the
nodes to sets of node identities, `V1` maps the nodes to `TRUE` or `FALSE`,
and `V4` maps the nodes to "cand", "lost", or "won". `O1` says that a winner
is an initiator, all other nodes have lost, and every other initiator has a
larger identity. `O3` says that the presence of a candidate leads to a
winner. `O7` says that eventually every control label is "Done".

`O2` is `<<3, 1, 2>>`, and `O4` is `3`. `O5` is `1..N`, and `O6` is the
same node set. `O9(n)` returns node `n`'s ring successor: 1 for node `N`,
and `n + 1` for every other node.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Id`, `N`
- Variables: `V1`, `V2`, `V3`, `V4`
- Actions: `A1`, `A2(self)`, `A3(self)`, `A4(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8`, `O9(n)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
