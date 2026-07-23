# Distributed declared-surface semantic promotions

Date: 2026-07-21

## Scope of this promotion

Three passing distributed tasks from the committed
[`declared-surface-gold-probe-smallest10.json`](../../registry/declared-surface-gold-probe-smallest10.json)
report now have permanent bounded semantic sidecars:

- `ewd426-self-stabilizing-token-ring`
- `synchronous-termination-abstraction`
- `spanning-tree-all-topologies`

For each task, `semantic-contract.yaml` reproduces the complete top-level
constant and variable declarations recorded by
[`contract-scaffolding-audit.yaml`](../../registry/contract-scaffolding-audit.yaml).
`semantic-small.cfg` is exactly the `CONSTANT(S)` block extracted from the
pinned imported TLC configuration by the probe. No protocol action, guard,
helper, invariant, temporal property, source module, or prompt was generated
or modified.

The gold candidate in every probe was the exact imported root with only its
outer module name changed to `Solution`. Reversing that one header edit
recovered the original bytes and source SHA-256.

## Committed probe evidence

The original probe ran both semantic directions in network-disabled Docker
using TLA+ Tools 1.7.4, whose JAR SHA-256 was
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.
State columns below are generated / distinct / depth / TLC seconds.

| Task | Oracle → candidate | Candidate → oracle |
|---|---:|---:|
| EWD426 token ring | 295,488 / 46,656 / 1 / 1.128 | 295,488 / 46,656 / 1 / 1.104 |
| Synchronous termination abstraction | 3,851 / 129 / 1 / 0.699 | 3,851 / 129 / 1 / 0.671 |
| Spanning tree over all four-node topologies | 25,768 / 3,984 / 4 / 0.848 | 25,768 / 3,984 / 4 / 0.854 |

All six directions passed. Each task recorded
`semantic_equivalence_assessed: true` and `semantic_pass: true`. The probe and
these permanent sidecars remain diagnostic: `official_pass` is `null`.

After promotion, the permanent files were rerun with `--network none` against
exact header-renamed gold candidates using image
`sha256:fcc212b0d69bb9bf47aa6e11037dff3e47bf8ba546ddd325d0665d8c11a7aaeb`.
All six directions passed again with identical generated and distinct state
counts. The confirmation TLC durations were:

| Task | Oracle → candidate | Candidate → oracle |
|---|---:|---:|
| EWD426 token ring | 1.151 s | 1.107 s |
| Synchronous termination abstraction | 0.687 s | 0.673 s |
| Spanning tree | 0.797 s | 0.797 s |

The confirmation results also retained `official_pass: null`.

The promoted finite assignments are:

| Task | Imported finite constants |
|---|---|
| EWD426 token ring | `N = 6`, `M = 6` |
| Synchronous termination abstraction | `N = 7` |
| Spanning tree | `Nodes = {n1, n2, n3, n4}`, `MaxCardinality = 5`, `Root = n1` |

## Interpretation and limitations

These identity checks establish that the current instance-based evaluator can
load the exact imported transition system and exhaust the declared finite
scope in both directions. They are useful gold and infrastructure checks, not
model-difficulty measurements.

- Equality is checked only for the imported finite constants and complete
  declared variable vector. It does not prove unbounded equivalence.
- The checker compares `Init` and `Next`, with stuttering allowed on both
  sides. Imported invariants, deadlock settings, fairness, aliases, and
  temporal properties are intentionally not correctness gates here.
- No existential projection over candidate auxiliary state is implemented.
- No negative traces, mutants, robustness permutations, action-coverage
  thresholds, liveness/fairness sensitivity, or official all-gates verdict is
  supplied.
- The EWD426 and synchronous-termination searches have depth 1 because their
  imported `Init` predicates enumerate many states; their large distinct-state
  counts must not be mistaken for long behavioral traces.
- Exact header-renamed gold passing does not establish that the
  natural-language prompt is behaviorally complete or that frontier agents
  will solve the task.

The focused regression test
[`test_gold_probe_distributed_promotions.py`](../../tests/test_gold_probe_distributed_promotions.py)
checks the audited declaration vectors, exact extracted constants and hashes,
reversible header-only candidates, and the committed bidirectional pass
counts.
