# Dataset statistics for the dataset section

All numbers in this note come from committed records. The primary evidence is
the 207 files at `dataset/tasks/<task_id>/task.yaml`, the imported bytes below
`dataset/tasks/<task_id>/upstream/`, the generated index
`dataset/metadata.yaml`, and the machine records at
`dataset/tasks/<task_id>/analysis/`. No number comes from prose.

The policy source of truth is `docs/DATASET.md`, `docs/ARCHITECTURE.md`, and
`docs/EVALUATION.md`. The closed category taxonomy is
`src/tla_agent_bench/models.py` (`Category`, `_CATEGORY_DOMAIN`).

## 0. Snapshot and freshness

- dataset size: **207 task packages** in `dataset/tasks/`.
- `dataset/metadata.yaml` lists 207 tasks. Every `manifest_sha256` in the index
  matches the SHA-256 of the manifest on disk (0 mismatches over 207 tasks).
  The committed index is therefore consistent with the committed manifests.
- **Pre-refresh flag.** A dataset re-run is in flight. The property counts in
  section 4 are the committed pre-refresh values. Label every property number
  in the paper as a snapshot of this commit. Repository, provenance, and
  imported-source size numbers read the manifests and the imported bytes, so a
  property re-run does not change them. Recompute statistics that filter tasks
  by a property state.

## 1. dataset composition

### 1.1 Domain

| Domain | Tasks | Share |
|---|---|---|
| distributed | 126 | 60.9% |
| concurrent | 81 | 39.1% |
| **Total** | **207** | **100%** |

### 1.2 Category

The taxonomy is closed and has 12 categories. Each category belongs to exactly
one domain.

| Domain | Category | Tasks | Share |
|---|---|---|---|
| distributed | transactions_storage_replication_consistency | 34 | 16.4% |
| distributed | election_membership_clocks_snapshots_termination | 27 | 13.0% |
| distributed | reconfiguration_topology_coordination | 25 | 12.1% |
| distributed | consensus_smr | 23 | 11.1% |
| distributed | byzantine_agreement_broadcast | 17 | 8.2% |
| concurrent | concurrent_data_structures | 21 | 10.1% |
| concurrent | mutual_exclusion_locks | 17 | 8.2% |
| concurrent | scheduling_work_stealing_barriers | 14 | 6.8% |
| concurrent | memory_reclamation | 9 | 4.3% |
| concurrent | persistent_recoverable_concurrency | 8 | 3.9% |
| concurrent | concurrent_transactions_misc | 6 | 2.9% |
| concurrent | weak_memory | 6 | 2.9% |

All 12 categories are populated. The minimum category size is 6.

### 1.3 Liveness

Read this row with care. The manifest field `has_liveness` is declared only on
the 7 tasks that already have an interface and an evaluator. It defaults to
`false` on the other 200 tasks.

| Measure | Tasks | Evidence |
|---|---|---|
| `has_liveness: true` declared in `task.yaml` | 5 | manifests; `dataset/metadata.yaml` records 5 true, 202 false |
| Imported root module contains `WF_` or `SF_` | 84 | `upstream/` bytes of the declared root |
| Imported root module contains `<>[]`, `[]<>`, `~>`, `Liveness`, or `Termination` | 85 | same |
| Declared source config contains `PROPERTY` or `PROPERTIES` | 95 | `upstream/` config files listed as `role: config` |
| Any of the three file signals | **126** | union of the three rows above |

The 5 declared liveness tasks are `chang-roberts-election`,
`priority-message-resource-pool`, `readers-writers-fifo`,
`ring-credit-termination`, and `sequence-ring-multicast`. By domain the
declared split is 3 concurrent and 2 distributed.

**Recommendation for the paper.** Report the manifest field as the *declared*
liveness count (5) and report the 126 as the *source liveness set*. Do
not present 5 as a dataset property; the field is not yet populated dataset-wide.

### 1.4 Split

| Split | Tasks |
|---|---|
| unassigned | 200 |
| dev | 4 |
| private | 3 |

The 4 dev tasks are `aiorwlock-current-production`, `chang-roberts-election`,
`readers-writers-fifo`, and `transaction-commit`. The 3 private tasks are
`priority-message-resource-pool`, `ring-credit-termination`, and
`sequence-ring-multicast`.

### 1.5 Curator status

The ladder in `docs/DATASET.md` has 7 rungs: `inventoried`, `source_validated`,
`prompt_ready`, `planned`, `draft`, `audited`, `released`.

| Status | Tasks |
|---|---|
| prompt_ready | 201 |
| draft | 3 |
| audited | 3 |

No task is at `inventoried`, `source_validated`, `planned`, or `released`. The 3
`audited` tasks are the dev tasks `chang-roberts-election`,
`readers-writers-fifo`, and `transaction-commit`. The 3 `draft` tasks are the
private tasks.

### 1.6 Other manifest flags

| Flag | true | false | absent (defaults to false) |
|---|---|---|---|
| `has_liveness` | 5 | 2 | 200 |
| `has_fault_model` | 1 | 6 | 200 |
| `multiphase` | 6 | 1 | 200 |

`difficulty` is set on 7 tasks only: 3 `expert`, 2 `medium`, 1 `anchor`, 1
`hard`. 200 tasks leave it null. Do not use `difficulty` as a paper axis.

### 1.7 Package files present

| Source type | Tasks |
|---|---|
| `RATIONALE.md` | 207 |
| `prompt.md` | 207 |
| `interface.yaml` | 74 |
| `analysis/bounded-execution.yaml` | 175 |
| `analysis/behavior-validation/contract.yaml` | 109 |
| `analysis/behavior-validation/identity.yaml` | 20 |
| `evaluator/` | 7 |
| `public/` | 7 |

Note the gap between 109 behavior contracts and 20 identity records. A contract
alone does not satisfy `behavior_validation`; the identity record does.

## 2. Source provenance

Evidence: the `source_record` block of every `dataset/tasks/*/task.yaml`.

### 2.1 Repositories and lineages

| Measure | Value |
|---|---|
| Distinct source repositories | **52** |
| Distinct `lineage` values | **207** |
| Tasks per lineage | 1 for every lineage (no lineage carries 2 or more tasks) |
| Tasks that declare `external_sources` | **37** (17.9%) |

Every task carries a unique lineage identifier. The deduplication rule in
`docs/DATASET.md` section 3, check 10, therefore holds by construction in the
committed dataset: no two tasks share a lineage ID.

### 2.2 Top repositories by task count

| Tasks | Repository |
|---|---|
| 83 | https://github.com/tlaplus/Examples |
| 10 | https://github.com/dfinity/formal-models |
| 9 | https://github.com/Vanlightly/raft-tlaplus |
| 7 | https://github.com/northriv/KAME |
| 6 | https://github.com/cometbft/cometbft |
| 6 | https://lamport.org/tla/wildfire-challenge.zip |
| 5 | https://github.com/Azure/unbounded |
| 5 | https://github.com/aneoconsulting/ArmoniK.Spec |
| 5 | https://github.com/microsoft/CCF |
| 5 | https://github.com/pingcap/tla-plus |
| 4 | https://github.com/Alexander-N/tla-specs |
| 4 | https://github.com/Vanlightly/kafka-tlaplus |
| 4 | https://github.com/lemmy/BlockingQueue |
| 3 | https://github.com/Vanlightly/vsr-tlaplus |
| 3 | https://github.com/apache/zookeeper |
| 3 | https://github.com/iotaledger/wasp-legacy |

The remaining 36 repositories supply 2 tasks or 1 task each. Section 5 lists
all 52.

Concentration: the single largest repository supplies 40.1% of the dataset. The
top 3 repositories supply 102 tasks (49.3%). The tail is long: 36 of 52
repositories supply 2 or fewer tasks.

### 2.3 License distribution

| License identifier | Tasks |
|---|---|
| MIT | 131 |
| Apache-2.0 | 50 |
| Apache-2.0 OR GPL-2.0-or-later | 7 |
| license_pending_private_only | 6 |
| BSD-3-Clause | 3 |
| BSD-2-Clause | 2 |
| GPL-3.0-only | 2 |
| Apache-2.0 OR MIT | 1 |
| CC-BY-3.0-US | 1 |
| CC-BY-4.0 | 1 |
| CC-BY-SA-4.0 | 1 |
| GPL-2.0 | 1 |
| MPL-2.0 | 1 |

Grouped: 195 tasks (94.2%) carry a permissive or dual permissive license
(MIT, Apache-2.0, BSD, MPL, or a dual option that includes one). 3 tasks carry
a GPL-only license. 3 tasks carry a Creative Commons license. 6 tasks carry
`license_pending_private_only`.

The 6 `license_pending_private_only` tasks are exactly the 6 tasks whose
`source_record` property is `unknown`. All 6 come from
`https://lamport.org/tla/wildfire-challenge.zip`: `alpha-memory-barrier`,
`alpha-memory-full`, `alpha-memory-llsc`, `alpha-memory-llsc-barrier`,
`alpha-memory-load-store`, and `wildfire-cache-coherence`. Do not redistribute
these 6 packages until a license record exists.

### 2.4 TLA+ Examples against other sources

Classification uses the repository URL only, so any reader can re-derive it.

| Origin | Tasks | Share |
|---|---|---|
| `tlaplus/Examples` | 83 | 40.1% |
| Every other repository | 124 | 59.9% |

A wider "canonical public TLA+ file" class adds `tlaplus/azure-cosmos-tla`
(1) and the Lamport wildfire challenge archive (6). That class holds 90 tasks
(43.5%). Section 5 gives the full four-way classification.

### 2.5 Source IDs

`source_id` is a curator label, not a provenance classifier. 200 tasks use the
generic `imported-source`. The remaining values are `tlaplus-examples` (3),
`aiorwlock` (1), `tlaplus-examples-resource-allocator` (1),
`official-tlaplus-ewd998` (1), and
`gray-lamport-transaction-commit-2006` (1). Use `repository`, not `source_id`,
for any provenance table.

### 2.6 External sources

37 tasks (17.9%) declare at least one `external_sources` entry. Counted by
external repository (one task can declare more than one):

| External repository | Tasks that declare it |
|---|---|
| https://github.com/tlaplus/CommunityModules | 31 |
| https://github.com/tlaplus/tlapm | 11 |
| https://github.com/tlaplus/tlaplus | 4 |

Every external dependency is pinned with its own commit, module list, license
identifier, license URL, and per-file SHA-256, and its bytes land under
`dataset/tasks/<task_id>/upstream/external/<source_id>/`.

The curator source catalog is
`src/tla_dataset_curator/sources/catalog.yaml`. It records 18 named sources.
The catalog is a discovery aid; the task-level `source_record` is the binding
record.

## 3. Scale statistics

Evidence: `local_files` in each manifest plus the bytes on disk under
`dataset/tasks/<task_id>/upstream/`.

### 3.1 Imported files per task

| Statistic | Value |
|---|---|
| Total imported files across the dataset | 1,376 |
| Min | 3 |
| 25th percentile | 5 |
| Median | 6 |
| 75th percentile | 7 |
| 90th percentile | 11 |
| Max | 19 |
| Mean | 6.6 |

Distribution: 103 tasks import 5 files or fewer, 76 import 6 to 10, and 28
import 11 to 20.

Imported files by declared role across the dataset: `document` 329,
`config` 228, `dependency` 221, `license` 207, `root` 207,
`external_dependency` 138, `external_license` 46. Every task has exactly one
`root` and at least one `license`.

### 3.2 `.tla` files and bytes per task

| Statistic | All `.tla` files | Primary-source `.tla` only |
|---|---|---|
| Files, min / median / max | 1 / 2 / 12 | 1 / 2 / 11 |
| Files, total | 567 | 429 |
| Bytes, min | 849 | 849 |
| Bytes, 25th percentile | 8,832 | 8,687 |
| Bytes, median | 18,759 | 14,876 |
| Bytes, 75th percentile | 41,021 | 31,402 |
| Bytes, max | 302,320 | 218,918 |
| Bytes, mean | 34,708 | 25,997 |
| Bytes, dataset total | 7,184,540 | 5,381,272 |

The difference (1,803,268 bytes) is the imported external dependency closure,
mostly CommunityModules and tlapm modules. Report the primary-source column in
the paper; the external column measures the standard-library closure, not the
protocol.

Byte distribution over all `.tla` files: 25 tasks at or under 5 KB, 34 in
5 to 10 KB, 60 in 10 to 25 KB, 42 in 25 to 50 KB, 30 in 50 to 100 KB, and 16
above 100 KB.

### 3.3 Lines of the root module

| Statistic | Value |
|---|---|
| Min | 4 |
| 25th percentile | 48 |
| Median | 192 |
| 75th percentile | 490 |
| 90th percentile | 900 |
| Max | 2,293 |
| Mean | 343.5 |
| dataset total | 71,107 |

Distribution: 72 tasks at or under 100 lines, 35 in 101 to 200, 37 in 201 to
400, 38 in 401 to 800, 21 in 801 to 1,600, and 4 above 1,600.

Largest root modules: `wildfire-cache-coherence` (2,293),
`byzantine-paxos-consistency-proof` (2,173), `zookeeper-system-3-7` (2,050),
`kraft-with-reconfiguration` (1,919), `byzantine-paxos-vote-proof` (1,473).

**Caveat.** The declared root is sometimes a thin model-check wrapper that
extends the real protocol module. The 4-line minimum is
`spanning-algorithm-checker`; other short roots are
`phantom-read-copy-update-memory-safety` (5),
`snapshot-isolation-key-value-store` (5), `lamport-bakery-model-checker` (7),
and `lamport-fast-mutual-exclusion` (7). Root-module lines therefore
understate task size for wrapper-rooted tasks.

Use this second measure alongside it. Total lines of all primary-source `.tla`
files per task:

| Statistic | Value |
|---|---|
| Min | 40 |
| 25th percentile | 208 |
| Median | 360 |
| 75th percentile | 669 |
| 90th percentile | 1,166 |
| Max | 4,467 |
| Mean | 551.8 |
| dataset total | 114,225 |

Distribution: 17 tasks at or under 100 lines, 52 in 101 to 250, 59 in 251 to
500, 50 in 501 to 1,000, 22 in 1,001 to 2,000, and 7 above 2,000. Largest:
`byzantine-paxos-consistency-proof` (4,467), `zookeeper-system-3-7` (2,603),
`wildfire-cache-coherence` (2,536), `kafka-replication-kraft-v3-5` (2,456),
`ccf-raft-model-checking` (2,413).

### 3.4 Prompt length

`prompt.md` exists for all 207 tasks. Words are whitespace-separated tokens.

| Statistic | 81 tasks with `task_definition: satisfied` | All 207 tasks |
|---|---|---|
| Min | 152 | 149 |
| 25th percentile | 324 | 332.5 |
| Median | 450 | 416 |
| 75th percentile | 605 | 548.5 |
| 90th percentile | 869 | 716.2 |
| Max | 1,621 | 1,621 |
| Mean | 507.7 | 462.8 |
| Total | 41,123 | 95,793 |

Report the 81-task column. The other 126 prompts exist but do not yet carry a
`task_definition` record.

Domain and category of the 81 tasks with `task_definition: satisfied`:

| Domain | Category | Tasks |
|---|---|---|
| distributed | election_membership_clocks_snapshots_termination | 11 |
| distributed | reconfiguration_topology_coordination | 10 |
| distributed | transactions_storage_replication_consistency | 8 |
| distributed | consensus_smr | 7 |
| distributed | byzantine_agreement_broadcast | 2 |
| concurrent | memory_reclamation | 9 |
| concurrent | concurrent_data_structures | 8 |
| concurrent | mutual_exclusion_locks | 8 |
| concurrent | scheduling_work_stealing_barriers | 7 |
| concurrent | persistent_recoverable_concurrency | 6 |
| concurrent | concurrent_transactions_misc | 5 |

38 distributed and 43 concurrent. `weak_memory` has 0 tasks in this subset.

## 4. Property matrix (pre-refresh)

**Flag every number in this section as a pre-refresh snapshot.** A dataset
re-run is in flight. The values below are the committed values in
`dataset/metadata.yaml` and in the 207 manifests, and the two agree exactly.

### 4.1 Marginal counts

| Property | satisfied | not_satisfied | unknown | Analysis location |
|---|---|---|---|---|
| `source_record` | 201 | 0 | 6 | `task.yaml` (`source_record`, `local_files`) |
| `bounded_execution` | 83 | 92 | 32 | `analysis/bounded-execution.yaml` |
| `task_definition` | 81 | 0 | 126 | `prompt.md`, `interface.yaml` |
| `behavior_validation` | 20 | 0 | 187 | `analysis/behavior-validation/` |
| `evaluator_validation` | 6 | 0 | 201 | `evaluator/` |

Cross-check: 175 tasks carry `analysis/bounded-execution.yaml`, and their
`diagnostic_passed` field is true for 83 and false for 92. The 32 `unknown`
tasks have no bounded-execution record at all. The record set and the property
counts are consistent.

`not_satisfied` appears on one property only. 92 recorded bounded executions
did not pass inside the declared budget. Under `docs/DATASET.md` this is a
recorded defect, not a missing record.

### 4.2 How many of the 5 properties each task satisfies

| Properties satisfied | Tasks | Share |
|---|---|---|
| 0 of 5 | 6 | 2.9% |
| 1 of 5 | 63 | 30.4% |
| 2 of 5 | 93 | 44.9% |
| 3 of 5 | 38 | 18.4% |
| 4 of 5 | 7 | 3.4% |
| 5 of 5 | **0** | 0% |

No task satisfies all five properties in this snapshot. The 7 tasks at 4 of 5
miss only `evaluator_validation`. The 6 tasks with `evaluator_validation:
satisfied` reach only 3 of 5, because each has `bounded_execution: unknown`.

### 4.3 Exact joint patterns

Order: `source_record | bounded_execution | task_definition |
behavior_validation | evaluator_validation`. 13 distinct patterns occur.

| Pattern | Tasks |
|---|---|
| satisfied \| satisfied \| unknown \| unknown \| unknown | 51 |
| satisfied \| not_satisfied \| unknown \| unknown \| unknown | 47 |
| satisfied \| not_satisfied \| satisfied \| unknown \| unknown | 36 |
| satisfied \| satisfied \| satisfied \| unknown \| unknown | 22 |
| satisfied \| unknown \| unknown \| unknown \| unknown | 16 |
| satisfied \| satisfied \| satisfied \| satisfied \| unknown | 7 |
| unknown \| unknown \| unknown \| unknown \| unknown | 6 |
| satisfied \| not_satisfied \| satisfied \| satisfied \| unknown | 6 |
| satisfied \| unknown \| satisfied \| unknown \| satisfied | 6 |
| satisfied \| unknown \| satisfied \| unknown \| unknown | 3 |
| satisfied \| not_satisfied \| unknown \| satisfied \| unknown | 3 |
| satisfied \| satisfied \| unknown \| satisfied \| unknown | 3 |
| satisfied \| unknown \| satisfied \| satisfied \| unknown | 1 |

### 4.4 Useful conjunctions for an experiment filter

| Filter | Tasks |
|---|---|
| `source_record=satisfied` | 201 |
| `source_record` and `task_definition` satisfied | 81 |
| `source_record`, `task_definition`, and `bounded_execution` satisfied | 22 |
| `source_record`, `task_definition`, and `behavior_validation` satisfied | 20 |
| `evaluator_validation=satisfied` (the scorable set today) | 6 |

The 6 tasks that a scored run can use today are `chang-roberts-election`,
`priority-message-resource-pool`, `readers-writers-fifo`,
`ring-credit-termination`, `sequence-ring-multicast`, and
`transaction-commit`. State this limit clearly in the paper.

### 4.5 Property state by source class

| Class | Tasks | `bounded_execution` sat. | `task_definition` sat. | `behavior_validation` sat. | `evaluator_validation` sat. |
|---|---|---|---|---|---|
| A canonical TLA+ | 90 | 43 | 34 | 5 | 6 |
| B organization | 61 | 23 | 23 | 6 | 0 |
| C academic lab | 5 | 3 | 3 | 0 | 0 |
| D individual | 51 | 14 | 21 | 9 | 0 |

All 6 evaluator-complete tasks come from the canonical class. This is a
contamination risk for the current scorable set. Section 5 explains.

## 5. Contamination profile

Public golden specs are unavoidable under the source-pinning policy of
`docs/DATASET.md` section 1. The controls are listed under "Contamination
control" in that document. This section measures the exposure.

### 5.1 Four-way classification by repository URL

The rule uses only the repository owner in the URL. Class A is the `tlaplus`
GitHub organization plus `lamport.org`. Class B is a company, foundation, or
product organization account. Class C is a university lab or a paper file
account. Class D is a personal account.

| Class | Repos | Tasks | Share | Contamination risk |
|---|---|---|---|---|
| A: canonical public TLA+ dataset | 3 | 90 | 43.5% | High. Widely mirrored and indexed. |
| B: organization-owned production repository | 22 | 61 | 29.5% | Medium. Public but less mirrored. |
| C: academic lab or paper file | 4 | 5 | 2.4% | Low to medium. |
| D: individual or small-community repository | 23 | 51 | 24.6% | Low. Long tail. |
| **Total** | **52** | **207** | **100%** | |

Obscure and industrial sources (classes B, C, and D together) supply
**117 tasks (56.5%)**. `tlaplus/Examples` alone supplies 83 tasks (40.1%).

By domain: class A is 51 distributed and 39 concurrent; class B is 46
distributed and 15 concurrent; class C is 2 distributed and 3 concurrent;
class D is 27 distributed and 24 concurrent.

### 5.2 Class A: canonical public TLA+ dataset (3 repositories, 90 tasks)

| Tasks | Repository |
|---|---|
| 83 | https://github.com/tlaplus/Examples |
| 6 | https://lamport.org/tla/wildfire-challenge.zip |
| 1 | https://github.com/tlaplus/azure-cosmos-tla |

`docs/DATASET.md` records that FormaLLM extracts 205 modules from TLA+
Examples, that FM-Alpaca and FM-Bench derive TLA slices mainly from TLA+
Examples, and that `phanerozoic/TLA-Plus` indexes 408 Examples files. Treat
these as a contamination fingerprint for the 83 Examples-derived tasks. The
same document reserves canonical teaching datasets "primarily for public
development and anchor tasks".

The 6 wildfire tasks are also the 6 tasks without a license record, so they
cannot be published in their current state.

### 5.3 Class B: organization-owned repositories (22 repositories, 61 tasks)

| Tasks | Repository |
|---|---|
| 10 | https://github.com/dfinity/formal-models |
| 6 | https://github.com/cometbft/cometbft |
| 5 | https://github.com/Azure/unbounded |
| 5 | https://github.com/aneoconsulting/ArmoniK.Spec |
| 5 | https://github.com/microsoft/CCF |
| 5 | https://github.com/pingcap/tla-plus |
| 3 | https://github.com/apache/zookeeper |
| 3 | https://github.com/iotaledger/wasp-legacy |
| 2 | https://github.com/cartesi/sequencer |
| 2 | https://github.com/deepcausa/safeatomic |
| 2 | https://github.com/obsidiandynamics/spire-tla |
| 2 | https://github.com/scalecube/scalecube-prism |
| 2 | https://github.com/ubisoft/task-scheduler |
| 1 | https://github.com/Entrolution/bengal-stm |
| 1 | https://github.com/JuliaLang/julia |
| 1 | https://github.com/aio-libs/aiorwlock |
| 1 | https://github.com/cactusdynamics/cactus-rt |
| 1 | https://github.com/etcd-io/raft |
| 1 | https://github.com/linkedin/venice |
| 1 | https://github.com/mongodb/mongo |
| 1 | https://github.com/tursodatabase/turso |
| 1 | https://github.com/unodb-dev/unodb |

### 5.4 Class C: academic lab or paper file (4 repositories, 5 tasks)

| Tasks | Repository |
|---|---|
| 2 | https://github.com/plasma-umass/scalene |
| 1 | https://github.com/LeaveSHY/Evolv-BFT-Artifact |
| 1 | https://github.com/cwi-swat/tla-ci |
| 1 | https://github.com/rs3lab/kernel-tla |

### 5.5 Class D: individual or small-community repositories (23 repositories, 51 tasks)

| Tasks | Repository |
|---|---|
| 9 | https://github.com/Vanlightly/raft-tlaplus |
| 7 | https://github.com/northriv/KAME |
| 4 | https://github.com/Alexander-N/tla-specs |
| 4 | https://github.com/Vanlightly/kafka-tlaplus |
| 4 | https://github.com/lemmy/BlockingQueue |
| 3 | https://github.com/Vanlightly/vsr-tlaplus |
| 2 | https://github.com/Gerold103/serverbox |
| 2 | https://github.com/lorin/tla-prophecy |
| 2 | https://github.com/pduarte21/tla-plus-by-example |
| 1 | https://github.com/JoshuaRowePhantom/Phantom.Coroutines |
| 1 | https://github.com/Tuntii/KayaDB |
| 1 | https://github.com/Vanlightly/bookkeeper-tlaplus |
| 1 | https://github.com/danwt/demo-chain-replication |
| 1 | https://github.com/danwt/demo-primary-backup-replication |
| 1 | https://github.com/dgpv/SASwap_TLAplus_spec |
| 1 | https://github.com/dredozubov/hazmat |
| 1 | https://github.com/lorin/snapshot-isolation-tla |
| 1 | https://github.com/nikolskiy/learn-tla |
| 1 | https://github.com/oxarbitrage/zcash-p2p-spec |
| 1 | https://github.com/peterzeller/TLA-broadcast-algorithms |
| 1 | https://github.com/polikow/bully_election |
| 1 | https://github.com/stephanfr/minimalstdlib |
| 1 | https://github.com/wallstop/fortress-rollback |

Two notes for the paper. First, the `Vanlightly/*` repositories (17 tasks) sit
on a personal account but track industrial protocols. Second, class D covers
several personal accounts that hold company or research software, so the class
boundary between B and D is an editorial choice. The repository list above
lets a reader re-derive any other grouping.

### 5.6 Contamination risk of the scorable set

All 6 tasks with `evaluator_validation: satisfied` come from class A. Any
headline score computed today therefore measures the most contaminated part of
the dataset. Do not report a headline score without this caveat, and prioritize
class B and class D tasks for the next evaluator packages.

## 6. Comparison anchors from the literature notes

Evidence: `reaper-workspace/notes/literature.md` and the seven note files in
`reaper-workspace/papers/`. The PDF cache at `.context/literature-papers/` is
not present in this checkout.

**Gap warning.** The committed literature notes record venue, contribution, and
evaluation model. They do **not** record a task count for any of the 10
benchmarks. The only numbers in `reaper-workspace/papers/*.md` are publication
years. The task-count column below is therefore blank. Fill it from the PDFs
before the paper cites a number. Do not infer a count from memory.

### 6.1 Same-goal benchmarks (10)

| # | Benchmark | Year / venue | Task count | Source of tasks (committed record) | Evaluation method (committed record) |
|---|---|---|---|---|---|
| 1 | AgentBench | 2023 / ICLR 2024 | not recorded | Eight interactive environments unified into one suite | Per-environment task success against a central agent |
| 2 | SWE-bench | 2023 / ICLR 2024 | not recorded | GitHub issues plus merged pull requests and repository snapshots | Execution of tests taken from the repository history, applied to the model patch |
| 3 | WebArena | 2023 / ICLR 2024 | not recorded | Self-hosted web applications, tools, and knowledge sources | Functional success check on the resulting environment state, separate from the agent loop |
| 4 | VisualWebArena | 2024 / LLMAgents at ICLR 2024 | not recorded | Visually grounded tasks over the same self-hosted web environments | Functional evaluation over one shared environment; evaluator internals stay hidden |
| 5 | OSWorld | 2024 / NeurIPS 2024 D&B | not recorded | Task configurations that drive configured virtual machines | Setup, agent interaction, post-processing, and evaluation scripts that produce a reward |
| 6 | tau-bench | 2024 / ICLR 2025 | not recorded | Databases, API tools, policy documents, and task instances | State-based reward against an annotated goal state, plus consistency over repeated trials |
| 7 | AppWorld | 2024 / ACL 2024 | not recorded | Task variations generated from a scenario, with a validation solution | Robust state checks over evaluation data; the validation solution must pass the evaluator |
| 8 | AndroidWorld | 2024 / ICLR 2025 | not recorded | Task code with initialization, parameter generation, and teardown, run on an emulator | Success checking that reads the resulting operating-system and app state and returns a reward |
| 9 | ToolSandbox | 2024 / preprint | not recorded | Authored scenario definitions, kept apart from run-time rollout data | Milestones and minefields evaluated over arbitrary stateful event logs |
| 10 | CORE-Bench | 2024 / TMLR 2025 | not recorded | Research code repositories plus a task prompt | An agent report compared with intervals derived from the original results |

### 6.2 Same-approach works (2)

| # | Work | Year / venue | Task count | Source of tasks | Evaluation method |
|---|---|---|---|---|---|
| 1 | AgentBoard | 2024 / NeurIPS 2024 D&B | "nine agent tasks" (task families, per `literature.md`) | Nine existing agent task settings | Progress and skill diagnostics linked to aggregate views |
| 2 | GAIA | 2023 / ICLR 2024 | not recorded | General-assistant questions at three difficulty levels | Exact-answer matching |

### 6.3 Where TLA-AgentBench sits in that table

Use these committed values for the TLA-AgentBench row:

- Task count: 207 task packages; 81 with a complete task definition; 6 with a
  complete evaluator package (pre-refresh snapshot).
- Source of tasks: 52 pinned source repositories, imported byte-for-byte at a
  pinned commit with per-file SHA-256; 207 distinct lineages.
- Evaluation method: 10 mandatory checks run inside a network-disabled
  container; the evaluator uses TLC to check bidirectional refinement between the
  candidate and the golden spec (`docs/EVALUATION.md` section 1). The headline
  score is the percentage of tasks that pass every mandatory check. Absence of a
  configured mandatory check fails the task.
- Distinguishing feature against all 10 anchors: `literature.md` records that
  most benchmark figures omit provenance and content hashes. TLA-AgentBench
  publishes a hash-linked source record and a generated property index.

### 6.4 Action items before the comparison table ships

1. Recover the PDF cache or refetch the 12 papers, then record the exact task
   count for each in `reaper-workspace/notes/literature.md`.
2. Record whether each count means task instances, task templates, or
   environments. AndroidWorld and AppWorld both parameterize tasks, so a raw
   count is ambiguous.
3. Add a "provenance record" column. `literature.md` states that this is the
   main gap in the related work and the main claim for this paper.

## 7. Reproduction

Every number above is derived from committed files by reading:

- `dataset/tasks/*/task.yaml` (composition, provenance, scale, properties);
- `dataset/tasks/*/upstream/**` (bytes, lines, liveness signals);
- `dataset/tasks/*/analysis/**` (bounded-execution and behavior records);
- `dataset/metadata.yaml` (generated index and manifest hashes);
- `src/tla_agent_bench/models.py` (closed category taxonomy);
- `src/tla_dataset_curator/sources/catalog.yaml` (18 named catalog sources);
- `reaper-workspace/notes/literature.md` and `reaper-workspace/papers/*.md`.

No TLC run, no Docker run, and no private evaluator content was used. This note
contains no hidden check name, no trace content, no mutant description, and no
golden spec text.

Regenerate the property counts with `uv run tlacurator sync` after the dataset
re-run completes, then update section 4 and section 4.5 of this note.
