# FIFO readers-writers admission

## Summary

Actors enqueue read or write requests in a single FIFO queue. Compatible
readers may be admitted while writers require exclusive access, and active
actors later finish.

## Why selected

This task is an accessible shared-memory anchor that still requires queue
ordering, compatibility, and nontrivial action guards. It provides a bridge
between simple phase machines and harder lock or concurrent-data-structure
tasks.

## Key semantic discriminators

The head request controls admission; writers exclude all other active users;
readers cannot bypass an earlier writer; duplicate requests are constrained;
and finishing changes only the relevant active set. Accepting arbitrary
compatible requests would preserve mutual exclusion but violate FIFO behavior.

## Provenance

The task is adapted from the MIT-licensed official TLA+ Examples corpus,
specifically its FIFO readers-writers lineage. The benchmark prompt, observable
API, bounded configurations, and hidden behavioral evidence are curated for
this evaluation.

## References

- [Official TLA+ ReadersWriters artifacts](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters)
