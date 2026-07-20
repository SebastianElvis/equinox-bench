# Abortable queue lock executable refreeze

Date: 2026-07-20

## Frozen contract

The normalized task digest is
`sha256:b6ff4d6ec20cc9068bcaa6af651df70907ca5d3306d490350c190c0afcc92478`.
Contract lint checks seven closed aliases and 17 observable variables with
zero issues. Private validation passes, and the evaluator API audit accepts
all 19 hidden configurations.

The refreeze found and repaired one real evaluator-independence defect.
`HiddenSafety` previously conjoined candidate-authored `Safety`, causing a
false candidate property to contaminate execution, refinement, and liveness
gates. `Check.tla` now independently defines the hidden queue, owner/grant,
link-repair, attempt-accounting, log, repair, and outcome disciplines.

## Executable evidence

The final direct and genuine translated PlusCal submissions pass all ten gate
families locally and in evaluator image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with eight TLC workers and networking disabled.

- Direct submission digest:
  `sha256:3c2b358a77384dbb79c463ad4a8820a3b9416ebe5e5067bf95715dfece281f38`.
- PlusCal submission digest:
  `sha256:ee3ee6ce73ad73bdfae347561dc91842c206a739a307ad0bc8b676af875417b3`.
- Both modes explore 30,300 aggregate distinct states.
- All 20 positive and 20 negative traces validate.
- All 12 retained mutants were freshly killed at common pre-normalization
  digest
  `sha256:26da662e63576d921bc78464e8fa0a60eaf9fb66edd9d70b5e40d39639c7baa9`.
- The four declared fairness/lasso cases plus the candidate-liveness check
  produce their expected verdicts.

The canonical mutant audit is `audit.json`; the final per-mutant results are
under `results-post-hidden-fix/`, and the final witness audit is
`trace-audit-final.json`.

## Isolated candidate properties

Persistent counterfactual submissions preserve the direct oracle except for
one intended property definition:

- `safety-false` defines `Safety == FALSE` and fails only the safety gate,
  locally and in Docker.
- `liveness-false` defines `Liveness == FALSE` and fails only the liveness
  gate, locally and in Docker.

Both controls explore 28,133 aggregate distinct states. These results verify
that hidden correctness remains authoritative while candidate-authored
properties are scored diagnostically and in isolation.

## Key commands

```sh
uv run tlabench lint-contract tasks/private/abortable-queue-lock
uv run tlabench validate-task tasks/private/abortable-queue-lock --private
uv run tlabench audit-evaluator-api tasks/private/abortable-queue-lock
uv run tlabench audit-traces \
  tasks/private/abortable-queue-lock \
  examples/submissions/abortable-queue-lock/oracle \
  --output curation/mutants/abortable-queue-lock/trace-audit-final.json
uv run tlabench score \
  tasks/private/abortable-queue-lock \
  examples/submissions/abortable-queue-lock/pluscal \
  --workers 8
```

