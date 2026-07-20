# Artifact-First Breadth Selection

## Purpose

The breadth selection is a fast, auditable route to a 150-slot NL-to-TLA+
evaluation. It replaces benchmark-authored protocol semantics with exact roots
from independently maintained upstream repositories. The machine-readable
selection is [`registry/breadth-selection.yaml`](../registry/breadth-selection.yaml);
it is generated and checked by
[`scripts/build_breadth_selection.py`](../scripts/build_breadth-selection.py).

`selected` means that an exact executable path exists in an audited source
inventory. It does **not** mean that the root is already an admitted benchmark
task. Admission still requires license, dependency, prose, transition-integrity,
parser, and bounded-execution audits.

## Selection result

The slate has exactly 150 quota slots:

| Domain | Quota slots | Exact selected roots | Blocked gaps |
|---|---:|---:|---:|
| Distributed protocols | 90 | 90 | 0 |
| Shared-memory concurrency | 60 | 49 | 11 |
| **Total** | **150** | **139** | **11** |

The 139 selected roots include:

- 129 roots with an upstream TLC configuration;
- 5 roots for which a finite TLC configuration must be derived; and
- 5 upstream executable/Apalache wrappers that require a TLC-facing adapter or
  configuration audit.

The full 150-slot identity target is also preserved: 120 slots target distinct
algorithm lineages and 30 target semantically distinct upstream versions,
refinement levels, or upstream bug/fix variants. No benchmark-authored mutant or
paraphrase is counted toward the 30.

## Category accounting

| Category | Quota | Selected | Gap |
|---|---:|---:|---:|
| Consensus and state-machine replication | 20 | 20 | 0 |
| Byzantine agreement and broadcast | 12 | 12 | 0 |
| Election, membership, clocks, snapshots, termination | 20 | 20 | 0 |
| Transactions, storage, replication, consistency | 22 | 22 | 0 |
| Reconfiguration, topology, coordination | 16 | 16 | 0 |
| Mutual exclusion and locks | 14 | 14 | 0 |
| Concurrent data structures | 14 | 14 | 0 |
| Scheduling, work stealing, barriers | 8 | 8 | 0 |
| Memory reclamation | 8 | 8 | 0 |
| Persistent and recoverable concurrency | 6 | 1 | 5 |
| Weak memory | 6 | 0 | 6 |
| Concurrent transactions and miscellaneous | 4 | 4 | 0 |

The 11 gaps are deliberate. The current exact inventories do not contain
licensed, upstream TLA+/PlusCal transition systems for those slots. Non-TLA
artifacts, proposed translations, sequentially consistent models using
weak-memory vocabulary, and unverified repository guesses are not presented as
sourced tasks.

### Memory-reclamation maturity

The reclamation quota is filled for rapid calibration, but it is not uniformly
time-tested:

| Source stratum | Roots | Interpretation |
|---|---:|---|
| Phantom Coroutines RCU | 1 | `mature_ready`; upstream TLA+ history begins in January 2023 |
| KAME pool reclamation | 7 | `provisional_recent`; human-only audited histories, but TLA+ history begins in May–June 2026 |

Every KAME record retains `artifact_maturity: provisional_recent`,
`authorship_status: human_only_history_audited`, and its inventory maturity
evidence. These tasks can be used in the early 150-slot calibration, but results
must report a separate recent-artifact stratum. They cannot support a claim that
all eight reclamation tasks are time-tested.

### Persistent/recoverable accounting

The inventory supports one WiredTiger storage lineage. Its `Storage.tla` and
`Storage2.tla` transition systems model storage logs,
stable/oldest/all-durable timestamps, prepared transactions, rollback results,
and durable commit timestamps. However, the upstream inventory classifies them
as refinement/evolution levels checked together and explicitly prohibits
counting them separately without a semantic-independence audit. The selection
therefore uses one task root, not two.

Five slots remain blocked. `RefLocking.tla` is a locking refinement rather than
a persistence/recovery protocol. The adjacent reclamation pool models allocation,
reuse, unmapping, or memory restoration, but does not justify relabeling those
roots as persistent/recoverable concurrency.

## Source priority and anchors

Selection prioritizes roots that are configuration-ready and documented.
Canonical teaching specifications are retained as anchors rather than consuming
the entire benchmark:

- Paxos, Fast Paxos, Multi-Paxos, Disk Paxos, Byzantine broadcast, Bosco, and
  asynchronous Byzantine agreement;
- Chang-Roberts and Yo-Yo election, Dijkstra termination/snapshot families,
  atomic commit, and spanning-tree protocols;
- Bakery/Boulangerie, Dijkstra and Lamport mutexes, Peterson, Disruptor, barriers,
  and the allocator refinements.

The remaining roots emphasize production-associated and history-rich artifacts:
Microsoft CCF, MongoDB, DFINITY, PingCAP, Kafka, Raft/VSR, etcd, ZooKeeper,
CometBFT, Azure Cosmos DB, Linux kernel locks, BlockingQueue, prophecy-variable
queue refinements, PGo/OmniLink, and Ubisoft's task scheduler.

## Interpretation of versions

The `identity_kind: upstream_version` label is a selection hypothesis, not a
waiver of the independence test. During ingestion, each such root must be shown
to change protocol semantics, implementation level, refinement relation, or an
upstream documented bug/fix behavior. A checker-only wrapper, simulation-only
module, alternate configuration, or property-only module must be collapsed into
its lineage and replaced with another root.

This audit is particularly important for clusters such as Raft/VSR refinements,
CometBFT light-client models, TLA+ Examples `MC`/`AP` pairs, and model-checking
wrappers over a shared protocol module.

## Fast-fill execution order

1. Ingest and smoke-test the 129 configuration-ready roots.
2. Run an early frontier-model calibration on the first balanced executable
   tranche; do not wait for all 150 slots.
3. Audit the 30 upstream-version labels for genuine semantic independence.
4. Derive finite configurations for the five `config_required` roots and adapt
   the five `wrapper_ready` roots where TLC execution is faithful.
5. Mine exact upstream roots for the 11 blocked concurrency gaps: six weak-memory
   and five persistent/recoverable tasks.
6. If the completed benchmark exceeds the 40% frontier threshold, replace the
   easiest roots with harder upstream artifacts while preserving every quota.

## Mechanical validation

Run:

```bash
python3 scripts/build_breadth_selection.py --check
```

The checker reconstructs every selected record from the three exact inventories,
rejects duplicate executable paths, verifies that concurrency subroots and
configuration paths are inventory members, and asserts:

- exactly 150 unique slots;
- exactly 90 distributed and 60 concurrent slots;
- exact category quotas;
- exactly 120 lineage and 30 upstream-version designations;
- every `selected` slot has an inventory, source/root identifier, immutable
  revision, repository, and exact executable path; and
- every unsourced slot is explicitly `blocked_gap`.
