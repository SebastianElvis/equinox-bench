# Viewstamped Replication: Assume-Mode View Changes

## Summary

This package imports the upstream VSR analysis model in which replicas adopt higher view numbers from view-change messages and start a new view-change round when the start-view-change phase stalls.

## Why selected

It is a genuine semantic VSR variant, not a paraphrase: its view-number update rule and stalled-phase recovery rule differ from the incremental/resend model. This creates a focused but difficult test of view-change guards, quorum messages, and liveness behavior.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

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
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The imported files and all third-party modules are pinned and hashed byte-for-byte. SANY succeeds under TLA+ Tools 1.7.4; the upstream TLC configuration exceeded the 30-second diagnostic cap, so bounded evaluation uses the task sidecar. The source-grounded reconstruction prompt is `prompt_ready`.

**References.**

- [Immutable upstream executable root](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.tla)
- [Immutable upstream configuration](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.cfg)
- [Upstream analysis cited by the module](https://jack-vanlightly.com/analyses/2022/12/20/vr-revisited-an-analysis-with-tlaplus)
- [Viewstamped Replication Revisited paper](https://pmg.csail.mit.edu/papers/vr-revisited.pdf)
- [Pinned upstream repository](https://github.com/Vanlightly/vsr-tlaplus/tree/7566e8af7bb4f5e323bb5601340c7d8192a1fab8)
