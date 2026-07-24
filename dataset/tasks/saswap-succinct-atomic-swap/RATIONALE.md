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
safety and liveness. The upstream project supplies the complete model,
dependency closure, finite config, operational documentation, and explicit
specification license. The repository history is from 2020 and identifies a
human author.

No transition, property, or finite bound was added for this benchmark package.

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

The package copies `MC.tla`, `SASwap.tla`, `HyperProperties.tla`,
`SASwap.cfg`, `README.md`, `COPYING`, `SPECIFICATION_LICENSE`, and
`SOFTWARE_LICENSE` byte-for-byte. Their hashes are recorded in
`task.yaml`.

**References.**

- [Pinned repository](https://github.com/dgpv/SASwap_TLAplus_spec/tree/82674da3f5d5d8c06a9e1ea8c79a23f25191566d)
- [Executable checker root](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/MC.tla)
- [Protocol specification](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.tla)
- [TLC configuration](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.cfg)
- [Operational README](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/README.md)
- [Original protocol post](https://lists.linuxfoundation.org/pipermail/bitcoin-dev/2020-May/017846.html)
- [Specification license notice](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/COPYING)
- [CC BY-SA 4.0 text](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SPECIFICATION_LICENSE)
