# Publish-on-ping source and abstraction audit

## Source skeleton

Ajay Singh and Trevor Brown introduce publish-on-ping (POP) as a way to move
reservation publication and its fence off the ordinary traversal path. The
PPoPP 2025 paper defines HazardPtrPOP, HazardEraPOP, and EpochPOP and provides
an archival evaluated C++ artifact.

The benchmark task selects HazardPtrPOP's publication protocol, not the
paper's performance evaluation and not EpochPOP's dual epoch/pointer
reclamation policy.

Primary sources:

- Paper DOI: https://doi.org/10.1145/3710848.3710890
- arXiv manuscript: https://arxiv.org/abs/2501.04250
- Evaluated artifact: https://doi.org/10.5281/zenodo.14219155

## Operational facts retained

The finite model retains the ordering in Algorithms 1 and 2:

1. a reader records a pointer in a private reservation slot;
2. a reclaimer records each publication counter;
3. it pings participating threads;
4. each handler copies private reservations to shared slots and then
   increments its publication counter;
5. the reclaimer waits for a post-snapshot increment from every target; and
6. it frees only retired nodes absent from the completed publication view.

The model also retains the paper's important distinction from neutralization:
publication neither restarts the recipient nor clears its reservation.

## Finite model boundary

- Sequentially consistent atomic actions replace C++ atomics, fences, signal
  delivery, and scheduler details.
- One private/shared reservation slot replaces `MAX_HP` slots.
- Per-thread sets replace ordered retire lists; frequency thresholds and
  batching affect performance rather than the selected safety boundary.
- Bounded monotone counters never wrap. `RoomForAnotherScan` reserves enough
  remaining counter capacity for every already-pending and newly introduced
  acknowledgement, so the finite bound cannot manufacture a stuck scan.
- Per-requester wait sets make acknowledgement ownership explicit. One
  `PublishOnPing` answers one pending requester; OS-level coalescing is not
  modeled.
- The source pseudocode signals other threads. The finite task copies the
  requester's own private slot directly at scan start, without a signal, so
  ownership of the requester's reservation is explicit and conservative.
- Nodes are never reused. ABA and allocator behavior are outside this task.

## Claims deliberately excluded

The task makes no throughput, speedup, memory-footprint, asymptotic
robustness, or real-time signal-delivery claim. The paper's Assumption 1
(bounded-time publication after ping) is represented only by explicit weak
fairness in `Spec`; the unfair configurations retain the corresponding
counterexample lassos.

## Source-model risks

- Real signal coalescing can satisfy multiple concurrent reclaimers with one
  handler invocation. The task uses one acknowledgement action per requester,
  preserving the safety ordering while avoiding an OS-specific delivery
  model.
- A shared slot may retain a stale pointer after a reader clears privately.
  This is conservative and intentionally observable; a later ping refreshes
  the shared slot.
- The source uses validation when acquiring a pointer. The task abstracts the
  data-structure read/validation pair to `Protect(t,n)` enabled only while
  `n` is live. The benchmark therefore evaluates the POP handshake, not a
  particular concurrent container.

## Review status

- Structured prompt and exact observable API: authored.
- Oracle independently encoded in direct TLA+: authored.
- Genuine PlusCal transition system: translated successfully.
- Hidden evaluator API audit: passed.
- Positive/negative trace corpus: 20/20, all machine replayed.
- Mutants: 12 concrete SANY-valid submissions, all killed without evaluator
  timeouts in a serial uncontended run.
