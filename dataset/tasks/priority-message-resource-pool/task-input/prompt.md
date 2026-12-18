# Natural-language formalization task

## Model

`Clients` and `Resources` are finite nonempty sets. A single allocator
manages the resources for concurrent clients. Communication is reliable
and unordered. Messages may be delayed and received in any order, but
are neither lost nor invented. The channel is a set, so an identical
message already in transit is not duplicated.

One client identity represents at most one logical request at a time.
There are no crashes, timeouts, request cancellation, or resource failures.

Define `Message` as the set of records with exactly three fields.

- `type` is one of `"request"`, `"allocate"`, or `"return"`.
- `clt` belongs to `Clients`.
- `rsrc` is a subset of `Resources`.

These field names and string values are part of the observable interface
and must be preserved.

## State

The allocator owns three observable variables.

- `pending[client]` is the set of requested resources not yet reserved
  for that client.
- `granted[client]` is the set of resources reserved for that client.
- `order` is a sequence giving the priority of received outstanding
  requests.

Each client maintains two observable state components.

- `wanted[client]` is the set of resources it requested but has not yet
  received.
- `owned[client]` is the set of resources it has received and not yet
  returned.

`mail` is a set of records from `Message`.

In `Init`, each of the four client-indexed functions maps every client
to the empty set. The sequence `order` and the set `mail` are empty.

## Communication

Sending adds a record to `mail`. Reception removes exactly that record.

A request may remain in transit while the allocator still has state
from an earlier request by the same identity. The allocator must not
receive that new request until its `granted` set for the client is empty.

## Transitions

`Request(client, resources)` requires a real client whose local `wanted`
and `owned` sets are both empty and a nonempty resource subset. It stores
that subset in `wanted` and sends the corresponding request message.
Allocator state does not change.

`RReq(message)` requires an in-transit `"request"` message and requires
the allocator's `granted` set for that message's client to be empty. It
replaces that client's allocator-side `pending` set by the message's
resource set and removes the message. It does not change the schedule.

`Schedule` is enabled exactly when at least one client has a nonempty
allocator-side `pending` set but does not occur in `order`. It appends
every such client exactly once, in one nondeterministically chosen
permutation.

`Allocate(client, resources)` requires a nonempty subset that is both
free (absent from every allocator-side `granted` set) and contained in
`pending[client]`. The client must occur at some position in `order`.
For the chosen subset, every earlier client in `order` must have a
disjoint `pending` set. The action moves the subset from this client's
`pending` set into its `granted` set and sends one allocation message.
If that subset completes the allocator-side pending request, remove
this client occurrence from `order`. Otherwise leave the sequence
unchanged.

`RAlloc(message)` requires an in-transit `"allocate"` message. It adds
the message's resource set to that client's local `owned` set, removes
it from the local `wanted` set, and consumes the message. Allocator
state is unchanged.

`Return(client, resources)` requires a nonempty subset of the client's
local `owned` set. It removes that subset locally and sends one return
message. A client may return a partial grant before the remainder of
its request is satisfied.

`RRet(message)` requires an in-transit `"return"` message. It removes
the message's resource set from that client's allocator-side `granted`
set and consumes the message.

Every action leaves every unmentioned observable unchanged. `Next` is
exactly the disjunction of the seven declared action families. Temporal
stuttering is provided only by `Spec`.

## Concurrency

Client and allocator state are intentionally not updated atomically.
A resource may be reserved in `granted` but still be represented by an
allocation message rather than `owned`. Similarly, a returned resource
may remain reserved until its return message is received.

The schedule is a resource-sensitive priority order. A later client may
receive resources out of order whenever none of the earlier clients is
still requesting those particular resources.

## Faults

There are no faults. Arbitrary reliable message delay is modeled by
choosing when reception actions occur.

## Fairness

Define `Liveness` as the conjunction of the following weak fairness
assumptions over the six observable variables.

- For every client, weak fairness applies to returning its entire
  currently owned set while its local `wanted` set is empty.
- For every client, weak fairness applies to the disjunction of its
  possible allocation steps.
- Weak fairness applies to `Schedule`.
- For every possible message in `Message`, weak fairness applies
  separately to `RReq`, `RAlloc`, and `RRet` for that message.

`Request` has no fairness requirement.

`Spec` starts in `Init`, permits only `Next` steps and stuttering, and
requires `Liveness`. Check the three progress properties under `Spec`.
Do not include them in `Liveness` or assume them in `Spec`.

## Properties

`TypeOK` requires `pending`, `granted`, `wanted`, and `owned` to map
each client to a subset of `Resources`. The priority order is a sequence
of clients and every element of `mail` belongs to `Message`.

`OwnershipMutex` requires distinct clients to have disjoint `owned`
sets.

`Safety` checks scheduling and resource conservation. Each scheduled
client has outstanding pending demand. A later client has no reservation
for a resource still pending for an earlier client. Every scheduled
client's pending demand must be covered by free resources, the pending
or reserved resources of earlier clients, or reservations of clients
outside the schedule.

Preserve exclusive reservations and a duplicate-free schedule in every
transition.

For each client, there is at most one request message in transit.
Include the following conservation requirements in `Safety`.

- The client's `wanted` set equals the union of its `pending` set and
  the resources in its request and allocation messages in transit.
- The client's `granted` set equals the union of its `owned` set and
  the resources in its allocation and return messages in transit.

Check all three temporal properties under `Spec`.

- `ClientsWillReturn` requires that whenever a client's `wanted` set
  is empty, its `owned` set is empty then or eventually becomes empty.
- `ClientsWillObtain` requires that every resource in a client's
  `wanted` set eventually belongs to that same client's `owned` set.
- `InfOftenSatisfied` requires each client's `wanted` set to be empty
  infinitely often, including when it stays empty forever.

Do not introduce state constraints that remove reachable behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Clients`, `Resources`
- Variables: `pending`, `granted`, `order`, `wanted`, `owned`, `mail`
- Actions: `Request(client, resources)`, `RReq(message)`, `Schedule`, `Allocate(client, resources)`, `RAlloc(message)`, `Return(client, resources)`, `RRet(message)`
- Operators: `Init`, `Next`, `Spec`, `Message`, `TypeOK`, `Safety`, `OwnershipMutex`, `Liveness`, `ClientsWillReturn`, `ClientsWillObtain`, `InfOftenSatisfied`

## Deliverables

Provide `Solution.tla`, `Solution.cfg`, and `submission.json`.
Implement every required declaration in the observable interface.
Auxiliary operators are allowed.