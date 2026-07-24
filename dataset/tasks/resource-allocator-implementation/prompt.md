# Natural-language formalization task

## Model

Model a message-passing implementation of the scheduling resource allocator.
`Clients` and `Resources` are sets of client and resource identifiers,
respectively, and `Resources` is finite. Clients maintain local requests and
holdings; the allocator maintains outstanding requests, allocations, and a
schedule; a shared unordered network set carries request, allocation, and
return records.

## State

`unsat`, `alloc`, and `sched` are allocator state. `requests` and `holding`
map each client to local pending and held resource sets. `network` is a set of
records with `type`, `clt`, and resource-subset `rsrc` fields. The `type` field
uses exactly the strings `"request"`, `"allocate"`, and `"return"`.
Initially all sets, mappings, the schedule, and the network are empty.

## Communication

`Request(c, S)` records a nonempty local request and sends it.
`RReq(m)` delivers a request only while the allocator records no allocation
for that client, then installs `unsat`. `Allocate(c, S)` performs the
schedule-constrained allocation and sends an allocation record; `RAlloc(m)`
updates the client's request and holding. `Return(c, S)` removes a local
holding subset and sends a return record; `RRet(m)` removes it from the
allocator's allocation. `Schedule` delegates to the scheduling allocator.

## Transitions

`Messages` defines the network record set. `Next` chooses a client-side
request, allocation, or return; delivery of any in-transit message of the
matching type; or scheduling. `Specification` combines initialization,
stuttering behavior, and `Liveness`.

## Faults

There are no crashes, message corruption, message loss under fairness,
resource failures, or dynamic membership. The network is an unordered set,
so distinct messages may be delivered in any order and identical records are
not multiply represented.

## Fairness

`Liveness` weakly requires satisfied clients to return holdings, continuously
possible allocations and scheduling to progress, and every request,
allocation, and return record to be received when its matching delivery
remains enabled.

## Properties

`RequestsInTransit(c)`, `AllocsInTransit(c)`, and `ReturnsInTransit(c)`
project payloads of the corresponding message type for client `c`.
`TypeInvariant` combines the scheduling allocator's type invariant with
client-indexed resource-subset functions for `requests` and `holding`, and
requires `network` to be a subset of `Messages`. `Invariant` combines the
scheduling invariant with accounting equations connecting local state,
allocator state, and in-transit messages, with at most one distinct request
payload in transit per client. `ResourceMutex` requires any two clients with
overlapping holdings to be the same client. `ClientsWillReturn` says that a
client with no requests eventually has no holdings. `ClientsWillObtain` says
that every requested resource is eventually held. `InfOftenSatisfied` says
each client has an empty request set infinitely often. `SchedAllocator`
exposes the abstract scheduling behavior refined by `Specification`.

## Observable Interface

Expose exactly:

- Constants: `Clients`, `Resources`
- Variables: `unsat`, `alloc`, `sched`, `requests`, `holding`, `network`
- Actions: `Request(c, S)`, `RReq(m)`, `Allocate(c, S)`, `RAlloc(m)`,
  `Return(c, S)`, `RRet(m)`, `Schedule`
- Operators: `Messages`, `TypeInvariant`, `Init`, `Next`, `Liveness`,
  `Specification`, `RequestsInTransit(c)`, `AllocsInTransit(c)`,
  `ReturnsInTransit(c)`, `Invariant`, `ResourceMutex`,
  `ClientsWillReturn`, `ClientsWillObtain`, `InfOftenSatisfied`,
  `SchedAllocator`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. The
supplied `SchedulingAllocator` module may be instantiated.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[message-passing implementation](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla),
[scheduling allocator](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SchedulingAllocator.tla),
and [allocator development note](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/README).
