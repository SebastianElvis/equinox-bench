# Abortable queue lock with neighbor repair

## Summary

Threads enqueue in FIFO order to acquire one shared lock. A waiting thread has a
bounded patience budget and may time out. Cancellation is not an atomic
deletion: the departing thread first repairs its predecessor and successor
links in separate steps, then detaches. The lock holder may hand ownership to
the next surviving waiter.

## Why selected

This is an expert shared-memory concurrency task with two interacting
subprotocols: FIFO lock handoff and timeout-driven queue repair. A plausible
specification can preserve mutual exclusion while still being behaviorally
wrong by granting a cancelled waiter, losing the tail, repairing only one
neighbor, allowing the head to time out instead of acquiring, or violating FIFO
order. Those errors are difficult to expose through invariant checking alone
and are well suited to trace and mutant discrimination.

## Key semantic discriminators

The queue contains the owner and all live waiters; only the first waiter can be
granted when the lock is free; a non-eligible waiter spends its finite budget
before requesting timeout; predecessor and successor links are repaired
separately; shared-link operations pause while a cancellation repair is
in-flight; and a release either frees the lock or grants exactly the first
surviving successor.

## Provenance

The lineage is the MCS-style queue try-lock with timeout introduced by Michael
L. Scott and William N. Scherer III at PPoPP 2001. The authors publish both the
paper and operational pseudocode. This benchmark task is a newly authored
finite abstraction: it preserves the paper's FIFO enqueue, local predecessor /
successor links, timeout, leaving state, neighbor repair, tail repair, and
handoff distinctions, but does not copy code or claim instruction-level
equivalence.

The paper and author pseudocode are copyrighted by their authors/ACM. An
author-hosted PDF is archived under `docs/related-work` for private curation but
is not part of the redistributable task package; release counsel must decide
whether to omit that research copy. The new prompt and curation text follow the
benchmark's CC BY 4.0 policy; the new oracle and evaluator modules follow its
Apache-2.0 policy.

## References

- [Scott and Scherer, “Scalable Queue-Based Spin Locks with Timeout,” PPoPP 2001 (author-hosted PDF)](https://www.cs.rochester.edu/u/scott/papers/2001_PPoPP_Timeout.pdf)
- [Author-hosted CLH and MCS timeout pseudocode](https://www.cs.rochester.edu/research/synchronization/pseudocode/timeout.html)
- [ACM DOI: 10.1145/568014.379566](https://doi.org/10.1145/568014.379566)
- [DBLP venue record](https://dblp.org/rec/conf/ppopp/ScottS01)
