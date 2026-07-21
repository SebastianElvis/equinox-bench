# Succinct atomic swap

## What it is

This task models an atomic asset swap between Alice and Bob. It includes a
UTXO transaction graph, signatures, secrets, absolute and relative timelocks,
a mempool, direct miner delivery, fee bumping, aborts, timeouts, and irrational
participant behavior.

## Why it is chosen

This is a good distributed transaction task because correctness depends on
several interacting mechanisms. An agent must model protocol phases,
conflicting spends, information release, deadlines, block production, and both
safety and liveness. The upstream project supplies the complete model,
dependency closure, finite config, operational documentation, and explicit
specification license. The repository history is from 2020 and identifies a
human author.

No transition, property, or finite bound was added for this benchmark package.

## References

- [Pinned repository](https://github.com/dgpv/SASwap_TLAplus_spec/tree/82674da3f5d5d8c06a9e1ea8c79a23f25191566d)
- [Executable checker root](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/MC.tla)
- [Protocol specification](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.tla)
- [TLC configuration](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SASwap.cfg)
- [Operational README](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/README.md)
- [Original protocol post](https://lists.linuxfoundation.org/pipermail/bitcoin-dev/2020-May/017846.html)
- [Specification license notice](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/COPYING)
- [CC BY-SA 4.0 text](https://github.com/dgpv/SASwap_TLAplus_spec/blob/82674da3f5d5d8c06a9e1ea8c79a23f25191566d/SPECIFICATION_LICENSE)

## Imported files

The package copies `MC.tla`, `SASwap.tla`, `HyperProperties.tla`,
`SASwap.cfg`, `README.md`, `COPYING`, `SPECIFICATION_LICENSE`, and
`SOFTWARE_LICENSE` byte-for-byte. Their hashes are recorded in
`breadth-task.yaml`.
