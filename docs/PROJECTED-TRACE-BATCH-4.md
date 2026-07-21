# Fourth deterministic projected-trace batch

Batch 4 raises the predeclared raw-state extraction capacity from 2,500 to
5,000 and selects at most five eligible committed finite dossiers in frozen
`(distinct_states, task_id)` order. This is capacity only: the observable
projection, source artifacts, configurations, 20-trace target, depth 12,
120-second timeout, seed, fingerprint polynomial, single worker, complete-graph
requirement, and shared host lock are unchanged.

Only three eligible untraced tasks fit under the new cap:

| Task | Raw states | Projected edges | Positive traces | Result |
|---|---:|---:|---:|---|
| `btree-key-value-store-core` | 2,641 | 28,584 | 20 | extracted |
| `kame-chunk-recycle-microscopic` | 3,922 | 8,523 | 20 | extracted |
| `spanning-tree-all-topologies` | 3,984 | 21,720 | 20 | extracted |

All three graphs exhausted completely with zero states left on their TLC
queues, and each admits 20 deterministic nonempty traces without padding. The
next eligible untraced task, `azure-engine-reclamation-recovery`, has 11,425
frozen distinct states and is explicitly excluded by the 5,000-state cap.

The cumulative audit covers 24 of 37 currently eligible tasks and leaves 13
without trace bases. The registry and evidence remain diagnostic only;
`official_pass` is null throughout. Timeouts, partial graphs, and over-cap
graphs still retain no evidence.

Validate the frozen registry without rerunning TLC:

```text
uv run python scripts/run_projected_trace_batch_4.py \
  --output registry/projected-trace-cap5000-batch4-v1.json \
  --check
```
