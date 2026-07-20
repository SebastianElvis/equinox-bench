# Breadth Package Quota Audit

Audit date: 2026-07-20.

This is a count and identity audit of the physical packages under
`breadth-tasks/`. It is not an admission or evaluation-readiness claim. Of the
107 packages currently present, 85 have status `imported` and 22 have status
`prompt_ready`.

## Result

- 107 physical artifact packages are present: 65 distributed and 42
  concurrent.
- All 107 manifests use one of the 12 canonical categories and their `domain`
  agrees with that category.
- 87 packages exactly match a selected slot in
  `registry/breadth-selection.yaml` by repository, immutable revision, and
  executable root. All 87 also match the slot's category and domain.
- 20 supplemental imports do not yet have an exact identity in the selection
  ledger. They must be deliberately assigned to a compatible slot or retained
  as reserves; an importer must not silently treat them as selected.
- Scheduling has 11 packages for 8 slots. Three must remain reserves or move
  only after a curator establishes that another canonical category is
  semantically correct.
- After reserving that scheduling overage, 46 category-specific additions are
  required to produce a quota-conforming 150-package slate. This reconciles
  the apparent 43-package raw shortfall: `107 - 3 reserves + 46 additions =
  150`.

## Canonical counts

| Category | Quota | Physical | Scored-slate deficit | Exact ledger matches |
|---|---:|---:|---:|---:|
| `consensus_smr` | 20 | 12 | 8 | 11 |
| `byzantine_agreement_broadcast` | 12 | 10 | 2 | 9 |
| `election_membership_clocks_snapshots_termination` | 20 | 15 | 5 | 14 |
| `transactions_storage_replication_consistency` | 22 | 14 | 8 | 12 |
| `reconfiguration_topology_coordination` | 16 | 14 | 2 | 13 |
| `mutual_exclusion_locks` | 14 | 9 | 5 | 5 |
| `concurrent_data_structures` | 14 | 12 | 2 | 8 |
| `scheduling_work_stealing_barriers` | 8 | 11 | 0 (3 reserves) | 7 |
| `memory_reclamation` | 8 | 8 | 0 | 8 |
| `persistent_recoverable_concurrency` | 6 | 0 | 6 | 0 |
| `weak_memory` | 6 | 0 | 6 | 0 |
| `concurrent_transactions_misc` | 4 | 2 | 2 | 0 |
| **Total** | **150** | **107** | **46 (plus 3 reserves)** | **87** |

The 46 additions comprise 25 distributed and 21 category-specific concurrent
additions. Because three existing concurrent scheduling packages are reserves,
the net concurrent growth is 18, reaching the required 90 distributed / 60
concurrent composition.

## Supplemental imports awaiting ledger assignment

The following 20 packages have no exact repository/revision/executable-root
match in the current selection ledger:

- `asyncio-lock-cancel-holder-bug`
- `asyncio-lock-canceled-waiter-bug`
- `asyncio-lock-canceled-waiter-fix`
- `chameneos-concurrency-game`
- `cigarette-smokers-synchronization`
- `crash-fault-folklore-broadcast`
- `dining-philosophers`
- `distributed-spanning-tree`
- `multiple-consumer-single-producer-queue`
- `one-communication-step-consensus`
- `parallel-misra-reachability`
- `pingcap-collapse-rollbacks`
- `poison-apple-blocking-queue`
- `poison-pill-blocking-queue`
- `readers-writers-lock`
- `ringmaster-checkpoint-coordination`
- `single-lane-bridge-coordination`
- `snapshot-isolation-key-value-store`
- `voucher-transaction-lifecycle`
- `write-through-cache-refinement`

Exact matching intentionally uses all three immutable identity fields. A
similar family name, repository, or category is not sufficient to claim a slot.
