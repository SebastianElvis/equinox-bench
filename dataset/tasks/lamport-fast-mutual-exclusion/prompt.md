# Natural-language formalization task

## Model

Model Lamport's 1978 distributed mutual-exclusion protocol for `N` processes
using pairwise FIFO channels. `maxClock` bounds local clocks for model checking.

## State

`clock` is each process's positive logical clock. `req[p][q]` is the timestamp
of q's request known by p, or zero. `ack[p]` is the set acknowledging p's
request. `network[p][q]` is the FIFO message sequence from p to q. `crit` is
the set in the critical section. Initially clocks are 1 and all other state is
empty or zero.

## Communication

Messages are timestamped requests, acknowledgements, or releases. Broadcast
appends to every outgoing channel except the sender's self-channel. Receiving
always removes the channel head.

## Transitions

`Request(p)` records p's current clock as its own request, broadcasts it, and
initializes acknowledgements with p. `ReceiveRequest(p,q)` consumes q's request,
stores its timestamp, advances p's clock above both values, and sends an ack.
`ReceiveAck(p,q)` consumes an ack and adds q. `Enter(p)` requires every ack and
priority over every peer according to known timestamps with process-id
tie-breaking. `Exit(p)` leaves, broadcasts release, and clears p's local
request and ack set. `ReceiveRelease(p,q)` consumes q's release and forgets
q's request.

## Faults

There are no crashes, loss, duplication, reordering within a channel, or
Byzantine behavior. Scheduling and inter-channel delivery are asynchronous.

## Fairness

No fairness condition is imposed.

## Properties

`TypeOK` checks all domains. `ClockConstraint` bounds clocks.
`BoundedNetwork` bounds every channel length by three. `Mutex` requires the
critical set to contain at most one process.

## Observable Interface

Expose exactly:

- Constants: `N`, `maxClock`, `MaxNat`
- Variables: `clock`, `req`, `ack`, `network`, `crit`
- Actions: `Request(p)`, `ReceiveRequest(p, q)`, `ReceiveAck(p, q)`,
  `Enter(p)`, `Exit(p)`, `ReceiveRelease(p, q)`
- Operators: `Proc`, `Clock`, `ReqMessage(c)`, `AckMessage`, `RelMessage`,
  `Message`, `TypeOK`, `Init`, `beats(p, q)`, `Broadcast(s, m)`, `Next`,
  `Spec`, `ClockConstraint`, `BoundedNetwork`, `Mutex`, `NatOverride`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[Lamport mutex model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/lamport_mutex/LamportMutex.tla),
[checker wrapper](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/lamport_mutex/MCLamportMutex.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/lamport_mutex/README.md).
