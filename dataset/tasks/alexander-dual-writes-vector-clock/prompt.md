# Natural-language formalization task

## Model

Model two or more clients that each write the same client-specific value to
two independent storage services. The constants are the finite set `Clients`,
the distinct storage identifiers `Database` and `Cache`, and the distinguished
values `Null` and `Ack`. Let `Storages` contain the database and cache.

Every client must finish its database write and receive its database
acknowledgement before it sends its cache write. Different clients still run
concurrently, so the database and cache may observe their writes in different
orders.

## State

Use the exact variables `Messages`, `VectorClock`, `Host`, `Event`, `pc`,
`receivedMessage_`, `localVectorClock_`, `value`, `received`,
`receivedMessage`, and `localVectorClock`.

`Messages` maps every client and storage host to a FIFO sequence. Each queued
message records its destination, source, vector clock, and value.

Every client and storage has a local vector clock whose domain is all clients
and storages. All clock entries start at zero. `VectorClock`, `Host`, and
`Event` are trace-visualization variables. Initially `VectorClock` is the
all-zero host clock and `Host` and `Event` are `Null`. After a send or receive,
they record the acting host, its current control label, and the JSON form of
its updated local clock.

Each client has a received-message slot and a local clock. Each storage has a
single current `value`, a receive count, a received-message slot, and a local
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

`SendDatabase(self)` is the first client step. It sends the client's own
identifier as a value to `Database` and advances the client to wait for an
acknowledgement.

`GetAckDatabase(self)` receives from the client's queue, requires an `Ack`
from `Database`, and advances the client to its cache write.

`SendCache(self)` sends the client's identifier to `Cache` and advances the
client to wait for the cache acknowledgement. `GetAckCache(self)` receives and
requires an `Ack` from `Cache`, then marks the client done.

`client(self)` is the disjunction of these four client actions.

`Receive(self)` is a storage step. It receives the head message, replaces that
storage's single value with the message value, increments its receive count,
and advances to acknowledgement. `SendAck(self)` sends `Ack` to the source of
the last received message. A storage returns to receive another message while
its receive count is less than two; otherwise it becomes done.

`storage(self)` is the disjunction of the two storage actions. `Terminating`
allows an unchanged step only when every process is done. `Next` allows one
client action, one storage action, or `Terminating`.

## Faults

There are no crashes, retries, message loss, duplication, or Byzantine
actions. The consistency problem comes only from independent FIFO queues and
concurrent client schedules. Do not add coordination between the database and
cache, and do not repair the dual-write race.

## Fairness

Allow stuttering. For each client, weakly fair the combined `client(self)`
action. For each storage, weakly fair the combined `storage(self)` action.
The explicit `Terminating` action permits infinite stuttering after every
process is done.

## Properties

`Termination` says every client and storage eventually reaches its done
control state. `AllValuesEqual` says that the current values at all storages
are equal. `EventuallyConsistent` says that eventually `AllValuesEqual` holds
forever.

The upstream configuration checks `EventuallyConsistent` to demonstrate the
dual-write race. Preserve the transition system even when TLC finds a
counterexample to this property.

## Observable Interface

Expose constants `Clients`, `Database`, `Cache`, `Null`, and `Ack`; variables
`Messages`, `VectorClock`, `Host`, `Event`, `pc`, `receivedMessage_`,
`localVectorClock_`, `value`, `received`, `receivedMessage`, and
`localVectorClock`; and operators `Storages`, `max(a,b)`, `merge(clockA,
clockB)`, `inc(clock,host)`, `vars`, `ProcSet`, `Init`, `SendDatabase(self)`,
`GetAckDatabase(self)`, `SendCache(self)`, `GetAckCache(self)`, `client(self)`,
`Receive(self)`, `SendAck(self)`, `storage(self)`, `Terminating`, `Next`,
`Spec`, `Termination`, `AllValuesEqual`, and `EventuallyConsistent`.

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Preserve the exact
observable names and action parameters above. If using PlusCal, preserve the
same client and storage control flow after translation. The local `Json`
module is available for the trace representation.

## Source record
Grounded in the pinned [PlusCal and translated TLA+ model](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/vector_clock/dual_writes_vector_clock.tla),
[TLC configuration](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/vector_clock/dual_writes_vector_clock.cfg),
[source explanation](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/README.md), and pinned
[JSON dependency](https://github.com/tlaplus/CommunityModules/blob/c2f2c77b1a399e56875d52afd92f4ffd1acb43f2/modules/Json.tla).
