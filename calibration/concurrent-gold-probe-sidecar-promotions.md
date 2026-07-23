# Concurrent gold-probe semantic sidecar promotions

Date: 2026-07-21

## Promotion basis

This milestone promotes three successful records from the committed
`declared-surface-gold-probe-smallest10` report into permanent task-local
bounded semantic sidecars:

- `reusable-thread-barrier-core`;
- `split-waitset-blocking-queue`; and
- `auxiliary-variable-lock`.

The probe had already run each exact imported root against a candidate made by
changing only its outer module name to `Solution`. It used the complete
top-level declared constant and variable surface, extracted only constants
from the first imported configuration, and checked finite `Init`/`Next`
inclusion in both directions. It ran sequentially with Docker networking
disabled, a 60-second limit per direction, image
`sha256:94316897529011dc60e1f94c4ee35fc59844da70c20cf7e9ead72bedf8a73ad9`,
and pinned TLA+ Tools 1.7.4 JAR
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

No networkless rerun was necessary for this promotion: the permanent
contracts and scopes are byte/content checked against the committed report,
the exact source files, and the imported configurations. No protocol action,
prompt, imported source, or imported configuration was modified.

## Permanent contracts and scopes

### Reusable thread barrier

- Oracle: `Barrier`
- Constants: `N`
- Complete state: `pc`
- Scope: `CONSTANT N = 6`, exactly extracted from imported `Barrier.cfg`
- Source SHA-256:
  `e4a28b2900e3769602e700c3d474e5ac2147a1187ce80ef2f365a029abc5c220`

The committed gold result was:

- oracle → candidate: 258 generated / 64 distinct states, depth 7,
  0.635 seconds;
- candidate → oracle: 258 generated / 64 distinct states, depth 7,
  0.676 seconds.

### Split-waitset blocking queue

- Oracle: `BlockingQueueSplit`
- Constants: `BufCapacity`, `Consumers`, `Producers`
- Complete state: `buffer`, `waitSetC`, `waitSetP`
- Scope: capacity 3, producers `{p1,p2,p3,p4}`, and consumers `{c1,c2,c3}`,
  exactly extracted from imported `BlockingQueueSplit.cfg`
- Source SHA-256:
  `4ba5cd6e0dafcb9b532567b6216e9e1ad672bb95176c6a8754c6e66258d5e256`

The committed gold result was:

- oracle → candidate: 13,913 generated / 1,600 distinct states, depth 16,
  0.752 seconds;
- candidate → oracle: 13,913 generated / 1,600 distinct states, depth 16,
  0.759 seconds.

### Auxiliary-variable lock

- Oracle: `Lock`
- Constants: none
- Complete state: `lock`, `pc`
- Scope: no constant assignments; `semantic-small.cfg` is intentionally an
  empty, zero-byte file, matching extraction from imported `Lock.cfg`
- Source SHA-256:
  `f10562642cb5d9cb6a3d3912d93917fa692a97ab9a879fa3b3f2c7989098765f`

The committed gold result was:

- oracle → candidate: 33 generated / 12 distinct states, depth 5,
  0.667 seconds;
- candidate → oracle: 33 generated / 12 distinct states, depth 5,
  0.646 seconds.

## Verification

`tests/test_concurrent_gold_probe_promotions.py` checks, for every promoted
task:

1. the exact root still parses to the complete contract constant and variable
   declarations;
2. the permanent finite scope equals both the imported-config extraction and
   the committed probe scope;
3. the gold candidate hash and reversible rename evidence are reproduced by
   changing only the outer module header; and
4. the committed report records passing semantic comparison in both
   directions, the exact generated/distinct/depth counts above,
   `semantic_equivalence_assessed: true`, and `official_pass: null`.

## Limitations

- These are finite identity-refinement controls, not unbounded equivalence
  proofs and not evaluations of agent-generated solutions.
- The evaluator compares the complete declared state under `Init` and `Next`
  with stuttering allowed. It does not score imported invariants, temporal
  properties, fairness, deadlock behavior, action coverage, mutants, traces,
  or robustness scopes.
- A header-only identity pass validates sidecar feasibility and evaluator
  wiring. It does not establish that a prompt is sufficiently difficult,
  contamination-resistant, or behaviorally complete.
- All three results remain diagnostic. Their semantic contracts do not create
  an official benchmark task verdict; `official_pass` is null.

