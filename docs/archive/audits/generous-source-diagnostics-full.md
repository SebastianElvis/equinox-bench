# Full generous source diagnostic audit

## Scope and policy

This audit covers all 58 selected tasks whose `generous-v1` source diagnostic
was not clean. The run used 8 TLC workers, a 16 GiB Java heap, and a 600-second
limit for each exact upstream configuration. No result here is an agent
correctness score.

The timeout policy changed after the run. Every 600-second timeout now receives
one 30-minute high-resource retry before replacement. We do not reduce a source
scope, invent a configuration, repair a transition, or guess a constant.

| Disposition | Tasks | Meaning |
|---|---:|---|
| Expected counterexample; keep | 5 | The source documents the negative verdict. |
| General adapter pending | 16 | A reusable evaluator or exact-dependency fix is needed. |
| High-resource retry pending | 16 | Retry the exact timed-out configuration for 30 minutes. |
| Replace: source/config defect | 16 | The exact source is not ready for scored use. |
| Replace: tool incompatible | 5 | The source does not work with the pinned TLC policy. |

Detailed machine-readable evidence paths and provisional flags are in
[`registry/source-diagnostic-dispositions.yaml`](../../registry/source-diagnostic-dispositions.yaml).

## Expected counterexample

| Task | Source | Reason | Action |
|---|---|---|---|
| `alexander-dual-writes-vector-clock` | [upstream](https://github.com/Alexander-N/tla-specs) | `expected_upstream_liveness_counterexample` | Keep. |
| `asyncio-lock-cancel-holder-bug` | [upstream](https://github.com/Alexander-N/tla-specs) | `expected_upstream_liveness_counterexample` | Keep. |
| `asyncio-lock-canceled-waiter-bug` | [upstream](https://github.com/Alexander-N/tla-specs) | `expected_upstream_liveness_counterexample` | Keep. |
| `kame-chunk-recycle-microscopic` | [upstream](https://github.com/northriv/KAME) | `expected_upstream_safety_counterexample` | Keep and record the expected config verdict. |
| `ringmaster-checkpoint-coordination` | [upstream](https://github.com/tlaplus/Examples) | `expected_upstream_counterexample` | Keep and record the expected failure-config verdict. |

## General adapter pending

| Task | Source | Reason | Action |
|---|---|---|---|
| `bookkeeper-ledger-recovery` | [upstream](https://github.com/Vanlightly/bookkeeper-tlaplus) | `deadlock_option_provenance_review` | Prove the exact `-deadlock` command, adapt, and rerun; otherwise replace. |
| `cartesi-optimistic-batch-recovery` | [upstream](https://github.com/cartesi/sequencer) | `upstream_deadlock_check_disabled` | Apply the source-declared `-deadlock` option and rerun. |
| `cartesi-preemptive-batch-recovery` | [upstream](https://github.com/cartesi/sequencer) | `upstream_deadlock_check_disabled` | Apply the source-declared `-deadlock` option and rerun. |
| `kafka-kraft-kip-853` | [upstream](https://github.com/Vanlightly/kafka-tlaplus) | `exact_dependency_missing_types_module` | Import the exact types module and rerun. |
| `kafka-kraft-kip-996` | [upstream](https://github.com/Vanlightly/kafka-tlaplus) | `exact_dependency_missing_types_module` | Import the exact types module and rerun. |
| `ewd687a-diffusing-termination` | [upstream](https://github.com/tlaplus/Examples) | `diagnostic_report_capture_insufficient` | Capture the first error and classify again. |
| `peter-zeller-reliable-broadcast` | [upstream](https://github.com/peterzeller/TLA-broadcast-algorithms) | `upstream_deadlock_check_disabled` | Apply the documented `-deadlock` option and rerun. |
| `pingcap-collapse-rollbacks` | [upstream](https://github.com/pingcap/tla-plus) | `config_requires_same_stem_module` | Import exact test wrappers, bind config to wrapper, and rerun. |
| `pingcap-distributed-transaction` | [upstream](https://github.com/pingcap/tla-plus) | `config_requires_same_stem_module` | Import all exact test wrappers, bind configs, and rerun. |
| `pingcap-percolator` | [upstream](https://github.com/pingcap/tla-plus) | `config_requires_same_stem_module` | Import exact test wrappers, bind config to wrapper, and rerun. |
| `poison-pill-blocking-queue` | [upstream](https://github.com/lemmy/BlockingQueue) | `upstream_deadlock_check_disabled` | Apply the source-compatible `-deadlock` option and rerun. |
| `pull-raft` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `upstream_deadlock_check_disabled` | Apply the documented `-deadlock` option and rerun. |
| `pull-raft-variant-2` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `upstream_deadlock_check_disabled` | Apply the documented `-deadlock` option and rerun. |
| `raft-and-fsync` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `upstream_deadlock_check_disabled` | Apply the documented `-deadlock` option and rerun. |
| `raft-reconfiguration-joint-consensus` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `upstream_deadlock_check_disabled` | Apply the documented `-deadlock` option and rerun. |
| `standard-raft` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `upstream_deadlock_check_disabled` | Apply the documented `-deadlock` option and rerun. |

## High-resource retry pending

| Task | Source | Reason | Action |
|---|---|---|---|
| `byzantine-paxos-consistency-proof` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `dfinity-governance-ledger` | [upstream](https://github.com/dfinity/formal-models) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `dfinity-ii-migration` | [upstream](https://github.com/dfinity/formal-models) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `dfinity-people-parties` | [upstream](https://github.com/dfinity/formal-models) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `dfinity-sns-governance-ledger` | [upstream](https://github.com/dfinity/formal-models) | `exact_config_timeout_600s_with_module_mismatch` | Fix exact module selection, then retry. |
| `disk-paxos-hdisk-synod` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `flexible-raft` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `lamport-clocked-mutual-exclusion` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `lock-based-linked-list-queue` | [upstream](https://github.com/lorin/tla-prophecy) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `one-communication-step-consensus` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `poison-apple-blocking-queue` | [upstream](https://github.com/lemmy/BlockingQueue) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `practical-smr-multipaxos` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s_with_small_config_pass` | Retry the large config; the exact small config already passes. |
| `safra-asynchronous-termination` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s_with_small_config_pass` | Retry the large config; the exact small config already passes. |
| `sailfish-dag-consensus-checker` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |
| `snapshot-isolation-key-value-store` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s_with_other_config_pass` | Retry the large config; medium and small already pass. |
| `unreliable-failure-detector` | [upstream](https://github.com/tlaplus/Examples) | `exact_config_timeout_600s` | Retry the exact config for 1800 seconds. |

## Replace: source or configuration defect

| Task | Source | Reason | Action |
|---|---|---|---|
| `dfinity-ckbtc` | [upstream](https://github.com/dfinity/formal-models) | `exact_source_spec_evaluation_error` | Replace without repairing transitions. |
| `dfinity-subnet-splitting-v1` | [upstream](https://github.com/dfinity/formal-models) | `upstream_configs_missing_init_routing_table` | Replace; the exact dependency is now present, but all exact configs omit `INIT_ROUTING_TABLE`. |
| `dfinity-subnet-splitting-v2` | [upstream](https://github.com/dfinity/formal-models) | `upstream_configs_missing_subnet_id_list` | Replace; the exact dependency is now present, but all exact configs omit `SUBNET_ID_LIST`. |
| `dijkstra-scholten-termination-checker` | [upstream](https://github.com/tlaplus/Examples) | `wrong_graphs_provider_and_sany_false_success` | Replace duplicate; separately fix provider order and SANY detection. |
| `etcd-raft-model-checking` | [upstream](https://github.com/etcd-io/raft) | `exact_source_spec_evaluation_and_config_root_errors` | Replace; separately fix config-to-root selection. |
| `kafka-consumer-group-kip-848` | [upstream](https://github.com/Vanlightly/kafka-tlaplus) | `undocumented_invariant_counterexample` | Replace unless expected-negative evidence is found. |
| `kafka-replication-kraft-v3-5` | [upstream](https://github.com/Vanlightly/kafka-tlaplus) | `configured_safety_counterexample` | Replace. |
| `kame-chunk-allocation` | [upstream](https://github.com/northriv/KAME) | `documented_clean_config_counterexample` | Replace. |
| `kame-thread-epoch-seqlock-reclamation` | [upstream](https://github.com/northriv/KAME) | `documented_clean_config_counterexample` | Replace. |
| `kraft-pull-raft` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `undocumented_invariant_counterexample` | Replace unless expected-negative evidence is found. |
| `kraft-with-reconfiguration` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `undocumented_invariant_counterexample` | Replace. |
| `raft-reconfiguration-add-remove` | [upstream](https://github.com/Vanlightly/raft-tlaplus) | `upstream_config_missing_constant` | Replace; do not guess `MaxClusterSize`. |
| `spanning-algorithm-checker` | [upstream](https://github.com/tlaplus/Examples) | `undocumented_upstream_invariant_counterexample` | Replace because configured `TypeOK` fails. |
| `vsr-revisited` | [upstream](https://github.com/Vanlightly/vsr-tlaplus) | `exact_source_spec_evaluation_error` | Replace without repairing transitions. |
| `vsr-view-change-assume-new-view-change` | [upstream](https://github.com/Vanlightly/vsr-tlaplus) | `undocumented_upstream_deadlock` | Replace unless exact `-deadlock` evidence is found. |
| `vsr-view-change-incremental-resend` | [upstream](https://github.com/Vanlightly/vsr-tlaplus) | `undocumented_upstream_deadlock` | Replace unless exact `-deadlock` evidence is found. |

## Replace: pinned tool incompatible

| Task | Source | Reason | Action |
|---|---|---|---|
| `ccf-raft-model-checking` | [upstream](https://github.com/microsoft/CCF) | `pinned_toolchain_config_unsupported` | Replace under fixed TLA+ Tools 1.7.4. |
| `disruptor-mpmc-apalache` | [upstream](https://github.com/tlaplus/Examples) | `apalache_config_not_tlc_compatible` | Replace with a TLC-native source. |
| `disruptor-spmc-apalache` | [upstream](https://github.com/tlaplus/Examples) | `apalache_config_not_tlc_compatible` | Replace with a TLC-native source. |
| `ewd426-self-stabilizing-token-ring` | [upstream](https://github.com/tlaplus/Examples) | `alias_directive_unsupported_by_pinned_tlc` | Replace; do not rewrite the exact config. |
| `ewd840-json-trace-export` | [upstream](https://github.com/tlaplus/Examples) | `pinned_toolchain_missing_tlcext_dependency` | Replace tooling duplicate unless generally supported. |

## Cross-cutting evaluator work

The next general fixes are source-declared TLC options, exact dependency
closure, config-to-entry-module selection, strict SANY semantic-error detection,
and structured capture of the first TLC error. After those fixes, rerun only
the affected tasks. Run the 16 high-resource retries separately. Tasks remain
ineligible for semantic scoring until their source diagnostics and exact
bidirectional bindings are validated.
