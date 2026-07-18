# Reusable two-turnstile barrier

## Summary

Threads repeatedly rendezvous through two semaphore-like turnstiles. A shared
lock protects arrival and departure accounting; the last arrival opens the
entry gate and the last departure opens the exit gate for the next generation.

## Why selected

Reusable barriers are a compact but demanding concurrency lineage. Correctness
depends on split critical sections, exact permit accounting, and separation of
successive generations. A one-shot barrier or an atomic all-arrived abstraction
does not reproduce the observable behavior required here.

## Key semantic discriminators

Only the lock owner may change the count; gates open exactly once with one
permit per thread; all entry permits drain before the exit gate opens; no
thread completes a round before every thread has arrived; and a fast thread may
start the next round while slower threads drain the prior exit gate without
mixing generations.

## Provenance

The task is adapted from the MIT-licensed reusable barrier specification in the
official TLA+ Examples corpus, originally associated with a University of Liège
master's thesis. The structured prompt, bounded API, oracle, witnesses, liveness
cases, and mutants are benchmark-specific curation.

## References

- [Official TLA+ barrier artifacts](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/barriers)
