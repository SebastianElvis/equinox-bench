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

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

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

These configurations define machine-checking scopes. They do not change the protocol behavior.

- `small`: `task-input/configurations/small.cfg` with a 120-second timeout and a 1000000-state limit.
- `medium`: `task-input/configurations/medium.cfg` with a 120-second timeout and a 1000000-state limit.
- `edge`: `task-input/configurations/edge.cfg` with a 120-second timeout and a 1000000-state limit.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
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

The source technical note is archived at
`source-records/resource-allocator-case-study.pdf` with
SHA-256
`6be62940317918bf19dc7f12aa1e4417443b4102fc87313bc91d851b95be3c77`.
Its adjacent `.LICENSE.md` records the complete redistribution notice.
The pinned executable module is vendored at
the imported files in this task package.

The official repository states that all examples are licensed under MIT.
The redistributed technical note retains an adjacent complete MIT notice.
New benchmark prose follows the repository's benchmark-data licensing policy.

**References.**

- [Pinned allocator module and all executable modules](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator)
- [Pinned `AllocatorImplementation.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla)
- [Pinned `SchedulingAllocator.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SchedulingAllocator.tla)
- [Pinned scheduling-to-simple refinement](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorRefinement.tla)
- [Pinned repository MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)
