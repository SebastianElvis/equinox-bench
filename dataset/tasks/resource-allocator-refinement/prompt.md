# Natural-language formalization task

## Model

Model the schedule-constrained finite-resource allocator and expose its
refinement to the simpler allocator that has no schedule. Clients may request
nonempty resource sets only while idle, receive requests in pieces, and
return held resources. Scheduling restricts allocation order without changing
the abstract request and allocation state.

## State

The concrete and abstract models share `unsat` and `alloc`, mapping clients to
outstanding and held resource subsets. The concrete model additionally has
the client sequence `sched`. Initially every mapping and the sequence are
empty.

## Shared-memory interaction

The concrete protocol admits `Request`, `Allocate`, `Return`, and `Schedule`
as in the scheduling allocator: unscheduled requesters are appended in an
arbitrary permutation, and a later scheduled client cannot receive resources
still requested by an earlier client. The abstract simple allocator observes
only request and allocation state and permits every corresponding concrete
state change.

## Transitions

`Allocator` is the concrete scheduling behavior, including its progress
assumptions. `SimpleAllocator` is the instantiated abstract behavior over the
same constants and shared variables. The refinement obligation requires every
concrete behavior, with `sched` hidden, to be an abstract behavior.

## Faults

There are no crashes, resource failures, revocation, dynamic participants, or
message transport.

## Fairness

The concrete behavior weakly requires satisfied clients to return, weakly
requires continuously possible allocations and scheduling to progress. The
abstract behavior has its own return and strong allocation fairness, which
the refinement must imply.

## Properties

Preserve the scheduling allocator's complete type, safety, scheduling, and
progress interface. The checker-facing property is `SimpleAllocator`, the
abstract temporal behavior that `Allocator` must refine.

## Observable Interface

Expose exactly:

- Constants: `Clients`, `Resources`
- Variables: `unsat`, `alloc`, `sched`
- Actions: `Request(c, S)`, `Allocate(c, S)`, `Return(c, S)`, `Schedule`
- Operators: `SchedulingAllocatorAssumptions`, `TypeInvariant`, `PermSeqs(S)`,
  `Drop(seq, i)`, `available`, `Range(f)`, `toSchedule`, `Init`, `Next`,
  `Liveness`, `Allocator`, `ResourceMutex`, `UnscheduledClients`,
  `PrevResources(i)`, `AllocatorInvariant`, `ClientsWillReturn`,
  `ClientsWillObtain`, `InfOftenSatisfied`, `Symmetry`, `SimpleAllocator`

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal. The
supplied `SimpleAllocator` module may be instantiated.

## Source record
This prompt paraphrases the pinned TLA+ Examples
[refinement module](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorRefinement.tla),
[concrete scheduling allocator](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SchedulingAllocator.tla),
and [abstract simple allocator](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SimpleAllocator.tla).
