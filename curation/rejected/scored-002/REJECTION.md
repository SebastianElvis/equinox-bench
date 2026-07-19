# Rejected candidate: bounded tagged-slot FIFO

## Candidate

This candidate was derived from Ruslan Nikolaev's DISC 2019 bounded
multi-producer, multi-consumer FIFO. The algorithm combines fetch-and-add
reservations, a twice-capacity physical ring, cycle-tagged reuse, safety
metadata, threshold-based empty evidence, and tail catch-up.

It was selected because a plausible NL-to-TLA+ model can easily confuse
reservation with publication, omit the ABA cycle or safety bit, treat an early
empty observation as authoritative, or strengthen global lock-freedom into
per-thread wait-freedom.

## Rejection

The first oracle draft was rejected before freeze. Its projected `contents`
history removed a value only when a dequeue reached its physical consume
action. In the source algorithm, however, an earlier pending dequeue may own
the next published value in a linearization extension. A later dequeue can
therefore return empty even while that earlier operation has not completed.
The draft could admit the source-valid physical execution but still leave the
value in `contents`, making its FIFO/cardinality invariants and trace oracle
incoherent.

This is not a cosmetic missing guard. Repair requires a source-justified
abstract ownership/history relation for pending dequeues. The draft task,
oracle, and golden submission were therefore deleted instead of being retained
under `tasks/private`. A future reconstruction may reuse the audited source
dossier, but it must receive a new task ID and pass the abstraction-soundness
audit from scratch.

## Sources and retained evidence

- [DISC 2019 paper](https://doi.org/10.4230/LIPIcs.DISC.2019.28)
- [arXiv record](https://arxiv.org/abs/1908.04511)
- [Pinned implementation artifact](https://github.com/rusnikola/lfqueue/tree/708c0052872950dcb15b487fa7a5dd77ce2a2746)
- [Pinned audited source](https://github.com/rusnikola/lfqueue/blob/708c0052872950dcb15b487fa7a5dd77ce2a2746/lfring_cas1.h)

The archived paper has SHA-256
`b95b5246c45c3240d5de40d4bc61b6fd1d0b05332d6be12239b18f161505c927`.
The audited `lfring_cas1.h` has SHA-256
`c5cc1071ce7422b9226a59bab3353324e5bdf53ca61d23abacf9490ee9150f71`
and retains its dual BSD-2-Clause/MIT notice.
