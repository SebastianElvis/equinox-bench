# Selection rationale

## Summary

This dossier records the `turso-sqlite-wal-transactions` task package. The scored prompt defines the reconstruction task when the task definition is ready.

## Why selected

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

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

This task does not model crashes, checkpointing, disk behavior, or liveness.
It is useful because it has exact executable upstream semantics, not because it
covers the full SQLite implementation.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/tursodatabase/turso` at revision `5e17d8ea0287de98f08b3cee11afbeab78530348`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source directory](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx)
- [Pinned model](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.tla)
- [Pinned configuration](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.cfg)
- [Pinned documentation](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/README.md)
- [Pinned license](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/LICENSE.md)
