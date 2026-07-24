# Turso SQLite WAL transactions

## What this task is

This task asks an agent to reconstruct a bounded model of SQLite WAL-mode
transactions. It covers concurrent readers, one exclusive writer, snapshot
versions, read-to-write upgrades, commit, and rollback.

## Source status

The model, finite TLC configuration, short upstream documentation, and license
are copied byte-for-byte from commit
`5e17d8ea0287de98f08b3cee11afbeab78530348`. The package is source-ready. It is
not semantically calibrated until the pinned model is connected to the exact
bidirectional evaluator.

## References

- [Pinned repository](https://github.com/tursodatabase/turso/tree/5e17d8ea0287de98f08b3cee11afbeab78530348)
- [SQLite WAL transaction model](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.tla)
- [Exact finite configuration](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/SqliteTx.cfg)
- [Upstream task documentation](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/tlaplus/sqlite-tx/README.md)
- [MIT license](https://github.com/tursodatabase/turso/blob/5e17d8ea0287de98f08b3cee11afbeab78530348/LICENSE.md)
