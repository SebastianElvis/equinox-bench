# Natural-language formalization task

## Model

Model two or more clients that each write the same client-specific value to
two independent storage services. The constants are the finite set `Clients`,
the distinct storage identifiers `Database` and `Cache`, and the distinguished
values `Null` and `Ack`. Let `O4` contain the database and cache.

Every client must finish its database write and receive its database
acknowledgement before it sends its cache write. Different clients still run
concurrently, so the database and cache may observe their writes in different
orders.

## State

Use the exact variables `V3`, `V4`, `V2`, `V1`, `V7`,
`V10`, `V6`, `V11`, `V8`,
`V9`, and `V5`.

`V3` maps every client and storage host to a FIFO sequence. Each queued
message records its destination, source, vector clock, and value.

Every client and storage has a local vector clock whose domain is all clients
and storages. All clock entries start at zero. `V4`, `V2`, and
`V1` are trace-visualization variables. Initially `V4` is the
all-zero host clock and `V2` and `V1` are `Null`. After a send or receive,
they record the acting host, its current control label, and the JSON form of
its updated local clock.

Each client has a received-message slot and a local clock. Each storage has a
single current `V11`, a receive count, a received-message slot, and a local
clock. Storage values and received messages start at `Null`; receive counts
start at zero.

## Communication

Sending increments the source component of the sender's local vector clock,
then appends a message to the destination queue. Receiving requires a nonempty
queue, removes its head, increments the receiver component of the local clock,
and merges that clock pointwise with the message clock by taking maxima.

Preserve FIFO order independently at each destination. There is no shared
ordering between the database queue and cache queue.

## Transitions

`A6(self)` is the first client step. It sends the client's own
identifier as a value to `Database` and advances the client to wait for an
acknowledgement.

`A2(self)` receives from the client's queue, requires an `Ack`
from `Database`, and advances the client to its cache write.

`A5(self)` sends the client's identifier to `Cache` and advances the
client to wait for the cache acknowledgement. `A1(self)` receives and
requires an `Ack` from `Cache`, then marks the client done.

`A8(self)` is the disjunction of these four client actions.

`A3(self)` is a storage step. It receives the head message, replaces that
storage's single value with the message value, increments its receive count,
and advances to acknowledgement. `A4(self)` sends `Ack` to the source of
the last received message. A storage returns to receive another message while
its receive count is less than two; otherwise it becomes done.

`A9(self)` is the disjunction of the two storage actions. `A7`
allows an unchanged step only when every process is done. `Next` allows one
client action, one storage action, or `A7`.

## Faults

There are no crashes, retries, message loss, duplication, or Byzantine
actions. The consistency problem comes only from independent FIFO queues and
concurrent client schedules. Do not add coordination between the database and
cache, and do not repair the dual-write race.

## Fairness

Allow stuttering. For each client, weakly fair the combined `A8(self)`
action. For each storage, weakly fair the combined `A9(self)` action.
The explicit `A7` action permits infinite stuttering after every
process is done.

## Properties

`O5` says every client and storage eventually reaches its done
control state. `O1` says that the current values at all storages
are equal. `O2` says that eventually `O1` holds
forever.

The source configuration checks `O2` to demonstrate the
dual-write race. Preserve the transition system even when TLC finds a
counterexample to this property.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Ack`, `Cache`, `Clients`, `Database`, `Null`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(self)`, `A2(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7`, `A8(self)`, `A9(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6(clock, host)`, `O7(a, b)`, `O8(clockA, clockB)`, `Spec`

## Deliverables

Write executable `Solution.tla` in direct TLA+. Preserve the exact
observable names and action parameters above. If using PlusCal, preserve the
same client and storage control flow after translation. The local module named
"Json" is available for the trace representation.
