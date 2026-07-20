# Declared-surface automatic gold probe: next ten eligible roots (v3)

Date: 2026-07-21

## Selection and execution

Batch v3 uses the same deterministic eligibility checks as v1 and v2. It
excludes every task in the committed v2 report through
`--exclude-report registry/declared-surface-gold-probe-smallest10-v2.json`.
Previously promoted v1 tasks are independently excluded because they now have
semantic contracts.

The remaining candidates were ordered by `(source_bytes, task_id)`, producing:

1. `ewd840-ring-termination`;
2. `kame-chunk-claim-publication`;
3. `disruptor-mpmc`;
4. `teaching-concurrency-simple-regular`;
5. `kame-separate-counts-orphan-chain`;
6. `herlihy-wing-prophecy-queue`;
7. `spanning-tree-topology`;
8. `byzantine-paxos-consensus`;
9. `bounded-btree-operations`; and
10. `yoyo-election-all-graphs`.

Every temporary candidate was the exact imported root with only its verified
outer module name changed to `Solution`. Contracts used the complete audited
top-level declarations, and finite configs used only the first imported
configuration's extracted `CONSTANT(S)` block.

The runner invoked `tla-agent-bench:semantic-current` sequentially with
Docker network access disabled, 8 CPUs, 16 GB memory, and 60 seconds per
direction. At execution time the image resolved to
`sha256:a62eac843d9b913d891dfdcb90b95687d233efc34d18a2e12d77ce324e72fe72`.
The evaluator reports the pinned TLA+ Tools 1.7.4 JAR.

## Results

V3 produced exactly seven passes, one timeout, two infrastructure failures,
and zero semantic mismatches. State columns are generated / distinct / depth /
TLC seconds.

| Rank | Task | Source bytes | Class | Oracle → candidate | Candidate → oracle |
|---:|---|---:|---|---|---|
| 1 | `ewd840-ring-termination` | 8,874 | pass | 2,303 / 302 / 9 / 0.683 | 2,303 / 302 / 9 / 0.675 |
| 2 | `kame-chunk-claim-publication` | 9,064 | pass | 39 / 17 / 5 / 0.648 | 39 / 17 / 5 / 0.656 |
| 3 | `disruptor-mpmc` | 9,143 | timeout | — / — / — / 60.057 | — / — / — / 60.032 |
| 4 | `teaching-concurrency-simple-regular` | 9,760 | pass | 1,732,502 / 277,726 / 25 / 5.929 | 1,732,502 / 277,726 / 25 / 5.909 |
| 5 | `kame-separate-counts-orphan-chain` | 10,301 | pass | 9,244 / 1,944 / 14 / 0.813 | 9,244 / 1,944 / 14 / 0.790 |
| 6 | `herlihy-wing-prophecy-queue` | 10,374 | infrastructure | pre-SANY rejection | pre-SANY rejection |
| 7 | `spanning-tree-topology` | 10,904 | pass | 11,514 / 1,236 / 5 / 0.736 | 11,514 / 1,236 / 5 / 0.764 |
| 8 | `byzantine-paxos-consensus` | 11,141 | pass | 8 / 4 / 2 / 0.698 | 8 / 4 / 2 / 0.667 |
| 9 | `bounded-btree-operations` | 11,350 | infrastructure | pre-SANY rejection | pre-SANY rejection |
| 10 | `yoyo-election-all-graphs` | 12,633 | pass | 75,266 / 26,731 / 39 / 11.425 | 75,266 / 26,731 / 39 / 11.478 |

Disruptor MPMC reached its fixed limit in both directions. Because neither
search exhausted, the report does not claim final state counts or semantic
equivalence.

The two infrastructure cases are finite operator-override limitations detected
by the current evaluator before wrapper generation:

- Herlihy–Wing defines `null == CHOOSE x : x \notin Values`, while the imported
  config assigns `null = null`. `null` is not a declared constant.
- The B-tree defines `NIL` and `MISSING` with unbounded `CHOOSE`, while its
  imported config assigns finite model values. Neither name is a declared
  constant.

The automatic probe does not infer a model-value mapping for undeclared
operators, because choosing one without an explicit audit would be unsafe.
The evaluator can propagate audited mappings through
`nullary_operator_overrides`; these two tasks need that task-local evidence
before they can be rerun. Both are therefore infrastructure results, not
semantic mismatches.

## Limitations

- A pass proves equality only for one imported finite scope over the complete
  declared state vector.
- The probe does not check imported invariants, liveness, fairness, deadlock
  directives, mutants, robustness, or prompt fidelity.
- The tiny four-state Byzantine Paxos result and the 277,726-state teaching
  example are both feasibility measurements, not difficulty scores.
- No task is promoted by this batch, and every result retains
  `official_pass: null`.

## Reproduction

```sh
uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v3.json \
  --exclude-report registry/declared-surface-gold-probe-smallest10-v2.json \
  --probe-version declared-surface-smallest10-v3 \
  --image tla-agent-bench:semantic-current

uv run python scripts/run_declared_surface_gold_probe.py \
  --output registry/declared-surface-gold-probe-smallest10-v3.json \
  --check

uv run pytest tests/test_declared_surface_gold_probe_v3.py
```
