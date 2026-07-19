# FIFO readers-writers source and rights audit

## Primary source

- [Pinned official TLA+ ReadersWriters artifact directory](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ReadersWriters).
- [Pinned TLA+ Examples MIT license](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/LICENSE).

## Relationship to the source

The benchmark is a newly curated bounded FIFO admission abstraction. Actors
place read and write requests in one persistent sequence. Only the head may be
admitted; readers may overlap, a writer requires exclusivity, and finishing
removes only the selected active actor. The benchmark exposes a compact API
and adds explicit weak-fairness and recurrent-service diagnostics.

## Why selected

This is an accessible shared-memory anchor, but mutual exclusion alone is
insufficient to solve it. Near-miss models can remain safe while admitting the
tail, prepending later requests, serializing all readers, retaining an admitted
head, or clearing peer readers during finish. Each error has a short
machine-validated witness.

## Rights and disposition

The source corpus is MIT licensed. The prompt is new CC BY 4.0 benchmark text;
the oracle, PlusCal realization, traces, mutants, and evaluator evidence are
new Apache-2.0 material. The semantics are frozen at task digest
`sha256:a18d33e7148aead6fb5dbd22b95a6a6ae0b5c0fa3134edcd5944b1604036bd59`,
pending independent Expert B review.
