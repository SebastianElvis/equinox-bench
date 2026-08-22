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
`SYN,ACK`, `ACK`, `RST`, `FIN`, and `ACKofFIN`.

The general `Init` has no control blocks, both endpoints closed, and empty
queues. The wrapper's `O1` instead gives both peers control blocks, places
one peer in `SYN-SENT` and the other in `LISTEN`, and puts the active peer's
initial `SYN` in the listener's inbound queue.

## Communication

Sending appends a message to the remote peer's FIFO queue. Receiving requires
the expected message or message pair at the head of the local queue and
removes that prefix. Messages are not independently lost, reordered, or
duplicated. The finite configuration adds `O2`, disallowing
identical adjacent messages in either inbound queue.

## Transitions

User-command actions provide passive open, active open, send while listening,
and close from `SYN-SENT`, `SYN-RECEIVED`, `LISTEN`, `ESTABLISHED`, or
`CLOSE-WAIT`. Opening creates a control block and enters the corresponding
listen or synchronization state. Active open and send emit `SYN`. Closing a
listening or synchronization-sent endpoint can return it to closed; other
close paths emit `FIN` and enter the appropriate waiting state.

System actions implement the endpoint state machine:

- In `SYN-SENT`, receipt of `SYN` emits `SYN,ACK` and enters `SYN-RECEIVED`;
  receipt of `SYN,ACK` emits `ACK` and establishes the connection.
- In `LISTEN`, receipt of `SYN` emits `SYN,ACK` and enters `SYN-RECEIVED`.
  In `SYN-RECEIVED`, receipt of `ACK` establishes the connection, while
  receipt of `RST` returns to listening.
- In `ESTABLISHED`, receipt of `FIN` emits its acknowledgement and enters
  `CLOSE-WAIT`.
- `FIN-WAIT-1` moves to `CLOSING` on a peer `FIN`, or to `FIN-WAIT-2` when
  the local `FIN` is acknowledged. `FIN-WAIT-2` moves to `TIME-WAIT` on
  `FIN`; `CLOSING` also moves there when its `FIN` is acknowledged.
- `LAST-ACK` closes after its `FIN` acknowledgement. `TIME-WAIT` eventually
  deletes the control block and closes. The RFC note-two action also permits
  `FIN-WAIT-1` to consume consecutive `FIN` and `ACKofFIN` messages, emit the
  peer acknowledgement, and move directly to `TIME-WAIT`.

One aggregate action groups user commands. A second aggregate action groups
ordinary protocol reactions. A third aggregate action groups the note-three
reset behavior. `Next` is their disjunction.

The finite wrapper's `O3` action constraint forbids further
active opens, passive opens, or sends; the one active open is represented by
`O1`.

## Faults

There are no Byzantine or crash failures. Reset behavior is explicit: an
endpoint with a control block may send `RST` and enter `TIME-WAIT`, while an
endpoint receiving `RST` consumes it and nondeterministically moves to
`LISTEN` or `CLOSED`. The model intentionally abstracts from TCP sequence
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
