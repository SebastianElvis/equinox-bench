# Flexible GitHub fill search, 2026-07-21

## Purpose

This search looks for ready upstream TLA+ tasks without requiring an exact
90/60 domain split. A candidate still needs an independently authored state
machine, an upstream finite TLC configuration, a meaningful upstream
correctness property, clear source history, and a usable license. No benchmark
transition, invariant, or finite scope was written during this search.

The commands used TLA+ Tools 1.7.4 unless the upstream project pinned another
version. A pass below means the exact upstream root and configuration completed
without a model-checking error in at most 60 seconds on the local search host.

## Ready candidates

### ArmoniK distributed scheduler: five tasks

- Repository: [aneoconsulting/ArmoniK.Spec](https://github.com/aneoconsulting/ArmoniK.Spec)
- Pinned commit: [`167ed97711558100a6ba23ef94a7d213f2c2ad14`](https://github.com/aneoconsulting/ArmoniK.Spec/tree/167ed97711558100a6ba23ef94a7d213f2c2ad14)
- License: Apache-2.0 in the pinned repository.
- Toolchain: the upstream-pinned TLA+ Tools 1.8.0 and Community Modules release
  `202604221529`.
- Why this commit: later commits modify configuration or specification files
  with Claude Fable 5 or Claude Sonnet 5 as a co-author. The pinned commit is
  before those changes. File history for the five selected specification roots
  and their original configurations attributes them to the human repository
  author. The later model-authored versions are not eligible.

The following exact roots and configurations passed:

| Proposed task | Upstream root | Exact config | TLC result | Why it is distinct |
|---|---|---|---:|---|
| task processing | [`specs/TaskProcessing1.tla`](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/TaskProcessing1.tla) | `TaskProcessing1.cfg` | 1,123 generated; 216 distinct | distributed task lifecycle |
| object processing 1 | [`specs/ObjectProcessing1.tla`](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing1.tla) | `ObjectProcessing1.cfg` | 1,196 generated; 125 distinct | base object-state protocol |
| object processing 2 | [`specs/ObjectProcessing2.tla`](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing2.tla) | `ObjectProcessing2.cfg` | 3,669 generated; 343 distinct | upstream refinement with added behavior |
| object processing 3 | [`specs/ObjectProcessing3.tla`](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/ObjectProcessing3.tla) | `ObjectProcessing3.cfg` | 26,309 generated; 2,744 distinct | further upstream refinement |
| session processing | [`specs/SessionProcessing1.tla`](https://github.com/aneoconsulting/ArmoniK.Spec/blob/167ed97711558100a6ba23ef94a7d213f2c2ad14/specs/SessionProcessing1.tla) | `SessionProcessing1.cfg` | 2,232 generated; 343 distinct | distributed session lifecycle |

All five configurations check non-type invariants and temporal properties.
Object processing 1, 2, and 3 are semantic refinement levels already present
upstream. They must be marked as related variants, not independent lineages.

### SafeAtomic: three concurrent persistence tasks

- Repository: [deepcausa/safeatomic](https://github.com/deepcausa/safeatomic)
- Pinned commit: [`4905a74334eb7fd0c93e292866d754047718f010`](https://github.com/deepcausa/safeatomic/tree/4905a74334eb7fd0c93e292866d754047718f010)
- License: MIT.
- Authorship check: 34 commits were inspected. No Claude, Fable, ChatGPT,
  OpenAI, Gemini, or Copilot attribution appears in the formal-model history.
  Dependabot co-authorship appears only in dependency maintenance.

The three roots model different protocols and have separate exact configs:

| Proposed task | Upstream root and config | TLC result | What it checks |
|---|---|---:|---|
| atomic file visibility | [`SafeAtomicSmoke.tla`](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicSmoke.tla), `SafeAtomicSmoke.cfg` | 51 generated; 15 distinct | partial writes never become committed reads |
| local lock recovery | [`SafeAtomicLock.tla`](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicLock.tla), `SafeAtomicLock.cfg` | 28 generated; 8 distinct | owner crash, stale release, remote locks, and corruption |
| checksum sidecar protocol | [`SafeAtomicChecksum.tla`](https://github.com/deepcausa/safeatomic/blob/4905a74334eb7fd0c93e292866d754047718f010/formal/SafeAtomicChecksum.tla), `SafeAtomicChecksum.cfg` | 1,548 generated; 259 distinct | write ordering, crashes, corruption, and mismatch detection |

These are small anchor candidates. They should not replace harder tasks unless
the early baseline confirms that they still provide useful discrimination.

### One-shot chain replication: one distributed task

- Repository: [danwt/demo-chain-replication](https://github.com/danwt/demo-chain-replication)
- Pinned commit: [`fafaf3581629a9675396a4d0a3bca2cb02aa3478`](https://github.com/danwt/demo-chain-replication/tree/fafaf3581629a9675396a4d0a3bca2cb02aa3478)
- License: GPL-3.0.
- Exact files: [`spec.tla`](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.tla) and [`spec.cfg`](https://github.com/danwt/demo-chain-replication/blob/fafaf3581629a9675396a4d0a3bca2cb02aa3478/spec.cfg).
- TLC result: 126,125 generated states, 36,774 distinct states, depth 20.
- Property: the exact config checks the upstream `Inv` invariant.
- Authorship: the repository has a multi-commit human history from 2022 and no
  model co-author attribution.
- Why chosen: it is a compact but nontrivial crash-stop replication protocol
  with an executable oracle and an exact finite model.

## Rejected or deferred candidates

| Repository | Decision | Reason |
|---|---|---|
| [granular-storage/RaftFix](https://github.com/granular-storage/RaftFix) | reject | The README and exact source history attribute the work to Claude. |
| [aneoconsulting/ArmoniK.Spec current main](https://github.com/aneoconsulting/ArmoniK.Spec) | reject current revision | Current spec/config paths contain Fable 5 or Sonnet 5 co-authored changes; only the pre-change commit above is eligible. |
| [danwt/demo-percolator](https://github.com/danwt/demo-percolator) | reject | The exact config has `INIT` and `NEXT` but no meaningful correctness property. |
| [tbg/caspaxos-tla](https://github.com/tbg/caspaxos-tla) | reject | The exact Toolbox model reaches an invariant counterexample: exit 12 after 67,736 generated and 17,373 distinct states. |
| [Mathdee/Lock-Free-RingBuffer](https://github.com/Mathdee/Lock-Free-RingBuffer) | defer | It has a specification and human history but no committed `.cfg` file. A README command is not an exact upstream finite configuration. |
| [ease-lab/Zeus](https://github.com/ease-lab/Zeus) | defer | Strong EuroSys artifact and Apache-2.0 license, but no committed TLC configuration. The README asks users to create finite constants manually. |
| [afonsonf/ceph-consensus-spec](https://github.com/afonsonf/ceph-consensus-spec) | defer | It has exact configs and an MIT license, but requires a separate Community Modules dependency and was not runtime-completed in this pass. |
| [tanvimoharir/crdts-tlaplus](https://github.com/tanvimoharir/crdts-tlaplus) | reject for fast fill | It contains several TLA+ roots but no committed TLC configuration. |

## Result

This local pass finds nine ready task packages. It does not select them yet.
Selection requires a duplicate-lineage check against the scored registry and a
byte-pinned import. If all nine remain distinct, the replacement gap falls from
10 to one. The search agents may provide additional candidates with a better
difficulty or provenance profile before selection.
