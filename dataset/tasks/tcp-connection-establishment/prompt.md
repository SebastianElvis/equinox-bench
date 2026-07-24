# Natural-language formalization task

## Model

Model the connection lifecycle of TCP for exactly two peers, abstracting away
sequence numbers and payload data while retaining the endpoint state machine
for opening, establishment, reset, and orderly close. Each transition names a
local endpoint and the distinct remote endpoint.

The finite model-checking wrapper declares constants `A` and `B`, defines the
two-peer set from them, and initializes one nondeterministically selected peer
as the active opener while the other listens.

## State

Track three variables. `tcb` maps every peer to whether its transmission
control block exists. `connstate` maps every peer to one of `LISTEN`, `CLOSED`,
`SYN-SENT`, `SYN-RECEIVED`, `ESTABLISHED`, `FIN-WAIT-1`, `FIN-WAIT-2`,
`CLOSING`, `CLOSE-WAIT`, `LAST-ACK`, or `TIME-WAIT`. `network` maps each peer
to its FIFO sequence of pending inbound messages. Message kinds are `SYN`,
`SYN,ACK`, `ACK`, `RST`, `FIN`, and `ACKofFIN`.

The general `Init` has no control blocks, both endpoints closed, and empty
queues. The wrapper's `MCInit` instead gives both peers control blocks, places
one peer in `SYN-SENT` and the other in `LISTEN`, and puts the active peer's
initial `SYN` in the listener's inbound queue.

## Communication

Sending appends a message to the remote peer's FIFO queue. Receiving requires
the expected message or message pair at the head of the local queue and
removes that prefix. Messages are not independently lost, reordered, or
duplicated. The finite configuration adds `NoRetransmission`, disallowing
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

`User` groups user commands, `System` groups ordinary protocol reactions,
and `Reset` groups the RFC note-three reset behavior. `Next` is their
disjunction.

The finite wrapper's `SingleActiveOpen` action constraint forbids further
active opens, passive opens, or sends; the one active open is represented by
`MCInit`.

## Faults

There are no Byzantine or crash failures. Reset behavior is explicit: an
endpoint with a control block may send `RST` and enter `TIME-WAIT`, while an
endpoint receiving `RST` consumes it and nondeterministically moves to
`LISTEN` or `CLOSED`. The model intentionally abstracts from TCP sequence
numbers and the concrete two-MSL timer.

## Fairness

`Spec` starts in `Init`, allows stuttering over the full state tuple, and
requires weak fairness of the aggregate `System` action. It also requires weak
fairness of the aggregate close command from `SYN-SENT`, preventing an
endpoint from remaining there forever solely because no user close occurs.

## Properties

`TypeOK` constrains the three state variables to the domains described above.
`Inv` states that when the relevant peer queues are empty, two peers agree on
whether they are established. `Prop` requires every peer that reaches
`SYN-SENT` eventually to reach `ESTABLISHED`, `LISTEN`, or `CLOSED`.

The committed configuration checks `TypeOK`, `Inv`, and `Prop` from `MCInit`,
under `NoRetransmission` and `SingleActiveOpen`.

## Observable Interface

Expose the following names and signatures exactly:

- Constants: `A`, `B`, `Peers`
- Variables: `tcb`, `connstate`, `network`
- Required actions and signatures: `PASSIVE_OPEN(local, remote)`,
  `ACTIVE_OPEN(local, remote)`, `CLOSE_SYN_SENT(local, remote)`,
  `CLOSE_SYN_RECEIVED(local, remote)`, `SEND(local, remote)`,
  `CLOSE_LISTEN(local, remote)`, `CLOSE_ESTABLISHED(local, remote)`,
  `CLOSE_CLOSE_WAIT(local, remote)`, `SynSent(local, remote)`,
  `SynReceived(local, remote)`, `Listen(local, remote)`,
  `Established(local, remote)`, `FinWait1(local, remote)`,
  `FinWait2(local, remote)`, `Closing(local, remote)`,
  `LastAck(local, remote)`, `TimeWait(local, remote)`,
  `Note2(local, remote)`, `Note3(local, remote)`
- Required operators: `peers`, `Symmetry`, `MCInit`, `NoRetransmission`,
  `SingleActiveOpen`, `States`, `User`, `System`, `Reset`, `Init`, `Next`,
  `Spec`, `TypeOK`, `Inv`, `Prop`

Names are exact. Helper operators may be added.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal that
implements the protocol and finite wrapper behavior described above.

## Source record
This task paraphrases the pinned
[model-checking wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/MCtcp.tla),
[TCP state-machine module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/tcp.tla),
[original TLC configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/MCtcp.cfg),
and [artifact manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/tcp/manifest.json).
The upstream model identifies
[RFC 9293](https://www.rfc-editor.org/rfc/rfc9293) as its protocol source.
