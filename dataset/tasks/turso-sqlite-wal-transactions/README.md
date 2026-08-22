# Selection rationale

## Summary

This rationale describes the `turso-sqlite-wal-transactions` task package. The scored prompt defines the reconstruction task when the task definition is ready.

## Why selected

- It is an exact model from an active database implementation project, not a
  benchmark-authored protocol.
- It tests shared-state concurrency and transaction snapshots instead of
  adding another consensus protocol.
- Its seven action types contain important distinctions: a direct write start
  differs from a read upgrade, and a write commit differs from a rollback.
- The stale-snapshot upgrade guard is a small but important behavior detail.
- The source config checks single-writer safety, lock ownership, and two
  forms of snapshot validity over five connections and eight versions.
- Its finite state graph is large enough to exercise the checker but completed
  in the source audit under the benchmark's generous resource profile.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

This task does not model crashes, checkpointing, disk behavior, or liveness.
It is useful because it has exact executable source behavior, not because it
covers the full SQLite implementation.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The package pins `https://github.com/tursodatabase/turso` at revision `5e17d8ea0287de98f08b3cee11afbeab78530348`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source directory](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx)
- [Pinned model](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.tla)
- [Pinned configuration](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.cfg)
- [Pinned documentation](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/README.md)
- [Pinned license](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/LICENSE.md)
