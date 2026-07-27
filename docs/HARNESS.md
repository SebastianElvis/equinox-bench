# Benchmark harness

This document covers the scoring contract, evaluator security, and the current
evaluator image pin. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first for the
terms and the two-pipeline overview.

![Benchmark harness run](assets/harness.svg)

The figure shows three blocks side by side. The dataset on the left supplies
one task package per task. Each package has a public part and a private part.
The harness in the middle drives the run and holds the evaluator. The agent
under test is on the right.

The harness opens one run slot per task and run seed. In each slot the harness
gives the agent the public part (1), observes the returned output (2), sends the
frozen output to the evaluator (3), and records the verdict (4). It then opens
more slots (5) until every task and seed has run. The harness gives the private
part to the evaluator only, and only after it freezes the candidate.

The harness can open more than one slot at a time. `--jobs` sets how many. Each
slot keeps its own anonymous workspace, so concurrent slots stay independent.
Slots therefore overlap in time, but the batch record always follows plan
order, so a concurrent batch and a serial batch produce the same record. Read
[Section 4](#4-run-stages-and-concurrency) for the resource rules.

The harness can also defer step 3. `tlabench evaluate` applies the evaluators
to frozen candidates later, at its own concurrency, and reports the result.
Section 4 describes when to use each shape.

## Contents

- [1. Scoring contract](#1-scoring-contract)
- [2. Evaluator security](#2-evaluator-security)
- [3. Current evaluator image](#3-current-evaluator-image)
- [4. Run stages and concurrency](#4-run-stages-and-concurrency)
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

1. Package/build: safe package and SANY.
2. Execution: small, medium, and edge configurations terminate in budget.
3. Non-vacuity: non-stuttering behavior and required phases/actions are reachable.
4. Positive inclusion: intended hidden witnesses are admitted.
5. Negative exclusion: near misses and source mutants are rejected.
6. Under-specification: the candidate accepts the bounded golden behavior.
7. Over-specification: the golden spec accepts the projected candidate behavior.
8. Safety: hidden invariants hold.
9. Liveness: hidden temporal checks agree across fair and designated unfair cases.
10. Robustness: permutations and allowed finite-scope changes preserve verdicts.

A submission is direct TLA+. The benchmark has no PlusCal submission mode and
no translation step. The package/build gate generates a `CandidateInterface`
module and runs SANY over every required action at its declared arity and every
required operator, so a wrong arity fails the package.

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
`statistics.py`, which resamples lineages and run seeds hierarchically. The task
is the independent unit, so a run-level interval over correlated runs is too
narrow and must not be reported as inferential. `clopper_pearson_interval` in the
same module gives an exact per-task interval; it is descriptive only, because the
runs of one task are neither independent nor a sample from a population.

One reader settles eligibility for every aggregation, and one command reports
every rate that follows from it. `tlabench summarize-evaluation <source>` accepts
either a result root of `run.json` records or one consolidated record file. It
normalizes both shapes to the same fields, applies the eligibility rule in
`report/runs.py` to each, and reports the rate by cohort, by agent, by task, the
cumulative gate survival, the gate rejections, and the failure signatures. Do not
write a separate aggregation script. Two such scripts once disagreed about
whether a run that reached no score belonged in the denominator, and the
published rates followed the wrong one.

Breakdowns must include domain, difficulty, safety or liveness, and
weak-memory status. Each breakdown reports pass@1 and pass@3 over the same
fully seeded tasks. Every facet comes from the scored run record: `domain`,
`difficulty`, `has_liveness`, and `category`. A task is a weak-memory task
when its category is `weak_memory`.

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

The harness has two run modes. They make different claims, so read this before
you pick one.

`run-agent` is the scored mode. It takes a released task package, applies the
official submission validation and the oracle, and writes `official_pass`. Use
it for every official trajectory:

```sh
uv run tlabench run-agent dataset/tasks/anonymous-001 \
  --agent codex --model gpt-5.6-sol --run-seed 1

uv run tlabench run-agent dataset/tasks/anonymous-001 \
  --agent claude --model claude-fable-5 --effort high --run-seed 1
```

`run-task-agent` and `run-task-batch` are the diagnostic mode. They take an
intake task and apply the build probe only. Their records pin `official_pass`
to `None`, because a bounded execution is not semantic validation. The batch
may run a separate semantic sidecar; that sidecar result is also not an
official score. `README.md` and `ARCHITECTURE.md` show the batch command
because it drives the current dataset work, not because it scores a run.

An executor holds one agent CLI, one model, and one reasoning effort. The
`--agent` option selects the executor. The `--model` and `--effort` options
override the defaults of that executor. The runner records all three values in
`run.json`. Omit `--effort` to use the default for the agent: `max` for Codex
and `high` for Claude.

The runner provides only the public task, quick reference, and pinned TLA+
Tools. It creates an anonymous workspace outside the repository and places the
model process under the recorded `seatbelt-repository-deny-v1` profile, which
denies every repository read and write. The workspace is copied into the result
record only after the model exits. SANY and TLC calls are brokered
into a separate container with `--network none`, 8 CPUs, 16 GB RAM, and no
capabilities.

The benchmark does not gate a run on host capacity. The container CPU and
memory settings are a declared runtime profile, not a scored limit and not an
eligibility criterion. The harness limits only agent behavior: wall-clock time,
tokens, and tool events. Give the Docker daemon enough capacity for the
declared profile before you start a batch.

Post-generation scoring forwards the same declared CPU limit as the TLC
worker count inside the evaluator container; it does not silently revert
official agent submissions to the scorer's one-worker library default. The
wall-clock and tool-event limits are supervised live. The recorded token
total counts fresh input, cache creation, and output. It excludes cache
reads, because a cache read repeats computation that the run already paid
for. A pilot run measured 255,960 tokens with cache reads and 61,014
without, so the accounting rule decides eligibility more than the agent
does. Report the rule with any token number.

The two providers report cache usage differently, so the harness cannot apply
one subtraction to both. Claude reports fresh input, cache creation, and cache
reads as disjoint fields. Codex reports `input_tokens` as the whole prompt and
`cached_input_tokens` as the cached part of it, so the harness subtracts the
cached part to reach fresh input. Measured on the same seven runs, the
uncorrected rule reports 452,653 to 816,809 tokens and the corrected rule
reports 62,253 to 91,842. A benchmark that skips this correction makes one
provider look an order of magnitude more expensive than another.

The harness terminates a run at the 20,000,000-token safety ceiling. The
250,000-token limit is an official accounting limit, not hard token
isolation: Claude usage is
observable and enforceable only between model invocations, while Codex
reports authoritative usage only in the terminal `turn.completed` event. A
Codex run can therefore exceed the limit before the runner can observe it.
Each `run.json` records `token_enforcement` as `per_invocation` or
`post_hoc`; older records default to `unrecorded`.

An official run must have all of the following:

- exact requested model, reasoning effort, and CLI version recorded;
- exact filesystem sandbox profile recorded;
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
semantically eligible runs enter the denominator. An agent score cannot change
the selected task set.

## 2. Evaluator security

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

The harness does not attest host capacity and does not make an official score
depend on it. Host CPU and memory depend on the local toolchain, so they are an
operator concern, not a benchmark property. The declared container profile
above remains the reference environment for comparable TLC stage timings.
Report the host profile with a result set when timings matter.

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

## 3. Current evaluator image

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

That revision still accepted a PlusCal submission mode. The harness now
accepts direct TLA+ only, so the second record above is history, not a current
capability. Those historical direct executions and both refinement directions
each exhaust 817,284 distinct states in 55-63 seconds. Both records admit all 28
scored positive checks, reject all 23 negative checks, and pass the same safety,
liveness, and robustness gates. Task-specific records retain their own exact
image and task digests.

This is currently a local content-addressed image, not a remotely published
registry artifact. Before public release, push an immutable registry manifest
for the same image, verify its pull digest from a clean host, and update this
document without replacing the historical local pin.

## 4. Run stages and concurrency

### 4.1 Two stages

The harness does two kinds of work with opposite costs.

Generation waits on a remote model service. It uses almost no local CPU.
Evaluation runs TLC in a container that claims the whole declared CPU profile.
One concurrency limit cannot serve both. A limit that is safe for evaluation
wastes most of the generation wait. A limit that suits generation
oversubscribes the host during evaluation, and every TLC stage timeout is wall
clock, so a starved container fails a correct candidate.

The harness therefore keeps the stages separate:

```sh
tlabench run-task-batch --agent claude --jobs 8
tlabench evaluate results/task-agents
```

`evaluate` applies the evaluators and then reports what the result directory
says. It needs no second command to produce the answer.

`run-task-batch` applies no evaluator. It generates candidates and freezes
them. `evaluate` scores them afterwards, so an operator can re-score a frozen
result directory without paying for generation again.

The pair above is the diagnostic mode. The scored mode keeps the same split
under one command:

```sh
tlabench run-evaluation results/scored --agent claude --from score
```

`tlabench run-evaluation RESULTS --agent AGENT` runs a scored evaluation as
four resumable stages: `plan`, `generate`, `score`, `report`. Use `--from` and
`--through` to run any contiguous range. Every stage is idempotent and reads
its input from the result root, so `--from score` applies the oracle to
archived submissions and `--from report` re-derives every rate from records
alone. A run record that names a different slot is an error and not a cache
hit. Generation and scoring stay separate, which is what makes a re-score
possible after an evaluator or golden-spec change; add `--rescore` to force it.

The two modes make different claims. `evaluate` applies diagnostic evaluators,
so every record it writes pins `official_pass` to `None`. The `score` stage
applies the official oracle, so its record can claim `official_pass`.

### 4.2 Concurrency

`--jobs` sets how many units run at once. Omit it and the thread pool picks
its own default.

A build probe runs one TLC worker on this host, so many probes fit on one
machine. The semantic sidecar holds a host lock and runs one at a time
whatever `--jobs` says, because concurrent semantic evaluations contend for
local TLC liveness and RMI resources.

Give the Docker daemon capacity for the declared profile before you raise
`--jobs` on generation. Each brokered TLA+ tool call starts a container with
that profile, the benchmark does not gate a run on host capacity, and a
container that misses its wall-clock stage timeout fails a correct candidate.

### 4.3 The evaluation record

A run record states what the agent did. The harness writes it once and never
rewrites it, so it cannot also hold a verdict that a later pass recomputes.
Each evaluator writes its own record instead:

```
<run directory>/run.json
<run directory>/eval/build-probe.json
<run directory>/eval/semantic.json
```

Each evaluator record names the digest of the candidate that it scored. Three
properties follow.

A sweep is resumable. An evaluator that already completed does not run again,
so a stopped sweep continues at file granularity. The harness writes each
record to a temporary name and then renames it, so a reader never sees a
partial file. An `evaluator_error` record is not terminal: it states that the
harness failed, not that the candidate failed, so the next sweep runs that
evaluator again.

A sweep is repeatable. An evaluator can run long after generation, because it
reads only the frozen candidate. `--refresh` re-runs one that already
completed.

A stale record is an error. If the candidate on disk no longer matches the
digest in the record, the sweep fails that run and names it. The report reader
checks the same digest, because the sweep cannot see a candidate that changes
after it ran. A stale record therefore reaches no score. Reporting the old
verdict for a new candidate would be a silent wrong result.

`tla_agent_bench.report.runs` joins these records into the run record it hands
to an aggregator. An aggregator therefore never has to know which stage
produced a verdict.

### 4.4 Sharding still applies

`--shard-count` and `--shard-index` remain the lever for spreading one batch
across hosts. `--jobs` is the lever within one host. They compose.

## Update the diagram

Update the figure in the same PR as the change. This is necessary when a
change adds, removes, renames, or reroutes a block, an edge, or a boundary in
the figure. `CONTRIBUTING.md` gives the full test for an architecture-level
change.

Edit `docs/assets/harness.dot`. Then run:

```sh
dot -Tsvg docs/assets/harness.dot -o docs/assets/harness.svg
dot -Tpng -Gdpi=150 docs/assets/harness.dot -o docs/assets/harness.png
```

Correct the text that describes the figure. Commit the `.dot` file, the SVG,
and the PNG together.
