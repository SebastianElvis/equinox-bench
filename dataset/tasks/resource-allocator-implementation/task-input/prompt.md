# Natural-language formalization task

## Model

Model a message-passing implementation of the scheduling resource allocator.
`Clients` and `Resources` are sets of client and resource identifiers,
respectively, and `Resources` is finite. Clients maintain local requests and
holdings; the allocator maintains outstanding requests, allocations, and a
schedule; a shared unordered network set carries request, allocation, and
return records.

## State

`V6`, `V1`, and `V5` are allocator state. `V4` and `V2`
map each client to local pending and held resource sets. `V3` is a set of
records with `type`, `clt`, and resource-subset `rsrc` fields. The `type` field
uses exactly the strings `"request"`, `"allocate"`, and `"return"`.
Initially all sets, mappings, the schedule, and the network are empty.

## Communication

`A5(c, S)` records a nonempty local request and sends it.
`A3(m)` delivers a request only while the allocator records no allocation
for that client, then installs `V6`. `A1(c, S)` performs the
schedule-constrained allocation and sends an allocation record; `A2(m)`
updates the client's request and holding. `A6(c, S)` removes a local
holding subset and sends a return record; `A4(m)` removes it from the
allocator's allocation. `A7` delegates to the scheduling allocator.

## Transitions

`O7` defines the network record set. `Next` chooses a client-side
request, allocation, or return; delivery of any in-transit message of the
matching type; or scheduling. `O12` combines initialization,
stuttering behavior, and `O6`.

## Faults

There are no crashes, message corruption, message loss under fairness,
resource failures, or dynamic membership. The network is an unordered set,
so distinct messages may be delivered in any order and identical records are
not multiply represented.

## Fairness

`O6` weakly requires satisfied clients to return holdings, continuously
possible allocations and scheduling to progress, and every request,
allocation, and return record to be received when its matching delivery
remains enabled.

## Properties

`O8(c)`, `O1(c)`, and `O10(c)`
project payloads of the corresponding message type for client `c`.
`O13` combines the scheduling allocator's type invariant with
client-indexed resource-subset functions for `V4` and `V2`, and
requires `V3` to be a subset of `O7`. `O5` combines the
scheduling invariant with accounting equations connecting local state,
allocator state, and in-transit messages, with at most one distinct request
payload in transit per client. `O9` requires any two clients with
overlapping holdings to be the same client. `O3` says that a
client with no requests eventually has no holdings. `O2` says
that every requested resource is eventually held. `O4` says
each client has an empty request set infinitely often. `O11`
exposes the abstract scheduling behavior refined by `O12`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Clients`, `Resources`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`, `V6`
- Actions: `A1(c, S)`, `A2(m)`, `A3(m)`, `A4(m)`, `A5(c, S)`, `A6(c, S)`, `A7`
- Operators: `Init`, `Next`, `O1(c)`, `O10(c)`, `O11`, `O12`, `O13`, `O2`, `O3`, `O4`, `O5`, `O6`, `O7`, `O8(c)`, `O9`

## Deliverables

Write an executable module named `Solution` in direct TLA+. The
supplied scheduling-allocator module may be instantiated.
