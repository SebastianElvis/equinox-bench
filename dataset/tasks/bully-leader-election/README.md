# bully-leader-election

## Summary

This is a PlusCal model of the Bully election algorithm. The old highest-ID
leader is failed, more peers may also be failed, and a live initiator starts an
election through election, OK, and leader messages.

## Why selected

The model combines failures, ordered identities, message handling, timeout
abstraction, weak fairness, and a real liveness property. Its exact five-peer
config finishes inside the source-screening limit. The task adds a useful
election family without changing the source specification.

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
| `task_definition` | `unknown` | the task definition has no prompt-to-source audit. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
- `task_definition` is `unknown`: the task definition has no prompt-to-source audit.
<!-- tlacurator:gaps:end -->

## Source record

The source importer copied the model, config, report, and license byte for byte. The
prompt preserves the exact source state, actions, fairness, and property.

**References.**

- [Pinned repository](https://github.com/polikow/bully_election/tree/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44)
- [PlusCal and TLA+ model](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.tla)
- [TLC configuration](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.cfg)
- [Protocol report](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/bully.pdf)
- [MIT license](https://github.com/polikow/bully_election/blob/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44/LICENSE)
