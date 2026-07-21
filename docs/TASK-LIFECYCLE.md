# Task lifecycle registry

`registry/semantic-readiness.yaml` is the source of truth for the state of
every scored task. It is generated from the committed scored slate, task
packages, property audit, simple diagnostic reports, and semantic identity
reports.

The registry uses separate axes because one task can be ready in one way and
not ready in another way. For example, a task can have a valid upstream TLC
configuration but still lack a semantic binding.

## States

### Source readiness

- `oracle_only`: the upstream model is present, but no usable finite config is
  imported.
- `bounded_config_imported`: an exact upstream finite config is present.
- `runtime_verified`: a committed source smoke report passed package checks,
  SANY, and the original TLC config.

### Simple diagnostics

- `not_run`: no committed report is available.
- `partial`: some gates passed, but required API, action reachability, or
  non-vacuity evidence is incomplete.
- `fail`: a committed diagnostic run failed.
- `pass`: every declared simple gate passed.

Simple diagnostics are always diagnostic only. They never count as semantic
correctness or an official task pass.

The `required_api` gate checks required constant and variable names plus action
and operator arities against the task's committed observable interface. It does
not check types, reachability, or behavior. A task remains `partial` until the
separate required-action reachability gate is also available and passes.

### Frontier diagnostics

- `not_recorded`: no committed frontier-agent report exists.
- `completed`: the agent run completed and produced its declared package.
- `agent_error`: the agent stopped without completing for a model-side reason.
- `infrastructure_error`: the service, CLI, sandbox, or evaluator failed. This
  is not an agent correctness failure.
- `timeout`: the run reached its wall-time limit.

Each run records its agent, model, seed, duration, tokens, tool calls, package
presence, termination reason, and a hash-linked raw run record. Frontier
diagnostics remain separate from calibration and official scoring.

### Mechanical binding

- `absent`: no semantic contract is committed.
- `present_unvalidated`: a contract exists, but exact configured semantics have
  not passed the current identity check.
- `exact`: observable state, effective `Init` and `Next`, constants, finite
  scope, substitutions, and configured state/action constraints are tied to
  exact upstream evidence and pass the current identity check.

### Exact-source identity

- `not_run`: no matching passing report is committed.
- `legacy_pass_needs_exact_config_review`: an older bidirectional identity
  report passed, but it did not attest the full configured semantics required
  by the current policy.
- `exact_config_pass`: both directions exhaust and pass with audited exact
  config semantics.

A timeout or evaluator error is not a semantic failure. It remains an
incomplete infrastructure result until the general adapter is fixed or the
task is replaced.

### Calibration and official eligibility

Calibration is never inferred from file presence or an identity pass. It
requires a separate committed decision based on eligible frontier runs.
Official eligibility is fail-closed and remains false until all required
diagnostic, semantic, calibration, replacement, and freeze conditions pass.

## Updating the registry

Run:

```sh
uv run python scripts/build_semantic_readiness_inventory.py
uv run python scripts/build_semantic_readiness_inventory.py --check
```

The generator reads committed evidence only. Uncommitted files cannot change a
task's recorded state.
