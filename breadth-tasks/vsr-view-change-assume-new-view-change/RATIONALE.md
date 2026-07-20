# Viewstamped Replication: Assume-Mode View Changes

## What it is

This package imports the upstream VSR analysis model in which replicas adopt higher view numbers from view-change messages and start a new view-change round when the start-view-change phase stalls.

## Why it is chosen

It is a genuine semantic VSR variant, not a paraphrase: its view-number update rule and stalled-phase recovery rule differ from the incremental/resend model. This creates a focused but difficult test of view-change guards, quorum messages, and liveness behavior.

## References

- [Immutable upstream executable root](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.tla)
- [Immutable upstream configuration](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.cfg)
- [Upstream analysis cited by the module](https://jack-vanlightly.com/analyses/2022/12/20/vr-revisited-an-analysis-with-tlaplus)
- [Viewstamped Replication Revisited paper](https://pmg.csail.mit.edu/papers/vr-revisited.pdf)
- [Pinned upstream repository](https://github.com/Vanlightly/vsr-tlaplus/tree/7566e8af7bb4f5e323bb5601340c7d8192a1fab8)

## Artifact and prompt status

The imported files and all third-party modules are pinned and hashed byte-for-byte. SANY succeeds under TLA+ Tools 1.7.4; the upstream TLC configuration exceeded the 30-second diagnostic cap, so bounded evaluation uses the task sidecar. The source-grounded reconstruction prompt is `prompt_ready`.
