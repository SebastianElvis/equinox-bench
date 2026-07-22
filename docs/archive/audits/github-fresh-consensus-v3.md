# Fresh consensus GitHub audit v3

## Result

This search did not find a new direct consensus or state-machine-replication
task that passes every hard gate. It found one clean adjacent distributed task:
a pre-AI pin of the Zcash peer block-synchronization protocol. This task is
ready for an exact source package, but it must not be counted as a consensus
lineage.

The main bottlenecks are not TLA+ syntax. They are missing repository licenses,
missing committed finite TLC configurations, weak operational documentation,
and direct contamination by the same agents that this benchmark evaluates.

| Repository | Strongest surface | Decision |
|---|---|---|
| [Double-oxygeN/Raft.tla](https://github.com/Double-oxygeN/Raft.tla/tree/206a2ee3465053bbd9fc7339bebd6ee984f06e56) | Three-server Raft, `ElectionSafety` | Reject: unchanged run did not terminate in 600 seconds |
| [oxarbitrage/zcash-p2p-spec at the clean 2024 pin](https://github.com/oxarbitrage/zcash-p2p-spec/tree/c0bc981c64af39a978d0b4d709d27c5c3cca8172) | Message-level block synchronization, liveness and inductive invariant | Accept as an adjacent distributed reserve, not consensus |
| [HappyCS-Gu/Parallel-Raft-tla](https://github.com/HappyCS-Gu/Parallel-Raft-tla/tree/567f3ee16432b778899d4802d9291bceea9306ad) | Parallel-Raft SE/CE and Multi-Paxos refinement | Reject: no committed finite `.cfg` |
| [Disalg-ICS-NJU/PaxosStore-TLA](https://github.com/Disalg-ICS-NJU/PaxosStore-TLA/tree/0188955e7023b4350943a9961d9b83a0d87e9fe9) | PaxosStore family | Reject: no committed finite `.cfg` |
| [sbnair/equity](https://github.com/sbnair/equity/tree/80e96a716c0e8d2283ed2d353a45b7507c0875bb) | Onomy/Equity model | Reject: config checks no meaningful property and there is no protocol README |
| [evelynmitchell/queso](https://github.com/evelynmitchell/queso/tree/fa002493588e073eb9d420253eabf8219c1f0d95) | QuePaxa abstract/concrete models | Reject: explicit Claude Opus 4.8 authorship |
| [stonysystems/jetpack](https://github.com/stonysystems/jetpack/tree/c03e318ec355b11edd42aac56c68d0765f88d1d2) | Jetpack compositions with Raft, Mencius, and Copilot | Reject: Claude and Codex artifacts |
| [gosuda/moreconsensus](https://github.com/gosuda/moreconsensus/tree/e9b18d8a73a97e1944890b6fd1d116b5416fb0a0) | Large EPaxos matrix | Reject: unresolved post-frontier provenance |
| [deterministicstatemachine/dsm](https://github.com/deterministicstatemachine/dsm/tree/1306a273ec2e90dd12bb9e31f6b5dd14b623fd83) | DSM protocol and liveness models | Reject: one squashed post-frontier source commit |
| [quantumcoinproject/quantum-coin-go](https://github.com/quantumcoinproject/quantum-coin-go/tree/a5fb8e312c3d75f33a91eb3cc03df1677344285d) | Proof-of-stake agreement, validity, and termination | Reject: history names “security hardening fable” |

## Clean adjacent reserve

### Zcash peer block synchronization

What it is: the pinned PlusCal/TLA+ model has listener and synchronizer
processes. They perform peer connection, handshake, inventory exchange, block
requests, block incorporation, and load-balanced synchronization.

Why choose it: it is a real distributed protocol with explicit messages,
multiple peers, parallel activity, and a temporal convergence property. The
README independently explains the state machine and how the finite model is
selected. It is useful for a distributed coordination or replication slot.
It is not a consensus algorithm, so using it must not inflate the consensus
quota.

- Commit: [`c0bc981c64af39a978d0b4d709d27c5c3cca8172`](https://github.com/oxarbitrage/zcash-p2p-spec/tree/c0bc981c64af39a978d0b4d709d27c5c3cca8172)
- Root: [`p2p.tla`](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/p2p.tla)
- Config: [`p2p.cfg`](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/p2p.cfg)
- Documentation: [`README.md`](https://github.com/oxarbitrage/zcash-p2p-spec/blob/c0bc981c64af39a978d0b4d709d27c5c3cca8172/README.md)
- License: MIT.
- Configured checks: `ExistsSyncPath` and `InductiveInvariant`.
- Exact unchanged run: 1,927 generated states, 727 distinct states, depth 44,
  three temporal branches, no error, one second.

The pin is important. Current repository HEAD is contaminated for this
benchmark: later changes explicitly credit Claude Sonnet 4.6 and Claude Opus
4.8. The selected 2024 commit and all of its ancestors contain no such marker.

## Why the direct candidates failed

### Runtime bound

The clean 2022
[Raft source](https://github.com/Double-oxygeN/Raft.tla/tree/206a2ee3465053bbd9fc7339bebd6ee984f06e56)
has an exact three-server configuration and checks `ElectionSafety`. Its
unchanged run parsed and explored at least 185,386 generated states and 60,827
distinct states. It did not terminate by 600 seconds and had produced 3.6 GiB
of TLC state files. It was stopped at 607 seconds. We did not shrink its
hard-coded request or log bounds, because that would author a new finite
scope.

### Missing exact finite configuration

Parallel-Raft and PaxosStore are useful research models with good prose, but
neither repository commits an exact finite TLC configuration. Gasper and the
reusable DAG-consensus proof collection have the same problem. Creating a
configuration would require us to choose constants and scopes. That is
hand-authoring benchmark semantics, so these sources are rejected.

### Missing rights

AdaptiveBFT, Bipartisan Paxos, Logless Reconfiguration, Anonymous Consensus,
verified Byzantine consensus, and SFSailfish do not contain a repository
license at the audited commit. Interesting source code is not enough to make a
redistributable benchmark package.

### Contamination

QuePaxa, Jetpack, and the current Zcash source explicitly name Claude or
Codex in their histories or artifacts. Quantum Coin's history includes a
“security hardening fable” commit. These are direct evaluated-model markers.

The large EPaxos repository and DSM do not show an explicit co-author marker,
but their post-frontier provenance is not auditable: one compresses a very
large model matrix into 178 same-day commits, and the other exposes one
squashed source commit. Under the fail-closed policy, unresolved provenance is
not clean provenance.

## Reproducibility

The clean run used unchanged upstream files with TLA+ Tools 1.7.4 / TLC 2.19,
SHA-256
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.
The container had 8 CPUs, 16 GiB RAM, no network, and a read-only source mount;
TLC state files went to container-local `/tmp`. Exact commit pins, file hashes,
dependencies, scopes, and verdicts are in
[`registry/github-audit-fresh-consensus-v3.yaml`](../../registry/github-audit-fresh-consensus-v3.yaml).

No protocol transition, invariant, constant, finite scope, or configuration was
invented or repaired.
