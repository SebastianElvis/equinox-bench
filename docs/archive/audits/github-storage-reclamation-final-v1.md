# Final GitHub audit: storage and memory reclamation

Date: 2026-07-21

## Result

This search found strict upstream replacements for both open slots:

| Use | Upstream model | Why it is ready | Fresh TLC result |
|---|---|---|---|
| Transaction/storage slot | [Succinct Atomic Swap](https://github.com/dgpv/SASwap_TLAplus_spec/tree/82674da3f5d5d8c06a9e1ea8c79a23f25191566d) | Distributed transaction with two blockchains, timelocks, secrets, aborts, safety invariants, and liveness | 26,475 generated, 18,890 distinct, depth 33, 60 s |
| Memory-reclamation slot | [Lock-free skip list](https://github.com/stephanfr/minimalstdlib/tree/2602e4eb394ce4644a4d50c786228a18ffe01a3b/tlaplus/lockfree_skiplist) | Explicit read epochs, nested readers, retirement, full unlinking, epoch lag, reclaim guards, safety, and liveness | Safety: 12,487 distinct, depth 55, 1 s. Liveness: 469 distinct, depth 31, 1 s |
| Transaction/storage reserve | [SQLite WAL transactions](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx) | Official project model with snapshots, five connections, single-writer locking, and four semantic invariants | 16,473,921 generated, 1,750,336 distinct, depth 24, 29 s |
| Concurrent-data-structure reserve | [Real-time double buffer](https://github.com/cactusdynamics/cactus-rt/tree/1ac871c818d4698684461e9fdbb6555c59cf549b/tla/double_buffer/original) | Reader/writer interleavings expose torn data, stale reads, and repeated slot exchange | 9,026 generated, 4,904 distinct, depth 48, 1 s |

All runs used unchanged upstream TLA+ files and unchanged upstream configs. No
transition, invariant, dependency, or finite scope was added by this benchmark.

## Why these checks are required

The checklist and its reasons are in [Source admission rules](../SOURCE-ADMISSION.md).
In short:

- A clear license is needed because public GitHub access alone does not allow redistribution.
- A pinned root and full dependency graph make the oracle reproducible.
- An upstream finite config prevents us from choosing a scope that hides behavior.
- A meaningful upstream property gives evidence about intended semantics.
- Operational prose lets a curator write an NL prompt without copying TLA+ structure.
- A fresh SANY/TLC run catches stale translations, missing modules, and unusable state spaces.
- Independent lineages stop small variants from inflating the task count.
- No benchmark-authored protocol repair keeps the oracle attributable to upstream work.

Admission is an AND rule. A candidate that misses one required check is not ready,
even when it would fill a quota.

## Notes on the two primary choices

### Succinct Atomic Swap

The README explains the protocol source, actors, timelocks, secrets, terminal
outcomes, properties, and known limits. `COPYING` clearly assigns CC BY-SA 4.0
to the specifications and other non-software files. The full history predates
modern coding agents and has no AI co-author marker.

The checked config enables eight protocol safety invariants and
`ContractEventuallyFinished`. This is a good distributed transaction task,
not only a syntax exercise.

### Lock-free skip-list reclamation

The upstream README maps the model to the C++ control flow. It explains
soft deletion, physical unlinking, nested reader-depth tracking, epoch
snapshots, epoch advance, the caller exemption, epoch lag, and reclamation.
The model checks both safety and fairness-based progress with small committed
configs.

The abstraction uses keys as node identities, so the task prompt must preserve
the README's note that a retired old node and a new node may share one key.
This is an upstream abstraction, not a benchmark repair.

## Important rejections

- [Kovan](https://github.com/vertexclique/kovan/tree/e9e75bd23eb72844272eb23128e9ccf2af2fdaf1) has strong reclamation prose and safety, but its exact config exceeded 120 seconds.
- The minimalstdlib lock-free allocator also exceeded 180 seconds even with its committed small config.
- [concurrent-collections](https://github.com/phdye/concurrent-collections/tree/d601dae31a033d69692df3268cad34cf73609198) has useful SMR models, but no committed config and no root license.
- The cactus CAS reclamation model has no committed config. The separate double-buffer model is admitted only as a concurrent-data-structure reserve.
- Whisperer and Runloom have explicit Claude co-author markers in relevant history, so they are excluded from this source-only pool.
- The Promscale cache model has a stale PlusCal translation warning and exceeded the runtime limit.

The complete machine-readable evidence, hashes, immutable links, and rejection
codes are in
[`registry/github-audit-storage-reclamation-final-v1.yaml`](../../registry/github-audit-storage-reclamation-final-v1.yaml).

## Remaining reserve gap

This pass did not find a new persistent or recoverable shared-memory task that
passed every strict gate. Existing accepted recovery sources should remain the
reserve for that category. We should not fill it with a new model that lacks an
upstream config, license, or runtime evidence.
