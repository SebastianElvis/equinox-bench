# Transferable-token mutual exclusion machine audit

Status: `local_machine_audited_pending_docker_and_independent_expert_review`.

## Frozen local evidence

- Task digest:
  `sha256:712faea5c408d900129413610b746f71e3d7f91cb84749c7cd3fdac5ecf1feed`.
- Oracle SHA-256:
  `3483ca0ca04065c86e4003c4daf0cf419feaba343cea1c1e2c6dc9774ae7143f`.
- The direct oracle and a genuine translated PlusCal implementation pass all
  ten mandatory gates using the local pinned TLA+ toolchain. Their task and
  submission digests are recorded in `golden-final-score.json` and
  `pluscal-final-score.json`.
- All 40 trace witnesses (20 positive and 20 distinct negative) are
  machine-validated against the oracle.
- All 14 retained mutants are machine-distinguished (kill rate 1.0): twelve by
  targeted positive/negative replay and two weakened-fairness mutants by full
  local scoring.
- Four fairness/lasso cases cover candidate-declared progress, independent
  hidden progress, omitted fairness, and weak-versus-strong transfer fairness.

The two fairness-mutant scores evaluated task digest
`sha256:323fd2499438a2ddf1e7616721ce91110ed5c57670fd9d81abddcce597453bd1`.
Recording their result digests and freezing the accurate complete-graph model
title produced the task digest above. The semantic modules and checks did not
change between those digests. The aggregate mutant audit records both values.

Evidence SHA-256 digests:

- trace audit:
  `68ec74540300be12b6640764c60038ce7c8da731734b8338a373a9a86131e8ef`;
- mutant audit:
  `872ed1c851a2e63b43365b9b85824ff06601f364cbcfe8033f226999327f859c`;
- fairness audit:
  `37128555b4a1e2e6a8a768570c26c7d6ed59c9988a17f11819209747baf8b3f5`;
- final local direct score:
  `f611238571f7a5c180ee4e9416d2692d36c21ae2eeae19b8a32ad5914009be2f`;
- final local PlusCal score:
  `1db89c5b2d6561178b61b3599c599a70d5f717e82d42c4ad7349993a5a0afad1`.

## Observable API audit

The manifest publishes the exact representation consumed by `private/Check.tla`:

- `Control` is exactly `{"idle", "waiting", "critical"}`;
- `phase` has type `[Proc -> Control]`;
- `token` is an element of `Proc`; and
- `Request(p)`, `Enter(p)`, `Exit(p)`, and `Pass(p)` are required public
  parameterized actions.

Contract lint checks one type alias and both observable variables with no
issues. The evaluator API audit finds nine private configurations and confirms
that they refer only to the approved `Check.tla` wrapper.

## Exhaustive scopes

| Scope | Generated states | Distinct states |
|---|---:|---:|
| edge (one process) | 4 | 3 |
| small (two processes) | 24 | 12 |
| medium (three processes) | 99 | 36 |

All four required actions are reachable. In the three-process exhaustive
scope, TLC observes 48 `Request`, 12 `Enter`, 12 `Exit`, and 24 `Pass`
transitions.

## Fairness controls

The oracle and candidate progress checks pass with weak fairness on each
process's `Enter` and `Exit`, plus strong fairness on each `Pass`. Removing all
fairness produces temporal counterexamples for all three liveness checks.
Replacing strong `Pass` fairness with weak fairness also produces temporal
counterexamples: a holder can repeatedly request, enter, and exit, so transfer
is recurrently but not continuously enabled while another process waits.

## Provenance limitation

The model abstracts a token-ring lineage but does not expose or enforce a ring
successor relation: a pass may choose any other process. This is documented in
the task rationale and source audit. The task is classified as an
expert-designed anchor, not an artifact-backed reconstruction.

## Reproduction

```sh
uv run tlabench validate-task tasks/dev/token-ring-mutex --private
uv run tlabench lint-contract tasks/dev/token-ring-mutex
uv run tlabench audit-evaluator-api tasks/dev/token-ring-mutex
uv run tlabench audit-traces tasks/dev/token-ring-mutex \
  tasks/dev/token-ring-mutex/oracle --jobs 1 \
  --output curation/mutants/token-ring-mutex/trace-audit.json
uv run tlabench score tasks/dev/token-ring-mutex \
  tasks/dev/token-ring-mutex/oracle --curation --workers 4 \
  --output curation/mutants/token-ring-mutex/golden-final-score.json
uv run tlabench score tasks/dev/token-ring-mutex \
  examples/submissions/token-ring-mutex/pluscal --curation --workers 4 \
  --output curation/mutants/token-ring-mutex/pluscal-final-score.json
```

The scoring integration test module passes. Docker scoring and an independent
Expert B review have not yet been performed; neither is claimed here.
