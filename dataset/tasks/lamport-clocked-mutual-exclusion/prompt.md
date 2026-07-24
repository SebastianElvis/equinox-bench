# Natural-language formalization task

## Model

Model Lamport's logical-clock distributed mutual-exclusion algorithm for
processes numbered 1 through `N`. Each ordered process pair has a reliable
first-in-first-out message queue. `maxClock` is a finite-model bound, not part
of the protocol logic.

## State

`clock` maps each process to a positive logical time. `req[p][q]` is the
timestamp of q's request known by p, or zero when p knows no such request.
`ack[p]` is the set of processes that acknowledged p's current request.
`network[p][q]` is the sequence sent by p and awaiting receipt by q. `crit` is
the set of processes in the critical section. Initially clocks are one,
request timestamps and queues are empty, and no acknowledgement or critical
section is present.

## Communication

Messages are request records carrying a clock, acknowledgement records, or
release records. `Broadcast(s, m)` appends a message to every outgoing queue
of s except its self-channel. Per-pair queues preserve order.
`beats(p, q)` says p considers its own request prior to q's when q has no known
request, p's timestamp is smaller, or timestamps tie and p's identifier is
smaller.

## Transitions

`Request(p)` records p's current clock as its own request, broadcasts it, and
starts its acknowledgement set with p. `ReceiveRequest(p, q)` consumes q's
head request at p, records its timestamp, advances p's clock beyond both local
and received times, and sends an acknowledgement. `ReceiveAck(p, q)` consumes
an acknowledgement and records q.

`Enter(p)` requires acknowledgements from all processes and priority over
every other request, then adds p to `crit`. `Exit(p)` removes p, clears its
local request and acknowledgements, and broadcasts release.
`ReceiveRelease(p, q)` consumes q's release and clears p's record of q's
request. `Next` chooses any enabled local or receive action, and `Spec`
permits stuttering.

## Faults

There are no crashes, message loss, duplication, reordering within a channel,
dynamic membership, or clock overflow in the protocol. The optional
`ClockConstraint` only bounds model exploration.

## Fairness

No fairness assumption is imposed.

## Properties

`TypeOK` checks clocks, request tables, acknowledgements, queues, and critical
membership. `ClockConstraint` bounds each local clock by `maxClock`.
`BoundedNetwork` limits every channel to three messages. `Mutex` requires
`crit` to contain at most one process.

## Observable Interface

Expose exactly:

- Constants: `N`, `maxClock`
- Variables: `clock`, `req`, `ack`, `network`, `crit`
- Actions: `Request(p)`, `ReceiveRequest(p, q)`, `ReceiveAck(p, q)`,
  `Enter(p)`, `Exit(p)`, `ReceiveRelease(p, q)`
- Operators: `NType`, `maxClockType`, `Proc`, `Clock`, `ReqMessage(c)`,
  `AckMessage`, `RelMessage`, `Message`, `TypeOK`, `Init`, `beats(p, q)`,
  `Broadcast(s, m)`, `Next`, `Spec`, `ClockConstraint`, `BoundedNetwork`,
  `Mutex`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[checker-facing model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/lamport_mutex/APLamportMutex.tla),
[protocol model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/lamport_mutex/LamportMutex.tla),
and [artifact README](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/lamport_mutex/README.md).
