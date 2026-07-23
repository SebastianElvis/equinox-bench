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

The artifact also exposes a valuable fairness distinction. At the simple
level, allocation needs strong fairness because a resource may be available
only intermittently. The scheduled refinement uses weak fairness after an
explicit ordering step guarantees that an eligible request eventually
remains eligible. Reconstructing that relationship from prose is substantially
harder than writing a TLC-accepted state machine.

The three task scopes reproduce the artifact's behavior. The medium scope has
exactly the official implementation model's 17,701 distinct states and 64,414
generated states.

## Key semantic discriminators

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
  and each message reception use the artifact's weak fairness.
- There is deliberately no request-cancellation transition; the source does
  not define one, and partial return is not rebranded as cancellation.

## Provenance

The task is reconstructed from Stephan Merz's resource-allocator case study in
the MIT-licensed official TLA+ Examples corpus, pinned at commit
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

The operational oracle follows `AllocatorImplementation.tla`: `Request`,
`RReq`, `Schedule`, `Allocate`, `RAlloc`, `Return`, and `RRet` preserve the
source guards and updates under consistently anonymized state names.
`SchedulingAllocator.tla` supplies the resource-sensitive priority rule.
`AllocatorImplementation` refines the scheduling allocator, and
`AllocatorRefinement.tla` proves that the scheduling allocator refines
`SimpleAllocator`.

## License

The official repository states that all examples are licensed under MIT.
The redistributed technical note retains an adjacent complete MIT notice.
New benchmark prose follows the repository's benchmark-data licensing policy.

## References

- [Pinned allocator artifact and all executable modules](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator)
- [Pinned `AllocatorImplementation.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorImplementation.tla)
- [Pinned `SchedulingAllocator.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/SchedulingAllocator.tla)
- [Pinned scheduling-to-simple refinement](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/allocator/AllocatorRefinement.tla)
- [Pinned repository MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE.md)

## Local archival record

The source technical note is archived at
`docs/related-work/2004-merz-tla-resource-allocator-case-study.pdf` with
SHA-256
`6be62940317918bf19dc7f12aa1e4417443b4102fc87313bc91d851b95be3c77`.
Its adjacent `.LICENSE.md` records the complete redistribution notice.
The pinned executable artifact is vendored at
`curation/sources/tlaplus-examples/specifications/allocator/`.
