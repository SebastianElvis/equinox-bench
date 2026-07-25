# Benchmark harness

This document covers the scoring contract, the PlusCal observable-interface
policy, evaluator security, the current evaluator image pin, and Inspect
integration. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first for the terms
and the two-pipeline overview.

![Benchmark harness run](assets/harness.svg)

## Contents

- [1. Scoring contract](#1-scoring-contract)
- [2. PlusCal observable-interface policy](#2-pluscal-observable-interface-policy)
- [3. Evaluator security](#3-evaluator-security)
- [4. Current evaluator image](#4-current-evaluator-image)
- [5. Inspect integration](#5-inspect-integration)
- [Update the diagram](#update-the-diagram)

## 1. Scoring contract

The headline score is the percentage of tasks passing all mandatory gates.
Absence of a configured mandatory gate fails the task. Hidden evaluator
properties are authoritative; candidate-authored `Safety` and `Liveness`
operators are diagnostic inputs, never a bypass.

The oracle is the authoritative scoring procedure. It uses TLC to check
bidirectional refinement between the candidate and the golden spec. The
golden spec is an input to the oracle. It is not itself an oracle.

### Gates

1. Package/build: safe package, PlusCal translation when selected, and SANY.
2. Execution: small, medium, and edge configurations terminate in budget.
3. Non-vacuity: non-stuttering behavior and required phases/actions are reachable.
4. Positive inclusion: intended hidden witnesses are admitted.
5. Negative exclusion: near misses and source mutants are rejected.
6. Under-specification: the candidate accepts the bounded golden behavior.
7. Over-specification: the golden spec accepts the projected candidate behavior.
8. Safety: hidden invariants hold.
9. Liveness: hidden temporal checks agree across fair and designated unfair cases.
10. Robustness: permutations and allowed finite-scope changes preserve verdicts.

In PlusCal mode, `Solution.tla` must contain a real `--algorithm` or
`--fair algorithm` block. The required action signatures are the benchmark's
logical API rather than the translator's uniform `Action(self)` ABI, so
transparent generated-action adapters are permitted under the
[PlusCal observable-interface policy](#2-pluscal-observable-interface-policy).

The executable check format maps each check to a gate and an expected TLC
outcome. An expected invariant or temporal violation is useful for hidden
reachability tests; it counts as a successful evaluator check only when the
correct violation marker appears.

Every TLC invocation enforces its own declared timeout. The networkless Docker
wrapper computes a separate aggregate containment deadline from the sum of all
sequential private checks, trace replays, and possible bounded-refinement
stages, with translation and cleanup margin. This outer deadline is not a
second fixed per-task scoring budget and must never be shorter than the
declared inner work.

The task's small configuration and the golden spec must still exhaust
within the declared small-stage limit. Evaluator-generated bidirectional
refinement modules compose the candidate and golden transition systems in one
TLC model, so each such composition receives a derived timeout equal to twice
the declared small-stage limit. This derived allowance does not relax the
candidate's execution gate or the task's two-minute small-scope acceptance
criterion.
The host `--workers` setting is forwarded into the container and applied to
every TLC stage; allocating CPUs to the container without forwarding this
setting would silently leave TLC single-threaded and make declared stage
timeouts depend on the invocation path.

For private scored tasks, the evaluator also loads the audited 20-positive and
20-negative trace corpus automatically. It generates a synchronized monitor
for each action sequence. Positive traces must reach completion while allowing
arbitrary candidate auxiliary state; negative traces must remain unreachable.
These 40 checks are added to the inclusion/exclusion gates and cannot be
disabled by a task's fixed check list.

When `evaluator/golden/Solution.tla` contains only observable state, the evaluator
also checks the candidate's exhaustive-small safety behavior
(`Init /\ [][Next]_vars`) as a temporal refinement of that frozen golden spec. This
rejects extra behavior that happens to preserve the current hidden invariants.
The refinement deliberately excludes each model's fairness conjunct: liveness
and fairness are scored by gate 9, and comparing full `Spec` operators can turn
an extra enabled candidate action into a spurious reverse-refinement failure.
TLC cannot model-check temporal existential hiding,
so when the golden spec declares auxiliary state this forward-refinement subcheck is
explicitly reported as skipped and neutral; projected negative traces plus
task-specific exhaustive hidden checks remain authoritative. If the candidate
declares exactly the required observable variables, the evaluator checks
reverse refinement as well, rejecting omitted golden behavior exhaustively.
Candidates with auxiliary variables retain their right to a different internal
representation. The scorer checks golden behavior inclusion through the
projected positive trace basis rather than by forcing an invalid one-to-one
auxiliary-state mapping.

Curator temporal fixtures conventionally name their state tuple `HiddenVars`.
Before TLC runs a private fixture, the evaluator expands that tuple to every
variable declared by the candidate. This preserves candidate auxiliary state
across fixture stuttering steps; otherwise a correct model with an extra
history variable can fail because the private temporal specification leaves
that variable unspecified. Fixture initial predicates must still begin from
candidate `Init` (or otherwise initialize the full candidate state).

### Repeated runs

Report mean pass@1 across three fixed seeds as the primary result. Report
pass@3 separately. Confidence intervals use the implementation in
`statistics.py`, which resamples lineages and run seeds hierarchically.
Breakdowns must include domain, safety/liveness, source kind, difficulty,
TLA+/PlusCal, and weak-memory status.

Every result records digests of both the exact task package and submission.
Public result payloads must include only those digests, redacted gate summaries,
and resource metrics. The local development scorer includes check IDs for debugging; the
leaderboard service must strip them, evaluator filenames, regular expressions,
and counterexample states.

`tlc_distinct_states` sums only completed exhaustive TLC explorations. Partial
counts from invariant or temporal counterexamples and counts from simulation
checks remain in private gate diagnostics but are excluded from the aggregate:
parallel TLC may discover the same counterexample after different numbers of
states, so including those partial counts makes otherwise identical redacted
results nondeterministic.

Curators may set `strategy: simulate` on a hidden check and must then provide a
fixed seed, trace count, and depth. These parameters are recorded in local
diagnostics. `cross_check_with_apalache` supports an optional Apalache 0.57
check on compatible specifications. This check is not a gate. It never
replaces a TLC gate.

### Run protocol

Use the supervised CLI runner for every official trajectory:

```sh
uv run tlabench run-agent dataset/tasks/anonymous-001 \
  --agent codex --model gpt-5.6-sol --run-seed 1

uv run tlabench run-agent dataset/tasks/anonymous-001 \
  --agent claude --model claude-fable-5 --run-seed 1
```

The runner provides only the public task, quick reference, and pinned TLA+
Tools. It creates an anonymous workspace outside the repository and places the
model process under the recorded `seatbelt-repository-deny-v1` profile, which
denies every repository read and write. The workspace is copied into the result
record only after the model exits. SANY, TLC, and PlusCal calls are brokered
into a separate container with `--network none`, 8 CPUs, 16 GB RAM, and no
capabilities. Before generation, the runner captures a `docker_resources`
attestation containing requested and daemon-effective CPU/memory capacity; a
successful preflight is recorded in the eventual `run.json`. An unreadable or
under-provisioned daemon causes preflight to fail before a result directory is
created or the paid model is launched.

Post-generation scoring forwards that same recorded CPU limit as the TLC
worker count inside the evaluator container; it does not silently revert
official agent submissions to the scorer's one-worker library default. The
wall-clock and tool-event limits are supervised live. The 250,000-token limit
is an official accounting limit, not hard token isolation: Claude usage is
observable and enforceable only between model invocations, while Codex
reports authoritative usage only in the terminal `turn.completed` event. A
Codex run can therefore exceed the limit before the runner can observe it.
Each `run.json` records `token_enforcement` as `per_invocation` or
`post_hoc`; older records default to `unrecorded`.

An official run must have all of the following:

- exact requested model and CLI version recorded;
- exact filesystem sandbox profile recorded;
- sufficient Docker CPU and memory attestation recorded;
- successful CLI terminal event and exit code zero;
- final usage record present;
- all three budgets satisfied;
- valid declared submission package;
- separate evaluator result.

Provider capacity failures and missing provider responses are ineligible and
must be rerun with the same model and run-seed slot. Budget terminations,
malformed packages, and semantic failures are eligible failed attempts and
remain in the denominator. No failure is silently replaced by a fallback
model.

Use `tlabench summarize-agent-runs RESULTS` to audit eligibility. A task
enters the official mean pass@1 only after three distinct eligible run seeds
exist. Store run records under `results/`. Every batch result records the
dataset metadata hash and the exact property filter from its plan. Only
post-attestation, semantically eligible runs enter the denominator. An agent
score cannot change the selected task set.

## 2. PlusCal observable-interface policy

The benchmark's required action signatures are a logical observable API, not
the PlusCal translator's process ABI. A PlusCal submission may therefore use a
transparent TLA+ action adapter around a translator-generated label action.
For example, when PlusCal emits `PCCollectVote(self)`, the submitted module may
expose:

```tla
CollectVote(t, s, d) == PCCollectVote(<<"vote", t, s, d>>)
```

This is the same kind of compilation boundary as the translator-generated
`pc` variable: it changes representation but does not add protocol behavior.
Forbidding it would make heterogeneous parameterized action APIs impossible
to express in ordinary multiprocess PlusCal, whose generated label actions
uniformly take `self`.

This decision does not relax behavioral equivalence. The translated artifact,
including the adapter, must expose every exact public action signature and pass
the same hidden trace, refinement, safety, liveness, mutation, and robustness
gates as a direct-TLA+ submission.

### What counts as a transparent adapter

For curated PlusCal goldens, an adapter is transparent only when all of the
following hold:

1. The PlusCal label deliberately uses the `PC` prefix (for example,
   `PCCollectVote`) to keep its generated name distinct; TLA+ does not
   overload operator names, so
   `CollectVote(self)` and `CollectVote(t, s, d)` cannot coexist.
2. The adapter body is a single call to that one translator-generated label
   action.
3. It only renames the action and packs, unpacks, or permutes the declared
   public parameters into the generated process identifier.
4. The parameter encoding is total and injective over the task's finite public
   domains.
5. It adds no guard, nondeterministic choice, quantifier, fairness condition,
   state update, or primed expression.
6. The generated label, not handwritten TLA+, contains the observable state
   transition.
7. Action-by-action projected traces and the complete direct/PlusCal gate
   results agree. When both models have no projected auxiliary state, curators
   also require bidirectional small-scope refinement.

Curators must record the generated action signature, adapter definition, and
finite-scope injectivity check in the task's machine audit. An adapter that
merges multiple generated labels, selects behavior existentially, or repairs a
split/incorrect PlusCal transition is not transparent.

### Submission and scoring behavior

`mode: "pluscal"` now has one enforceable syntactic meaning: `Solution.tla`
must contain a `--algorithm` or `--fair algorithm` block, and the pinned
translator must successfully translate it before SANY and TLC run. Surrounding
TLA+ definitions are permitted because PlusCal is embedded in a TLA+ module.
The pre-translation validator recognizes an algorithm marker only inside a
TLA+ block comment; an ordinary string containing `--algorithm` is
insufficient. After translation, the package/build gate generates a
`CandidateInterface` module and runs SANY over every required action at its
declared arity and every required operator. Names that appear only in the
algorithm comment, and definitions with the wrong arity, therefore fail the
package. Subsequent hidden semantic checks reject behaviorally incorrect
definitions.

The evaluator does not trust an adapter because it looks transparent. Hidden
semantic gates remain authoritative, and the headline score is unchanged.
The stricter seven-part transparency review above applies when the project
labels a curated golden spec as a *genuine PlusCal golden*; it is source record and
equivalence records, not a replacement correctness test.

### Effect on the five remaining static-ready tasks

This policy removes the compiler-signature blocker for
`byzantine-transaction-fallback`, `dependency-sensitive-leaderless-commit`,
and `helped-faa-wait-free-queue`. They remain static-ready until real PlusCal
algorithms, transparent adapters, direct/PlusCal parity records, and pinned
Docker results are checked in.

It does not solve the semantic blockers for `hazard-protected-ms-queue` or
`lossy-hinted-handoff-register`. Those tasks still need PlusCal algorithms
whose atomic CAS/hazard-publication boundaries and lossy hinted-handoff
behavior match their frozen direct golden specs.

## 3. Evaluator security

Generation and scoring are separate trust domains. The agent sees only the
prompt, public task data, local documentation, and toolchain. Private modules
are mounted only after generation has ended.

On the supported macOS baseline host, generation occurs in a randomly named
temporary workspace outside the repository. The model CLI is a child of
`sandbox-exec` using `seatbelt-repository-deny-v1`, which denies all repository
reads and writes even when the model invokes an absolute shell path. A baseline
run without this recorded profile is ineligible. Other operating systems must
provide an equivalent external filesystem sandbox; the runner refuses to label
an unsandboxed run official.

Untrusted scoring uses the container profile in `docker/compose.yaml`: no
network, read-only root filesystem, all Linux capabilities dropped, no new
privileges, 256-process limit, 8 CPUs, 16 GB RAM, and an isolated temporary
filesystem. Production deployment must additionally enforce a 90-minute wall
clock limit, 20,000,000 model-token safety ceiling, and 300 agent tool calls
outside the container.

Before an official agent trajectory starts, the runner reads the Docker
daemon's effective `NCPU` and `MemTotal` capacity and records both values,
alongside the requested CPU and byte limits, in `run.json`. Capacity
attestation is fail-closed: an unreadable response, fewer requested CPUs, or
less requested memory makes that run ineligible for an official score. This
check exposed a daemon that reported 10 CPUs but only 8,321,515,520 bytes.
Docker Desktop has since been raised to a 16.5-GiB allocation and reports
17,250,099,200 effective bytes with 10 CPUs, sufficient for the
8-CPU/16-GiB profile. The supervised runner raises before creating a result
directory or launching the paid model CLI, so no trajectory is started under
an insufficient or unattested profile. The run must instead start on an
adequately provisioned daemon. This policy is confined to the supervised agent
runner. Standalone trusted scorer invocations retain their existing behavior.

Baseline aggregation also fails closed: a historical `run.json` without a
resource attestation is diagnostic-only and cannot enter the official
denominator. This invalidates the eligibility labels emitted by the
pre-attestation pilot runner. It does not discard the old trajectories or
semantic records.

The 90-minute limit applies to agent generation, not to the trusted
post-generation scorer. The scorer runs many TLC stages sequentially, each
with its task-declared timeout. Its outer Docker deadline is derived from the
sum of those check, trace-replay, and possible refinement limits plus bounded
startup and cleanup margin; it therefore cannot preempt a healthy inner stage.
If that aggregate backstop is reached, the wrapper force-removes the named
Docker container. Killing only the Docker CLI is insufficient because the
daemon-owned evaluator would otherwise continue with private mounts attached.
The requested TLC worker count is an explicit inner scorer argument and is
forwarded through the Docker boundary. The container CPU quota and TLC worker
count are separate controls and both are recorded by the scoring invocation.

The Python validator rejects symbolic links, path traversal, undeclared files,
unexpected file types, incorrect entry modules, and evaluator/submission
filename collisions. A submission may include a byte-identical copy of a
task-supplied public module so that local module resolution works; altered
copies and all private-file collisions are rejected. These checks are defense
in depth and do not replace the container boundary.

The private service must redact evaluator module names, trace states, mutant
identities, hidden regular expressions, and filesystem paths. Persist exact
container digest, evaluator version, agent/model version, seeds, token/tool
usage, and resource limits for reproducibility.

## 4. Current evaluator image

The current evaluator image is:

```text
tla-agent-bench@sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is tagged `tla-agent-bench:local` and
`tla-agent-bench:semantic-current`. It was built on 2026-07-22 from source
commit `f1864b1` (`Preserve config source closure`). The build context
was created with `git archive`, so uncommitted workspace files were excluded.

This pin replaces local image
`sha256:2667fa12d449ebca0c926184920f705e5f8f6f4c51f7387e1c30dc179e34fc27`.
The current image includes bounded weak trace comparison for legal auxiliary
state, the task-agent runner, diagnostic resource controls, and deterministic
lifecycle support from committed HEAD.

### Toolchain contents

- Python 3.12.11 slim Bookworm base, digest-pinned in `docker/Dockerfile`;
- Eclipse Temurin Java 21 JRE, digest-pinned in `docker/Dockerfile`;
- TLA+ Tools 1.7.4 with SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`;
- `tla-agent-bench` evaluator installed from the committed `pyproject.toml`
  and `src/` tree.

The build requires network access to fetch the pinned TLA+ Tools JAR. Scoring
uses `docker run --network none`, a read-only root filesystem, dropped
capabilities, a PID limit, and explicit CPU and memory limits.

### Reproduction and inspection

```sh
git checkout f1864b1
docker build -f docker/Dockerfile -t tla-agent-bench:local .
docker tag tla-agent-bench:local tla-agent-bench:semantic-current
docker image inspect tla-agent-bench:local --format '{{.Id}}'
```

The expected inspection result is:

```text
sha256:63ec3d7da86974f6637a55bc2d79dc583123bb11b20437b6ee5ddad221b7b03e
```

Focused config-binding, semantic-engine, promotion, frontier-freezing, and
lifecycle tests pass at this source revision. The full release suite must run
again after the scored set is frozen.

Historical exact-image Red Belly goldens at task digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`
passed all ten gates with eight TLC workers on the prior pinned image:

- direct TLA+ result SHA-256
  `e0088a992c69bc91268effaba2d642f4d68784844002768f835a0dc94b396b35`;
- genuine PlusCal result SHA-256
  `43f013073fc0b2798059c3d0465aa5de9f99304b36009769a537ee8e1809d7f1`.

Those historical direct executions and both refinement directions each exhaust
817,284 distinct states in 55–63 seconds. The PlusCal small execution remains
under the public 120-second limit; its generated two-model refinement uses the
separate derived allowance. Both modes admit all 28 scored positive checks,
reject all 23 negative checks, and pass the same safety, liveness, and
robustness gates. Task-specific records retain their own exact image
and task digests.

This is currently a local content-addressed image, not a remotely published
registry artifact. Before public release, push an immutable registry manifest
for the same image, verify its pull digest from a clean host, and update this
document without replacing the historical local pin.

## 5. Inspect integration

Install the optional dependency and build the evaluator image:

```sh
uv sync --extra inspect
docker build -f docker/Dockerfile -t tla-agent-bench:local .
```

`build_inspect_task` accepts any Inspect-compatible solver or agent. This keeps
the benchmark independent of a specific external-agent package:

```python
from pathlib import Path
from inspect_ai import eval
from inspect_ai.solver import basic_agent
from inspect_ai.tool import bash, python
from tla_agent_bench.inspect_adapter import build_inspect_task

solver = basic_agent(tools=[bash(), python()])
task = build_inspect_task(Path("dataset/tasks/token-ring-mutex"), solver=solver)
eval(task, model="provider/model")
```

A Codex CLI or Claude Code Inspect bridge can be passed in place of
`basic_agent`. Authentication and the external-agent installation belong in a
separate generation image; they are intentionally absent from the evaluator
image.

The generation container receives only the public task package and has no
network. After generation, the scorer copies only the declared submission files
out of that sandbox and launches a separate, networkless evaluator container
with the private task. Private checks are never mounted into the agent
container.

Private Inspect samples use a stable opaque `scored-<digest>` label. They omit
the descriptive task ID, source record, difficulty, repository path, and prompt
title from the sample, files, metadata, and redacted scorer result. The
delivered `interface.yaml` contains only the same solver-visible fields as the
supervised CLI runner. This prevents the Inspect path from becoming a
side-channel that identifies an anonymized private protocol.

Inspect enforces the 90-minute and 20,000,000-token limits. The adapter records
the 300-tool-call budget and uses a 300-message hard limit; experiment launchers
using bridge agents must additionally enforce the exact tool-event count,
because message count is not identical to tool calls.

## Update the diagram

Edit `docs/assets/harness.dot`. Then run:

```sh
dot -Tsvg docs/assets/harness.dot -o docs/assets/harness.svg
dot -Tpng -Gdpi=150 docs/assets/harness.dot -o docs/assets/harness.png
```
