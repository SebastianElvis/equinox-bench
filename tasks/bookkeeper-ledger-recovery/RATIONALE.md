# BookKeeper ledger recovery

## What it is

This upstream model specifies a BookKeeper ledger with multiple storage
servers, an original writer, fencing, recovery reads, write-back, metadata
closure, ensemble changes, and failures. It models the full recovery protocol,
not only a WAL durability invariant.

## Why it is chosen

The artifact is a mature, specialist-authored protocol model with a committed
TLC configuration and unusually detailed recovery documentation. It is useful
for hard NL-to-TLA+ evaluation because a candidate must preserve interacting
quorums, message races, fencing, recovery phases, and ledger metadata.

Taxonomy caveat: BookKeeper is a distributed replicated-log recovery protocol,
not a shared-memory recoverable object. It is a breadth substitute until a
qualified persistent-memory TLA+/PlusCal artifact replaces it.

## References

- [Pinned upstream root](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.tla)
- [Pinned upstream configuration](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.cfg)
- [Pinned protocol and recovery documentation](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/README.md)
- [Pinned MIT license](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/LICENSE)
