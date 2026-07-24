# Scoring contract

The headline score is the percentage of tasks passing all mandatory gates.
Absence of a configured mandatory gate fails the task. Hidden evaluator
properties are authoritative; candidate-authored `Safety` and `Liveness`
operators are diagnostic inputs, never a bypass.

The oracle is the authoritative scoring procedure. It uses TLC to check
bidirectional refinement between the candidate and the golden spec. The
golden spec is an input to the oracle. It is not itself an oracle.

## Gates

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
[PlusCal observable-interface policy](PLUSCAL-INTERFACE-POLICY.md).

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

## Repeated runs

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

## Run protocol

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
