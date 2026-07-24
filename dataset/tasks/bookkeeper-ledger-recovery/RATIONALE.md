# BookKeeper ledger recovery

## Summary

This upstream model specifies a BookKeeper ledger with multiple storage
servers, an original writer, fencing, recovery reads, write-back, metadata
closure, ensemble changes, and failures. It models the full recovery protocol,
not only a WAL durability invariant.

## Why selected

The artifact is a mature, specialist-authored protocol model with a committed
TLC configuration and unusually detailed recovery documentation. It is useful
for hard NL-to-TLA+ evaluation because a candidate must preserve interacting
quorums, message races, fencing, recovery phases, and ledger metadata.

Taxonomy caveat: BookKeeper is a distributed replicated-log recovery protocol,
not a shared-memory recoverable object. It is a breadth substitute until a
qualified persistent-memory TLA+/PlusCal artifact replaces it.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `task.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/Vanlightly/bookkeeper-tlaplus` at revision `fe199dc717b5723f5308aca74eda6ab3b03917e5`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned upstream root](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.tla)
- [Pinned upstream configuration](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/BookKeeperProtocol.cfg)
- [Pinned protocol and recovery documentation](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/README.md)
- [Pinned MIT license](https://github.com/Vanlightly/bookkeeper-tlaplus/blob/fe199dc717b5723f5308aca74eda6ab3b03917e5/LICENSE)
