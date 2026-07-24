# Natural-language formalization task

## Model

Model a finite-resource allocator that orders clients with outstanding
requests in a schedule. Requests may be filled in pieces and out of schedule
order, but a later client may receive a resource only when no earlier
scheduled client still requests it.

## State

For every client, `unsat` records outstanding resources and `alloc` records
held resources. `sched` is a sequence of scheduled clients. All are initially
empty. `available` is the set held by no client; `Range(f)` is a function's
range; and `toSchedule` contains requesting clients not already in `sched`.

## Shared-memory interaction

`Request(c, S)` installs a nonempty request for a client with no outstanding
request or holding. `Schedule` appends an arbitrary permutation of all
currently unscheduled requesters. `Allocate(c, S)` transfers a nonempty
available subset requested by scheduled c, provided no earlier scheduled
client requests any member of S. It removes c from the schedule exactly when
the allocation completes c's request. `Return(c, S)` relinquishes a nonempty
held subset.

## Transitions

`PermSeqs(S)` produces all sequence permutations of a finite set and
`Drop(seq, i)` removes one position. `Next` chooses a request, allocation,
return, or scheduling action. `Allocator` combines initialization,
stuttering behavior, and `Liveness`.

## Faults

There are no crashes, resource failures, revocation, duplicate schedule
entries, dynamic participants, or message transport.

## Fairness

`Liveness` weakly requires satisfied clients to return their holdings, weakly
requires each client's possible allocations to progress, and weakly requires
`Schedule` to run when continuously enabled.

## Properties

`TypeInvariant` checks request, allocation, and sequence domains.
`ResourceMutex` requires exclusive allocation. `UnscheduledClients`,
`PrevResources(i)`, and `AllocatorInvariant` establish that scheduled
requests remain satisfiable in order and later clients do not hold earlier
clients' requested resources. `ClientsWillReturn`, `ClientsWillObtain`, and
`InfOftenSatisfied` state return, acquisition, and repeated-satisfaction
progress. `Symmetry` permutes resources only.

## Observable Interface

Expose exactly:

- Constants: `Clients`, `Resources`
- Variables: `unsat`, `alloc`, `sched`
- Actions: `Request(c, S)`, `Allocate(c, S)`, `Return(c, S)`, `Schedule`
- Operators: `SchedulingAllocatorAssumptions`, `TypeInvariant`, `PermSeqs(S)`,
  `Drop(seq, i)`, `available`, `Range(f)`, `toSchedule`, `Init`, `Next`,
  `Liveness`, `Allocator`, `ResourceMutex`, `UnscheduledClients`,
  `PrevResources(i)`, `AllocatorInvariant`, `ClientsWillReturn`,
  `ClientsWillObtain`, `InfOftenSatisfied`, `Symmetry`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[scheduling allocator model](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SchedulingAllocator.tla)
and [allocator development note](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/README).
