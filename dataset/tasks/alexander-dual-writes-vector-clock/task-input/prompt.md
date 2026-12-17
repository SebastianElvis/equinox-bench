# Natural-language formalization task

## Model

Model a finite set of clients that each write the same client-specific value
to two independent storage services. The constants are the finite set `Clients`,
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
message is a record with the fields `"destination"`, `"source"`, `"clock"`,
and `"value"`. These fields hold the destination host, the source host, the
vector clock of the sender, and the value.

`V7` maps every client and storage to its control label. A client starts at
`"SendDatabase"` before its database write. It is at `"GetAckDatabase"` while
it waits for the database acknowledgement. It is at `"SendCache"` before its
cache write. It is at `"GetAckCache"` while it waits for the cache
acknowledgement. It is at `"Done"` after it receives that acknowledgement. A
storage starts at `"Receive"` before it receives a message. It is at
`"SendAck"` before it sends the acknowledgement. It is at `"Done"` after its
second acknowledgement.

Every client and storage has a local vector clock whose domain is all clients
and storages. All clock entries start at zero. `V2` is the acting host, `V1`
is its source action label, and `V4` is the trace form of its updated local
clock. Initially `V4` is not a string. Initially `V4` is a function that maps
every client and every storage to zero. Initially `V2` and `V1` are `Null`.
`V4` becomes a JSON string only at the first send or receive step.

After each send or receive step, `V1` is the control label of the acting host
before that step. Thus `V1` is one of `"SendDatabase"`, `"GetAckDatabase"`,
`"SendCache"`, `"GetAckCache"`, `"Receive"`, and `"SendAck"`. After each such
step, `V4` is a string. The string is a JSON object with one key for each host.
Each key is the host name in double quotes, followed by `:` and the clock
entry. A comma and one space separate the entries. With the checker hosts, the
key order is `"ClientA"`, `"ClientB"`, `"Database"`, `"Cache"`. For example,
the first database write of the second client gives the text
`{"ClientA":0, "ClientB":1, "Database":0, "Cache":0}`.

`V10` and `V6` map each client to its received-message slot and local clock.
`V11`, `V8`, `V9`, and `V5` map each storage to its current value, receive
count, received-message slot, and local clock. Storage values start at `Null`.
Every received-message slot of a client or a storage starts at `Null`.
Receive counts start at zero.

## Communication

`O3` is the union of clients and storages. `O6(clock, host)` increments the
host component. `O7(a, b)` returns the larger value. `O8(clockA, clockB)`
merges clocks pointwise with `O7`. Sending increments the source component of the sender's local vector clock,
then appends a message to the destination queue. Receiving requires a nonempty
queue, removes its head, increments the receiver component of the local clock,
and merges that clock with the message clock.

A local module named
"Json" is available for the `V4` trace representation. The scorer supplies this module. Do not edit it. If you copy it next to
`Solution.tla`, keep its bytes identical.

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

The source configuration checks `O2`, and TLC reports a counterexample.
This counterexample is the intended dual-write race. Keep the transitions
that produce it. Do not list `O2` in `Solution.cfg`. The scorer requires TLC
to finish without an error under that configuration.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Ack`, `Cache`, `Clients`, `Database`, `Null`
- Variables: `V1`, `V10`, `V11`, `V2`, `V3`, `V4`, `V5`, `V6`, `V7`, `V8`, `V9`
- Actions: `A1(self)`, `A2(self)`, `A3(self)`, `A4(self)`, `A5(self)`, `A6(self)`, `A7`, `A8(self)`, `A9(self)`
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`, `O4`, `O5`, `O6(clock, host)`, `O7(a, b)`, `O8(clockA, clockB)`, `Spec`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
