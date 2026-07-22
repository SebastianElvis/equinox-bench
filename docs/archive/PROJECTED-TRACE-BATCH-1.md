# First deterministic projected-trace batch

The first scale batch audits every committed breadth task that has all three of
a semantic contract, a mechanically exact finite-evaluation dossier, and an
observable interface. It validates that the interface variables exactly match
the contract, ranks eligible tasks by the frozen oracle-in-candidate distinct
state count and task ID, excludes the previously traced auxiliary lock, and
selects the next ten tasks.

The frozen selection is:

| Rank after exclusion | Task | Raw states | Positive traces |
|---:|---|---:|---:|
| 1 | `byzantine-paxos-consensus` | 4 | 3 |
| 2 | `spanning-algorithm-checker` | 16 | 20 |
| 3 | `kame-chunk-claim-publication` | 17 | 20 |
| 4 | `distributed-spanning-tree` | 26 | 20 |
| 5 | `kayadb-wal-crash-recovery` | 30 | 20 |
| 6 | `yoyo-election-without-pruning` | 60 | 20 |
| 7 | `reusable-thread-barrier-core` | 64 | 20 |
| 8 | `dining-philosophers` | 67 | 20 |
| 9 | `yoyo-election-with-pruning` | 102 | 20 |
| 10 | `synchronous-termination-abstraction` | 129 | 20 |

All ten TLC graphs exhaust under the pinned networkless toolchain. Nine graphs
admit at least twenty deterministic nonempty walks within depth 12 and emit the
full target. Byzantine Paxos has one initial projected state with exactly three
outgoing transitions to three terminal states. Its complete graph therefore
admits exactly three nonempty traces; the evidence explicitly records a
shortfall of 17 rather than manufacturing repetitions or stuttering actions.

The batch runner handles every selected task independently. A timeout,
incomplete graph, unsupported binding, hash drift, or TLC failure removes that
task's output and records a stable fail-closed reason while allowing later
tasks to continue. Every actual TLC invocation is serialized by the same
host-wide lock as semantic gold probes.

The registry report and individual trace bases are diagnostic evidence only:
`official_pass` remains null throughout, and neither bounded traces nor an
exhausted finite graph establish unbounded correctness.

Validate the frozen batch without executing TLC:

```text
uv run python scripts/run_projected_trace_batch.py \
  --output registry/projected-trace-smallest10-v1.json \
  --check
```
