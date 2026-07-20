# Breadth Package Quota Audit

Audit date: 2026-07-20.

This is a count audit of committed physical packages under `breadth-tasks/`.
It is not an admission or semantic-evaluation-readiness claim.

## Result

- 147 byte-preserving artifact packages are committed: 90 distributed and 57
  concurrent.
- All manifests use one of the 12 canonical categories, and every category
  agrees with its domain.
- All 147 packages are `prompt_ready` under the enforced structured-prompt
  contract. This status does not imply hidden semantic gates.
- Nine categories have reached their exact quotas. Every distributed category
  is full, as are mutual exclusion and locks, concurrent data structures,
  memory reclamation, and concurrent miscellaneous.
- Scheduling has 11 packages for 8 slots. Three must remain reserves.
- The quota-conforming slate needs six category-specific additions and
  removal of the three scheduling reserves: `147 - 3 + 6 = 150`.
- Those operations also produce the exact domain allocation:
  the distributed side is already 90, while `57 - 3 + 6 = 60` concurrent.

## Canonical counts

| Category | Quota | Committed | Addition needed | Reserve |
|---|---:|---:|---:|---:|
| `consensus_smr` | 20 | 20 | 0 | 0 |
| `byzantine_agreement_broadcast` | 12 | 12 | 0 | 0 |
| `election_membership_clocks_snapshots_termination` | 20 | 20 | 0 | 0 |
| `transactions_storage_replication_consistency` | 22 | 22 | 0 | 0 |
| `reconfiguration_topology_coordination` | 16 | 16 | 0 | 0 |
| `mutual_exclusion_locks` | 14 | 14 | 0 | 0 |
| `concurrent_data_structures` | 14 | 14 | 0 | 0 |
| `scheduling_work_stealing_barriers` | 8 | 11 | 0 | 3 |
| `memory_reclamation` | 8 | 8 | 0 | 0 |
| `persistent_recoverable_concurrency` | 6 | 6 | 0 | 0 |
| `weak_memory` | 6 | 0 | 6 | 0 |
| `concurrent_transactions_misc` | 4 | 4 | 0 | 0 |
| **Total** | **150** | **147** | **6** | **3** |

The six remaining additions are all weak-memory tasks. The
persistent/recoverable-concurrency quota is now physically full.

The weak-memory slots are a strict source gap. The audits in
[`registry/import-sources/weak-memory-artifact-hunt.yaml`](../registry/import-sources/weak-memory-artifact-hunt.yaml)
and
[`registry/import-sources/weak-memory-deep-archive-audit.yaml`](../registry/import-sources/weak-memory-deep-archive-audit.yaml)
found no publicly redistributable, human-authored, executable upstream TLA+
artifact with genuine weak-memory semantics. Sequentially consistent,
generated, AI-attributed, unlicensed, configuration-free, or paper-only
candidates are not counted as substitutes. The persistent/recoverable quota's
sixth package is the source-defined false/false cancellation variant of
Azure's single-flight buffer-pool model; it changes the expected liveness
verdict without changing any upstream TLA+ byte.

## Selection reconciliation

The original 150-slot selection ledger predates several supplemental imports.
It must be regenerated from the committed package identities before the scored
slate is frozen. Reconciliation must match repository URL, immutable revision,
executable root, category, and domain; similar names are insufficient. The
three scheduling reserves and any future over-quota artifact remain outside
the scored slate.
