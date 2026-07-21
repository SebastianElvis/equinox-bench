# Task state registry

## Purpose

Every scored task has an independent lifecycle record in
[`registry/semantic-readiness.yaml`](../registry/semantic-readiness.yaml). This
is the authoritative answer to questions such as:

- Does the upstream source have a finite configuration?
- Did the simple diagnostic evaluator run?
- Is the semantic binding exact?
- Did the unchanged upstream source pass both identity directions?
- Was the task calibrated and accepted?
- May the task contribute to an official score?

The registry is generated from committed files and hash-linked reports. Do not
edit it by hand. Regenerate it with:

```sh
uv run python scripts/build_semantic_readiness_inventory.py
```

## Query command

Show one task:

```sh
uv run python scripts/task_state.py tcp-connection-establishment
```

Show all open replacement slots:

```sh
uv run python scripts/task_state.py --needs-replacement
```

Show tasks without an accepted calibration decision:

```sh
uv run python scripts/task_state.py --not-calibrated
```

Use `--format json` or `--format yaml` for scripts.

## Independent state axes

The axes are independent. A simple diagnostic pass does not imply semantic
correctness, and an exact identity pass does not imply final calibration.

| Axis | Main states | Meaning |
|---|---|---|
| Source readiness | `oracle_only`, `bounded_config_imported`, `runtime_verified` | Upstream files and source-run evidence. |
| Simple diagnostics | `not_run`, `partial`, `pass`, `fail` | Diagnostic package, SANY, TLC, API-name, action-coverage, and non-vacuity checks. Exact required-action reachability remains incomplete. These results never count as correctness. |
| Source diagnostic disposition | `clean`, `expected_counterexample`, `general_adapter_pending`, `high_resource_retry_pending`, `replace_source_defect`, `tool_incompatible` | Audited meaning of a source or runtime problem. An isolated action-reachability failure stays in simple diagnostics. |
| Frontier diagnostics | `not_recorded`, `completed`, `agent_error`, `infrastructure_error` | Early Codex or Claude agent runs used to measure completion and resource behavior. |
| Mechanical binding | `absent`, `present_unvalidated`, `exact` | Whether observable state, `Init`, `Next`, constants, and the finite config are connected to the evaluator. |
| Exact source identity | `not_run`, `legacy_pass_needs_exact_config_review`, `evaluator_infrastructure`, `exact_config_pass` | Whether an unchanged source candidate passed both bounded behavioral directions under exact upstream config semantics, or the evaluator stopped before comparison. |
| Calibration | `not_started`, `accepted`, `rejected` | Hash-validated curator decision after all required semantic checks. No task is calibrated merely because files exist. |
| Replacement | `not_needed`, `search_required` | Whether the current source lacks a finite config or meaningful configured property. |
| Official score | Boolean plus blocker list | True only after every mandatory prerequisite and calibration acceptance pass. |

## Required order

For a normal task, progress is:

1. import and pin the upstream source;
2. run simple diagnostics;
3. create a mechanical semantic binding from upstream names and config;
4. pass exact-source identity in both directions;
5. run semantic calibration and record the curator decision;
6. mark the task official-eligible only when its blocker list is empty.

Calibration decisions come from
[`registry/calibration-decisions.yaml`](../registry/calibration-decisions.yaml).
The builder rejects missing checks, stale hashes, uncommitted evidence,
duplicate tasks, fewer than two reviewers, and accepted decisions containing
any failed check. See
[`docs/CALIBRATION-DECISIONS.md`](CALIBRATION-DECISIONS.md) for the full policy.

Simple diagnostics use neutral reason codes. A TLC timeout or nonzero result is
an infrastructure/source diagnostic, not proof that the protocol is wrong.
The current generous profile uses 8 TLC workers, a 16 GiB Java heap, and a
10-minute timeout per declared configuration. A timeout receives one
escalation run with 16 TLC workers, a 32 GiB Java heap, and a 30-minute
timeout. A task is not classified as impractical from the standard-tier
timeout alone. The registry prefers the
package-local `source-smoke.json` over older historical reports.

Simple diagnostic state is never an official-score blocker by itself. Its
audited source disposition may create a separate blocker: a missing general
adapter, a pending high-resource retry, an expected-verdict binding, or a
required source replacement. Official eligibility also depends on exact
mechanical binding, exact-source identity, calibration acceptance, and any
task-specific semantic gates. This separation prevents syntax or resource
diagnostics from entering the correctness score while keeping unresolved
source problems visible.

Required-action reachability is checked from TLC coverage counters. Some exact
upstream actions are composed actions or PlusCal procedures that TLC does not
report as direct coverage entries. A missing coverage count therefore stays an
early diagnostic until semantic calibration supplies exact reachability
evidence. It is not, by itself, a source defect or an official correctness
result.

Failures stay visible. Infrastructure failures must not be changed into
semantic failures. Replaced task IDs leave the scored slate, while their old
audit records remain as historical evidence.
