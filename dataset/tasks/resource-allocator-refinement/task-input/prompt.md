# Natural-language formalization task

## Model

Model the schedule-constrained finite-resource allocator and expose its
refinement to the simpler allocator that has no schedule. Clients may request
nonempty resource sets only while idle, receive requests in pieces, and
return held resources. Scheduling restricts allocation order without changing
the abstract request and allocation state.

## State

The concrete and abstract models share `V3` and `V1`, mapping clients to
outstanding and held resource subsets. The concrete model additionally has
the client sequence `V2`. Initially every mapping and the sequence are
empty.

## Shared-memory interaction

The concrete protocol lets a client submit a request, receive resources,
return resources, or extend the schedule. Unscheduled requesters are appended
in an arbitrary permutation. A later scheduled client cannot receive
resources that an earlier client still requests. The abstract simple
allocator observes only request and allocation state. It permits every
corresponding concrete state change.

## Transitions

The concrete temporal behavior includes the scheduling steps and their
progress assumptions. `O1` is the instantiated abstract behavior over the
same constants and shared variables. The refinement obligation requires every
concrete behavior, with `V2` hidden, to be an abstract behavior.

## Faults

There are no crashes, resource failures, revocation, dynamic participants, or
message transport.

## Fairness

The concrete behavior weakly requires satisfied clients to return, weakly
requires continuously possible allocations and scheduling to progress. The
abstract behavior has its own return and strong allocation fairness, which
the refinement must imply.

## Properties

Preserve the complete type, safety, scheduling, and progress requirements.
The checker-facing property is `O1`. The concrete temporal behavior must
refine this abstract temporal behavior.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Clients`, `Resources`
- Variables: `V1`, `V2`, `V3`
- Actions: none
- Operators: `Init`, `Next`, `O1`

## Deliverables

Write an executable module named `Solution` in direct TLA+. Use `O1` as the
checker-facing refinement property.
