# Declared-surface automatic gold probe: next ten eligible roots (v4)

Date: 2026-07-21

## Cumulative frozen selection

V4 passes three `--exclude-report` arguments in chronological order:

1. `registry/declared-surface-gold-probe-smallest10.json`;
2. `registry/declared-surface-gold-probe-smallest10-v2.json`; and
3. `registry/declared-surface-gold-probe-smallest10-v3.json`.

The runner verifies and records each report hash and excludes the union of all
30 task IDs. Tasks that acquired semantic contracts are independently
ineligible. Applying the unchanged source/header/`Init`/`Next`/config checks
and sorting by `(source_bytes, task_id)` selected:

1. `multiple-consumer-single-producer-queue`;
2. `hazmat-secret-store-recovery`;
3. `ccf-consistency-generic`;
4. `lock-based-linked-list-queue`;
5. `pingcap-percolator`;
6. `kame-orphan-chain-adoption`;
7. `kame-atomic-shared-orphan-chain`;
8. `cosmos-anomalies`;
9. `cartesi-preemptive-batch-recovery`; and
10. `unreliable-failure-detector`.

Every candidate was the exact imported source with only the verified outer
module name changed to `Solution`. Temporary contracts used the complete
audited declaration surface, and temporary configs used only imported
`CONSTANT(S)` blocks.

## Execution

The batch used the current `tla-agent-bench:semantic-current` image,
network-disabled Docker, 8 CPUs, 16 GB memory, sequential execution, and 60
seconds per semantic direction. At launch the image resolved to
`sha256:a62eac843d9b913d891dfdcb90b95687d233efc34d18a2e12d77ce324e72fe72`.
The evaluator reports pinned TLA+ Tools 1.7.4.

## Results

V4 produced exactly two passes, three timeouts, five infrastructure failures,
and zero semantic mismatches. State columns are generated / distinct / depth /
TLC seconds.

| Rank | Task | Source bytes | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---:|---|---|---|
| 1 | `multiple-consumer-single-producer-queue` | 12,888 | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 2 | `hazmat-secret-store-recovery` | 13,143 | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 3 | `ccf-consistency-generic` | 13,871 | timeout | — / — / — / 60.042 | — / — / — / 60.059 |
| 4 | `lock-based-linked-list-queue` | 13,880 | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 5 | `pingcap-percolator` | 15,022 | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 6 | `kame-orphan-chain-adoption` | 15,328 | pass | 8,357 / 1,715 / 20 / 0.786 | 8,357 / 1,715 / 20 / 0.811 |
| 7 | `kame-atomic-shared-orphan-chain` | 15,495 | pass | 1,235 / 269 / 10 / 0.689 | 1,235 / 269 / 10 / 0.700 |
| 8 | `cosmos-anomalies` | 15,762 | infrastructure | pre-wrapper rejection | pre-wrapper rejection |
| 9 | `cartesi-preemptive-batch-recovery` | 17,112 | timeout | — / — / — / 60.005 | — / — / — / 60.021 |
| 10 | `unreliable-failure-detector` | 17,863 | timeout | — / — / — / 60.067 | — / — / — / 60.063 |

All five infrastructure results were explicit evaluator rejections of finite
config assignments to root-level operators that are not declared constants:

- MPSC queue: `cons1`, `cons2`, and `cons3`;
- Hazmat recovery: `claude`, `codex`, `v1`, and `v2`;
- linked-list queue: `NoVal`;
- Percolator: `c1`, `c2`, and `c3`; and
- Cosmos anomalies: `Checkpoints`, `Epochs`, and `LogIndices`.

The automatic probe cannot safely infer the required model-value mappings.
The evaluator can propagate task-local, audited
`nullary_operator_overrides`; these five tasks need that evidence before a
rerun. They are infrastructure limitations, not semantic differences.

## Interpretation and limitations

- Passing results establish finite equality of `Init` and `Next` only.
- Timed-out searches do not establish semantic equivalence or final state
  counts.
- Source invariants, temporal properties, fairness, deadlock directives,
  mutants, robustness, and prompt fidelity remain outside this probe.
- No task is promoted, and every task preserves `official_pass: null`.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v4.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v3.json \
  --probe-version declared-surface-smallest10-v4 \
  --image tla-agent-bench:semantic-current

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v4.json \
  --check

uv run pytest tests/test_declared_surface_gold_probe_v4.py
```
