# Benchmark evaluation system

This document covers the scoring contract, evaluator security, and the current
evaluator image pin. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first for the
terms and the two-process overview.

![Benchmark evaluation system run](assets/evaluation-flow.svg)

Read the figure as two flows. The dataset contains the task input and the hidden
evaluation data. In the upper flow, the agent executor runs the agent. The agent
reads the task input and writes the raw results. The raw results contain the
TLA+ module and the token-use record. In the lower flow, the evaluator reads
the raw results and the hidden evaluation data. The hidden evaluation data
contains the pinned source module, the source adapter, and the finite
configuration. The evaluator writes the pass rate and the token efficiency.
The green area is visible to the agent. The red area stays hidden until the
agent exits.

The evaluation system opens one planned run per task and seed under a fixed
agent, model, and reasoning effort. In each run, it gives the agent the task
input, observes the returned submission, sends the saved submission to the
evaluator, and records the verdict. It then opens more runs until every task
and seed has run. The evaluation system gives the hidden evaluation data to
the evaluator only, and only after it saves the candidate.

The evaluation system can open more than one run at a time. `--jobs` sets the
maximum number. Each
run keeps its own anonymous workspace, so concurrent runs stay independent.
Runs therefore overlap in time, but the batch record always follows plan
order, so a concurrent batch and a serial batch produce the same record. Read
[Section 4](#4-run-stages-and-concurrency) for the resource rules.

The evaluation system can also defer step 3. `tlacurator evaluate` applies the evaluators
to saved candidates later, at its own concurrency, and reports the result.
Section 4 describes when to use each shape.

## Contents

- [1. Scoring contract](#1-scoring-contract)
- [2. Evaluator security](#2-evaluator-security)
- [3. Current evaluator image](#3-current-evaluator-image)
- [4. Run stages and concurrency](#4-run-stages-and-concurrency)
- [Update the diagram](#update-the-diagram)

## 1. Scoring contract

Report pass@k as the only aggregate; [Repeated runs](#repeated-runs) states the
rule. A check that produced no result fails the task unless the evaluator
reports an infrastructure error.

The scoring reference is the pinned source module that the task package
imported byte for byte. The evaluator compares the candidate with that module. No
reference module exists. A candidate-authored `Safety` or `Liveness` operator is a
diagnostic input, never a bypass.

### Checks

The contract holds five gates. Each gate names the check that it runs. Gates 1
to 3 form a chain: a module that does not build cannot run.

The paper calls these gates G1 to G5. The table below maps each paper name to
the record value and to the enum member in
`tla_agent_bench.evaluator.schema.Check`. `Check.label` returns the paper
name.

| Paper | Record value | Enum member |
|-------|--------------|-------------|
| G1 | `package_build` | `Check.PACKAGE_BUILD` |
| G2 | `execution` | `Check.EXECUTION` |
| G3 | `multiple_state` | `Check.MULTIPLE_STATE` |
| G4 | `required_behavior` | `Check.REQUIRED_BEHAVIOR` |
| G5 | `extra_behavior` | `Check.EXTRA_BEHAVIOR` |

Do not confuse these five with the build-probe checks in
`report/checks.py`. Those belong to `tlacurator` and produce no benchmark
score.

1. Static check: the package is safe and SANY accepts `Solution`.
2. Execution check: TLC runs the candidate under its declared finite
   configuration, inside the budget, and terminates normally.
3. Vacuity check: the candidate reaches more than one distinct state.

Gates 2 and 3 run the submitted configuration and check that it executes
and reaches more than one distinct state. Gates 4 and 5 independently use
the evaluator's finite configuration. Both directions take their search
constraint from the shared scope module when present, otherwise from the
pinned source applied to the observable state. The public constraint named
by the adapter remains available for the submitted run. Its definition
cannot narrow either behavior search, including after auxiliary projection.

Gates 4 and 5 are the two directions of the equivalence check. The evaluator
applies both of them to every scored submission, so neither result depends on
the other one.

4. Equivalence check, required behavior: the candidate permits every source
   behavior.
5. Equivalence check, extra behavior: the candidate permits no behavior that
   the source module forbids.

The two directions cover visible safety properties at the declared scope.

Gates 4 and 5 compare observable variables by value. For an interface alias
such as `O12`, SANY must resolve both definitions to nullary string literals
before the evaluator binds a renamed label to the source spelling. Comments
and line breaks do not affect the binding. A candidate that merges distinct
source labels fails both behavior gates. An expression, a non-string value,
or a literal that already names another source label keeps its own meaning.
The behavior record lists the bindings in `contract.symbolic_constant_bindings`.

For candidates with auxiliary state, both directions compare projected
traces. Record fields, finite function entries and set elements can appear
in any order. Tuple positions and the contents of strings remain significant.
The comparison keeps an unrecognized TLC rendering opaque.

#### Operators that depend on the model checker

Gates 4 and 5 are correct only if a candidate formula depends on the current
state and the next state. TLC replaces some operators of the `TLC` and
`Randomization` modules with Java code that breaks this rule. The TLC runs of
gates 2, 4, and 5 load `TLCOverrides.java`, which replaces that code. The pinned
JAR stays unchanged.

| Operator | Behavior in gates 2, 4, and 5 |
|----------|-------------------------------|
| `RandomElement`, `RandomSubset`, `RandomSetOfSubsets`, `TestRandomSetOfSubsets`, `JavaTime` | TLC refuses the operator. |
| `TLCGet` | TLC refuses the operator. Gate 2 permits `TLCGet("level")`, because one prompt requires it. |
| `TLCSet` | With a number, the value is `TRUE`. TLC refuses any other first argument. |
| `ToString` | Equal values give equal text. |

TLC refuses an operator only when it evaluates the operator. A refusal fails the
gate. It is not an infrastructure error.

A task passes only when all five gates pass. Gate 4 and gate 5 together require
equivalence at the declared finite scope. Report the two markers
separately. A cumulative order over the five gates counts gate 5 only over the
runs that gate 4 accepted, which understates gate 5. Use
`report.insights.analyze_agent_behavior` and read its `behavior_gates` block,
which applies each direction to the runs that pass gates 1 to 3.

Checks 4 and 5 read the two direction checks of `evaluate_task_behavior`. That
function builds one TLC configuration from the source module and the candidate
module. It uses the private source adapter in
`hidden-eval-data/source-adapter.yaml` and the finite configuration in
`hidden-eval-data/behavior.cfg`. Check 4 reads
`source_behavior_in_candidate`. Check 5 reads `candidate_behavior_in_source`.
A task package without both files has no scoring reference, and the evaluator
reports an error.

#### Binding a name that the configuration overrides

The finite configuration binds names that the two compared modules do not
declare the same way, so one reader decides for both. `ModuleNames.of` asks
SANY what each instantiated module declares as a constant and what it defines,
and the wrapper binds each name accordingly:

- a module that declares the name as a constant takes an INSTANCE
  substitution, because TLA+ needs every declared constant of an instantiated
  module substituted;
- a module that defines the name takes a module-scoped TLC override, because
  TLC refuses an override for a name that its module does not define;
- a module that does neither is not named in the configuration at all.

Gate 1 follows the same rule. A candidate can declare such a name as a
constant or define it. Gate 1 requires every constant that the source
declares and the adapter binds through `exported_constant_substitutions`.

The source adapter states the binding. `config_scope_substitutions` binds a
declared constant. An operator override needs `exported_operator_substitutions`
with a target that the wrapper owns, either a `config_scope_operators` entry or
a name from `config_scope_extends` listed in `config_scope_exported_operators`.

A source root reaches a name through EXTENDS as readily as it declares one, and
a bare `INSTANCE` of a module that declares its own variables needs those
variables substituted at every level. The wrapper generator follows both. A
source that does neither renders exactly as before.

TLC evaluates a constant definition once in a root module and in each module
that the root extends. Through INSTANCE, TLC evaluates it at each use. The
wrapper therefore copies each instantiated module closure under a
`TlaAgentBenchCache` name. The wrapper root reads each constant definition
from the copy, so TLC evaluates it once. A module-scoped override gives that
value to the original module. The copy takes the same substitutions and
overrides, so each value equals the original value. A direct run of the same
module evaluates the same definitions at startup.

An official scored task must also map the complete source state to generated
public variable aliases. The default scored planner excludes a task without
`source_variables`. A task with inherited or auxiliary state stays outside the
official tier until the alias-aware projection supports that state.

The campaign task-set migration also requires `task_definition: satisfied`.
A current negative task-definition review therefore excludes the task before
the migration freezes the new identities. A stale review gives `unknown` and
also stays outside the migrated task set. A frozen legacy plan keeps its
fail-closed identity check. The default planner excludes explicit
`not_satisfied` evidence for bounded behavior comparison and admits `unknown`
evidence for that property. These checks leave 120 packages with private
references. The planner excludes four packages with a `duplicate_lineage`
record. The current default plan contains 116 tasks.

An explicit list can select the old task IDs. The reported campaign still
uses its frozen list of 115 tasks. All identity checks still apply.
A new strict experiment must use `--require-behavior-suitability`. This option
selects only tasks whose property is `satisfied`. The plan records this
requirement.
The schema 4.0 field is optional in old plans. A missing field means `false`.
A legacy plan file omits the field, so an old strict reader can still read it.
A preserved plan must use the same policy as the command.

A submission is direct TLA+. The benchmark has no PlusCal submission mode and
no translation step. The package build check generates a `CandidateInterface`
module and runs SANY over every required action at its declared arity and every
required operator, so a wrong arity fails the package. Each observable
variable of the interface must also be a state variable of the candidate.

An auxiliary module can have the name of an imported private task module only
when its bytes equal the one pinned module with that declared name. Validation
rejects changed bytes and an ambiguous source module name. This rule lets a
source-derived control carry its exact dependency closure. It does not publish
the private dependency in `task-input`. An auxiliary module cannot have the name
`Solution` or the name of a module that the evaluator writes: `CandidateInterface`,
a `Behavior` comparison wrapper, or a name that ends with `TlaAgentBenchCache`.

A behavior gate reports `not_run` when a failed prerequisite blocks the
comparison. This verdict is not a behavior mismatch. The positive-control
aggregate marks behavior equivalence as not assessed.

### Resource limits and infrastructure errors

A check ends with one of four verdicts: `pass`, `fail`, `resource_limit`, or
`infrastructure_error`. A `resource_limit` verdict means that a behavior
comparison used its declared timeout, graph-size limit, or product-state
limit. This verdict fails the applicable behavior gate. The run stays in the
denominator. Task suitability controls must show that the source-derived
positive control finishes under the same limits before the campaign starts.
This rule prevents candidate-specific state growth from changing eligibility.

An `infrastructure_error` means that an evaluator operation failed. A TLC
crash, a parse failure, an absent direction record, or an evaluator container
failure gives this verdict. The result names the blocked checks in
`infrastructure_error`. The run record carries the same text in
`evaluator_error`. The run leaves the denominator because an infrastructure
failure is not a candidate failure.

A comparison failure that the classifier does not recognize can come from the
candidate. The evaluator then reads a TLC run of the candidate alone, under the
finite configuration of the comparison. If that run stops at an evaluation fault
or a resource limit, the evaluator reads a run of the source alone. If the source
run completes, the failure belongs to the candidate. After a fault, each
unresolved behavior check records the raw verdict `candidate_fault`, and the
check verdict is `fail`. After a resource limit, the check verdict is
`resource_limit`. Any other result stays `infrastructure_error`. The state-label
binding is an evaluator rewrite, so the candidate runs alone without it.

A confirmed Docker memory kill is a resource limit. The wrapper inspects the
container OOM state before it removes the container. It gives all five checks
`resource_limit` when Docker reports an OOM kill. A generic exit 137 does not
prove an OOM kill. It stays an infrastructure error.

A candidate whose package does not build reaches no comparison. That is a
`fail`, because nothing about the evaluator went wrong.

### Budgets

Every TLC invocation enforces its own declared timeout. The network-disabled Docker
wrapper computes a separate aggregate behavior-comparison deadline from the execution
check bound, the two source comparisons, and one more run of each module alone,
with cleanup margin. This outer deadline is not a second fixed per-task scoring
budget and must never be shorter than the declared inner work.

The behavior timeout is also a scored comparison limit. A direct comparison
that reaches this timeout gives `resource_limit`. A full-graph comparison gives
the same verdict when graph extraction reaches this timeout, the graph exceeds
the declared file-size limit, or trace inclusion reaches the product-state
limit. Do not increase a finite bound or a resource limit after you inspect a
candidate result. A timeout outside the evaluator process, such as a container
failure, stays an `infrastructure_error`.

The scored profile uses 8 TLC workers and 600 seconds for each behavior
direction. The evaluator container has 8 CPUs and 16 GB of memory. Java uses
a 12 GB maximum heap. This leaves 4 GB for Python, graph parsing, and container
overhead. The profile also limits one graph to 512 MiB and trace inclusion to
1,000,000 product states. The source-derived suitability control uses the same
evaluator code and profile. Its record stores the immutable image that ran.
A score-bound plan stores the scored-profile digest and one immutable image
ID. The profile digest binds all scored resource values. The image ID binds the
image layers and configuration. Scoring also checks the evaluator-code label
against the checkout. Reconciliation applies the same checks. It rejects a
worker count or timeout outside the scored profile.

The score binding is independent of behavior-suitability selection. A migrated
legacy subset can bind exact scoring without claiming that unknown tasks passed
the controls. A behavior-suitability plan must carry the score binding.

The host `--workers` setting is forwarded into the container. The execution
check and each behavior-comparison TLC process use this setting. The behavior
comparison runs its TLC processes in series. It never runs the source graph,
the candidate graph, or the two direct comparison directions at the same time.
Allocating CPUs to the container without forwarding this setting would leave
TLC single-threaded and make a declared timeout depend on the invocation path.

### Repeated runs

Report pass@k as the only result. The campaign runs three fixed seeds on each
task, so k is 3. One agent and one task make one attempt group, and the
group counts as solved when any of its three attempts passes. A group that
holds fewer than three distinct seeds reaches no pass@k value, and the record
counts it apart instead of dropping it in silence.

The report command uses k=3 by default. Use `--k 20` only for a separate
follow-up campaign whose plan contains 20 attempt identities for each selected
task. Keep that campaign in separate result roots. Do not change the frozen
pass@3 plans.

Report pass@k for agent capability. Use pooled check survival only as a
diagnostic comparison of the acceptance checks.

CLI agent summaries use `task_cluster_bootstrap_ci` in `statistics.py`. It
resamples tasks and holds each task's outcome fixed, because the seeds of one
task already produced that outcome. The task is the independent unit. The
interval measures sensitivity to task selection within this benchmark.
The paper analysis reports Wilson intervals over the planned task groups.

The archived two-seed pilot predates this rule. Its repeated-run agreement is a
historical diagnostic. Do not report it as pass@3 or as reliability.

One reader settles eligibility for every aggregation, and one command reports
every rate that follows from it. `tlabench summarize <source>` accepts
either a result root of `run.json` records or one consolidated record file. It
normalizes both shapes to the same fields, applies the eligibility rule in
`report/runs.py` to each, and reports the rate by cohort, by agent, by task, the
cumulative check survival, the check rejections, and the failure signatures. Do not
write a separate aggregation script. Two such scripts once disagreed about
whether a run that reached no score belonged in the denominator, and the
published rates followed the wrong one.

Run `tlabench summarize --kind task-mix <source> --task-root dataset/tasks` to report
task concentration, canonical-source exposure, observable-variable groups,
domain groups, and the domain groups after canonical examples are removed.
Treat these groups as descriptive. They are not controlled causal effects.

Breakdowns must include domain, difficulty, safety or liveness, and
weak-memory status. Each breakdown reports pass@k over the same complete
attempt groups. Every facet comes from the scored run record: `domain`,
`difficulty`, `has_liveness`, and `category`. A task is a weak-memory task
when its category is `weak_memory`.

Every result records digests of both the exact task package and submission.
Public result payloads must include only those digests, redacted check summaries,
and resource metrics. The local development scorer includes check IDs for debugging; the
leaderboard service must strip them, evaluator filenames, regular expressions,
and counterexample states.

`tlc_distinct_states` sums only completed exhaustive TLC explorations. Partial
counts from invariant or temporal counterexamples and counts from simulation
checks remain in private check diagnostics but are excluded from the aggregate:
parallel TLC may discover the same counterexample after different numbers of
states, so including those partial counts makes otherwise identical redacted
results nondeterministic.

### Run protocol

The evaluation system has two run modes. They make different claims, so read this before
you pick one.

`tlabench run` is the scored mode. It applies the official submission
validation and the evaluator, and it writes `official_pass`. Use it for every
official run log. Name one task to score one task:

```sh
uv run tlabench run results/one-task --task-id anonymous-001 --seed 1 \
  --agent codex --model gpt-5.6-sol

uv run tlabench run results/one-task --task-id anonymous-001 --seed 1 \
  --agent claude --model claude-fable-5 --effort high

uv run tlabench run results/one-task --task-id anonymous-001 --seed 1 \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high
```

`tlacurator run-batch` is the diagnostic mode. It takes an intake task and
applies the build probe only. Its records pin `official_pass` to `None`,
because a bounded execution is not behavior validation. The batch may run a
separate behavior evaluator process; that result is also not an official
score. The batch belongs to `tlacurator` because it drives the dataset work,
not because it scores a run.

An agent combines one language model, one reasoning effort, and one agent harness.
The agent executor invokes and supervises that agent. The `--agent` option
selects the harness. The `--model` and `--effort` options override its defaults.
The runner records all three values in
`run.json`. Omit `--effort` to use the default for the agent: `max` for Codex
and `high` for Claude.

The runner provides only the public task, quick reference, and pinned TLA+
Tools. It creates an anonymous workspace outside the repository. It places the
language-model process under the recorded `seatbelt-repository-deny-v1`
profile. This profile denies every repository read and write. The runner copies
the workspace into the result record only after the language-model process
exits. A request service sends SANY and TLC calls to a separate container. The
container uses `--network none`, 8 CPUs, 16 GB RAM, and no capabilities.

The request service handles one SANY or TLC request at a time for each run.
An agent can start more than one wrapper command at the same time. Each wrapper
starts its 1080-second response deadline when it creates the request. Time in
the service queue and bounded Docker control operations use part of that
deadline. The service gives the tool container a separate 900-second execution
deadline after the container starts. The additional wrapper time does not
increase the tool execution budget.

The service creates a named container and keeps it until it reads the exit
status and logs. The Docker daemon can finish an operation while its client
stays open. Therefore, the service uses the state of the named container as
the lifecycle record. It starts the container, inspects its state, waits for a
terminal state, reads standard output and standard error, and then removes the
container. The service stops and reaps a Docker client that stays open after
the container reaches a terminal state. A stop request force-removes the named
container and waits for the request-service thread.

A wrapper timeout or a container timeout is process evidence. It is not an
official evaluator verdict. The public process artifact stores only the count
of these fixed timeout events. It does not store the tool output or the Docker
client state.

The benchmark does not check a run on host capacity. The container CPU and
memory settings are a declared runtime profile, not a scored limit and not an
eligibility criterion. The evaluation system limits only agent behavior: wall-clock time,
tokens, and tool events. Give the Docker daemon enough capacity for the
declared profile before you start a batch.

Post-generation scoring uses the scored profile of eight TLC workers. The
runner forwards that value into the evaluator container. The
wall-clock and tool-event limits are supervised live. The recorded token
total counts fresh input, cache creation, and output. It excludes cache
reads, because a cache read repeats computation that the run already paid
for. A pilot run measured 255,960 tokens with cache reads and 61,014
without, so the accounting rule decides eligibility more than the agent
does. Report the rule with any token number.

To score only selected agents, pass only their result roots to
`tlabench resume` and start at the score stage. This command does not
start an agent and does not read another result root:

```sh
uv run tlabench resume \
  results/k3-sol=codex,gpt-5.6-sol,max \
  results/k3-terra=codex,gpt-5.6-terra,max \
  --seed 1 --seed 2 --seed 3 \
  --from score --through score \
  --preserve-existing-plans \
  --workers 8 \
  --behavior-timeout-seconds 600 \
  --evaluator-image IMAGE_ID
```

Run scoring serially when wall-clock checks apply. Do not score one agent at
the same time as generation for another agent.

The three harnesses report cache usage differently, so the evaluation system
does not apply one rule to all event streams. Claude reports fresh input,
cache creation, and cache reads as disjoint fields. OpenCode reports fresh
input, cache writes, cache reads, output, and reasoning as disjoint fields in
each finished step. The evaluation system adds all fields except cache reads.
Codex reports `input_tokens` as the whole prompt and `cached_input_tokens` as
the cached part of it, so the evaluation system subtracts the cached part to
reach fresh input. Measured on the same seven runs, the
uncorrected rule reports 452,653 to 816,809 tokens and the corrected rule
reports 62,253 to 91,842. A benchmark that skips this correction makes one
provider look an order of magnitude more expensive than another.

The evaluation system terminates a run at the 20,000,000-token safety ceiling. The
250,000-token limit is an official accounting limit, not hard token
isolation: Claude usage is
observable and enforceable only between model invocations, while Codex
reports authoritative usage only in the terminal `turn.completed` event. A
Codex run can therefore exceed the limit before the runner can observe it.
Each `run.json` records `token_enforcement` as `per_invocation` or
`post_hoc`; older records default to `unrecorded`.

The retained `official_pass` accounting flag requires all of the following:

- exact requested model, reasoning effort, and CLI version recorded;
- exact filesystem sandbox profile recorded;
- successful CLI terminal event and exit code zero;
- final usage record present;
- all three budgets satisfied;
- valid declared submission package;
- separate evaluator result.

Provider capacity failures and missing provider responses are ineligible and
must be rerun with the same agent, model, reasoning effort, and run seed.
Budget terminations remain eligible final attempts. The evaluator scores any
submission saved at a generation limit. A malformed package or a failed
behavior check fails the five-check criterion. No failure is silently
replaced by a fallback model.

`tlabench summarize` preserves the `official_pass` accounting rule. The paper
analysis derives an equivalence pass from the five public check verdicts. A
generation limit can therefore leave a submission that earns an equivalence
pass. The paper does not use the retained accounting flag.

Use `tlabench summarize --kind agents RESULTS` to audit generation eligibility.
Store run records under `results/`. Every batch result records the dataset
metadata hash and the exact property filter from its plan. A repeated-run
aggregate uses only complete seed groups. An evaluator infrastructure error
stays in the planned matrix but leaves the official denominator. An agent
score cannot change the selected task set.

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

The evaluation system does not attest host capacity and does not make an official score
depend on it. Host CPU and memory depend on the local toolchain, so they are an
operator concern, not a benchmark property. The declared container profile
above remains the reference environment for comparable TLC stage timings.
Report the host profile with a result set when timings matter.

The 90-minute limit applies to agent generation, not to the trusted
post-generation scorer. The scorer runs its TLC stages sequentially, each with
its task-declared timeout. `total_evaluator_timeout_seconds` derives the outer Docker
deadline from the execution-check bound, the two source comparisons, and one
more run of each module alone, plus a bounded startup and cleanup margin; the
deadline therefore cannot preempt a
healthy inner stage. If that aggregate backstop is reached, the wrapper
force-removes the named Docker container. Killing only the Docker CLI is insufficient because the
daemon-owned evaluator would otherwise continue with private mounts attached.
The requested TLC worker count is an explicit inner scorer argument and is
forwarded through the Docker boundary. The container CPU quota and TLC worker
count are separate controls and both are recorded by the scoring invocation.

The Python validator rejects symbolic links, path traversal, undeclared files,
oversize packages, incorrect entry modules, and evaluator/submission filename
collisions. A submission may include a byte-identical copy of a
task-supplied public module so that local module resolution works; altered
copies and all private-file collisions are rejected. These checks are defense
in depth and do not replace the container boundary.
The validator also rejects standard-module shadow files and reserved runtime
artifact paths. It requires exactly one declared `.cfg` file.

The private service must redact the pinned source module names, the behavior
contract, the counterexample states of the two source comparisons, the
evaluator-generated module names, and filesystem paths. `redact_result` in
`evaluator/sandbox.py` enforces this. It drops every per-check diagnostic and
copies only the digests, the metrics, the infrastructure-error check names, and,
for each check, the check name, the verdict, the count, and the fixed summary
sentence. The redaction is an allowlist, so a new field stays out of public
output until a curator adds it. Persist exact container digest, evaluator
version, agent/model version, seeds, token/tool usage, and resource limits for
reproducibility.

## 3. Current evaluator image

The current evaluator image is:

```text
tla-agent-bench@sha256:0ca6fc015dd57862d97133e83e832ff23fdfd276d51e5a38f57e47a671c5ed58
```

Its Docker image ID and local repository digest are the same SHA-256 value.
The image is tagged `tla-agent-bench:local`. It was built on 2026-08-03 from
source commit `13c33d20484539d9a8fcce9a4d4e8d6c5c1647fd`. The image records this
commit in the `org.opencontainers.image.revision` label. The build context was
created with `git archive`, so uncommitted workspace files were excluded.

This image contains the current five-gate evaluator. The final campaign
record identifies a saved candidate that passes all five checks. The public
plan records that scoring smoke after finalization.

### Toolchain contents

- Python 3.12.11 slim Bookworm base, digest-pinned in `docker/Dockerfile`;
- Eclipse Temurin Java 21 JRE, digest-pinned in `docker/Dockerfile`;
- Eclipse Temurin Java 21 JDK build stage, digest-pinned in
  `docker/Dockerfile`;
- TLA+ Tools 1.7.4 with SHA-256
  `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`;
- `tla-agent-bench` evaluator installed from the committed `pyproject.toml`
  and `src/` tree;
- Python runtime and build dependencies from the committed `uv.lock`, with
  the selected wheel hashes checked before installation.

The build script requires network access to fetch the hash-checked Python
wheels. Docker also fetches the digest-pinned base images and the pinned TLA+
Tools JAR. Python package installation reads only the named wheelhouse context.
Scoring uses `docker run --network none`, a read-only root filesystem, dropped
capabilities, a PID limit, and explicit CPU and memory limits.

### Reproduction and inspection

```sh
git checkout 13c33d20484539d9a8fcce9a4d4e8d6c5c1647fd
git archive HEAD | tar -x -C /path/to/empty/build-context
docker build \
  --label org.opencontainers.image.revision=13c33d20484539d9a8fcce9a4d4e8d6c5c1647fd \
  -f /path/to/empty/build-context/docker/Dockerfile \
  -t tla-agent-bench:local /path/to/empty/build-context
docker image inspect tla-agent-bench:local --format '{{.Id}}'
```

The expected inspection result is:

```text
sha256:0ca6fc015dd57862d97133e83e832ff23fdfd276d51e5a38f57e47a671c5ed58
```

Build each new evaluator image with the repository build script. Commit the
source first. The script archives that commit, derives the Linux ARM64
wheelhouse from its lock file, and supplies the wheelhouse as a named build
context. It records the full commit in the image label.

```sh
./scripts/build-evaluator-image HEAD tla-agent-bench:local
```

The script checks each downloaded wheel against `uv.lock`. The Dockerfile
checks the selected wheel hashes again during installation. The Dockerfile
also checks the TLA+ Tools JAR against its fixed SHA-256 value. The image build
does not read an uncommitted source file or resolve a Python dependency.

The scoring stage resolves a mutable image tag to this image ID before it
validates a submission. It records the immutable reference on the run. The
public artifact audit rejects an image that the experiment plan does not bind
to a source commit. A prompt-only rerun can reuse unchanged runs. The plan
keeps the prior image and source binding as a compatible evaluator image. It
keeps the new image as the primary evaluator image. Task-specific records also
retain their evaluator version and task and submission digests.
A curator adds a compatible binding only after the evaluator review finds no
change to the scoring contract. The release command does not infer this
compatibility from an image tag or an evaluator version.

This is currently a local content-addressed image, not a remotely published
registry image. Before public release, push an immutable registry manifest
for the same image, verify its pull digest from a clean host, and update this
document without replacing the historical local pin.

## 4. Run stages and concurrency

### 4.1 Two stages

The evaluation system does two kinds of work with opposite costs.

Generation waits on a remote model service. It uses almost no local CPU.
Evaluation runs TLC in a container that claims the whole declared CPU profile.
One concurrency limit cannot serve both. A limit that is safe for evaluation
wastes most of the generation wait. A limit that suits generation
oversubscribes the host during evaluation, and every TLC stage timeout is wall
clock, so a starved container fails a correct candidate.

The evaluation system therefore keeps the stages separate:

```sh
tlacurator run-batch --agent claude --jobs 8
tlacurator evaluate results/task-agents
```

`evaluate` applies the evaluators and then reports what the result directory
says. It needs no second command to produce the answer.

`tlacurator run-batch` applies no evaluator. It generates candidates and saves
them. `evaluate` scores them afterwards, so an operator can re-score a fixed
result directory without paying for generation again.

The pair above is the diagnostic mode. The scored mode keeps the same split
under one command:

```sh
tlabench run results/scored --agent claude --from score
```

`tlabench run RESULTS --agent AGENT` runs a scored evaluation as
four resumable stages: `plan`, `generate`, `score`, `report`. Use `--from` and
`--through` to run any contiguous range. Every stage is idempotent and reads
its input from the result root, so `--from score` applies the evaluator to
archived submissions and `--from report` re-derives every rate from records
alone. A run record that names a different run is an error and not a cache
hit. The plan records the effective reasoning effort. Generation and scoring
reject a record that omits that effort or records a different effort.
Generation and scoring stay separate, which is what makes a re-score possible
after an evaluator change; add `--rescore` to force it.

The two modes make different claims. `evaluate` applies diagnostic evaluators,
so every record it writes pins `official_pass` to `None`. The `score` stage
applies the official evaluator, so its record can claim `official_pass`.

### 4.1.1 The reported campaign

The reported pass@3 campaign uses frozen plans with the same 115 tasks and
three attempt identities. Its migration removed three known unsuitable tasks
from the old 118-task plan. One result root holds one agent:

```sh
tlabench run results/k3-opus \
  --agent claude --model claude-opus-5 --effort high \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600
tlabench run results/k3-sonnet \
  --agent claude --model claude-sonnet-5 --effort high \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600
tlabench run results/k3-sol \
  --agent codex --model gpt-5.6-sol --effort max \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600
tlabench run results/k3-terra \
  --agent codex --model gpt-5.6-terra --effort max \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600
```

Run the OpenCode and GLM-5.3 experiment in a separate result root. Freeze the
current default 116-task set before generation:

```sh
tlabench run results/k3-glm53 \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600 \
  --through plan

tlabench run results/k3-glm53 \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600 \
  --preserve-existing-plan --from generate --through generate
```

After generation finishes, score the saved candidates:

```sh
tlabench run results/k3-glm53 \
  --agent opencode --model zai-coding-plan/glm-5.3 --effort high \
  --seed 1 --seed 2 --seed 3 --behavior-timeout-seconds 600 \
  --preserve-existing-plan --from score
```

Each frozen plan in the reported campaign contains 345 runs.
A new default plan with three seeds contains 348 runs.
The generation limits are 5,400 seconds, 300 agent tool calls, and a
20,000,000-token safety ceiling. The retained `official_pass` field also
applies the earlier 250,000-token accounting rule. The paper uses the
five-check outcome instead of that field.

Use `--behavior-timeout-seconds 600` to match the scored profile. A comparison
that reaches its declared limit gives `resource_limit`. An evaluator process
or container failure gives `infrastructure_error`.

Do not score while generation runs. Generation holds the processors, every
check timeout is a wall-clock value, and a starved container reports an
infrastructure error for a candidate that nothing is wrong with. The effect is
plain in the timing: `abstract-thread-barrier` scores in about two seconds on
an idle host and took three to five minutes beside eight generating agents. Run
`--through generate` for the whole campaign first, and score afterwards.

A score that a contended host produced is not a measurement. Re-score it with
`--rescore` rather than keeping it.

Add `--preserve-existing-plan` when you run one of the four commands again.
The option validates the saved plan against the current task packages. It does
not replace the frozen task set. The command reuses each run that already has a
terminal record. It does not generate or score that identity again.

Add `--through generate` to stop before scoring. Generation reads no behavior
contract, so it can finish while an evaluator repair is still in progress.
`--from score` then applies the evaluator to the archived submissions without
paying for generation again.

Reconcile provider failures and evaluator failures with the same comparison
budget as the campaign:

```sh
tlabench resume \
  results/k3-opus=claude,claude-opus-5,high \
  results/k3-sonnet=claude,claude-sonnet-5,high \
  results/k3-sol=codex,gpt-5.6-sol,max \
  results/k3-terra=codex,gpt-5.6-terra,max \
  --seed 1 --seed 2 --seed 3 \
  --generation-retry-limit 3 \
  --scoring-retry-limit 3 \
  --preserve-existing-plans \
  --behavior-timeout-seconds 600
```

The `--preserve-existing-plans` option validates each saved plan against the
current task packages. It does not replace the frozen task set. The
reconciliation command keeps a declared limit outcome. It moves a
provider or CLI failure to its quarantine directory and runs that identity
again. It also retries an evaluator infrastructure error. It must use the
campaign comparison budget. A smaller budget changes the measurement.

The generation retry limit applies to each run identity during one command.
The default value is three. The command preserves the last failed attempt in
the quarantine and stops with an error when an identity reaches the limit.
Inspect and correct a deterministic provider, CLI, or harness failure before
you start a new reconciliation command. This limit prevents an unattended
command from making an unlimited number of paid generation requests.

The scoring retry limit also applies to each run identity during one command.
The default value is three. The command keeps the last evaluator record and
stops with an error when an identity reaches the limit. Inspect and correct a
deterministic evaluator, container, or host failure before you start a new
reconciliation command. This limit prevents an unattended command from
repeating the same scoring failure without a limit.

The command resolves the requested evaluator image to one immutable image ID
before scoring starts. It treats a record from a different evaluator image as
unsettled. It scores that submission again with the requested image. Thus, the
final matrix cannot silently reuse a score from an earlier evaluator build.

Add `--through generate` to settle only the generation matrix. Take the
generation snapshot after that command exits. Then run the command again
without this option to settle the evaluator records.

Finalize the four roots together:

```sh
tlabench release --through generation results/k3-opus results/k3-sonnet \
  results/k3-sol results/k3-terra
tlabench release results/k3-opus results/k3-sonnet \
  results/k3-sol results/k3-terra
```

`tlabench release` reads the task set, the run count, and the attempt count
from the four plans. It refuses a campaign whose roots do not share one task
set and one seed set, so a partial rerun cannot reach the reported numbers.
For a prompt-only rerun, first make each result root complete. Copy only the
unchanged task runs from the prior campaign. Keep the new runs for each changed
task. The release command then records both immutable evaluator bindings. Do
not change an evaluator image value in a raw run record.

### 4.2 Concurrency

`--jobs` sets how many units run at once. Omit it and the thread pool picks
its own default.

A build probe runs one TLC worker on this host, so many probes fit on one
machine. The behavior evaluator process holds a host lock and runs one at a time
whatever `--jobs` says, because concurrent behavior evaluations contend for
local TLC liveness and RMI resources.

Give the Docker daemon capacity for the declared profile before you raise
`--jobs` on generation. Each requested TLA+ tool call starts a container with
that profile, the benchmark does not check a run on host capacity, and a
container that misses its wall-clock stage timeout fails a correct candidate.

### 4.3 The evaluation record

A run record states what the agent did. The evaluation system writes it once and never
rewrites it, so it cannot also hold a verdict that a later pass recomputes.
Each evaluator writes its own record instead:

```
<run directory>/run.json
<run directory>/eval/build-probe.json
<run directory>/eval/behavior.json
```

Each evaluator record names the digest of the candidate that it scored. Three
properties follow.

A batch evaluation is resumable. An evaluator that already completed does not run again,
so a stopped batch evaluation continues at file granularity. The evaluation system writes each
record to a temporary name and then renames it, so a reader never sees a
partial file. An `evaluator_error` record is not terminal: it states that the
evaluation system failed, not that the candidate failed, so the next batch evaluation runs that
evaluator again.

A batch evaluation is repeatable. An evaluator can run long after generation, because it
reads only the saved candidate. `--refresh` re-runs one that already
completed.

A stale record is an error. If the candidate on disk no longer matches the
digest in the record, the batch evaluation fails that run and names it. The report reader
checks the same digest, because the batch evaluation cannot see a candidate that changes
after it ran. A stale record therefore reaches no score. Reporting the old
verdict for a new candidate would be a silent wrong result.

Export a completed scored matrix as one public record:

```sh
tlabench export paper/records/clean-evaluation-runs.json \
  results/scored-model-a results/scored-model-b
```

The export sorts records by agent, model, task, and seed. It removes raw
workspaces, event logs, private diagnostics, local paths, and detailed error
text. It refuses a generation-only record, so an incomplete score stage cannot
be published as a completed evaluation.

Create a public checkpoint while generation or scoring is in progress:

```sh
uv run tlabench release --through generation results/<campaign>/*
```

This command writes the current generation records, public-safe declared
submission files, and count-only process evidence to `paper/records/`. The generation checkpoint
keeps the terminal status, resource counts, budget status, submission status,
agent version, limits, task features, and run times. It removes raw paths,
prompts, event logs, stderr, tool output, submission text, and evaluator
records. A later checkpoint replaces these deterministic files. The separate
retry artifact preserves an attempt that the reconciliation stage replaces.
The checkpoint records generation eligibility before scoring. A later
evaluator infrastructure error does not change that field.

Preserve public-safe declared agent submission files in a separate public record:

```sh
uv run tlabench release \
  results/scored-model-a results/scored-model-b \
  --output paper/records/clean-agent-submissions.json
```

This record stores public-safe UTF-8 files as text and public-safe binary files
as base64. It omits an arbitrary auxiliary file or private-looking text. It
stores a SHA-256 for each omitted declared file. The private raw repository
stores all bytes. The public record does not store prompts, event logs, tool
requests, evaluator records, or workspace paths. It rejects symbolic links and
unsafe paths. It keeps the full scorer digest and adds a digest for the public
files. The public artifact audit verifies the digests and every run identity.

The process evidence stores one count-only row for each run. It retains the
public identity, outcome, failure signature, submission status, and declared
event counts. It does not retain trace text. The audit matches all row
identities and outcomes to the public run record. It also recomputes each
process aggregate from these rows. Each row states whether the event trace is
complete. A malformed event makes the counts for that row lower bounds. The
audit keeps the official run outcome and reports the trace coverage. An
evaluator infrastructure error gives the row an `ineligible` outcome.
This outcome is settled, but it does not enter official outcome statistics.

The agent-behavior insight artifact joins the public scored rows and the
count-only process rows by identity. It reports cumulative check attrition, the
two behavior gates over the runs that pass gates 1 to 3, behavior-disagreement
direction, resource summaries by outcome, complete three-attempt consistency,
and process-feature contrasts. Read the gate block rather than the attrition
ladder when you compare the strength of the two behavior directions. These contrasts are
post-hoc descriptions. They do not identify a cause. The final audit recomputes
the complete artifact from its two public inputs. The process-feature contrasts
exclude a row whose event trace is incomplete. Outcome, check, resource, and
consistency results use only eligible scored rows. The artifact also records
the planned count and the excluded count.

Preserve a privacy-safe record for each replaced generation attempt:

```sh
uv run tlabench release \
  --quarantine .context/quarantine-clean-evaluation \
  --output paper/records/clean-generation-retries.json \
  results/scored-model-a results/scored-model-b
```

This record stores the public identity, resource counts, failure category,
and digests of the quarantined attempt. It does not store prompts, event
text, stderr, workspaces, or paths. The export requires an eligible final
replacement with the same identity.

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

Edit `docs/assets/evaluation-flow.tex`. It is a TikZ picture and it is the only
source of the figure. The same file supplies panel (b) of Figure 1 of the
paper. It inputs `docs/assets/figure-style.tex`, which holds the shared colors
and node styles, so `pdflatex` must run inside `docs/assets`. Then run:

```sh
cd docs/assets
pdflatex evaluation-flow.tex
pdftocairo -svg evaluation-flow.pdf evaluation-flow.svg
pdftocairo -png -r 150 -singlefile evaluation-flow.pdf evaluation-flow
rm -f evaluation-flow.aux evaluation-flow.log
```

`make -C paper figures` runs the same build.

Correct the text that describes the figure. Commit the `.tex` file, the PDF,
the SVG, and the PNG together.
