# Natural-language formalization task

## Model

Model a finite nonempty set of nodes that track causal knowledge with vector
clocks. Each vector component is bounded by `MaxClock`. The network is an
unordered finite set of messages bounded by `MaxNet`.

Each message records its sender, receiver, and a complete vector-clock
snapshot. The sender and receiver must be different for a send.

## State

Expose `vc`, `network`, and `vc_prev`. `vc` maps each node to its current
vector clock. `vc_prev` stores the vector-clock map before the last event so
monotonicity can be checked. Initially every component is zero, `vc_prev`
equals `vc`, and the network is empty.

## Communication

Sending increments the sender's own component and places the resulting vector
in the unordered network. Receiving removes one selected message. The receiver
first takes the pointwise maximum of its vector and the message vector, then
increments its own component.

## Transitions

- `Put(n)` is a local event at node `n`; it saves the previous clocks and
  increments that node's own component.
- `Send(f, t)` saves the previous clocks, increments the sender component, and
  adds the resulting snapshot to the network when the network and clock bounds
  permit it.
- `Receive(m)` saves the previous clocks, merges one present message into its
  receiver, increments the receiver component, and removes the message.
- `Next` selects one of these events.

## Faults

The unordered set permits message reordering and collapses identical messages.
Do not add message loss, duplication actions, crashes, recovery, or timeouts.

## Fairness

`Spec` permits stuttering and adds no fairness.

## Properties

`TypeInvariant` checks clocks and messages against their exact bounded domains.
`Monotonic` requires every node's current vector to be componentwise at least
its saved previous vector. Also expose the source comparison, causality,
concurrency, receive-knowledge, and concurrency-state operators.

## Observable Interface

Expose exactly:

- Constants: `Node`, `MaxNet`, `MaxClock`
- Variables: `vc`, `network`, `vc_prev`
- Actions: `Put(n)`, `Send(f, t)`, `Receive(m)`
- Operators: `vars`, `Messages`, `Init`, `Next`, `Spec`, `TypeInvariant`,
  `Leq(v1, v2)`, `HappensBefore(v1, v2)`, `Concurrent(v1, v2)`,
  `ReceivePreservesKnowledge`, `Monotonic`, `ConcurrencyState`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.

## Source record
This task is grounded in Paulo Duarte's pinned
[vector-clock model](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks/VectorClocks.tla),
[finite configuration](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks/VectorClocks.cfg),
and [model documentation](https://github.com/pduarte21/tla-plus-by-example/blob/e95ed0ca7925fd307a3b7dc3475519e5190d0ec6/models/03-distributed-systems/vector-clocks/README.md).
