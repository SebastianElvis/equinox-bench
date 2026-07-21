# Generous source diagnostic audit: tasks 1–40

## Scope

This audit covers the first 40 tasks in `registry/scored-slate.yaml`. Each task
received 8 TLC workers, a 16 GiB Java heap, and up to 10 minutes for each exact
upstream configuration. These results are diagnostic only. They do not enter
the benchmark correctness score.

## Result classes

| Task | Source | Observed result | Neutral classification | Action |
|---|---|---|---|---|
| `alexander-dual-writes-vector-clock` | [Alexander-N/tla-specs](https://github.com/Alexander-N/tla-specs) | TLC exit 13 | `expected_upstream_liveness_counterexample` | Keep. The source documents the dual-write race and expected error trace. |
| `asyncio-lock-cancel-holder-bug` | [Alexander-N/tla-specs](https://github.com/Alexander-N/tla-specs) | TLC exit 13 | `expected_upstream_liveness_counterexample` | Keep. The source documents the expected deadlock trace. |
| `asyncio-lock-canceled-waiter-bug` | [Alexander-N/tla-specs](https://github.com/Alexander-N/tla-specs) | TLC exit 13 | `expected_upstream_liveness_counterexample` | Keep. The source documents the expected canceled-waiter trace. |
| `bookkeeper-ledger-recovery` | [Vanlightly/bookkeeper-tlaplus](https://github.com/Vanlightly/bookkeeper-tlaplus) | TLC exit 11 | `deadlock_option_provenance_review` | Review before adding a general adapter. The upstream `-deadlock` example names a related version, not the imported master module. Replace if exact provenance cannot be proved. |
| `cartesi-optimistic-batch-recovery` | [cartesi/sequencer](https://github.com/cartesi/sequencer) | TLC exit 11 | `upstream_disabling_deadlock_not_applied` | Add a general, source-declared `check_deadlock: false` adapter and rerun. Do not edit the source config. |
| `cartesi-preemptive-batch-recovery` | [cartesi/sequencer](https://github.com/cartesi/sequencer) | TLC exit 11 | `upstream_disabling_deadlock_not_applied` | Add the same general adapter and rerun. |
| `byzantine-paxos-consistency-proof` | [TLA+ Examples](https://github.com/tlaplus/Examples) | Timeout after 600 seconds | `exact_upstream_config_exceeds_limit` | Replace. `byzantine-paxos-vote-proof` is the closest source candidate but still needs a prompt and pinned smoke run. |
| `dfinity-governance-ledger` | [dfinity/formal-models](https://github.com/dfinity/formal-models) | Timeout after 600 seconds | `exact_upstream_config_exceeds_limit` | Replace. `ccf-single-node-consistency` is the closest candidate but still needs pinned runtime evidence. |
| `dfinity-ii-migration` | [dfinity/formal-models](https://github.com/dfinity/formal-models) | Timeout after 600 seconds | `exact_upstream_config_exceeds_limit` | Replace or find a general source-compatible runtime adapter. No ready replacement is known. |
| `ccf-raft-model-checking` | [microsoft/CCF](https://github.com/microsoft/CCF) | TLC exit 255 | `pinned_toolchain_config_unsupported` | Replace under the fixed TLA+ Tools 1.7.4 policy. Do not rewrite the upstream config. |
| `dfinity-ckbtc` | [dfinity/formal-models](https://github.com/dfinity/formal-models) | TLC exit 75 | `exact_source_spec_evaluation_error` | Replace. Do not repair the source transition system or stale translation. |

## Replacement audit

No failing task above has an immediately ready, quota-matched replacement.
The two strongest near-candidates are:

- `byzantine-paxos-vote-proof`: exact upstream finite config and meaningful
  properties, but no prompt or pinned smoke report yet;
- `ccf-single-node-consistency`: prompt-ready with 12 configured invariants,
  but no successful pinned smoke report yet.

`distributed-spanning-tree` is fast but configures only `TypeOK`, so it does
not meet the meaningful-property rule. The ArmoniK reserves run with TLA+
Tools 1.8.0 but fail with the benchmark's pinned 1.7.4 toolchain. They are not
ready replacements.

## Policy consequence

Expected upstream counterexamples may remain when the task prompt and oracle
explicitly require that behavior. Adapter cases need one general evaluator
feature backed by an exact upstream command. Source errors, unsupported exact
configs, and configurations that exceed the generous limit enter the
replacement queue. None of these outcomes is an agent correctness result.
