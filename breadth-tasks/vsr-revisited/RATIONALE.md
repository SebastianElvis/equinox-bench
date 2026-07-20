# Viewstamped Replication Revisited

## What it is

This package imports Jack Vanlightly's executable TLA+ model of the normal-operation, view-change, state-transfer, and recovery portions of Viewstamped Replication Revisited. The upstream author explicitly records protocol defects and modeling limits in the module.

## Why it is chosen

It contributes a mature, independently authored state-machine-replication lineage whose view changes and state transfer are substantially richer than single-decree consensus. Those interacting phases make it useful for evaluating whether an NL-to-TLA+ agent preserves operational detail rather than producing generic consensus.

## References

- [Immutable upstream executable root](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/VSR.tla)
- [Immutable upstream configuration](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/vsr-revisited/paper/VSR.cfg)
- [Immutable upstream project documentation](https://github.com/Vanlightly/vsr-tlaplus/blob/7566e8af7bb4f5e323bb5601340c7d8192a1fab8/README.md)
- [Viewstamped Replication Revisited paper](https://pmg.csail.mit.edu/papers/vr-revisited.pdf)
- [Pinned upstream repository](https://github.com/Vanlightly/vsr-tlaplus/tree/7566e8af7bb4f5e323bb5601340c7d8192a1fab8)

## Artifact and prompt status

The artifact importer copied the root, dependency closure, upstream configuration, documentation, and license byte-for-byte from pinned revisions. SANY succeeds under TLA+ Tools 1.7.4; the benchmark records the upstream model's undefined `client_vars` successor-state defect and evaluates through a validated bounded sidecar. The source-grounded reconstruction prompt is `prompt_ready`.
