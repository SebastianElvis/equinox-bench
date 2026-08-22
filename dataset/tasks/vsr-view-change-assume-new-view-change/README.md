# Viewstamped Replication: Assume-Mode View Changes

## Summary

This package imports the source VSR analysis model in which replicas adopt higher view numbers from view-change messages and start a new view-change round when the start-view-change phase stalls.

## Why selected

It is a genuine behavior VSR variant, not a paraphrase: its view-number update rule and stalled-phase recovery rule differ from the incremental/resend model. This creates a focused but difficult test of view-change guards, quorum messages, and liveness behavior.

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

The imported files and all third-party modules are pinned and hashed byte-for-byte. SANY succeeds under TLA+ Tools 1.7.4; the source TLC configuration exceeded the 30-second diagnostic cap, so bounded evaluation uses the task behavior comparison configuration. The reconstruction prompt is based on the source documentation and is `prompt_ready`.

**References.**

- [Immutable source executable root](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.tla)
- [Immutable source configuration](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.cfg)
- [source analysis cited by the module](https://jack-vanlightly.com/analyses/2022/12/20/vr-revisited-an-analysis-with-tlaplus)
- [Viewstamped Replication Revisited paper](https://pmg.csail.mit.edu/papers/vr-revisited.pdf)
- [Pinned source repository](https://github.com/Vanlightly/vsr-tlaplus/tree/7566e8af7bb4f5e323bb5601340c7d8192a1fab8)
