# Fifth deterministic projected-trace batch

Batch 5 applies the batch-4 machinery without changing capacity or semantics.
It uses the same 5,000-state full-exhaustion cap, 20-trace target, depth 12,
120-second timeout, deterministic seed and fingerprint polynomial, single TLC
worker, networkless pinned toolchain, and shared host lock.

Two dossiers became eligible after the batch-4 snapshot:
`single-lane-bridge-coordination` and
`phantom-read-copy-update-memory-safety`. The bridge has 3,605 frozen distinct
states and is the sole next untraced task below the 5,000-state cap. Phantom
RCU has 311,988 states and remains outside this capacity. The deterministic
audit therefore contains 39 eligible tasks rather than the prior 37.

The bridge graph exhausted completely:

| Task | Raw/projected states | Projected edges | Positive traces | Shortfall |
|---|---:|---:|---:|---:|
| `single-lane-bridge-coordination` | 3,605 | 13,128 | 20 | 0 |

The retained evidence records zero states left on the TLC queue. No partial
graph or padded trace is retained. The cumulative audit now covers 25 of 39
eligible tasks and leaves 14 without trace bases. The next-ranked unextracted
task is `azure-engine-reclamation-recovery` at 11,425 states; Phantom RCU
appears later in the same frozen ranking.

The registry and trace basis remain diagnostic only, with `official_pass`
null. Validate the frozen report without rerunning TLC:

```text
uv run python scripts/run_projected_trace_batch_5.py \
  --output registry/projected-trace-cap5000-batch5-v1.json \
  --check
```
