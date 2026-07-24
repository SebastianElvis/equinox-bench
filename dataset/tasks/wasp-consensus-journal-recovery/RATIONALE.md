# wasp-consensus-journal-recovery

## Summary

This model checks how a lagging consensus replica catches up after seeing
enough matching log-index reports. It also models quorum-based journal advance
and a changing set of correct replicas.

## Why selected

The task has quorum recovery, dynamic failure membership, weak fairness, and a
real termination property. Its exact four-node model reaches 66,240 distinct
states in 18 seconds. The source and config were added to the Wasp repository
by a human author in 2022. We add no state transition, property, or bound.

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
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `task_definition` | `unknown` | the observable interface is missing. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The package pins `https://github.com/iotaledger/wasp-legacy` at revision `856bf7f214ebd3d95c737cfdf45db9d16afd02f3`. The manifest records imported paths, hashes, and license data.

**References.**

- [Pinned repository](https://github.com/iotaledger/wasp-legacy/tree/856bf7f214ebd3d95c737cfdf45db9d16afd02f3)
- [Executable model](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal.tla)
- [TLC configuration](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/packages/chain/WaspChainConsensusJournal_N4F1.cfg)
- [Authorship commit](https://github.com/iotaledger/wasp-legacy/commit/01f7c058de6d0321e499dec2ad9c5503b2194cf7)
- [Apache-2.0 license](https://github.com/iotaledger/wasp-legacy/blob/856bf7f214ebd3d95c737cfdf45db9d16afd02f3/LICENSE)

The importer copied the upstream files byte-for-byte. This is a recovery and
termination task, not a Byzantine agreement task.
