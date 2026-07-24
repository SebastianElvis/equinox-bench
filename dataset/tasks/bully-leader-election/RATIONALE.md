# bully-leader-election

## Summary

This is a PlusCal model of the Bully election algorithm. The old highest-ID
leader is failed, more peers may also be failed, and a live initiator starts an
election through election, OK, and leader messages.

## Why selected

The model combines failures, ordered identities, message handling, timeout
abstraction, weak fairness, and a real liveness property. Its exact five-peer
config finishes inside the source-screening limit. The task adds a useful
election family without changing the upstream model.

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
| `semantic_validation` | `unknown` | semantic validation evidence is not present. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `task_definition` is `unknown`: the observable interface is missing.
- `semantic_validation` is `unknown`: semantic validation evidence is not present.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied the model, config, report, and license byte for byte. The
prompt preserves the exact source state, actions, fairness, and property.

**References.**

- [Pinned repository](https://github.com/polikow/bully_election/tree/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44)
- [PlusCal and TLA+ model](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.tla)
- [TLC configuration](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.cfg)
- [Protocol report](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.pdf)
- [MIT license](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/LICENSE)
