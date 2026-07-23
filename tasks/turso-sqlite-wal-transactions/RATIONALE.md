# Selection rationale

## Why this task was chosen

- It is an exact model from an active database implementation project, not a
  benchmark-authored protocol.
- It tests shared-state concurrency and transaction snapshots instead of
  adding another consensus protocol.
- Its seven action types contain important distinctions: a direct write start
  differs from a read upgrade, and a write commit differs from a rollback.
- The stale-snapshot upgrade guard is a small but important semantic detail.
- The upstream config checks single-writer safety, lock ownership, and two
  forms of snapshot validity over five connections and eight versions.
- Its finite state graph is large enough to exercise the checker but completed
  in the source audit under the benchmark's generous resource profile.

## Lineage and classification

The independent lineage is `sqlite-wal-single-writer-transactions`. The task is
classified as concurrent transaction synchronization. It may replace a task
from another category under the benchmark's source-readiness-first quota
policy.

## Limits

This task does not model crashes, checkpointing, disk behavior, or liveness.
It is useful because it has exact executable upstream semantics, not because it
covers the full SQLite implementation.

## References

- [Pinned source directory](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx)
- [Pinned model](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.tla)
- [Pinned configuration](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.cfg)
- [Pinned documentation](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/README.md)
- [Pinned license](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/LICENSE.md)
