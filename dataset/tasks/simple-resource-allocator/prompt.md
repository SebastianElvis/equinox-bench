# Natural-language formalization task

## Model

Model an allocator for finite `Resources` shared by `Clients`. A client may
issue a nonempty request only after its previous request has been satisfied
and it holds nothing. The allocator may satisfy a request in pieces, and a
client may return held resources before its entire request is satisfied.

## State

`unsat[c]` is the subset still outstanding for client c and `alloc[c]` is the
subset currently allocated to c. Both mappings are initially empty.
`available` contains exactly those resources absent from every allocation.

## Shared-memory interaction

`Request(c, S)` installs a nonempty request for an idle client.
`Allocate(c, S)` transfers a nonempty subset of both available and outstanding
resources to c, removing it from `unsat[c]` and adding it to `alloc[c]`.
`Return(c, S)` removes any nonempty held subset from c. `Next`
nondeterministically chooses a client, a resource subset, and one action.

## Transitions

`Init` initializes both mappings and `Next` combines `Request`, `Allocate`,
and `Return`. `SimpleAllocator` permits stuttering, weakly requires each
client to return all holdings when return remains enabled, and strongly
requires allocation progress for each client.

`SimpleAllocator2` weakens the return obligation: a client must return its
holdings only while its outstanding request is empty. Its allocation
fairness remains strong.

## Faults

There are no crashes, resource failures, revocation, duplication, dynamic
clients, or message transport.

## Fairness

The two behavior operators impose the return and allocation assumptions
described above. No fairness is imposed on issuing requests.

## Properties

`TypeInvariant` checks both mappings. `ResourceMutex` gives every resource at
most one owner. `ClientsWillReturn` requires a satisfied client eventually to
hold nothing. `ClientsWillObtain` requires every outstanding resource
eventually to be allocated to its requester. `InfOftenSatisfied` requires
every client to have no outstanding request infinitely often. `Symmetry`
permutes clients and resources for model checking.

## Observable Interface

Expose exactly:

- Constants: `Clients`, `Resources`
- Variables: `unsat`, `alloc`
- Actions: `Request(c, S)`, `Allocate(c, S)`, `Return(c, S)`
- Operators: `TypeInvariant`, `available`, `Init`, `Next`,
  `SimpleAllocator`, `ResourceMutex`, `ClientsWillReturn`,
  `ClientsWillObtain`, `InfOftenSatisfied`, `Symmetry`, `SimpleAllocator2`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[simple allocator model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SimpleAllocator.tla)
and [allocator development note](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/README).
