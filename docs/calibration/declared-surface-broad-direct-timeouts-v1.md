# Broad exact-direct probes: three bounded timeouts

Date: 2026-07-21

Three source-grounded identity probes reached TLC in both refinement directions
but did not exhaust within the 60-second diagnostic bound:

- `poison-apple-blocking-queue` (concurrent BlockingQueue poison-apple model),
- `pingcap-raft-merge` (distributed Raft region-merge model), and
- `raft-and-fsync` (distributed Raft persistence-ordering model).

For every task, SANY resolved the upstream `Init`, `Next`, and complete state
vector, the imported TLC configuration was bound from its recorded source, and
the candidate was produced only by a reversible module-header rename. Both TLC
directions produced progress with tens of thousands or hundreds of thousands
of distinct states before timing out. These results therefore record bounded
state-space cost, not a parser or adapter failure and not semantic equivalence.
They are diagnostic results only: `semantic_pass` and `official_pass` remain
null and no benchmark score is inferred.

The frozen reports can be validated without rerunning TLC:

```sh
for report in \
  registry/declared-surface-broad-eighteenth1-v1.json \
  registry/declared-surface-broad-nineteenth1-v1.json \
  registry/declared-surface-broad-twentieth1-v1.json
do
  uv run python scripts/run_declared_surface_gold_probe.py \
    --output "$report" --check
done
```
