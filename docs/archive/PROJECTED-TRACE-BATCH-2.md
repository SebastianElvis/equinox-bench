# Second deterministic projected-trace batch

The second scale batch applies the same committed-input audit, frozen
distinct-state ranking, host-wide TLC lock, and fail-closed extraction policy
as batch 1. It excludes the auxiliary lock and all ten tasks selected by the
first batch, then selects ranks 12 through 21 from the same 35-task eligible
set. The limits remain 20 traces, depth 12, 1,000 raw states, and 120 seconds
per task.

| Overall rank | Task | Dossier states | Result | Positive traces |
|---:|---|---:|---|---:|
| 12 | `synchronous-termination-apalache-instance` | 129 | extracted | 20 |
| 13 | `chang-roberts-apalache-instance` | 137 | extracted | 20 |
| 14 | `chang-roberts-ring-election-checker` | 137 | extracted | 20 |
| 15 | `kame-atomic-shared-orphan-chain` | 269 | extracted | 20 |
| 16 | `asyncio-lock-cancel-holder-bug` | 295 | extracted | 20 |
| 17 | `spanning-tree-topology` | 1,236 | state limit | 0 |
| 18 | `bounded-blocking-queue` | 1,600 | state limit | 0 |
| 19 | `kame-orphan-chain-adoption` | 1,715 | state limit | 0 |
| 20 | `pingcap-distributed-transaction` | 1,722 | state limit | 0 |
| 21 | `kame-separate-counts-orphan-chain` | 1,944 | state limit | 0 |

All five retained graphs exhausted completely and admit the 20 deterministic
nonempty walks requested. The other five reached the predeclared 1,000-state
ceiling. Their partial files were deleted and the registry records
`state_limit_exceeded`; the batch does not turn a truncated graph into trace
evidence or manufacture traces to fill a quota.

After batch 2, 16 of the 35 eligible tasks have deterministic trace bases: the
initial auxiliary-lock basis, ten batch-1 bases, and five new bases. Nineteen
eligible tasks remain without trace bases. These counts and the exact task IDs
are machine-checked in the batch-2 registry's cumulative audit.

The registry and all trace bases remain diagnostic only. Their
`official_pass` fields are null, and bounded finite evidence does not establish
unbounded correctness.

Validate the report and cumulative audit without running TLC:

```text
uv run python scripts/run_projected_trace_batch_2.py \
  --output registry/projected-trace-smallest10-batch2-v1.json \
  --check
```
