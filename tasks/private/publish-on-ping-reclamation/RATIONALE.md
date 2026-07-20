# Publish-on-ping reclamation

## Summary

This expert task asks an agent to formalize a finite operational abstraction
of HazardPtrPOP. Readers keep a single reservation private. A reclaimer first
records every publication counter, then pings the other threads, waits for
post-snapshot publications, and frees only nodes absent from the completed
publication snapshot.

## Why selected

Publish-on-ping has a compact interface but a difficult correctness boundary:
a private reservation is intentionally invisible until an asynchronous signal
handler both copies it to shared state and increments a counter. Correctness
depends on the ordering of counter collection, publication, acknowledgement,
and reclamation. The task therefore distinguishes a behaviorally faithful
formalization from a conventional eager hazard-pointer model or a model that
mistakes ping delivery for publication.

The finite abstraction keeps one reservation slot per thread, bounded
monotone counters, no address reuse, and explicit per-reclaimer wait sets.
It does not model POSIX implementation details, weak-memory instructions,
allocator reuse, performance, or the paper's empirical bounded-response
assumption. Liveness is conditional on the task's explicit weak fairness.

## Key semantic discriminators

- `Protect` changes only private state; it does not publish.
- A scan snapshots counters before issuing pings.
- The reclaimer publishes its own reservation as part of scan start.
- A target acknowledges only after copying its current private reservation.
- Concurrent scans keep distinct counter snapshots and wait sets.
- Reclamation cannot begin until every requested publication is acknowledged.
- A completed scan reclaims every unprotected node owned by that reclaimer,
  but retains protected nodes for a later scan.
- Signal handling publishes without restarting or clearing the target.
- Counters are bounded and never wrap.

The self-publication step is an explicit finite-model choice: the paper's
pseudocode signals other threads, while this model directly copies the
requester's own slot at scan start so its reservation cannot be lost between
the data-structure abstraction and the reclamation protocol.

## References

- Ajay Singh and Trevor Brown, *Publish on Ping: A Better Way to Publish
  Reservations in Memory Reclamation for Concurrent Data Structures*,
  PPoPP 2025, DOI:
  https://doi.org/10.1145/3710848.3710890
- arXiv record and author manuscript:
  https://arxiv.org/abs/2501.04250
- Archival evaluated artifact, Zenodo v1:
  https://doi.org/10.5281/zenodo.14219155
- Local reviewed paper:
  `docs/related-work/2025-singh-brown-publish-on-ping-ppopp.pdf`

## Provenance

The paper and its Zenodo-evaluated C++ implementation ground the transition
facts, but the bounded TLA+ oracle, prompt, traces, and mutants are newly
authored. The task is therefore classified `new_oracle`, not
`artifact_backed`.
