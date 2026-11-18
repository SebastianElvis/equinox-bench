# Natural-language formalization task

## Model

Model a finite nonempty set of nodes that track causal knowledge with vector
clocks. Each vector component is bounded by `MaxClock`. The network is an
unordered finite set of messages bounded by `MaxNet`.

Each message records its sender, receiver, and a complete vector-clock
snapshot. The sender and receiver must be different for a send.

## State

Expose `V2`, `V1`, and `V3`. `V2` maps each node to its current
vector clock. `V3` stores the vector-clock map before the last event so
monotonicity can be checked. `V1` is the network: a set of messages. Each
message in `V1` is a record with fields `"from"`, `"to"`, and `"data"`. The
`"from"` field holds the sender node. The `"to"` field holds the receiver
node. The `"data"` field holds the vector-clock snapshot of the sender after
the send. Initially every component is zero, `V3`
equals `V2`, and the network is empty.

## Communication

Sending increments the sender's own component and places the resulting vector
in the unordered network. Receiving removes one selected message. The receiver
first takes the pointwise maximum of its vector and the message vector, then
increments its own component.

## Transitions

- `A1(n)` is a local event at node `n`; it saves the previous clocks and
  increments that node's own component.
- `A3(f, t)` saves the previous clocks, increments the sender component, and
  adds the resulting snapshot to the network when the network and clock bounds
  permit it.
- `A2(m)` saves the previous clocks, merges one present message into its
  receiver, increments the receiver component, and removes the message.
- `Next` selects one of these events.

## Faults

The unordered set permits message reordering and collapses identical messages.
Do not add message loss, duplication actions, crashes, recovery, or timeouts.

## Fairness

`Spec` permits stuttering and adds no fairness.

## Properties

`O8` checks clocks and messages against their exact bounded domains.
`O6` requires every node's current vector to be componentwise at least
its saved previous vector. Also expose the source comparison, causality,
concurrency, receive-knowledge, and concurrency-state operators.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `MaxClock`, `MaxNet`, `Node`
- Variables: `V1`, `V2`, `V3`
- Actions: `A1(n)`, `A2(m)`, `A3(f, t)`
- Operators: `Init`, `Next`, `O1`, `O2(v1, v2)`, `O3(v1, v2)`, `O4(v1, v2)`, `O5`, `O6`, `O7`, `O8`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
Preserve the exact observable names and parameters. Auxiliary helpers are
allowed.
