# Third deterministic projected-trace batch

Batch 3 retries the five batch-2 tasks that failed closed at the 1,000-state
capacity limit. It raises only the raw-state extraction capacity to 2,500.
The observable projection, source artifacts, configurations, trace target of
20, depth limit of 12, 120-second timeout, deterministic seed, fingerprint
polynomial, single worker, full-graph requirement, and host-wide lock are
unchanged. This is a capacity change, not a semantic change.

The runner mechanically reads the batch-2 registry and requires the retry set
to be exactly its five `state_limit_exceeded` results, each without a retained
partial evidence file. It may then select up to five further eligible untraced
tasks in frozen `(distinct_states, task_id)` order, but only when their dossier
state count is at most 2,500. No additional task qualifies: the next candidate,
`btree-key-value-store-core`, has 2,641 frozen distinct states.

| Overall rank | Task | Raw states | Positive traces | Result |
|---:|---|---:|---:|---|
| 17 | `spanning-tree-topology` | 1,236 | 20 | extracted |
| 18 | `bounded-blocking-queue` | 1,600 | 20 | extracted |
| 19 | `kame-orphan-chain-adoption` | 1,715 | 20 | extracted |
| 20 | `pingcap-distributed-transaction` | 1,722 | 20 | extracted |
| 21 | `kame-separate-counts-orphan-chain` | 1,944 | 20 | extracted |

All five TLC graphs exhausted completely, each admitted the full 20-trace
target, and none has a trace shortfall. The retained evidence records zero
states left on the exploration queue. A timeout, incomplete graph, or graph
larger than 2,500 states would still be deleted and reported as failed closed.

The cumulative audit now records trace bases for 21 of the 35 eligible tasks,
leaving 14 without trace bases. All evidence remains diagnostic only and has a
null `official_pass` field.

Validate the frozen report without rerunning TLC:

```text
uv run python scripts/run_projected_trace_batch_3.py \
  --output registry/projected-trace-cap2500-batch3-v1.json \
  --check
```
