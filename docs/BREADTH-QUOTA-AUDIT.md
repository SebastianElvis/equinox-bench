# Breadth Package Quota Audit

Audit date: 2026-07-21.

This is a count audit of the selected physical packages under `breadth-tasks/`.
It is not an admission or semantic-evaluation-readiness claim.

## Result

- 153 byte-preserving artifact packages are selected: 90 distributed and 63
  concurrent. This consists of the prior 147 packages plus six provisional
  Alpha/Wildfire weak-memory scopes.
- All manifests use one of the 12 canonical categories, and every category
  agrees with its domain.
- All 153 packages are `prompt_ready` under the enforced structured-prompt
  contract. This status does not imply hidden semantic gates.
- Nine categories have reached their exact quotas. Every distributed category
  is full, as are mutual exclusion and locks, concurrent data structures,
  memory reclamation, and concurrent miscellaneous.
- Scheduling has 11 packages for 8 slots. Three must remain reserves.
- The six weak-memory additions fill the last category gap. Removing the
  three scheduling reserves produces the scored slate: `153 - 3 = 150`.
- That operation also produces the exact domain allocation: the distributed
  side remains 90, while `63 - 3 = 60` concurrent tasks are scored.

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
| `weak_memory` | 6 | 6 | 0 | 0 |
| `concurrent_transactions_misc` | 4 | 4 | 0 | 0 |
| **Total** | **150** | **153** | **0** | **3** |

Every category is now physically full. The three excess scheduling packages
remain reserves outside the 150-task scored slate.

The prior weak-memory source gap is provisionally filled from the
human-authored 2000 Wildfire Challenge archive. The six scopes cover Alpha
load/store, Alpha with barriers, Alpha LL/SC, Alpha LL/SC with barriers, the
full Alpha request language, and the published Wildfire protocol. All use
exact archive TLA+ bytes identified by SHA-256
`d169d5b1e541741bba275f40de4b68b1adf108579f8c0a4b8b5d94116153d69a`.
The archive contains no redistribution license, so all six are explicitly
`license_pending_private_calibration_only`, are release-ineligible, and may
not be treated as public-release candidates until rights are confirmed.

The earlier audits in
[`registry/import-sources/weak-memory-artifact-hunt.yaml`](../registry/import-sources/weak-memory-artifact-hunt.yaml)
and
[`registry/import-sources/weak-memory-deep-archive-audit.yaml`](../registry/import-sources/weak-memory-deep-archive-audit.yaml)
found no publicly redistributable, human-authored, executable upstream TLA+
artifact with genuine weak-memory semantics. Sequentially consistent,
generated, AI-attributed, unlicensed, configuration-free, or paper-only
candidates were not counted as release-ready substitutes. The Wildfire
archive resolves the private calibration count only; it does not resolve the
release-license gap.

## Selection reconciliation

The original 150-slot selection ledger predates several supplemental imports.
It must be regenerated from the selected package identities before the scored
slate is frozen. Reconciliation must match repository URL, immutable revision,
executable root, semantic scope, category, and domain; similar names are
insufficient. The three scheduling reserves remain outside the scored slate.
The six provisional weak-memory tasks may participate only in private
calibration and require licensed replacements or permission before a public
benchmark release.
