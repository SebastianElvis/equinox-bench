# Natural-language formalization task

## Model

Model the connection lifecycle of TCP for exactly two peers, abstracting away
sequence numbers and payload data while retaining the endpoint state machine
for opening, establishment, reset, and orderly close. Each transition names a
local endpoint and the distinct remote endpoint.

The finite model-checking wrapper declares constants `A` and `B`, defines the
two-peer set from them, and initializes one nondeterministically selected peer
as the active opener while the other listens. `O5` is `{A, B}` and replaces
`Peers` in the finite configuration. `O4` is the set of all permutations of
`O5`.

## State

Track three variables. `V3` maps every peer to whether its transmission
control block exists. `V1` maps every peer to one of `LISTEN`, `CLOSED`,
`SYN-SENT`, `SYN-RECEIVED`, `ESTABLISHED`, `FIN-WAIT-1`, `FIN-WAIT-2`,
`CLOSING`, `CLOSE-WAIT`, `LAST-ACK`, or `TIME-WAIT`. `V2` maps each peer
to its FIFO sequence of pending inbound messages. Message kinds are `SYN`,
`SYN,ACK`, `ACK`, `RST`, `FIN`, and `ACKofFIN`. Encode each state and each
message kind as a string, for example `"SYN-SENT"` and `"SYN,ACK"`. `V3` holds
Boolean values.

The general `Init` maps every peer to `FALSE` in `V3` and to `"CLOSED"` in
`V1`, and gives every peer an empty queue. The wrapper's `O1` instead gives both peers control blocks, places
one peer in `SYN-SENT` and the other in `LISTEN`, and puts the active peer's
initial `SYN` in the listener's inbound queue.

## Communication

Sending appends a message to the remote peer's FIFO queue. Receiving requires
the expected message or message pair at the head of the local queue and
removes that prefix. Messages are not independently lost, reordered, or
duplicated. The finite configuration adds `O2`, disallowing
identical adjacent messages in either inbound queue.

## Transitions

Every transition has a local peer and a distinct remote peer. A transition
changes only the variables that its description names. In particular, `V3`
becomes `FALSE` only through a close from `LISTEN` or `SYN-SENT` and through
the `TIME-WAIT` deletion. Every other transition leaves `V3` unchanged. This
rule also applies to the `LAST-ACK` close and to both reset transitions.

User-command actions:

- Passive open: a `CLOSED` endpoint sets its `V3` entry to `TRUE` and enters
  `LISTEN`. It sends nothing.
- Active open: a `CLOSED` endpoint sets its `V3` entry to `TRUE`, sends `SYN`,
  and enters `SYN-SENT`.
- Send: a `LISTEN` endpoint sends `SYN` and enters `SYN-SENT`.
- Close from `SYN-SENT` or from `LISTEN`: the endpoint sets its `V3` entry to
  `FALSE` and enters `CLOSED`. It sends nothing.
- Close from `SYN-RECEIVED` or from `ESTABLISHED`: the endpoint sends `FIN`
  and enters `FIN-WAIT-1`.
- Close from `CLOSE-WAIT`: the endpoint sends `FIN` and enters `LAST-ACK`.

System actions implement the endpoint state machine:

- In `SYN-SENT`, receipt of `SYN` emits `SYN,ACK` and enters `SYN-RECEIVED`;
  receipt of `SYN,ACK` emits `ACK` and establishes the connection.
- In `LISTEN`, receipt of `SYN` emits `SYN,ACK` and enters `SYN-RECEIVED`.
  In `SYN-RECEIVED`, receipt of `ACK` establishes the connection, while
  receipt of `RST` returns to listening.
- In `ESTABLISHED`, receipt of `FIN` emits `ACKofFIN` and enters
  `CLOSE-WAIT`.
- In `FIN-WAIT-1`, receipt of `FIN` emits `ACKofFIN` and enters `CLOSING`.
  Receipt of `ACKofFIN` emits nothing and enters `FIN-WAIT-2`.
- In `FIN-WAIT-2`, receipt of `FIN` emits `ACKofFIN` and enters `TIME-WAIT`.
- In `CLOSING`, receipt of `ACKofFIN` emits nothing and enters `TIME-WAIT`.
- In `LAST-ACK`, receipt of `ACKofFIN` emits nothing and enters `CLOSED`.
  The `V3` entry stays unchanged.
- In `TIME-WAIT`, an endpoint whose `V3` entry is `TRUE` sets that entry to
  `FALSE` and enters `CLOSED`. This step needs no message, and it sends
  nothing.
- The RFC note-two action also permits a `FIN-WAIT-1` endpoint whose queue
  starts with `FIN` followed by `ACKofFIN` to remove both messages, emit
  `ACKofFIN`, and enter `TIME-WAIT`.

Each "emits" above appends the message to the remote peer's queue.

One aggregate action groups user commands. A second aggregate action groups
ordinary protocol reactions. A third aggregate action groups the note-three
reset behavior. `Next` is their disjunction.

The finite wrapper's `O3` action constraint forbids further
active opens, passive opens, or sends; the one active open is represented by
`O1`.

## Faults

There are no Byzantine or crash failures. Reset behavior is explicit. In any
state, an endpoint whose `V3` entry is `TRUE` may send `RST` and enter
`TIME-WAIT`. In any state, an endpoint whose queue starts with `RST` may
remove it and nondeterministically enter `LISTEN` or `CLOSED`. Both reset
transitions leave `V3` unchanged. The model intentionally abstracts from TCP sequence
numbers and the concrete two-MSL timer.

## Fairness

The behavior starts in `Init` and allows stuttering over the full state tuple.
It requires weak fairness of the aggregate protocol-reaction action. It also
requires weak fairness of the aggregate close command from `SYN-SENT`. This
condition prevents an endpoint from remaining there forever solely because no
user close occurs.

## Properties

The type invariant constrains the three state variables to the domains
described above. The safety invariant states that two peers agree on whether
they are established when the relevant peer queues are empty. The liveness
property requires every peer that reaches `SYN-SENT` eventually to reach
`ESTABLISHED`, `LISTEN`, or `CLOSED`.

The committed configuration checks the type invariant, the safety invariant,
and the liveness property from `O1`, under `O2` and `O3`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `A`, `B`, `Peers`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
