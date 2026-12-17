# BookKeeper ledger recovery

## Summary

This source specification specifies a BookKeeper ledger with multiple storage
servers, an original writer, fencing, recovery reads, write-back, metadata
closure, ensemble changes, and failures. It models the full recovery protocol,
not only a WAL durability invariant.

## Why selected

The module is a mature, specialist-authored protocol model with a committed
TLC configuration and unusually detailed recovery documentation. It is useful
for hard NL-to-TLA+ evaluation because a candidate must preserve interacting
quorums, message races, fencing, recovery phases, and ledger metadata.

Taxonomy caveat: BookKeeper is a distributed replicated-log recovery protocol,
not a shared-memory recoverable object. It is a breadth substitute until a
qualified persistent-memory TLA+/PlusCal module replaces it.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

The curator has not recorded task-specific near-miss behavior. Treat this omission as a curation gap. Machine records alone do not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic only. It does not define the protocol.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The package pins `https://github.com/Vanlightly/bookkeeper-tlaplus` at revision `fe199dc717b5723f5308aca74eda6ab3b03917e5`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned source root](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.tla)
- [Pinned source configuration](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.cfg)
- [Pinned protocol and recovery documentation](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/README.md)
- [Pinned MIT license](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/LICENSE)
