# Evaluation protocol

Read-only analysis of the repository at branch `fix-dataset`, commit `05f9265a`.
All paths are absolute. All line numbers refer to that commit.

This document is the runnable experimental-setup protocol for four
agent/model combinations on two task waves:

- Wave A (scored): 6 tasks with `evaluator_validation: satisfied`, 3 seeds,
  4 agent/model combinations = 72 scored runs.
- Wave B (diagnostic): 20 tasks with `behavior_validation: satisfied`,
  3 seeds, 4 combinations = 240 diagnostic runs.

Contents:

1. [Which command produces the official score](#1-which-command-produces-the-official-score)
2. [check taxonomy](#2-check-taxonomy)
3. [Sandbox requirements](#3-sandbox-requirements)
4. [Agent workspace](#4-agent-workspace)
5. [Determinism and seeds](#5-determinism-and-seeds)
6. [pass@k aggregation](#6-passk-aggregation)
7. [Exact command sequence](#7-exact-command-sequence)
8. [Risks](#8-risks)
9. [Blockers found](#9-blockers-found-fix-before-you-start)

---

## 0. The two waves, resolved from the dataset

`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/dataset/metadata.yaml`
holds 207 tasks. Property counts:

| property | satisfied | not_satisfied | unknown |
|---|---|---|---|
| `source_record` | 201 | 0 | 6 |
| `task_definition` | 81 | 0 | 126 |
| `bounded_execution` | 83 | 92 | 32 |
| `behavior_validation` | 20 | 0 | 187 |
| `evaluator_validation` | 6 | 0 | 201 |

Wave A, the 6 `evaluator_validation: satisfied` tasks:

| task_id | split | checks in `evaluator/checks.yaml` | golden spec present |
|---|---|---|---|
| `chang-roberts-election` | dev | 14 | yes |
| `priority-message-resource-pool` | private | 26 | yes |
| `readers-writers-fifo` | dev | 18 | no |
| `ring-credit-termination` | private | 21 | no |
| `sequence-ring-multicast` | private | 19 | yes |
| `transaction-commit` | dev | 13 | yes |

All 6 pass `uv run tlabench validate-task <dir> --private` (verified).
All 6 hold a 20-positive / 20-negative trace dataset except
`readers-writers-fifo`, which holds 22 / 22.

Wave B, the 20 `behavior_validation: satisfied` tasks (all `split: unassigned`):

`alexander-dual-writes-vector-clock`, `asyncio-lock-cancel-holder-bug`,
`asyncio-lock-canceled-waiter-bug`, `byzantine-paxos-vote-proof`,
`cactus-double-buffer`, `ccf-multi-node-consistency`,
`ccf-single-node-consistency`, `cf1s-one-step-crash-consensus`,
`kame-chunk-recycle-microscopic`, `kame-separate-counts-orphan-chain`,
`minimalstdlib-lockfree-skiplist-reclamation`,
`phantom-read-copy-update-memory-safety`, `poison-pill-blocking-queue`,
`practical-smr-multipaxos`, `scalecube-static-lease-election`,
`serverbox-task-scheduler`, `synchronous-termination-abstraction`,
`tlaplus-nano-blockchain-small`, `turso-sqlite-wal-transactions`,
`ubisoft-task-scheduler`.

None of the 20 has `evaluator_validation: satisfied`. Wave B therefore cannot
produce an official score. It gives build, execution, and bounded behavior
diagnostics only.

---

## 1. Which command produces the official score

### Short answer

`uv run tlabench run-agent` is the only command that writes `official_pass`.
Report `official_pass == true` as "task solved".

`uv run tlabench run-task-batch` and `uv run tlabench run-task-agent` never
produce a benchmark score. Their result schemas hard-type `official_pass` to
`None`.

### The three paths, traced

**Path 1: `run-agent` — the official path.**

`cli.py:461-479` calls `run_agent()` in
`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/src/tla_agent_bench/agents.py:151`.
The sequence is:

1. `validate_task_package(task_root, require_private=True)` (`agents.py:166`).
   This requires `evaluator/checks.yaml` and refuses a package that omits any
   mandatory check (`evaluator/validation.py:186-193`).
2. `_copy_public_task()` stages the public workspace (`agents.py:91-115`).
3. `execute()` runs the agent under the supervisor
   (`executor/supervisor.py:76`).
4. The workspace is copied to the result directory and the temporary root is
   deleted (`agents.py:193-196`). The candidate is now saved.
5. `validate_submission()` then `score_in_docker()` (`agents.py:202-212`).
6. `_official_eligibility()` (`agents.py:70-75`) and the `official_pass`
   conjunction (`agents.py:219-226`).

`official_pass` is true only when all of these hold (`agents.py:219-226`):

```
eligible                                  # limit_termination or normal_eligible
and record.normal_eligible                # exit 0, agent_completed, usage_verified,
                                          # termination_reason == "completed"
and record.budget_compliant               # within wall time, tokens, tool calls
and submission_valid                      # validate_submission passed
and public_score is not None
and public_score["passed"]                # every check passed
```

`eligible_for_official_score` is set by `_official_eligibility` at
`agents.py:70-75`:

```python
return limit_termination or normal_eligible
```

`limit_termination` is `termination_reason in {wall_time_limit, token_limit,
tool_call_limit}` (`executor/base.py:73-77`). `normal_eligible` is `exit_code
== 0 and agent_completed and usage_verified and termination_reason ==
"completed"` (`executor/base.py:79-88`).

The practical meaning: a run that hit a declared budget is an eligible
failure and stays in the denominator. A provider API error or a crash is
ineligible and must be rerun in the same seed run.

**Path 2: `tlabench score TASK SUBMISSION` — the same scorer, standalone.**

`cli.py:327-355`. With `--docker` it calls `score_in_docker()`
(`evaluator/sandbox.py:52`), which starts the evaluator container and runs
`tlabench score /input/task /input/submission --workers N` inside it. Without
`--docker` it calls `score_task()` (`evaluator/scoring.py:282`) on the host.

`score_task` returns `TaskResult.passed = all(check.passed for check in
gate_results)` (`evaluator/scoring.py:611`). This boolean is exactly the
`public_score["passed"]` that `run-agent` consumes. Exit code is 0 on pass, 2
on fail.

Use `score` to re-score a saved submission or to score a submission produced
by another route. It carries no run-eligibility information, so it alone does
not give "task solved" for the paper.

**Path 3: `run-task-batch` / `run-task-agent` — diagnostic only.**

`cli.py:410-453` calls `plan_task_batch()` then `execute_task_batch()`
(`task_batch.py:304`, `task_batch.py:521`). `execute_task_batch` calls
`run_task_agent()` (`task_agents.py:123`) for each run.

`TaskAgentRunResult` (`task_agents.py:36-70`) declares:

```python
eligible_for_official_score: bool = False   # line 59
official_pass: None = None                  # line 60
behavior_score: None = None                 # line 61
```

The result is constructed at `task_agents.py:205-216` from
`**record.model_dump()`. `ExecutionRecord` has no
`eligible_for_official_score` field, so the field keeps its `False` default
for every task-agent run. Consequently
`BatchSlotOutcome.eligible_for_official_score` (`task_batch.py:621`) is
`False` in every batch outcome, and `TaskBatchPlan.official_pass` /
`TaskBatchResult.official_pass` are typed `None` and can never hold a verdict
(`task_batch.py:129-130`, `165-166`).

`_terminal_behavior()` (`task_batch.py:280-301`) and `run_evaluator_process()`
(`task_batch.py:508-512`) actively raise if a evaluator process result claims
`official_pass` or `behavior_score`. The explicit-error design is deliberate.

### The two batch evaluator profiles

`EVALUATOR_PROFILES` at `task_batch.py:52-66`.

| profile | selection | post-agent work | result file |
|---|---|---|---|
| `simple` (default) | property filter | none beyond the in-process build diagnostic | none |
| `behavior` | property filter, requires `analysis/behavior-validation/contract.yaml` and `config.cfg` | `evaluate-task-behavior` in a container | `behavior-small.json` |

Both profiles run the identical agent runner. The profile changes only task
eligibility and post-processing (`task_batch.py:39-43`).

The `simple` profile's verdict is `diagnostic["diagnostic_passed"]`
(`tla/probe.py:610-614`), derived from seven named diagnostic checks
(`tla/probe.py:634-648`): `package`, `sany`, `execution`,
`basic_multiple_state`, `action_coverage_observed`, `required_api`,
`required_action_reachability`. These are NOT the ten scoring checks. Note also
that this diagnostic runs TLC with `workers=1` (`tla/probe.py:596`).

The `behavior` profile adds a bounded bidirectional refinement comparison
between the candidate and the curator's behavior contract
(`tla/behavior.py:1633`). Its output key is `behavior_pass`
(`tla/behavior.py:1907`) and its `kind` is
`bounded_bidirectional_behavior_refinement_prototype`
(`tla/behavior.py:1904`). It is explicitly a prototype and not an official
verdict.

### `evaluator/checks.yaml`

`checks.yaml` is the private per-task check list. It is read in exactly two
places:

- `validate_task_package()` (`evaluator/validation.py:174-199`) — verifies
  that every referenced module and config exists, and that the check list
  covers every mandatory check.
- `score_task()` (`evaluator/scoring.py:295`, loop at `466-504`) — runs each
  check through TLC and assigns its verdict to its declared check.

`checks.yaml` is therefore the input to the official score, not a separate
score.

### Verdict for the paper

Report `official_pass` from `run.json` files written by `run-agent`. Nothing
else in this repository is a benchmark score.

---

## 2. check taxonomy

The check enum and its order are in
`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/src/tla_agent_bench/models.py:128-138`.
`score_task` iterates `for check in check` (`evaluator/scoring.py:586`), so this
is also the report order.

Every check is pass/fail. There is no scored check. The combination rule is at
`evaluator/scoring.py:588`:

```python
passed = bool(checks) and all(item[1] for item in checks)
```

A check with zero configured checks FAILS. The summary text is
`"No evaluator check was configured; mandatory check fails."`
(`evaluator/scoring.py:591`). The task verdict is
`all(check.passed for check in gate_results)` (`evaluator/scoring.py:611`).

| # | check | what it checks | source of checks | pass/fail |
|---|---|---|---|---|
| 1 | `package_build` | SANY parses `Solution.tla`; a generated `CandidateInterface` module resolves every required action at its declared arity and every required operator | 2 built-in checks (`scoring.py:323-345`) | pass/fail |
| 2 | `execution` | small, medium, and edge configurations terminate within their declared timeouts; run with TLC coverage on | `checks.yaml` | pass/fail |
| 3 | `multiple_state` | required actions are actually reached; behavior is not stuttering-only | `checks.yaml` plus 1 built-in aggregation over observed action counts (`scoring.py:568-582`) | pass/fail |
| 4 | `positive_inclusion` | intended hidden witness behaviors are permitted; the generated monitor for each positive trace must reach completion | `checks.yaml` plus one check per positive trace witness (`scoring.py:505-566`) | pass/fail |
| 5 | `negative_exclusion` | near misses and source mutants are rejected; each negative trace monitor must stay unreachable | `checks.yaml` plus one check per negative trace witness | pass/fail |
| 6 | `required_behavior` | the candidate admits the bounded golden behavior (reverse refinement `IncludesCandidate`); runs only when the candidate declares exactly the required observable variables | `checks.yaml` plus 1 conditional built-in (`scoring.py:419-464`) | pass/fail |
| 7 | `extra_behavior` | the golden spec admits the projected candidate behavior (forward refinement `RefinesGolden`); reported as a neutral skip when the golden spec has auxiliary state, because TLC cannot check temporal existential hiding | `checks.yaml` plus 1 conditional built-in (`scoring.py:365-417`) | pass/fail |
| 8 | `safety` | hidden invariants hold | `checks.yaml` | pass/fail |
| 9 | `liveness` | hidden temporal properties agree across fair and designated unfair cases | `checks.yaml` | pass/fail |
| 10 | `robustness` | permutations and allowed finite-scope changes preserve the verdict | `checks.yaml` | pass/fail |

`validate_task_package` requires that `checks.yaml` configures every check
except `package_build` (`evaluator/validation.py:186-193`). `package_build` is
always supplied by the two built-ins.

One check passes when all of these hold (`evaluator/scoring.py:480-484`):

- TLC did not time out;
- the observed exit code and output match the declared expected outcome
  (`_outcome_matches`, `scoring.py:229-253`), including the correct violation
  marker for an expected invariant, temporal, or deadlock violation;
- every `required_output` pattern matched and no `forbidden_output` pattern
  matched;
- the distinct-state count is within the declared `max_states`.

The only numeric output is `metrics.tlc_distinct_states`
(`evaluator/scoring.py:613`). It sums only completed exhaustive explorations
(`_deterministic_distinct_states`, `scoring.py:50-67`). It is a metric, not a
check.

### Concrete check distribution for the two tasks named in the request

`transaction-commit` — 13 checks in `evaluator/checks.yaml`, plus 20 positive
and 20 negative trace witnesses, plus a golden spec:

| check | checks in checks.yaml |
|---|---|
| `execution` | 3 |
| `liveness` | 2 |
| `negative_exclusion` | 1 |
| `multiple_state` | 1 |
| `extra_behavior` | 1 |
| `positive_inclusion` | 1 |
| `robustness` | 2 |
| `safety` | 1 |
| `required_behavior` | 1 |

`ring-credit-termination` — 21 checks, plus 20 positive and 20 negative trace
witnesses, no golden spec:

| check | checks in checks.yaml |
|---|---|
| `execution` | 3 |
| `liveness` | 7 |
| `negative_exclusion` | 1 |
| `multiple_state` | 2 |
| `extra_behavior` | 1 |
| `positive_inclusion` | 2 |
| `robustness` | 2 |
| `safety` | 2 |
| `required_behavior` | 1 |

Effective check counts after the built-ins and the trace dataset are added:

| task | checks.yaml | trace checks | built-ins | total TLC/SANY stages |
|---|---|---|---|---|
| `chang-roberts-election` | 14 | 40 | 2 SANY + 1 multiple-state + 2 refinement | 59 |
| `priority-message-resource-pool` | 26 | 40 | 2 SANY + 1 multiple-state + 2 refinement | 71 |
| `readers-writers-fifo` | 18 | 44 | 2 SANY + 1 multiple-state (no golden) | 65 |
| `ring-credit-termination` | 21 | 40 | 2 SANY + 1 multiple-state (no golden) | 64 |
| `sequence-ring-multicast` | 19 | 40 | 2 SANY + 1 multiple-state + 2 refinement | 64 |
| `transaction-commit` | 13 | 40 | 2 SANY + 1 multiple-state + 2 refinement | 58 |

Refinement stages run only when the golden spec exists and, for
`required_behavior`, only when the candidate declares exactly the observable
variables.

---

## 3. Sandbox requirements

### Files

- `/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/docker/Dockerfile`
- `/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/docker/compose.yaml`
- `/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/docker/inspect-compose.yaml`
- `/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/.dockerignore`

### Image content

`docker/Dockerfile` builds a digest-pinned two-stage image:

- `eclipse-temurin:21-jre-jammy@sha256:d63bd8d9…` supplies the JRE.
- `python:3.12.11-slim-bookworm@sha256:519591d6…` is the runtime base.
- TLA+ Tools 1.7.4, downloaded at build time and verified against SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.
- `pip install .` of the repository `pyproject.toml` and `src/` tree.
- Non-root user `evaluator` (uid 10001), `ENTRYPOINT ["tlabench"]`.

The build needs network access for the JAR. Every later run uses
`--network none`.

### Image names

Two tags are used, and both must exist:

- `tla-agent-bench:local` — default `--evaluator-image` for `run-agent`,
  `run-task-agent`, and `run-task-batch`, default `--image` for
  `tlabench score --docker`. It is used for the scorer AND for the agent tool
  broker.
- `tla-agent-bench:behavior-current` — default `--behavior-image` for
  `run-task-batch --evaluator behavior` (`cli.py:259-262`).

`docs/EVALUATION.md:258-276` pins them to the same content-addressed image.

### Local images: the existing one is STALE

`docker image ls` on this host shows:

```
tla-agent-bench:local              63ec3d7da869
tla-agent-bench:behavior-current   63ec3d7da869
tla-agent-bench:audit-config-bindings, :contract-v2, :inherited-variable-regression,
:pilot21, :refinement-budget, :stage-timeouts, :worker-forwarding   (older)
```

`docker image inspect tla-agent-bench:local --format '{{.Id}} {{.Created}}'`
returns
`sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e
2026-07-22T04:39:40Z`. That matches the pin recorded in `docs/EVALUATION.md:263`.

It is nonetheless the WRONG image for this evaluation. It was built from
source commit `f1864b1`. `git diff --stat f1864b1 HEAD -- src pyproject.toml
docker` shows 49 changed files and 4405 insertions, including the rename of
`breadth_*` modules to `task_agents.py`, `task_batch.py`, and the `tla/`
subpackage.

Verified directly:

```
$ docker run --rm --network none --entrypoint tlabench tla-agent-bench:local --help
usage: tlabench [-h] {validate-task,...,diagnose-breadth-candidate,
                      evaluate-breadth-behavior,run-breadth-agent,run-breadth-batch,...}

$ docker run --rm --network none --entrypoint tlabench tla-agent-bench:local \
    evaluate-task-behavior --help
tlabench: error: argument command: invalid choice: 'evaluate-task-behavior'
```

The current evaluation system invokes `evaluate-task-behavior` inside the container
(`task_batch.py:477`). The stale image does not have that subcommand, so
`--evaluator behavior` fails for every run. The stale image also carries the
old scoring code for `tlabench score`.

**Build a fresh image. Do not reuse any existing tag.**

### Exact build commands

```sh
cd /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo

# Retag the old pin so it is not silently overwritten.
docker tag tla-agent-bench:local tla-agent-bench:pin-f1864b1

# Build from a clean git archive so uncommitted files never enter the image.
# This reproduces the documented procedure in docs/EVALUATION.md.
git archive --format=tar HEAD | docker build -f docker/Dockerfile -t tla-agent-bench:local -
docker tag tla-agent-bench:local tla-agent-bench:behavior-current

# Record the digest. Put this value in the paper.
docker image inspect tla-agent-bench:local --format '{{.Id}}'
```

If your Docker version rejects a tar build context on stdin, use the plain
form. It uses `.dockerignore`, which excludes the working tree noise:

```sh
docker build -f docker/Dockerfile -t tla-agent-bench:local .
docker tag tla-agent-bench:local tla-agent-bench:behavior-current
```

Verify the fresh image before you spend money:

```sh
docker run --rm --network none --entrypoint tlabench tla-agent-bench:local --help
# The subcommand list must contain run-task-agent, run-task-batch,
# diagnose-task-candidate, and evaluate-task-behavior.
```

### What gets mounted, and when

Three separate container invocations exist. They have different mounts.

**A. Scoring container** — `evaluator/sandbox.py:52-93`:

```
docker run --rm --name tlabench-<uuid> --network none --read-only \
  --cpus 8 --memory 16g --pids-limit 256 \
  --security-opt no-new-privileges:true --cap-drop ALL \
  --tmpfs /tmp:size=2g,mode=1777 \
  --mount type=bind,src=<task_root>,dst=/input/task,readonly \
  --mount type=bind,src=<submission_root>,dst=/input/submission,readonly \
  tla-agent-bench:local score /input/task /input/submission --workers <N>
```

The private `evaluator/` directory enters here, and only here, and only after
the agent process has exited and its workspace has been copied
(`agents.py:193-212`). The outer deadline is
`aggregate_timeout_seconds(task_root)` (`sandbox.py:18-49`), derived from the
declared inner stage timeouts. On timeout the wrapper force-removes the named
container (`sandbox.py:110-121`); killing only the Docker CLI would leave a
daemon-owned container with the private mount attached.

**B. Agent tool broker** — `executor/workspace.py:151-183`. One container per
SANY or TLC call the agent makes:

```
docker run --rm --network none --read-only \
  --cpus 8 --memory 16g --pids-limit 256 --cap-drop ALL \
  --security-opt no-new-privileges:true --tmpfs /tmp:size=2g,mode=1777 \
  --user <uid>:<gid> \
  --mount type=bind,src=<agent workspace>,dst=/workspace \
  --workdir /workspace/<relative cwd> --entrypoint java \
  tla-agent-bench:local -cp /opt/tla/tla2tools.jar <tla2sany.SANY|tlc2.TLC> <args>
```

Only the agent workspace is mounted, and it is writable. No task package and
no private data. The broker validates argument count, argument length, and cwd
escape (`workspace.py:135-146`) and forces `-metadir /tmp/tlc`
(`workspace.py:149-150`). Its per-call timeout is 900 s
(`workspace.py:188`); the wrapper script inside the workspace also gives up
after 900 s (`workspace.py:61`).

**C. behavior evaluator process** — `task_batch.py:462-486`:

```
docker run --rm --network none --cpus 8 --memory 16g \
  -v <REPOSITORY>:/workspace:ro \
  -v <candidate>:/candidate:ro \
  tla-agent-bench:behavior-current evaluate-task-behavior \
  /workspace/<manifest> /candidate /workspace/<contract> /workspace/<config> \
  --root /workspace/<task dir> --timeout-seconds <N>
```

Note: this mounts the WHOLE repository read-only, including every task's
private `evaluator/` directory. It runs after the agent has exited, so it does
not violate the generation boundary, but it is a wider mount than the scoring
container. It also lacks `--read-only`, `--cap-drop`, `--pids-limit`, and
`--security-opt` compared with A and B.

The evaluator process takes an exclusive host lock (`host_lock.py:15`,
`/tmp/tla-agent-bench-gold-probe.lock`, overridable via
`TLABENCH_GOLD_PROBE_LOCK`), so concurrent behavior evaluations serialize
across processes on one host.

### Generation-side boundary

`executor/supervisor.py:24-41` wraps the agent CLI in `sandbox-exec` with the
profile named `seatbelt-repository-deny-v1`:

```
(version 1)
(allow default)
(deny file-read* file-write* (subpath "<repository root>"))
```

This denies every read and write of the repository tree, including the
`dataset/` directory. `preflight_sandbox()` (`supervisor.py:44-65`) proves the
boundary works before a paid run starts. The runner refuses to run at all on a
non-Darwin platform (`supervisor.py:31-34`). The agent workspace lives in
`tempfile.mkdtemp(prefix="tlabench-agent-")`, outside the repository
(`agents.py:176`).

### Host prerequisites

```sh
cd /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
uv sync --extra dev
./scripts/fetch-tools           # writes tools/tla2tools.jar, verifies SHA-256
```

`resolve_tool_jar()` (`executor/__init__.py:64-72`) requires
`tools/tla2tools.jar`. `_jar_attestation()` (`tla/probe.py:76-91`) refuses to
run diagnostics against a JAR whose SHA-256 differs from the pin.

Docker must be able to give one container 8 CPUs and 16 GB RAM. The evaluation system
does not check this (`docs/EVALUATION.md:167-171`).

---

## 4. Agent workspace

There are TWO workspace layouts. They differ, and the difference matters for
the paper.

### Common tool interface

`stage_agent_workspace()` (`executor/workspace.py:74-95`) stages, for both
modes:

```
<workspace>/docs/TLA_QUICK_REFERENCE.md      copy of docs/agent/TLA_QUICK_REFERENCE.md
<workspace>/tools/tla2tools.jar              pinned TLA+ Tools 1.7.4
<workspace>/tools/run-sany                   broker wrapper, mode 0755
<workspace>/tools/run-tlc                    broker wrapper, mode 0755
<workspace>/.tool-broker/requests/           broker mailbox
<workspace>/.tool-broker/responses/
<workspace>/submission/                      empty; the agent writes here
```

The wrappers do not run Java. They write a JSON request and poll for a
response (`workspace.py:36-71`). The host-side `ToolBroker` thread services
requests in a separate container. The wrapper refuses to run outside the
workspace (`workspace.py:50-54`).

### Layout A: `run-agent` (Wave A, scored)

`_copy_public_task()` (`agents.py:91-115`) adds:

```
<workspace>/task/prompt.md         from <task>/prompt.md; for split: private the
                                   H1 title line is stripped (agents.py:78-88)
<workspace>/task/interface.yaml    exactly 9 keys, copied from task.yaml:
                                   schema_version, prompt_version, constants,
                                   observable, configurations, allowed_modules,
                                   has_liveness, has_fault_model, multiphase
<workspace>/task/public/           copy of <task>/public/ (small.cfg, medium.cfg, edge.cfg)
```

Nothing else. The `evaluator/`, `upstream/`, `analysis/`, and `RATIONALE.md`
directories are never copied. Confirmed by reading `agents.py:91-115`: the
only sources are `task.yaml` (nine allow-listed keys), `prompt.md`, and
`public/`.

The system prompt is `_agent_prompt()` (`agents.py:118-148`). It names the
required outputs, gives the wrapper commands, forbids network and external
repositories, and states the budgets.

**Required outputs** (validated by `validate_submission()`,
`evaluator/validation.py:203-267`):

| file | requirement |
|---|---|
| `submission/Solution.tla` | required; must declare `MODULE Solution`; must textually contain every observable variable name, every observable action name, and every required operator name |
| `submission/Solution.cfg` | required in practice; it must be listed in `configurations` and must exist |
| `submission/submission.json` | required |
| helper `.tla` modules | allowed; must be listed in `auxiliary_files` |

`submission.json` schema (`SubmissionManifest`, and the exact literal in the
prompt at `agents.py:138-139`, matching all six files under
`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/examples/submissions/*/*/submission.json`):

```json
{
  "schema_version": "1.0",
  "entry_module": "Solution",
  "configurations": ["Solution.cfg"],
  "auxiliary_files": []
}
```

Additional validator rules:

- at most 64 files, at most 2,000,000 bytes total (`validation.py:23-24`);
- allowed suffixes only `.tla`, `.cfg`, `.json` (`validation.py:215-218`);
- no symbolic links, no path escape (`validation.py:31-43`);
- every actual file must be declared; every declared file must exist
  (`validation.py:240-247`);
- every `EXTENDS` and `INSTANCE` target must be in `allowed_modules`, in
  `auxiliary_files`, or be `Solution` (`validation.py:248-266`).

### Layout B: `run-task-agent` and `run-task-batch` (Wave B, diagnostic)

`_copy_task_agent_inputs()` (`task_agents.py:73-93`) adds only:

```
<workspace>/task/prompt.md
```

No `interface.yaml`. No `public/`. The system prompt is
`_task_agent_prompt()` (`task_agents.py:96-120`). It asks for
`submission/Solution.tla` and, when executable, `submission/Solution.cfg`. It
does NOT ask for `submission.json`, and the diagnostic does not require one.

This is a materially easier information setting than Layout A on the
`interface.yaml` side and a materially harder one on the `public/` config
side. State this in the paper. Wave A and Wave B numbers are not comparable.

### Tools the agent can use

Claude (`executor/claude.py:77-121`):

```
claude -p --model <model> --effort <effort> --output-format stream-json --verbose
  --no-session-persistence --safe-mode --permission-mode dontAsk
  --tools Read,Write,Edit,Bash
  --allowedTools Read Write Edit "Bash(java *)" "Bash(../tools/run-*)"
    "Bash(tools/run-*)" "Bash(ls *)" "Bash(find *)" "Bash(rg *)" "Bash(pwd)"
    "Bash(mkdir *)" "Bash(test *)" "Bash(chmod *)" "Bash(head *)" "Bash(tail *)"
    "Bash(sed *)" "Bash(wc *)" "Bash(printf *)" "Bash(cp *)" "Bash(mv *)"
    "Bash(shasum *)" "Bash(javac *)"
  --disallowedTools WebSearch WebFetch
```

Codex (`executor/codex.py:54-81`):

```
codex --ask-for-approval never exec --ephemeral --ignore-user-config
  --ignore-rules --skip-git-repo-check
  --dangerously-bypass-approvals-and-sandbox
  -c model_reasoning_effort="<effort>" -c model_context_window=250000
  -m <model> --json -C <workspace> -
```

Codex's own sandbox is disabled on purpose because the outer Seatbelt profile
already contains the process (`codex.py:65-70`). The comment is accurate but
this means Codex's filesystem confinement rests entirely on Seatbelt.

Both processes receive `TLAPLUS_JAR`, `NO_COLOR=1`, `CI=1`
(`supervisor.py:101-108`).

### Confirmation: no private material during generation

Three independent facts:

1. `_copy_public_task` (`agents.py:91-115`) and `_copy_task_agent_inputs`
   (`task_agents.py:73-93`) copy only public sources. Neither touches
   `evaluator/`.
2. `sandbox_command()` (`supervisor.py:24-41`) denies all repository reads for
   the agent process and every child, and `preflight_sandbox()` verifies the
   profile before the run.
3. Scoring mounts (`sandbox.py:84-86`) happen after `execute()` returns and
   after the workspace is copied out (`agents.py:183-196`).

The tool-broker container mounts only the workspace, so the brokered TLC also
cannot read the task package.

---

## 5. Determinism and seeds

**`--run-seed` is a run label. It is not an agent seed.**

Full trace of `run_seed` in `src/tla_agent_bench/`:

| location | use |
|---|---|
| `cli.py:394`, `cli.py:468` | passed to the runner |
| `agents.py:171` | `run_id = f"{task_id}-{agent}-seed{n}"` |
| `task_agents.py:156` | `run_id = f"{task_id}-{agent}-seed{n}-task"` |
| `agents.py:232`, `task_agents.py:209` | recorded in `run.json` |
| `task_batch.py:92,259,404,570` | run identity and resume matching |
| `baselines.py:64`, `results.py:41` | grouping for pass@k and bootstrap |

It never reaches `Executor.command()` in `executor/claude.py` or
`executor/codex.py`, and it never reaches the process environment
(`supervisor.py:101-108`).

**Neither executor sets a temperature or a provider seed.** Read
`claude.py:77-121` and `codex.py:54-81`: there is no `--temperature`, no
`--seed`, and no `-c` key for either.

The only knob that touches sampling is `--effort` / `model_reasoning_effort`,
which is the same for all three seeds.

Consequences the paper must state:

- Three seeds are three independent samples from the same nondeterministic
  agent policy. They are not three replays of a seeded random source.
- Runs are NOT reproducible. Rerunning `--run-seed 1` will not reproduce the
  original event log.
- What IS reproducible: the scoring of a saved submission. `score_task`
  writes `task_digest` and `submission_digest`
  (`evaluator/scoring.py:608-610`, `io.directory_digest`), so any archived
  submission can be re-scored deterministically against the pinned image.
- Provider-side drift, model routing, prompt caching, and CLI version changes
  all move the distribution between runs. Record `cli_version`
  (`executor/base.py:149-157`) from every `run.json` and report the range.

Recommended paper wording: "Each task is attempted three times with
independent agent samples. The evaluation system records a run seed as a run label
only; it does not control the provider sampling seed or temperature, so
individual event logs are not reproducible. Scoring of an archived
submission is deterministic given the pinned evaluator image digest."

---

## 6. pass@k aggregation

There are two aggregators, and they are not interchangeable.

### 6.1 `tlabench summarize-agent-runs RESULTS`

`cli.py:480-482` -> `summarize_agent_runs()`
(`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/src/tla_agent_bench/baselines.py:45-102`).

Input: a directory. It reads every `**/run.json` under that root via
`sorted(root.rglob("run.json"))` (`baselines.py:11`). No other file is needed.

Behavior (`baselines.py:9-42`):

- If `run.json` already has `official_pass` (that is, it came from
  `run-agent`), the value is used as written.
- If not (a task-agent run), eligibility and `official_pass` are synthesized
  from `exit_code`, `agent_completed`, `usage_verified`,
  `termination_reason`, `budget_compliant`, `submission_valid`, and `score`.
  Task-agent records have no `submission_valid` and no `score`, so the
  synthesized `official_pass` is always `False`.
- Any run whose `termination_reason` is neither `completed` nor a budget
  limit is forced ineligible with `official_pass = None`
  (`baselines.py:37-39`).

Output, grouped by `"<agent>:<model>"` (`baselines.py:71-97`):
`scheduled_runs`, `eligible_runs`, `ineligible_runs`,
`submission_valid_runs`, `budget_compliant_runs`, `agent_completed_runs`,
`usage_verified_runs`, `eligible_passes`, `provisional_pass_rate`,
`verified_three_run_tasks`, `official_mean_pass_at_1`, and a
`termination_reasons` histogram.

**pass@1**: `official_mean_pass_at_1` (`baselines.py:82-86`) is the mean of
`official_pass` over runs belonging to tasks that have exactly 3 distinct
eligible seeds (`baselines.py:61-70`). A task with 2 eligible seeds
contributes nothing. This is the check that makes reruns mandatory.

**pass@3**: this command does NOT compute pass@3.

Because it groups by `(agent, model)`, one invocation over a parent directory
holding all four models gives all four rows. But see the run-id collision
warning in section 7 — you still need one results root per model.

### 6.2 `tlabench summarize RESULTS.jsonl`

`cli.py:454-460` -> `summarize_jsonl()`
(`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/src/tla_agent_bench/results.py:93`).

Input: a JSONL file, one `RunRecord` per line
(`results.py:13-24`). Required fields:

```
task_id, lineage_id, run_seed, passed, domain, source_kind, difficulty,
has_liveness, weak_memory (optional, default false), metrics (optional)
```

`StrictModel` rejects unknown fields, so the JSONL must contain exactly these
keys.

Output (`results.py:73-90`):

- `mean_pass_at_1` — mean of `passed` over all records
  (`statistics.py:15-18`);
- `pass_at_3` — over tasks with exactly 3 distinct seeds, the fraction with at
  least one pass (`results.py:52-62`);
- `hierarchical_bootstrap_95_ci` — `hierarchical_bootstrap_ci`
  (`statistics.py:21-51`), 10,000 replicates by default, fixed internal seed
  `20260717` (`results.py:47`), resampling lineages then seeds then runs;
- `breakdowns` for `domain`, `source_kind`, `difficulty`, `has_liveness`,
  `weak_memory`.

**Nothing in this repository writes that JSONL.** `grep -rn "RunRecord"` finds
only `results.py` and `tests/test_results.py`. You must build it. Use this
converter:

```sh
cat > /tmp/to_jsonl.py <<'PY'
import json, sys, yaml
from pathlib import Path

results_root = Path(sys.argv[1])
out = Path(sys.argv[2])
tasks_dir = Path("/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/dataset/tasks")

lines = []
for run_json in sorted(results_root.rglob("run.json")):
    run = json.loads(run_json.read_text(encoding="utf-8"))
    if run.get("official_pass") is None:
        continue                      # ineligible; rerun the run instead
    task_id = run["task_id"]
    manifest = yaml.safe_load((tasks_dir / task_id / "task.yaml").read_text(encoding="utf-8"))
    lines.append(json.dumps({
        "task_id": task_id,
        "lineage_id": manifest["source_record"]["lineage"],
        "run_seed": run["run_seed"],
        "passed": bool(run["official_pass"]),
        "domain": manifest["domain"],
        "source_kind": manifest["source_record"]["source_id"],
        "difficulty": manifest.get("difficulty") or "medium",
        "has_liveness": bool(manifest["has_liveness"]),
        "weak_memory": manifest["category"] == "weak_memory",
        "metrics": {
            "tlc_distinct_states": (run.get("score") or {}).get("metrics", {}).get("tlc_distinct_states"),
            "duration_seconds": run["duration_seconds"],
            "tokens_used": run["tokens_used"],
            "tool_calls": run["tool_calls"],
        },
    }, sort_keys=True))
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(lines)} records -> {out}")
PY
```

Replace `source_kind` with your own taxonomy if `source_id` is too fine
grained; the field is a free string.

### Exact aggregation commands

```sh
cd /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo

# Eligibility audit and official mean pass@1, per agent:model.
uv run tlabench summarize-agent-runs results/paper-official \
  > results/paper-official/eligibility.json

# Build the RunRecord JSONL, then get pass@1, pass@3, and the bootstrap CI.
uv run python /tmp/to_jsonl.py results/paper-official results/paper-official/runs.jsonl

uv run tlabench summarize results/paper-official/runs.jsonl \
  --bootstrap-replicates 10000 \
  --output results/paper-official/summary.json
```

For Wave B, `summarize-agent-runs` will report every run as ineligible with
`official_mean_pass_at_1: null`. Use the diagnostic scorer instead:

```sh
uv run tlabench score-simple-milestone results/paper-behavior \
  --batch results/paper-behavior/batch-claude-opus-5.json \
  --batch results/paper-behavior/batch-claude-sonnet-5.json \
  --batch results/paper-behavior/batch-codex-sol.json \
  --batch results/paper-behavior/batch-codex-terra.json \
  --threshold 0.4 \
  --output results/paper-behavior/simple-milestone.json
```

`score_simple_milestone` (`simple_milestone.py`) classifies each run as
`pass`, `fail`, or `excluded`. It excludes provider API errors and evaluator
infrastructure errors with `rerun_required: true`
(`simple_milestone.py:198-260`), and keeps candidate-caused failures in the
denominator. Its verdict field is `under_40_percent`; the command exits 0 only
when the diagnostic pass rate is below the threshold. Treat that exit code as
a milestone assertion, not as an error.

---

## 7. Exact command sequence

### 7.0 Preconditions

```sh
cd /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo

uv sync --extra dev
./scripts/fetch-tools
uv run pytest                                    # full suite before a paid campaign

claude --version                                 # observed: 2.1.216
codex --version                                  # observed: codex-cli 0.144.6
docker info >/dev/null                           # daemon must allow 8 CPU / 16 GB

# Fix the two CLI blockers in section 9 FIRST, then build the image.
docker tag tla-agent-bench:local tla-agent-bench:pin-f1864b1
git archive --format=tar HEAD | docker build -f docker/Dockerfile -t tla-agent-bench:local -
docker tag tla-agent-bench:local tla-agent-bench:behavior-current
docker image inspect tla-agent-bench:local --format '{{.Id}}'   # record this digest

mkdir -p results
```

Record for the paper: the image digest, `claude --version`,
`codex --version`, the `dataset_metadata_sha256`
(`3f5f6052700d558444a000ea39ec2e6c485f708ac37007ac56f22f1b199ee7da` at this
commit), and the host CPU and memory profile.

### 7.1 CRITICAL: one results root per model

`run_id` does not contain the model:

- `agents.py:171`: `f"{task_id}-{agent}-seed{n}"`
- `task_agents.py:156`: `f"{task_id}-{agent}-seed{n}-task"`

Two models on the same agent therefore collide. `run-agent` raises
`FileExistsError` (`agents.py:174`); `run-task-batch` raises
`existing run record does not match run ...: model` (`task_batch.py:261-268`)
and records an `orchestration_error`.

Use one results root per agent/model combination:

```
results/paper-official/claude-opus-5/
results/paper-official/claude-sonnet-5/
results/paper-official/codex-gpt-5.6-sol/
results/paper-official/codex-gpt-5.6-terra/
```

`summarize-agent-runs` recurses, so pointing it at `results/paper-official`
still gives all four groups.

### 7.2 Wave A — the 72 scored runs

There is no batch driver for `run-agent`. Drive it with a shell loop. The
`--evaluator-image` flag serves both the tool broker and the scorer.

```sh
cd /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo

TASKS="chang-roberts-election priority-message-resource-pool readers-writers-fifo \
ring-credit-termination sequence-ring-multicast transaction-commit"

run_wave_a () {          # $1 agent   $2 model   $3 effort   $4 results subdir
  agent="$1"; model="$2"; effort="$3"; root="results/paper-official/$4"
  mkdir -p "$root"
  for task in $TASKS; do
    for seed in 1 2 3; do
      if [ -f "$root/$task-$agent-seed$seed/run.json" ]; then
        echo "skip $task $agent $model seed$seed"
        continue
      fi
      echo "=== $(date -u +%FT%TZ) $task $agent $model seed$seed ==="
      uv run tlabench run-agent "dataset/tasks/$task" \
        --agent "$agent" \
        --model "$model" \
        --effort "$effort" \
        --run-seed "$seed" \
        --results "$root" \
        --wall-time-seconds 5400 \
        --token-limit 20000000 \
        --tool-call-limit 300 \
        --evaluator-image tla-agent-bench:local \
        > "$root/$task-$agent-seed$seed.stdout.json" \
        2> "$root/$task-$agent-seed$seed.driver.log" || true
    done
  done
}

run_wave_a claude claude-opus-5    high claude-opus-5
run_wave_a claude claude-sonnet-5  high claude-sonnet-5
run_wave_a codex  gpt-5.6-sol      max  codex-gpt-5.6-sol
run_wave_a codex  gpt-5.6-terra    max  codex-gpt-5.6-terra
```

Notes:

- `|| true` is required. `run-agent` exits 2 when `official_pass` is false
  (`cli.py:479`), which is a normal experimental outcome.
- The `-f run.json` guard gives crude resume. `run-agent` itself has no resume;
  it refuses to write into an existing directory.
- `--jar` defaults to `tools/tla2tools.jar`. Leave it unset.
- `--effort` defaults to `high` for Claude and `max` for Codex
  (`claude.py:71`, `codex.py:49`). Set it explicitly so the value appears in
  the paper.
- Scoring is inline: each `run-agent` invocation generates, saves, validates,
  and scores in one process (`agents.py:183-226`). You do not run a separate
  scoring pass.
- Model names are not validated by the evaluation system. A typo is passed straight to
  the provider CLI. Check the first `run.json` per combination and confirm the
  `model` field.

### 7.3 Wave A — repair pass

```sh
uv run tlabench summarize-agent-runs results/paper-official \
  > results/paper-official/eligibility.json

uv run python - <<'PY'
import json
from pathlib import Path
for run_json in sorted(Path("results/paper-official").rglob("run.json")):
    run = json.loads(run_json.read_text(encoding="utf-8"))
    if not run.get("eligible_for_official_score"):
        print("RERUN", run["task_id"], run["run_seed"], run["model"],
              run["termination_reason"], run.get("submission_error"))
PY
```

For each printed run: delete its result directory and rerun the identical
command with the identical `--run-seed`. Ineligible runs are provider
capacity failures and crashes. Budget terminations are eligible failures and
must NOT be rerun.

Repeat until `summarize-agent-runs` reports
`verified_three_run_tasks: 6` for all four `agent:model` groups.

### 7.4 Wave A — aggregation

```sh
uv run python /tmp/to_jsonl.py results/paper-official results/paper-official/runs.jsonl
uv run tlabench summarize results/paper-official/runs.jsonl \
  --bootstrap-replicates 10000 \
  --output results/paper-official/summary.json
```

Run the converter and summarizer once per model directory as well if you want
per-model confidence intervals:

```sh
for m in claude-opus-5 claude-sonnet-5 codex-gpt-5.6-sol codex-gpt-5.6-terra; do
  uv run python /tmp/to_jsonl.py "results/paper-official/$m" "results/paper-official/$m/runs.jsonl"
  uv run tlabench summarize "results/paper-official/$m/runs.jsonl" \
    --bootstrap-replicates 10000 \
    --output "results/paper-official/$m/summary.json"
done
```

### 7.5 Wave B — the 240 diagnostic runs

Always dry-run first. It is free and it verifies the metadata hash, the task
selection, and the evaluator process prerequisites.

```sh
cd /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo

for combo in "claude claude-opus-5 high" \
             "claude claude-sonnet-5 high" \
             "codex gpt-5.6-sol max" \
             "codex gpt-5.6-terra max"; do
  set -- $combo
  uv run tlabench run-task-batch \
    --metadata dataset/metadata.yaml \
    --require behavior_validation=satisfied \
    --agent "$1" --model "$2" --effort "$3" \
    --seeds 1,2,3 \
    --evaluator behavior \
    --results "results/paper-behavior/$2" \
    --dry-run \
    --output "results/paper-behavior/plan-$2.json"
done
```

Each plan must report `selected_task_count: 20` and `run_count: 60`
(verified for one seed: 20 tasks selected, all evaluator process files present).

Then execute. `run-task-batch` is resumable, so rerunning the same command
skips completed runs (`task_batch.py:562-580`).

```sh
run_wave_b () {          # $1 agent  $2 model  $3 effort
  uv run tlabench run-task-batch \
    --metadata dataset/metadata.yaml \
    --require behavior_validation=satisfied \
    --agent "$1" --model "$2" --effort "$3" \
    --seeds 1,2,3 \
    --evaluator behavior \
    --results "results/paper-behavior/$2" \
    --wall-time-seconds 5400 \
    --token-limit 20000000 \
    --tool-call-limit 300 \
    --evaluator-image tla-agent-bench:local \
    --behavior-image tla-agent-bench:behavior-current \
    --diagnostic-timeout-seconds 120 \
    --behavior-timeout-seconds 600 \
    --output "results/paper-behavior/batch-$2.json"
}

run_wave_b claude claude-opus-5   high
run_wave_b claude claude-sonnet-5 high
run_wave_b codex  gpt-5.6-sol     max
run_wave_b codex  gpt-5.6-terra   max
```

`--diagnostic-timeout-seconds` and `--behavior-timeout-seconds` must be
between 1 and 600 (`tla/probe.py:28`, `_validate_timeout` at
`tla/probe.py:57-61`, `task_agents.py:145-149`). 600 is the maximum. The
evaluator process subprocess gets `timeout + 30` (`task_batch.py:493`).

Sharding, if you have more than one machine:

```sh
# machine 0 of 4
uv run tlabench run-task-batch ... --shard-count 4 --shard-index 0
```

Shards partition tasks by list position (`task_batch.py:382-386`), so all
three seeds of a task stay on one machine.

Then aggregate as shown in section 6.

### 7.6 Wall-clock cost

Agent generation, per run, is capped at `--wall-time-seconds 5400`
(90 minutes, `executor/base.py:31`). The token and tool-call limits
(20,000,000 and 300) are not time bounds; in practice the tool-call limit of
300 is the binding constraint for a well-behaved agent, since each brokered
TLC call is one tool call.

Scoring, per run, is bounded by `aggregate_timeout_seconds(task_root)`
(`sandbox.py:18-49`). Computed values for the six Wave A tasks:

| task | sum of declared inner stage timeouts | outer container deadline |
|---|---|---|
| `transaction-commit` | 7,980 s | 8,778 s |
| `chang-roberts-election` | 8,100 s | 8,910 s |
| `priority-message-resource-pool` | 8,580 s | 9,438 s |
| `readers-writers-fifo` | 10,020 s | 11,022 s |
| `ring-credit-termination` | 12,000 s | 13,200 s |
| `sequence-ring-multicast` | 12,060 s | 13,266 s |
| **6-task pass** | **58,740 s (16.3 h)** | **64,614 s (17.9 h)** |

These are UPPER bounds. A stage that finishes early does not consume its
timeout. A healthy pass is far faster; `docs/EVALUATION.md:321-325` records a
historical golden task at 55-63 s per exhaustive stage on eight workers. Use
the bounds for scheduling, not for the reported cost.

Totals:

| wave | runs | agent upper bound | scoring upper bound | combined upper bound |
|---|---|---|---|---|
| A | 72 | 72 x 5,400 s = 108 h | 12 x 64,614 s = 215 h | 323 h |
| B | 240 | 240 x 5,400 s = 360 h | 240 x (120 + 600 + 30) s = 50 h | 410 h |
| both | 312 | 468 h | 265 h | **733 h serial upper bound** |

A realistic expectation, assuming a median agent run of 15-25 minutes and a
median score of 10-20 minutes, is roughly 60-100 h for Wave A and 70-110 h
for Wave B on one 8-core host. Budget one week of dedicated machine time and
plan for reruns.

### 7.7 What can run in parallel, what cannot

**Must be serialized on one host:**

- Scoring containers. `score_in_docker` hard-codes `--cpus 8 --memory 16g`
  (`sandbox.py:68-74`) and `run-agent` forwards `--workers 8`
  (`agents.py:210`). Two concurrent scorers oversubscribe an 8-core host,
  which inflates every TLC stage and can push a healthy stage past its
  declared timeout. That turns a passing submission into a failing one.
  **This is the single largest silent-invalidation risk.**
- The behavior evaluator process. `run_evaluator_process` takes
  `exclusive_host_probe_lock()` (`task_batch.py:487`), so it already
  serializes across processes on one host through
  `/tmp/tla-agent-bench-gold-probe.lock`.
- `run-task-batch` itself. `execute_task_batch` is a sequential loop
  (`task_batch.py:550`) and `TaskBatchPlan.execution_order` is the literal
  `"sequential"` (`task_batch.py:110`).
- Agent tool-broker containers. They also request 8 CPUs
  (`workspace.py:157-160`), so a concurrent agent competes with a concurrent
  scorer.

**Can run in parallel:**

- Different hosts. Give each host its own results root and its own freshly
  built image at the same digest. Combine the result trees afterwards and run
  the aggregators once.
- `--shard-count` / `--shard-index` for Wave B across hosts
  (`task_batch.py:382-386`).
- Aggregation. `summarize`, `summarize-agent-runs`, and
  `score-simple-milestone` read files only.
- Image builds.

**Recommended schedule on a single 8-core host:** run the four Wave A loops
one after another, then the four Wave B batches one after another. Do not
overlap. If you have four hosts, put one agent/model combination on each host
and combine results.

---

## 8. Risks

Ordered by how quietly they invalidate the result.

### 8.1 A stale evaluator image (CONFIRMED PRESENT)

`tla-agent-bench:local` and `tla-agent-bench:behavior-current` both point at
`sha256:63ec3d7d…`, built 2026-07-22 from `f1864b1`. HEAD differs by 49 files
and 4405 inserted lines under `src/`. The image exposes the old
`*-breadth-*` subcommands and has no `evaluate-task-behavior`. Wave B fails
completely; Wave A would score with old scoring code that silently differs
from `evaluator/scoring.py` in this tree.

Mitigation: rebuild, retag the old pin, record and publish the new digest,
and update `docs/EVALUATION.md:258-276`.

### 8.2 Scoring CPU contention (HIGH)

Every scoring container asks for 8 CPUs and 8 TLC workers. Declared stage
timeouts are wall-clock. Contention converts a correct submission into a
`timed_out: true` check, which fails its check, which fails the task. The
failure is indistinguishable from a real specification defect in the redacted
result. Serialize scoring. Record the host profile.

The same hazard applies to the build diagnostic, which uses `workers=1`
(`tla/probe.py:596`) with a default 120 s timeout — a very tight budget for a
single-worker exhaustive run on a busy host.

### 8.3 Run-ID collision across models (HIGH)

`run_id` omits the model. Two models of the same agent kind written into one
results root either abort (`run-agent`) or record an `orchestration_error`
(`run-task-batch`). Worse, a partly populated root can make
`summarize-agent-runs` group runs from one model under the other's
`agent:model` key if a `run.json` is later overwritten. Always use one results
root per agent/model.

### 8.4 The dataset metadata hash (MEDIUM)

`plan_task_batch` records `dataset_metadata_sha256` (`task_batch.py:428`) and
`execute_task_batch` copies it into the result (`task_batch.py:652`). If
anyone runs `uv run tlacurator sync` mid-campaign, the hash changes and the
old and new plans describe different task sets while both look valid. save
`dataset/metadata.yaml`, record the hash
(`3f5f6052700d558444a000ea39ec2e6c485f708ac37007ac56f22f1b199ee7da`), and do
not run the curator until the campaign ends.

`run-agent` records no metadata hash at all. Record it yourself alongside the
Wave A results.

### 8.5 Silent seed-count truncation (MEDIUM)

`official_mean_pass_at_1` counts only tasks with exactly 3 distinct eligible
seeds (`baselines.py:61-65`). `pass_at_3` in `results.py:52-56` uses the same
rule. If one seed of one task stays ineligible, that task silently drops out
of the headline number, and the reported denominator shrinks without an
error. Always print `verified_three_run_tasks` and confirm it equals 6 for
each of the four groups before you report a number.

### 8.6 The agent CLI writing outside the workspace (MEDIUM)

Seatbelt denies the repository tree, not the whole filesystem: the profile is
`(allow default)` with one deny rule (`supervisor.py:36-40`). The agent can
write anywhere else on the host, including `$HOME` and `/tmp`. Codex runs with
`--dangerously-bypass-approvals-and-sandbox` (`codex.py:70`), so its own
confinement is off. Claude's tool allowlist includes `Bash(cp *)`,
`Bash(mv *)`, and `Bash(javac *)`, which are unrestricted in their target
paths.

Impact on validity: the evaluation system copies only `workspace/` into the result
(`agents.py:194`) and `validate_submission` rejects anything undeclared, so a
stray file outside the workspace cannot enter the score. But it can pollute
the host and can, in principle, leave state that a later run reads. Run the
campaign on a dedicated host or a fresh user account.

The tool broker is tighter: it validates cwd escape, argument count, and
argument length, and mounts only the workspace
(`workspace.py:135-150`).

### 8.7 Token accounting is not enforcement (MEDIUM)

`token_enforcement` is `per_invocation` for Claude (`claude.py:75`) and
`post_hoc` for Codex (`codex.py:52`). The supervisor can only kill Codex
after `turn.completed` reports usage, so a Codex run can exceed 20,000,000
tokens before the evaluation system notices. `budget_compliant`
(`supervisor.py:171-176`) is then computed after the fact and the run becomes
ineligible for `official_pass`, but the money is spent. Record the
`token_enforcement` field per run and state the asymmetry in the paper.

Also note a documentation inconsistency: `docs/EVALUATION.md:177` says
"250,000-token limit" while `executor/base.py:32` sets
`OFFICIAL_TOKEN_LIMIT = 20_000_000`. The code is authoritative. Do not quote
the document.

### 8.8 Provider rate limits and capacity failures (MEDIUM)

`_provider_api_error()` (`simple_milestone.py:75-88`) looks for `API Error:`,
`ECONNRESET`, and `terminal_reason: api_error` in the event log. In
`summarize-agent-runs`, such a run appears as `agent_error` and becomes
ineligible with `official_pass: None` (`baselines.py:37-39`). It must be
rerun in the same run; it must not be replaced by a different model.

A partial rate limit that degrades a run without producing an error marker is
NOT detected. Watch `duration_seconds` and `tool_calls` distributions for
outliers.

### 8.9 Missing evaluator records (LOW for Wave A, CERTAIN for Wave B)

`validate_task_package(require_private=True, require_records=True)` requires
that every retained trace has `machine_validated` and an
`audit_result_digest`, and that every retained mutant has
`machine_distinguished` and an `audit_result_digest`
(`evaluator/validation.py:78-87`). All six Wave A tasks pass. Verify again
after any dataset change:

```sh
for t in chang-roberts-election priority-message-resource-pool readers-writers-fifo \
         ring-credit-termination sequence-ring-multicast transaction-commit; do
  uv run tlabench validate-task "dataset/tasks/$t" --private
done
```

For Wave B, no task has `evaluator_validation: satisfied`. Do not present any
Wave B number as a benchmark score.

### 8.10 Host-dependent timeouts (MEDIUM)

Every declared timeout is wall-clock seconds, calibrated on the curator's
host. `docs/EVALUATION.md:228-232` explicitly refuses to attest host capacity.
A slower host makes more stages time out and lowers the reported score. Report
the host CPU model, core count, memory, and Docker resource allocation
alongside every number, and score all four models on the same host.

### 8.11 Redaction (LOW, but check it)

`run-agent` stores `redact_result(...)` (`agents.py:205`,
`sandbox.py:133-152`), which strips per-check diagnostics and check IDs and
keeps only check name, `passed`, `checks_run`, and `summary`. The `summary`
string is `"K/N checks passed."` — safe. But `run.json` also stores the FULL
`stderr.log` and `event log.jsonl` next to it, and `run.json` records the
absolute `workspace` path. Do not publish raw result directories. Publish
`summary.json`, `eligibility.json`, `runs.jsonl`, and the redacted `score`
blocks only.

Note also that the diagnostic path leaks less carefully in one respect: it
hides host paths in TLC output (`tla/probe.py:100-108`) but stores up to 4,000
characters of TLC stdout and stderr tails in `run.json`
(`tla/probe.py:33`, `122-123`).

### 8.12 Task split leakage (LOW)

Three Wave A tasks are `split: private` and three are `split: dev`. For
private tasks `_prompt_text()` strips the H1 title (`agents.py:78-88`) to
avoid naming the protocol; for dev tasks the title is kept. This is an
uncontrolled information difference within the same 6-task set. Mention it, or
report the two splits separately.

### 8.13 Wave A and Wave B use different prompts and different workspaces

Section 4 documents this. Wave B agents get no `interface.yaml` and no public
configuration files, and are not asked for `submission.json`. Never compare a
Wave A pass rate with a Wave B diagnostic rate.

---

## 9. Blockers found (fix before you start)

Two argparse destination mismatches in
`/Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/src/tla_agent_bench/cli.py`.
Both were reproduced on this host.

**Blocker 1 — `diagnose-task-candidate` crashes.**

`cli.py:98` declares the positional as `candidate`; `cli.py:358` reads
`args.wrapper`.

```
$ uv run tlabench diagnose-task-candidate dataset/tasks/transaction-commit/task.yaml /tmp/x
AttributeError: 'Namespace' object has no attribute 'wrapper'   (cli.py:359)
```

Fix: change `args.wrapper` to `args.candidate` at `cli.py:358`.

Impact: the CLI subcommand is unusable. The Wave B batch is NOT affected,
because `run_task_agent` calls `diagnose_task_candidate()` in process
(`task_agents.py:195`), not through the CLI.

**Blocker 2 — `evaluate-task-behavior` crashes. This breaks Wave B.**

`cli.py:116` declares the positional as `wrapper`; `cli.py:371` reads
`args.candidate`.

```
$ uv run tlabench evaluate-task-behavior dataset/tasks/transaction-commit/task.yaml \
    /tmp/nope /tmp/c.yaml /tmp/c.cfg
AttributeError: 'Namespace' object has no attribute 'candidate'  (cli.py:372)
```

Fix: change `args.candidate` to `args.wrapper` at `cli.py:371`, or rename the
positional at `cli.py:116` to `candidate`.

Impact: `run_evaluator_process` invokes this subcommand inside the container
(`task_batch.py:477`). A crash writes a traceback to stderr and nothing to
stdout, so `json.loads(completed.stdout)` raises and the evaluator process raises
`RuntimeError("behavior evaluator process returned invalid JSON ...")`
(`task_batch.py:495-502`). Every Wave B run then records an
`orchestration_error` and the batch exits 2. **The entire 240-run behavior
wave fails without this fix.**

Both fixes are one-line changes. Add a regression test that invokes both
subcommands through `main()` with a nonexistent path and asserts a clean
error exit rather than a traceback. Then rebuild the evaluator image, because
Blocker 2 lives inside the container.

### Pre-flight checklist

```
[ ] Blocker 1 and Blocker 2 fixed; uv run pytest green
[ ] Fresh image built from HEAD; digest recorded; old pin retagged
[ ] Fresh image verified to expose evaluate-task-behavior
[ ] tools/tla2tools.jar present with the pinned SHA-256
[ ] dataset/metadata.yaml saved; hash recorded
[ ] All six Wave A packages pass validate-task --private
[ ] Both Wave A and Wave B dry-run plans produce the expected run counts
[ ] One results root per agent/model
[ ] One scoring container at a time on the host
[ ] claude --version and codex --version recorded
[ ] Host CPU, memory, and Docker resource limits recorded
```
