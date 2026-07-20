# Breadth Package Quota Audit

Audit date: 2026-07-20.

This is a count audit of committed physical packages under `breadth-tasks/`.
It is not an admission or semantic-evaluation-readiness claim.

## Result

- 134 byte-preserving artifact packages are committed: 83 distributed and 51
  concurrent.
- All manifests use one of the 12 canonical categories, and every category
  agrees with its domain.
- 22 packages are `prompt_ready`, 106 are `imported`, and 6 are
  `smoke_validated`. These status labels do not imply hidden semantic gates.
- Five categories have reached their exact quotas: Byzantine agreement and
  broadcast; transactions, storage, replication, and consistency; mutual
  exclusion and locks; memory reclamation; and concurrent miscellaneous.
- Scheduling has 11 packages for 8 slots. Three must remain reserves.
- The quota-conforming slate needs 19 category-specific additions and removal
  of the three scheduling reserves: `134 - 3 + 19 = 150`.
- Those operations also produce the exact domain allocation:
  `83 + 7 = 90` distributed and `51 - 3 + 12 = 60` concurrent.

## Canonical counts

| Category | Quota | Committed | Addition needed | Reserve |
|---|---:|---:|---:|---:|
| `consensus_smr` | 20 | 16 | 4 | 0 |
| `byzantine_agreement_broadcast` | 12 | 12 | 0 | 0 |
| `election_membership_clocks_snapshots_termination` | 20 | 19 | 1 | 0 |
| `transactions_storage_replication_consistency` | 22 | 22 | 0 | 0 |
| `reconfiguration_topology_coordination` | 16 | 14 | 2 | 0 |
| `mutual_exclusion_locks` | 14 | 14 | 0 | 0 |
| `concurrent_data_structures` | 14 | 12 | 2 | 0 |
| `scheduling_work_stealing_barriers` | 8 | 11 | 0 | 3 |
| `memory_reclamation` | 8 | 8 | 0 | 0 |
| `persistent_recoverable_concurrency` | 6 | 2 | 4 | 0 |
| `weak_memory` | 6 | 0 | 6 | 0 |
| `concurrent_transactions_misc` | 4 | 4 | 0 | 0 |
| **Total** | **150** | **134** | **19** | **3** |

The seven remaining distributed additions are four consensus, one
election/membership/clocks/snapshots/termination, and two
reconfiguration/topology/coordination tasks. The twelve net concurrent
additions are two concurrent data structures, four persistent/recoverable
concurrency tasks, and six weak-memory tasks.

The weak-memory slots are a strict source gap. The audit in
[`registry/import-sources/weak-memory-artifact-hunt.yaml`](../registry/import-sources/weak-memory-artifact-hunt.yaml)
found no publicly redistributable, human-authored, executable upstream TLA+
artifact with genuine weak-memory semantics. Sequentially consistent,
generated, AI-attributed, unlicensed, or paper-only candidates are not counted
as substitutes.

## Selection reconciliation

The original 150-slot selection ledger predates several supplemental imports.
It must be regenerated from the committed package identities before the scored
slate is frozen. Reconciliation must match repository URL, immutable revision,
executable root, category, and domain; similar names are insufficient. The
three scheduling reserves and any future over-quota artifact remain outside
the scored slate.
