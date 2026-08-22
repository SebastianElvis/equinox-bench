# Viewstamped Replication Revisited

## Summary

This package imports Jack Vanlightly's executable TLA+ model of the normal-operation, view-change, state-transfer, and recovery portions of Viewstamped Replication Revisited. The source author explicitly records protocol defects and modeling limits in the module.

## Why selected

It contributes a mature, independently authored state-machine-replication lineage whose view changes and state transfer are substantially richer than single-decree consensus. Those interacting phases make it useful for evaluating whether an NL-to-TLA+ agent preserves operational detail rather than producing generic consensus.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement `task-input/interface.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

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

The source importer copied the root, dependency closure, source configuration, documentation, and license byte-for-byte from pinned revisions. SANY succeeds under TLA+ Tools 1.7.4; the benchmark records the source specification's undefined `client_vars` successor-state defect and evaluates through a validated bounded behavior comparison configuration. The reconstruction prompt is based on the source documentation and is `prompt_ready`.

**References.**

- [Immutable source executable root](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/VSR.tla)
- [Immutable source configuration](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/VSR.cfg)
- [Immutable source project documentation](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/README.md)
- [Viewstamped Replication Revisited paper](https://pmg.csail.mit.edu/papers/vr-revisited.pdf)
- [Pinned source repository](https://github.com/Vanlightly/vsr-tlaplus/tree/7566e8af7bb4f5e323bb5601340c7d8192a1fab8)
