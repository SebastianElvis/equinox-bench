# Succinct atomic swap

## Summary

This task models an atomic asset swap between Alice and Bob. It includes a
UTXO transaction graph, signatures, secrets, absolute and relative timelocks,
a mempool, direct miner delivery, fee bumping, aborts, timeouts, and irrational
participant behavior.

## Why selected

This is a good distributed transaction task because correctness depends on
several interacting mechanisms. An agent must model protocol phases,
conflicting spends, information release, deadlines, block production, and both
safety and liveness. The source project supplies the complete model,
dependency closure, finite config, operational documentation, and explicit
specification license. The repository history is from 2020 and identifies a
human author.

No transition, property, or finite bound was added for this benchmark package.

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

The package copies `MC.tla`, `SASwap.tla`, `HyperProperties.tla`,
`SASwap.cfg`, `README.md`, `COPYING`, `SPECIFICATION_LICENSE`, and
`SOFTWARE_LICENSE` byte-for-byte. Their hashes are recorded in
`hidden-eval-data/manifest.yaml`.

**References.**

- [Pinned repository](https://github.com/dgpv/SASwap_TLAplus_spec/tree/82674da3f5d5d8c06a9e1ea8c79a23f25191566d)
- [Executable checker root](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/MC.tla)
- [Protocol specification](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.tla)
- [TLC configuration](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.cfg)
- [Operational README](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/README.md)
- [Original protocol post](https://lists.linuxfoundation.org/pipermail/bitcoin-dev/2020-May/017846.html)
- [Specification license notice](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/COPYING)
- [CC BY-SA 4.0 text](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SPECIFICATION_LICENSE)
