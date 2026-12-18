# Scheduled message-split resource pool

## Summary

This expert task models concurrent clients sharing a finite resource pool
through an unordered reliable message channel. A priority sequence prevents
resource starvation without imposing a global FIFO lock: later clients may
receive disjoint resources, while contested resources remain reserved for
earlier requests. Requests, partial grants, receipts, partial releases, and
release receipts are separate state transitions.

## Why selected

The task contributes a non-toy concurrent scheduling problem with a published,
executable refinement chain. Its abstract safety statement is simple mutual
exclusion, but the operational implementation has six coupled state
components: client demand and ownership, allocator demand and reservation,
the priority sequence, and messages in transit. Correctness requires exact
conservation across those components.

The module also exposes a valuable fairness distinction. At the simple
level, allocation needs strong fairness because a resource may be available
only intermittently. The scheduled refinement uses weak fairness after an
explicit ordering step guarantees that an eligible request eventually
remains eligible. Reconstructing that relationship from prose is substantially
harder than writing a TLC-accepted state machine.

The three task scopes reproduce the module's behavior. The medium scope has
exactly the official implementation model's 17,701 distinct states and 64,414
generated states.

## Criteria

**Required behavior.**

The public task description in `task-input/prompt.md` defines the
required protocol behavior. The candidate must implement the observable
interface in `task-input/interface.yaml`.

The source adapter maps the six allocator, client, and network state
variables to their public names. All seven action families retain their
original names and arities.

The message representation preserves the source record fields `type`,
`clt`, and `rsrc`, together with their original value domains.

The public operators `Spec`, `Message`, `TypeOK`, `Safety`, and
`OwnershipMutex` correspond to `Specification`, `Messages`,
`TypeInvariant`, `Invariant`, and `ResourceMutex`, respectively.

The task distinguishes the source fairness assumptions from the three
temporal properties that the candidate must satisfy.

**Behavior discriminators.**

- A client cannot extend a pending request or request while owning resources.
- The allocator cannot receive a new request while an older reservation for
  that identity remains.
- Scheduling atomically appends every received unscheduled client in one
  arbitrary permutation.
- Allocation may be partial and is split from client receipt.
- A later client may bypass an earlier one only for resources absent from
  every earlier pending set.
- A full allocator-side grant removes the client from the priority sequence;
  a partial grant does not.
- Partial release is allowed even before the full request is satisfied.
- A returned resource remains unavailable until the allocator receives its
  return message.
- Client and allocator state are related by exact message-based conservation.
- Request generation is unfair; scheduling, allocation, conditional return,
  and each message reception use the module's weak fairness.
- There is deliberately no request-cancellation transition; the source does
  not define one, and partial return is not rebranded as cancellation.

**Scope and assumptions.**

The small configuration matches the behavior comparison with three
clients and two resources. The medium configuration retains the
two-client case with two resources. The edge case uses one resource.

- `small`: `task-input/configurations/small.cfg` with a 120-second timeout and a 1000000-state limit.
- `medium`: `task-input/configurations/medium.cfg` with a 120-second timeout and a 1000000-state limit.
- `edge`: `task-input/configurations/edge.cfg` with a 120-second timeout and a 1000000-state limit.

**Fairness and liveness.**

The source includes `Liveness` in `Specification` as a conjunction
of weak fairness assumptions over scheduling, allocation, conditional
resource return, and individual message reception.

Scheduling appends newly scheduled clients behind existing clients.
Once a resource needed by the earliest waiting client becomes free,
later clients cannot reserve it while that demand persists.

Allocation is weakly fair per client. Message reception is weakly fair
per message, including return messages that must release previous
reservations before the allocator can accept a new request from the
same client.

Once a client's local demand is empty, returning its entire remaining
holding is weakly fair. Request generation itself has no fairness
requirement.

The pinned configuration checks the refinement property `SchedAllocator`.
A separate TLC run under the unchanged source specification, with three
clients and two resources, checked all three temporal properties:

- `ClientsWillReturn`
- `ClientsWillObtain`
- `InfOftenSatisfied`

TLC explored 17,701 distinct states without finding a violation.
The existing weak fairness assumptions are sufficient for these
properties in the checked finite configuration.

Each public configuration explicitly checks the three temporal
properties under the same fairness assumptions.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The task is reconstructed from Stephan Merz's resource-allocator case study in
the MIT-licensed official TLA+ Examples dataset, pinned at commit
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

The operational source module follows `AllocatorImplementation.tla`: `Request`,
`RReq`, `Schedule`, `Allocate`, `RAlloc`, `Return`, and `RRet` preserve the
source guards and updates under consistently anonymized state names.
`SchedulingAllocator.tla` supplies the resource-sensitive priority rule.
`AllocatorImplementation` refines the scheduling allocator, and
`AllocatorRefinement.tla` proves that the scheduling allocator refines
`SimpleAllocator`.

The imported executable modules and the technical note `allocator.pdf`
are stored in `upstream/specifications/allocator/`.

The source license is available in `upstream/LICENSE.md`.
The pinned revision and SHA-256 digests of all imported files are
recorded in `hidden-eval-data/manifest.yaml`.

**References.**

- [Pinned allocator module and all executable modules](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator)
- [Pinned `AllocatorImplementation.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla)
- [Pinned `SchedulingAllocator.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SchedulingAllocator.tla)
- [Pinned scheduling-to-simple refinement](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorRefinement.tla)
- [Pinned repository MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
