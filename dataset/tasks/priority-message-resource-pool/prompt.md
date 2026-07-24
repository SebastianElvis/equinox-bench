# Scheduled message-split resource pool

## Model

`Client` and `Resource` are finite nonempty sets. A single allocator manages
the resources for concurrent clients. Communication is reliable and unordered:
messages may be delayed and received in any order, but are neither lost nor
invented. The channel is a set, so an identical message already in transit is
not duplicated.

One client identity represents at most one logical request at a time. There
are no crashes, timeouts, request cancellation, or resource failures.

Use this exact public type alias:

```tla
Message == [kind : {"request", "allocate", "return"},
            client : Client,
            resources : SUBSET Resource]
```

## State

The allocator owns:

- `pending[client]`, the requested resources not yet reserved for that client;
- `granted[client]`, the resources reserved for that client; and
- `order`, a sequence giving the priority of received outstanding requests.

Each client owns:

- `wanted[client]`, the resources it requested but has not yet received; and
- `owned[client]`, the resources it has received and not yet returned.

`mail` is a set of records. Each record has exactly the fields `kind`,
`client`, and `resources`; `kind` is `"request"`, `"allocate"`, or `"return"`,
`client` is in `Client`, and `resources` is a subset of `Resource`.
The quoted message-kind strings and all three field names are part of the
observable API and may not be renamed.

Initially all six collections are empty.

## Communication

Sending adds a record to `mail`; reception removes exactly that record. A
request may remain in transit while the allocator still has state from an
earlier request by the same identity. The allocator must not receive that new
request until its `granted` set for the client is empty.

## Transitions

`Request(client, resources)` requires a real client whose local `wanted` and
`owned` sets are both empty and a nonempty resource subset. It stores that
subset in `wanted` and sends the corresponding request message. Allocator
state does not change.

`RReq(message)` requires an in-transit `"request"` message and requires the
allocator's `granted` set for that message's client to be empty. It replaces
that client's allocator-side `pending` set by the message's resource set and
removes the message. It does not itself change the schedule.

`Schedule` is enabled exactly when at least one client has a nonempty
allocator-side `pending` set but does not occur in `order`. It appends every
such client exactly once, in one nondeterministically chosen permutation.

`Allocate(client, resources)` requires a nonempty subset that is both free
(not in any allocator-side `granted` set) and in `pending[client]`. The client
must occur at some position in `order`. For the chosen subset, every earlier
client in `order` must have a disjoint `pending` set. The action moves the
subset from this client's `pending` set into its `granted` set and sends one
allocation message. If that subset completes the allocator-side pending
request, remove this client occurrence from `order`; otherwise leave the
sequence unchanged.

`RAlloc(message)` requires an in-transit `"allocate"` message. It adds the
message's resource set to that client's local `owned` set, removes it from the
local `wanted` set, and consumes the message. Allocator state is unchanged.

`Return(client, resources)` requires a nonempty subset of the client's local
`owned` set. It removes that subset locally and sends one return message. A
client may return a partial grant before the remainder of its request is
satisfied.

`RRet(message)` requires an in-transit `"return"` message. It removes the
message's resource set from that client's allocator-side `granted` set and
consumes the message.

Every action leaves every unmentioned observable unchanged. `Next` is exactly
the disjunction of the seven declared action families. Temporal stuttering is
provided only by `Spec`.

## Concurrency

Client and allocator state are intentionally not updated atomically. A
resource may be reserved in `granted` but still be represented by an
allocation message rather than `owned`; similarly, a returned resource may
remain reserved until its return message is received.

The schedule is a resource-sensitive priority order, not a global FIFO lock.
A later client may receive resources out of order whenever none of the earlier
clients is still requesting those particular resources.

## Faults

There are no faults. Arbitrary reliable message delay is modeled by choosing
when reception actions occur.

## Fairness

For every client, weak fairness applies to returning its entire currently
owned set only while its local request has been completely received
(`wanted[client]` is empty). For every client, weak fairness applies to the
disjunction of its possible allocation steps. Weak fairness applies to
`Schedule`. For every well-typed possible message, weak fairness applies
separately to `RReq`, `RAlloc`, and `RRet` for that message. `Request` itself
has no fairness requirement.

## Properties

`Safety` includes type correctness; exclusive allocator reservation;
exclusive client ownership; a duplicate-free schedule containing only clients
with outstanding allocator-side requests; the priority invariant that a later
client never holds a resource still requested by an earlier client; and exact
conservation across client state, allocator state, and in-transit messages.

`Liveness` states all three source obligations: a locally completed request is
eventually followed by release of all locally owned resources; every resource
remaining locally wanted is eventually locally owned; and every client's
local wanted set is infinitely often empty.

`StateConstraint` is `TRUE`: the declared finite constants and set-valued
channel already make each official configuration finite. Do not add an
execution-history or message-count restriction that removes source behavior.

## Observable Interface

Declare exactly the six observable variables and seven actions listed in the
task manifest. Auxiliary variables and operators are allowed.

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`, defining every
required operator in the task manifest.
