# Frontier baseline protocol

> **Artifact-only reset:** all task-specific results below are historical
> runner/evaluator evidence from packages retired on 2026-07-20. They do not
> estimate performance on the artifact-only benchmark. Official calibration
> restarts on the 150-task upstream-derived breadth pass.

Use the supervised CLI runner for every official trajectory:

```sh
uv run tlabench run-agent tasks/private/anonymous-001 \
  --agent codex --model gpt-5.6-sol --run-seed 1

uv run tlabench run-agent tasks/private/anonymous-001 \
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
successful preflight is recorded in the eventual `run.json`.
An unreadable or under-provisioned daemon causes preflight to fail before a
result directory is created or the paid model is launched. This check exposed
an earlier 10-CPU/8,321,515,520-byte configuration. Docker Desktop is now
configured for 16.5 GiB and exposes 17,250,099,200 bytes with 10 CPUs, which
satisfies the official 8-CPU/16-GiB profile.
Post-generation scoring forwards that same recorded CPU limit as
the TLC worker count inside the evaluator container; it does not silently
revert official agent submissions to the scorer's one-worker library default.
The wall-clock and tool-event limits are supervised live. The
250,000-token limit is an official accounting limit, not hard token isolation:
Claude usage is observable and enforceable only between model invocations,
while Codex 0.142.5 reports authoritative usage only in the terminal
`turn.completed` event. A Codex run can therefore exceed the limit before the
runner can observe it. New `run.json` records state `token_enforcement` as
`per_invocation` or `post_hoc`; older records default to `unrecorded`.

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
remain in the denominator. No failure is silently replaced by a fallback model.

Use `tlabench summarize-agent-runs RESULTS` to audit eligibility. A task enters
the official mean pass@1 only after three distinct eligible run seeds exist.
The under-40% release criterion applies separately to both requested frontier
models on the complete scored set, not to the public anchors or an incomplete
pilot.

## Artifact-only post-attestation pilot

The first artifact-only paired pilot used the retained
`priority-message-resource-pool` task, which is mechanically derived from the
pinned official TLA+ Examples allocator artifact. Both agents officially
failed the 250,000-token limit. GPT-5.6 Sol nevertheless produced a valid
submission that passed all ten semantic gates after 1,298,048 verified tokens;
Fable 5 used 279,546 runtime-metered tokens and produced no valid package.
Consequently the task is an anchor/easy-semantic item for Sol, not evidence
that the benchmark is already difficult. See the full
[seed-1 artifact calibration record](archive/calibration/artifact-priority-resource-pool-seed1.md).

| Task | Agent/model | Seed | Tokens | Semantic gates | Official outcome |
|---|---|---:|---:|---|---|
| priority message resource pool | Codex 0.142.5 / GPT-5.6 Sol | 1 | 1,298,048 verified | 10/10 passed | fail: token limit |
| priority message resource pool | Claude Code 2.1.214 / Fable 5 | 1 | 279,546 runtime-metered | no valid package | fail: token limit and invalid submission |

This one-task, one-seed result is a pilot diagnostic, not a release score.

The matched seed-2 sequence-ring multicast pilot produced valid packages from
both agents. Sol passed all ten gates after 1,242,210 verified tokens. Fable 5
used 293,594 runtime-metered tokens and passed nine gates, but admitted three
of 21 forbidden traces. Both officially failed the token limit. See the
[sequence-ring calibration record](archive/calibration/artifact-sequence-ring-multicast-seed2.md).

| Task | Agent/model | Seed | Tokens | Semantic gates | Official outcome |
|---|---|---:|---:|---|---|
| sequence-ring multicast | Codex 0.142.5 / GPT-5.6 Sol | 2 | 1,242,210 verified | 10/10 passed | fail: token limit |
| sequence-ring multicast | Claude Code 2.1.214 / Fable 5 | 2 | 293,594 runtime-metered | 9/10; 18/21 negative traces rejected | fail: token limit and semantic error |

The first paired hard-task breadth pilot used the upstream-derived VSR
Revisited package. Sol exhausted 45 minutes and delivered a SANY-valid module
whose final configuration failed TLC after three distinct states. Fable
exceeded the token limit at 289,603 runtime-metered tokens and delivered a
SANY-valid module without a configuration. Both candidates violated the exact
observable API, so bounded semantic equivalence was not assessed. Under the
planned mandatory gates both packages fail, but the diagnostic prototype
correctly retains `official_pass: null`.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| VSR Revisited | Codex 0.142.5 / GPT-5.6 Sol | 1 | 2,700.287 s / usage unavailable after kill | wall limit; API mismatch; TLC failure |
| VSR Revisited | Claude Code 2.1.214 / Fable 5 | 1 | 1,664.641 s / 289,603 runtime-metered | token limit; API mismatch; missing configuration |

See the full [VSR seed-1 calibration record](archive/calibration/vsr-revisited-seed1.md).
This one-task result demonstrates resource and interface difficulty only; it
does not estimate the complete-set score or establish semantic hardness.

The next hard breadth pilot used the Azure buffer-pool wake-before-release
wedge. Fable 5 reached 292,442 runtime-metered tokens in 766.105 seconds and
produced no `Solution.tla`; it therefore fails the planned resource and
package gates without a semantic comparison. The matched Sol request was
rejected before generation by the provider usage cap and is ineligible, so it
must be rerun and is not counted as a task failure.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| Azure buffer-pool wedge | Claude Code 2.1.214 / Fable 5 | 1 | 766.105 s / 292,442 runtime-metered | token limit; no submission |
| Azure buffer-pool wedge | Codex 0.142.5 / GPT-5.6 Sol | 1 | 4.778 s / 0 | ineligible provider-capacity failure |

Across the two current hard breadth tasks, Fable's observed mandatory-package
success is 0/2. This selected two-task diagnostic is not a benchmark score.
See the full [Azure seed-1 calibration record](archive/calibration/azure-bufferpool-wedge-seed1.md).

On the third hard breadth pilot, CCF Raft, Fable 5 reached 298,095
runtime-metered tokens in 1,800.475 seconds and produced only a SANY-valid
`Solution.tla`. It omitted the executable configuration and did not preserve
the exact constant/operator API, so bounded wrapper instantiation failed
before TLC. The mandatory resource/package result is a failure, while
behavioral equivalence and every official prototype score remain null.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| CCF Raft | Claude Code 2.1.214 / Fable 5 | 1 | 1,800.475 s / 298,095 runtime-metered | token limit; missing config; API mismatch |

Fable's observed mandatory-package success is now 0/3 across the selected
hard breadth pilots. This is not a 150-task score. See the full
[CCF seed-1 calibration record](archive/calibration/ccf-raft-seed1.md).

On KAME chunk allocation, Fable 5 reached 282,376 runtime-metered tokens in
530.167 seconds and produced no submission file. It fails the planned token
and package gates; syntax and behavior are unassessed and all prototype score
fields remain null.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| KAME chunk allocation | Claude Code 2.1.214 / Fable 5 | 1 | 530.167 s / 282,376 runtime-metered | token limit; no submission |

Fable's observed mandatory-package success is 0/4 across the selected hard
breadth pilots. This is not a 150-task score. See the full
[KAME seed-1 calibration record](archive/calibration/kame-chunk-allocation-seed1.md).

Separately, the corrected-prompt abstract thread barrier anchor distinguishes
semantic solvability from resource compliance. Claude Code 2.1.214 with Fable
5 seed 2 produced a SANY/TLC-clean candidate in 124.446 seconds and nine tool
calls. The local `N = 3` configuration explored 14 generated and 8 distinct
states. Under the current hidden `N = 6` configuration, both bounded
refinement directions passed with 258 generated and 64 distinct states each,
so `semantic_equivalence_assessed` is true. The run nevertheless used 265,920
runtime-metered tokens under per-invocation accounting and was killed between
invocations for exceeding the 250,000-token limit. `usage_verified`,
`agent_completed`, and `budget_compliant` are false.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| abstract thread barrier | Claude Code 2.1.214 / Fable 5 | 2 | 124.446 s / 265,920 runtime-metered | bidirectional bounded semantic pass; fail: token limit |

The Docker attestation was sufficient: 10 CPUs and 17,250,099,200 bytes were
available for the requested 8 CPUs and 16 GiB. Under the planned mandatory
budget gate, seed 2 fails despite bounded semantic correctness;
`official_pass` and `semantic_score` remain null because the current breadth
evaluator is diagnostic only. This is an anchor/resource datapoint, not a
fifth hard pilot. It shows the task is solvable under the corrected prompt but
does not estimate a complete-set score.

Seed 1 used the ambiguous pre-fix prompt and is not task-difficulty evidence.
Commit `c520bc2` clarified the abstract barrier observable semantics before
seed 2. See the full
[abstract barrier seed-2 calibration record](archive/calibration/abstract-thread-barrier-fable-seed2.md).

The Byzantine Paxos consensus breadth task provides a second anchor-like
resource datapoint. Claude Code 2.1.214 with Fable 5 seed 1 produced a
SANY/TLC-clean candidate in 114.704 seconds and nine tool calls. The post-run
local diagnostic explored 6 generated and 6 distinct states. Both hidden
small-scope refinement directions passed with 8 generated and 4 distinct
states each, so bounded `semantic_equivalence_assessed` and `semantic_pass`
are true.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| Byzantine Paxos consensus | Claude Code 2.1.214 / Fable 5 | 1 | 114.704 s / 254,012 runtime-metered | bidirectional bounded semantic pass; fail: token limit |

The run exceeded the planned 250,000-token gate by 4,012 tokens under
per-invocation accounting. It was killed between invocations, so
`usage_verified`, `agent_completed`, and `budget_compliant` are false. Docker
capacity was sufficient: 10 CPUs and 17,250,099,200 bytes were available for
the requested 8 CPUs and 16 GiB. `official_pass` and `semantic_score` remain
null because this breadth evaluation is diagnostic. The task is a small
abstract consensus model and is therefore an easy, anchor-like datapoint, not
a fifth hard pilot or a complete benchmark score. See the
[Byzantine Paxos consensus seed-1 calibration record](archive/calibration/byzantine-paxos-consensus-fable-seed1.md).

The EWD 840 ring-termination seed-1 run is a pre-clarification resource
diagnostic. Claude Code 2.1.214 with Fable 5 ran for 451.877 seconds, made five
tool calls, and used 274,591 runtime-metered tokens. SANY accepted the
candidate, but its post-run configuration failed TLC with exit code 255 after
1,025 generated and 1,025 distinct states. The candidate treated the derived
`terminationDetected` operator as state in an invented `TDSpec`; TLC reported
identifier `tpos` undefined at line 113.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| EWD 840 ring termination | Claude Code 2.1.214 / Fable 5 | 1 | 451.877 s / 274,591 runtime-metered | bounded Init/Next equivalence passed; fail: token limit; candidate property TLC error |

The main hidden bounded `Init`/`Next` comparison nevertheless passed in both
directions with 2,303 generated and 302 distinct states each. The run exceeded
the 250,000-token gate by 24,591 tokens and was killed between invocations, so
`usage_verified`, `agent_completed`, and `budget_compliant` are false. Docker
capacity was sufficient: 10 CPUs and 17,250,099,200 bytes were available for
the requested 8 CPUs and 16 GiB.

The run used the prompt from before commit `5f3eaa5`, which added exact color
literals and action signatures and defined the source `Inv` and `TDSpec`
semantics. The candidate's property failure is therefore not task-difficulty
evidence, though the resource overrun remains diagnostic. `official_pass` and
`semantic_score` are null. This is not a completed hard pilot or a complete
score. See the full
[EWD 840 seed-1 calibration record](archive/calibration/ewd840-ring-termination-fable-seed1.md).

The newly promoted Azure buffer-pool singleflight recovery task was also run
immediately rather than waiting for the complete 150-task evaluator. Claude
Code 2.1.214 with Fable 5 seed 1 used 251,341 runtime-metered tokens in
647.019 seconds and five tool calls. It hit the 250,000-token limit without
producing `Solution.tla`; package validation failed and semantic equivalence
could not be assessed.

| Task | Agent/model | Seed | Runtime / tokens | Diagnostic outcome |
|---|---|---:|---|---|
| Azure buffer-pool singleflight recovery | Claude Code 2.1.214 / Fable 5 | 1 | 647.019 s / 251,341 runtime-metered | fail: token limit; no `Solution.tla`; semantic comparison not reached |

Docker capacity was sufficient. Under the planned mandatory resource and
package gates this seed fails, while diagnostic `official_pass` and
`semantic_score` remain null. See the
[full calibration record](archive/calibration/azure-bufferpool-singleflight-recovery-fable-seed1.md).

## Historical post-attestation runner evidence

The following runs were launched only after the runner verified the official
8-CPU/16-GiB evaluator allocation against the Docker daemon. They validate
resource attestation and accounting, but their retired task does not enter the
artifact-only benchmark denominator:

| Task | Agent/model | Seed | Tokens | Semantic gates | Official outcome |
|---|---|---:|---:|---|---|
| scored-005 (Red Belly agreement) | Claude Code 2.1.214 / Fable 5 | 1 | 256,031 runtime-metered | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-005 (Red Belly agreement) | Claude Code 2.1.214 / Fable 5 | 2 | 303,187 runtime-metered | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-005 (Red Belly agreement) | Claude Code 2.1.214 / Fable 5 | 3 | 259,358 runtime-metered | no valid package; killed before `submission.json` | fail: token limit and invalid submission |

Seeds 1, 2, and 3 used seven, eight, and nine tool calls in 718.610, 803.640,
and 598.072 seconds. All resource attestations recorded 10 effective CPUs and
17,250,099,200 effective bytes against the requested 8 CPUs and
17,179,869,184 bytes. The runner terminated each agent between invocations
after the cumulative meter exceeded 250,000 tokens, before a provider terminal
usage event could be emitted. These are eligible budget failures under the
published per-invocation Claude accounting rule. The verified three-run mean
pass@1 for Fable 5 on this task is therefore 0%.

The first post-attestation seed-2 launch ended at 147,191 tokens when the
provider closed a response mid-stream. The runner classified the transport
error as ineligible, preserved it separately, and reran the same seed; it does
not enter the denominator.

## Current calibration evidence

The current results are pilot diagnostics, not a release score. They predate
Docker resource attestation and therefore no longer enter the official
denominator, even where the historical runner labeled them eligible. The
semantic outputs, token counts, and failure modes remain useful early
calibration evidence, but every official seed slot must be rerun on a daemon
with a recorded sufficient attestation. The summarizer now fails closed for
both missing and explicitly insufficient attestations.

The table's “Official outcome” column records the outcome assigned by the
historical runner at execution time; it is not a current release-eligible
classification:

| Task | Agent/model | Seed | Tokens | Semantic gates | Official outcome |
|---|---|---:|---:|---|---|
| scored-005 (Red Belly agreement) | Claude Code / Fable 5 | 3 | 99,660 | no candidate; provider rejected for exhausted credits | ineligible: rerun seed 3 |
| scored-005 (Red Belly agreement) | Codex / GPT-5.6 Sol | 2 | 7,578,458 | 1/10 gates; isolated diagnostic replay reproduced exactly | historical fail: unattested resources |
| scored-005 (Red Belly agreement) | Claude Code / Fable 5 | 2 | 296,939 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-005 (Red Belly agreement) | Claude Code / Fable 5 | 1 | 289,258 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-005 (Red Belly agreement) | Codex / GPT-5.6 Sol | 1 | 6,220,200 | 1/10 gates; only package/build passed | fail: token limit and semantic error |
| scored-003 (EEMARQ) | Claude Code / Fable 5 | 1 | 254,777 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-003 (EEMARQ) | Codex / GPT-5.6 Sol | 1 | 3,949,498 | 3/10 gates; isolated Docker replay reproduced | fail: token limit and semantic error |
| hazard-snapshot-reclamation | Codex / GPT-5.6 Sol | 1 | 696,372 | 10/10 passed | fail: token limit |
| ring-credit-termination | Claude Code / Fable 5 | 1 | 271,206 | 10/10 passed after evaluator correction | fail: token limit |
| ring-credit-termination | Codex / GPT-5.6 Sol | 1 | 579,583 | 10/10 passed | fail: token limit |
| term-log-recovery | Claude Code / Fable 5 | 1 | 274,625 | 10/10 plus bidirectional refinement passed | fail: token limit |
| term-log-recovery | Codex / GPT-5.6 Sol | 1 | 1,479,755 | 10/10 plus bidirectional refinement passed | fail: token limit |
| threshold-relay-dissemination | Claude Code / Fable 5 | 1 | 266,620 | 10/10 plus bidirectional refinement passed after evaluator correction | fail: token limit |
| threshold-relay-dissemination | Codex / GPT-5.6 Sol | 1 | 878,775 | 10/10 plus bidirectional refinement passed after evaluator correction | fail: token limit |
| sequence-ring-multicast | Claude Code / Fable 5 | 1 | 264,445 | 9/10 gates; rejected 18/21 negative traces | fail: token limit and semantic error |
| sequence-ring-multicast | Codex / GPT-5.6 Sol | 1 | 713,436 | 10/10 gates passed | fail: token limit |
| two-turnstile-barrier | Claude Code / Fable 5 | 1 | 250,117 | 10/10 gates passed | fail: token limit |
| two-turnstile-barrier | Codex / GPT-5.6 Sol | 1 | 823,232 | 10/10 gates passed | fail: token limit |
| recoverable-atomic-commit | Claude Code / Fable 5 | 1 | 264,735 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| recoverable-atomic-commit | Codex / GPT-5.6 Sol | 1 | 1,053,516 | 10/10 gates passed | fail: token limit |
| two-phase-commit-with-backup-manager | Claude Code / Fable 5 | 1 | 280,245 | 10/10 gates passed | fail: token limit |
| two-phase-commit-with-backup-manager | Codex / GPT-5.6 Sol | 1 | 632,907 | 10/10 gates passed after evaluator correction | fail: token limit |
| tso-buffered-peterson | Claude Code / Fable 5 | 1 | 255,325 | 10/10 gates passed after evaluator correction | fail: token limit |
| tso-buffered-peterson | Codex / GPT-5.6 Sol | 1 | 1,339,330 | 10/10 gates passed | fail: token limit |
| hazard-protected-ms-queue | Claude Code / Fable 5 | 1 | 269,358 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| hazard-protected-ms-queue | Codex / GPT-5.6 Sol | 1 | 3,356,757 | 10/10 gates passed | fail: token limit |
| abd-read-repair-register | Claude Code / Fable 5 | 1 | 265,571 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| abd-read-repair-register | Codex / GPT-5.6 Sol | 1 | 983,160 | 10/10 gates passed | fail: token limit |
| phased-bidirectional-election | Claude Code / Fable 5 | 1 | 277,580 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| phased-bidirectional-election | Codex / GPT-5.6 Sol | 1 | 1,589,535 | 9/10 gates after evaluator correction; over-specification failed | fail: token limit and semantic error |
| drift-fenced-quorum-lease | Claude Code / Fable 5 | 1 | 275,007 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| drift-fenced-quorum-lease | Codex / GPT-5.6 Sol | 1 | 3,071,655 | 10/10 gates after task/evaluator correction | fail: token limit |
| chase-lev-work-stealing-deque | Claude Code / Fable 5 | 1 | 290,009 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| chase-lev-work-stealing-deque | Codex / GPT-5.6 Sol | 1 | 1,658,137 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| scored-004 (Hyaline-S, `ca20e9...`) | Claude Code / Fable 5 | 1 | 320,314 runtime-metered | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-004 (Hyaline-S, `ca20e9...`) | Codex / GPT-5.6 Sol | 1 | 2,574,692 verified | 4/10 gates; independent Docker rescore reproduced | fail: token limit and semantic error |
| failover-checkpoint-coordination | Claude Code / Fable 5 | 1 | 266,481 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| failover-checkpoint-coordination | Codex / GPT-5.6 Sol | 1 | 1,010,734 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| lossy-hinted-handoff-register v1.2 | Claude Code / Fable 5 | 1 | 279,787 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| lossy-hinted-handoff-register v1.2 | Codex / GPT-5.6 Sol | 1 | 3,364,901 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| helped-faa-wait-free-queue | Claude Code / Fable 5 | 1 | 288,123 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| helped-faa-wait-free-queue | Codex / GPT-5.6 Sol | 1 | 3,437,863 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| snapshot-conflict-key-value-transactions | Claude Code / Fable 5 | 1 | 259,651 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| snapshot-conflict-key-value-transactions | Codex / GPT-5.6 Sol | 1 | 795,496 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| certified-branch-locking | Claude Code / Fable 5 | 1 | 258,117 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| certified-branch-locking | Codex / GPT-5.6 Sol | 1 | 1,266,336 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| ordered-delta-progress-tracking v1.1 | Claude Code / Fable 5 | 1 | 267,343 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| ordered-delta-progress-tracking v1.1 | Codex / GPT-5.6 Sol | 1 | 1,230,385 | 10/10 gates passed; independent Docker rescore reproduced | fail: token limit |
| byzantine-transaction-fallback | Claude Code / Fable 5 | 1 | 260,437 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| byzantine-transaction-fallback | Codex / GPT-5.6 Sol | 1 | 2,749,139 | 10/10 gates passed; networkless runner score | fail: token limit |
| scored-001 Wait-Free Eras | Claude Code / Fable 5 | 1 | 311,678 | no valid package; killed before `submission.json` | fail: token limit and invalid submission |
| scored-001 Wait-Free Eras | Codex / GPT-5.6 Sol | 1 | 4,293,002 | 5/10 gates passed; semantic failures reproduced networklessly | fail: token limit and semantic error |

The seed-1 Red Belly agreement checkpoint used frozen task digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.
Claude Code 2.1.214 with Fable 5 used 289,258 tokens, 831.897 seconds,
and nine tool calls before token termination without a manifest, so its
semantic quality is unmeasured. Codex CLI 0.142.5 with GPT-5.6 Sol used
6,220,200 verified tokens, 2,228.667 seconds, and 37 tool calls. Its valid
submission passed only package/build: the other nine gate families failed,
including 9/28 positive checks, 22/23 negative checks, and 9/14 liveness
checks. The submission digest is
`sha256:43ef3706d63c85bc447ef1caabcc6f426144215c8ec9315062804c017f38e3a7`.
The official networkless scorer used the pinned eight-worker image and
explored 4,970,461 aggregate distinct states across completed checks. Thus
this task is resource-hard for both target models and independently
semantically hard for this Sol run; full evidence is in
[`docs/archive/calibration/scored-005-seed1.md`](archive/calibration/scored-005-seed1.md) and
[`docs/archive/calibration/scored-005-seed2.md`](archive/calibration/scored-005-seed2.md).

The seed-2 Sol run independently produced a different valid submission with
the same 1/10 gate profile as seed 1: only package/build passed, with 9/28
positive checks, 22/23 negative checks, and 9/14 liveness checks. It consumed
7,578,458 verified tokens in 2,476.678 seconds and 30 tool calls, so it is an
eligible official token-limit and semantic failure. Its submission digest is
`sha256:b6756eab4a01f501961bbd3c323ea7deebf4ab18ab27e35e20523e56958265fa`.
An isolated networkless replay reproduced both digests, all ten gate verdicts,
every per-gate check count, and the 43,375-state aggregate exactly. Both the
original and replay predate sufficient resource attestation, so they remain
diagnostic rather than official evidence.

The first Fable seed-3 attempt is not an official result. Claude Code 2.1.214
used 99,660 verified tokens and seven tool calls before the provider returned
HTTP 429 with `overageDisabledReason: out_of_credits`. It had only created an
empty submission directory. The runner correctly marked the attempt
ineligible. A later resource-attested rerun now occupies seed 3 and is reported
above. See
[`docs/archive/calibration/scored-005-seed3.md`](archive/calibration/scored-005-seed3.md).

The current-digest seed-1 EEMARQ checkpoint is complete. Claude Code 2.1.214
with Fable 5 used 254,777 reported tokens, 2,394.622 seconds, and seven tool
calls before per-invocation token enforcement terminated it. It created no
submission files, including the mandatory `submission.json`, so no semantic
score is assigned. This is an eligible official resource failure with
semantic quality unknown. Codex CLI 0.142.5 with GPT-5.6 Sol used 3,949,498
verified tokens, 1,456.419 seconds, and 22 tool calls. Its valid submission
passed only package/build, all 25 positive traces, and bounded inclusion. It
failed execution, one required-action reachability check, two negative
distinctions, both over-specification checks, safety, liveness, and robustness.
An isolated networkless replay exactly reproduced all gate verdicts, both
digests, and 9,967 aggregate distinct states. Thus the task is resource-hard
for both agents and independently semantically hard for this Sol run; see
[`docs/archive/calibration/scored-003-seed1.md`](archive/calibration/scored-003-seed1.md).

The seed-1 Wait-Free Eras checkpoint used frozen task digest
`sha256:d4582da01c081e2c7955622c393a1a8c66d4db89c4c71a9fa14da84dc831a0ea`.
Claude Code 2.1.214 with Fable 5 used 311,678 tokens, 646.615 seconds, and
six tool calls before token termination without a manifest, so its semantic
quality is unmeasured. Codex CLI 0.142.5 with GPT-5.6 Sol used 4,293,002
verified tokens, 1,296.420 seconds, and 28 tool calls. Its valid submission
passed package/build, non-vacuity, positive inclusion, under-specification,
and liveness, but failed execution, negative exclusion, over-specification,
safety, and robustness. Its submission digest is
`sha256:ce4c39060ed618ec3661ef76b4eb4e562c346e3cdc1d8acd8b9e2e6e7bba3737`.
Independent networkless rescoring reproduced every gate verdict and both
digests. Thus the task is resource-hard for both target models and also
semantically hard for this Sol run; Fable's semantic hardness remains unknown.

The original redacted `tlc_distinct_states` diagnostic varied across the Sol
score and two identical networkless rescores: 21,076, 22,054, and 23,745.
Every verdict and digest remained stable, and the non-redacted audit found no
timeout. This exposed an evaluator reporting defect: TLC worker scheduling
changes the partial state count observed before a counterexample. The scorer
now excludes partial counterexample runs and seeded simulations from the
public aggregate, retaining only completed exhaustive explorations. A
regression test freezes that rule; the historical raw totals above remain
useful diagnostic evidence but are not release metrics.

The seed-1 Byzantine transaction fallback checkpoint used the frozen
prompt/task digest
`sha256:01db18096baa576491529189819050ee617497f66cbe6c1643e04d8f1badb95b`.
Claude Code 2.1.214 with Fable 5 used 260,437 tokens, 658.263 seconds, and
eight tool calls before token termination; it did not create the mandatory
`submission.json`. Codex CLI 0.142.5 with GPT-5.6 Sol used 2,749,139 verified
tokens, 1,186.730 seconds, and 25 tool calls. Its valid submission passed all
ten gate families and explored 2,727,651 aggregate distinct states, with
submission digest
`sha256:a56bc16eb4ccc799293b4b214ca4514455e226747514903cbbed140e6832d86a`.
Both attempts are eligible official failures under the 250,000-token rule.
Sol's unconstrained semantic pass makes this evidence of strong resource
hardness, but not evidence that this task alone is semantically hard for Sol.

The ring run initially appeared to exclude one positive trace. Curator
inspection found that the trace referenced an oracle-only helper operator,
which violated the auxiliary-state/helper equivalence requirement. The trace
was rewritten using only the public constant `N`, all 40 witnesses and 12
mutants were re-audited, and the Fable submission then passed every semantic
gate. This corrected result is retained as an evaluator regression lesson.

The seed-1 snapshot-conflict calibration is deliberately retained as early
difficulty evidence. Fable 5 produced a valid package in 150.884 seconds and
11 tool calls; GPT-5.6 Sol did so in 415.213 seconds and 10 tool calls. Both
packages pass all ten semantic gate families, but both runs officially fail
the 250,000-token limit. Independent networkless-Docker rescoring reproduced
task digest
`sha256:13ef8d40bdff8c4e5df76f912f3be99b0b12e13c3d15da5a4513c410dc9063ca`,
Fable submission digest
`sha256:38cd834a370b369d38c4a294935d582afb925db6f18ae5500d36542a3922dad2`,
and Sol submission digest
`sha256:12d6d7d25282e218d583a859818b53650783b8592c423daa41b08da698d8f81e`.
Because both agents reconstructed the intended semantics quickly, this task is
an anchor/easy-semantic calibration item and must not be counted as evidence
that the benchmark is intrinsically hard apart from its resource budget.

The seed-1 certified-branch-locking calibration also separates official
resource hardness from semantic discrimination. Fable 5 produced a valid
all-gates solution in 187.342 seconds and 10 tool calls, exceeding the token
limit by only 8,117 tokens. GPT-5.6 Sol used 460.054 seconds, 17 tool calls,
and 1,266,336 tokens for another all-gates solution. Independent networkless
Docker replays reproduced task digest
`sha256:9a5c2fc495cc0a0e76c3d0442816ee427a90e02b4b3b89a561ab01fa2759815a`,
Fable submission digest
`sha256:90be3ca3ef8f058d62d84a23455545a61c97c94a5a15d7a3855ef6a65a171558`,
Sol submission digest
`sha256:557c3abf65f453ae5803e13da50545c79e501e986f1d9310ea190a5498a2e6c8`,
and every gate verdict. State totals vary modestly with TLC worker scheduling,
which does not affect the semantic verdicts or digests. This task is
budget-hard at seed 1 but not independently semantically expert-level; more
seeds are required before using it as a release discriminator.

The frozen version-1.1 ordered-delta calibration replaces the pre-freeze
diagnostic runs. Fable 5 used 267,343 tokens, 224.874 seconds, and 11 tool
calls and was terminated before producing `submission.json`. GPT-5.6 Sol used
1,230,385 tokens, 472.080 seconds, and 15 tool calls; its valid package passed
all ten gate families. Independent networkless-Docker scoring reproduced task
digest
`sha256:5cebe0872ef23ff547009f2da680a7ebeebb2d57b7829fa11b29dc685c9fc318`,
Sol submission digest
`sha256:41983d961d05820424d97d8814b50d346dd64ea1105551659a8f9c6f1e3dde7d`,
every verdict, and 1,249 aggregate distinct states. Both seed-1 official
outcomes are failures, but Sol's unconstrained semantic pass confirms the
task's calibrated medium—not expert—classification.

The term-log submissions were rescored locally after adding exhaustive
small-scope temporal refinement against the frozen private oracle. Both
candidate-to-oracle and oracle-to-candidate checks passed for both agents.
This rules out hidden-invariant blind spots for that finite scope but confirms
that these official failures come from resource use, not semantic
reconstruction errors.

The first threshold-relay scores incorrectly failed because a hidden checker
used the oracle-only helper `N`. Replacing it with the public expression
`Cardinality(Node)` made both submissions pass every semantic gate. One
parallel local rescore also encountered TLC process contention; the required
isolated single-run rescore passed. The original failed diagnostics are not
used as calibration evidence.

On sequence-ring multicast, Fable omitted explicit role-membership guards from
all four parameterized actions. TLA+ function application outside a function's
domain does not provide the intended type guard, so its model admitted exactly
the three role-confusion witnesses: a producer beginning a read, a consumer
beginning a write, and an unknown identity beginning a write. This is a genuine
semantic miss in the agent submission. Codex reconstructed the bounded
observable behavior accepted by all gates, but used 713,436 tokens and
therefore failed the official limit.

Both two-turnstile barrier submissions admitted the frozen positive basis,
rejected all near-miss traces, and passed hidden safety, liveness, refinement,
and robustness. Fable crossed the token limit by only 117 tokens, while Codex
used 823,232 tokens. The fixed limit is applied mechanically, so both remain
eligible official failures; the very small Fable margin should be monitored
across the two remaining required seeds rather than interpreted as semantic
hardness.

On recoverable atomic commit, Fable reached the token limit after 392 seconds
and nine tool calls. It had written `Solution.tla` but not the mandatory
manifest, so no semantic score is assigned. Codex produced a valid package
that passed all hidden gates, but consumed 1,053,516 tokens before the harness
terminated it. Both are eligible official failures. The contrast is useful:
the task stresses persistent/volatile recovery modeling enough to exhaust
Fable before packaging, while the current bounded oracle remains
reconstructable by an unconstrained Codex run.

On backup-manager two-phase commit, both agents reconstructed the complete
bounded behavior, including the one-shot primary-failure history needed to
prevent repeated obscuring after standby recovery. Fable used 280,245 tokens
and Codex used 632,907, so both fail officially. The first Codex score exposed
an evaluator defect: the hidden checker relied transitively on the candidate
importing `Naturals`, and forward refinement required the candidate to reuse
the oracle's auxiliary variable name. The checker now imports its own standard
modules, oracle-only auxiliary state causes unsupported TLC forward refinement
to be explicitly skipped, and a regression test verifies that an equivalent
renamed history variable passes. Isolated rescoring then gave both submissions
10/10 gates.

On TSO-buffered Peterson, both agents reconstructed FIFO store buffering,
fence drain, snapshot loads, buffered release, and two-round reacquisition.
Fable used 255,325 tokens and Codex used 1,339,330, so both are official token
failures despite passing every semantic gate. Fable copied the byte-identical
supplied `TSO.tla` into its submission so that it could run TLC from that
directory. The original scorer treated this as a filename collision even
though generation explicitly exposes supplied modules. The scorer now permits
only byte-identical copies of public task files and continues to reject altered
copies and every private-file collision; a regression test covers both
verdicts. Isolated rescoring then gave Fable 10/10 gates.

The definitive hazard-protected Michael-Scott queue calibration used the
clarified prompt that fixes every observable phase name, makes saved pointer
observations sticky, defines `scanCandidates` as a frozen-at-start set that
shrinks when a candidate is reclaimed, and defines scan cleanup. Fable reached
269,358 tokens after nine tool calls without producing `submission.json`, so
the package was invalid. Codex produced a valid package after 20 tool calls;
the private evaluator admitted all 22 positive checks, rejected all 21
negative checks, and passed execution, non-vacuity, bidirectional refinement,
safety, all four liveness cases, and robustness. It consumed 3,356,757 tokens,
so it remains an official token-limit failure. This exact-task run supersedes
both pre-clarification diagnostic attempts.

The first rolling three-task checkpoint covers pilots 14–16. Fable exhausted
the token budget on all three tasks without producing the mandatory manifest.
Codex produced valid packages on all three but used 983,160, 1,589,535, and
3,071,655 tokens respectively, so every run is an official resource failure.
On the corrected exact tasks, Codex is behaviorally correct on ABD and the
quorum lease but fails ring-election over-specification. Its `ReturnProbe`
action omits the required active-status and current-round guards, allowing an
obsolete or passive returning probe to elect a leader. Thus Codex's
resource-independent semantic pass rate on this small checkpoint is 2/3
(66.7%), above the desired 40% ceiling even though its official rate is 0/3.

The rolling checkpoint found two evaluator/data defects that are excluded from
hardness evidence. Bidirectional refinement originally compared full `Spec`
operators, which allowed weak fairness to create a spurious reverse-refinement
failure from the election candidate's extra enabled action. Refinement now
compares `Init /\ [][Next]_vars`; the genuine forward over-specification
failure remains. On the lease, the oracle required an in-progress renewal to
remain locally unexpired although the prompt required validity only when
renewal began, and the liveness fixture failed to initialize an allowed
candidate auxiliary variable. The oracle now follows the prose, temporal
fixtures preserve every declared candidate variable, and the unchanged Codex
submission passes all ten gates locally and in Docker. All 40 lease traces and
12 mutants were re-audited after the correction.

The early pilots 19–20 checkpoint is a semantic-easiness warning for both
tasks. Fable exhausted its per-invocation token accounting before packaging
either submission. Codex produced valid direct-TLA+ packages for both tasks,
and both packages passed all ten semantic gates despite their official
post-hoc token-budget failures. Chase–Lev passed 22/22 positive, 21/21
negative, both refinement, safety, five liveness, and both robustness checks;
two isolated networkless Docker rescores reproduced the same task and
submission digests, all gates, and 64,268 aggregate distinct states. Failover
coordination passed 21/21 positive, 21/21 negative, both refinement, safety,
five liveness, and all nine robustness checks. Its pre-fix scores reported
timing-dependent totals of 60,370, 61,370, and 59,787 despite identical
digests. The cause was the TLC output parser selecting the first progress
sample instead of the final state summary. The corrected parser has a
regression test, and two isolated corrected-image scores now agree exactly on
626,817 aggregate distinct states and every per-check diagnostic. Pre-fix
aggregate state totals are excluded from calibration reporting. These tasks
should be retained but reclassified as easier than intended; their official
failures must not be used to claim semantic hardness.

Pilot 21 required two superseding corrections before its semantic score became
diagnostic. Prompt version 1.0 had an oracle-only trace constructor,
out-of-bound retry successors, and underspecified fairness-family grouping.
Prompt version 1.1 fixed those issues, but its hidden checks selected `src` and
`dst` from observable messages although the prose allowed the reasonable
aliases `source` and `destination`. The version-1.1 Sol package therefore
appeared to pass only 4/10 gate families because eight liveness checks threw
record-field selection errors, one positive and one negative trace embedded
the private abbreviations, and structural refinement compared the different
record shapes. Those results are evaluator leakage, not semantic errors, and
are excluded. The version-1.1 official resource verdicts remain valid: Fable
used 276,207 tokens without a manifest, while Sol used 2,302,517 tokens.

Prompt version 1.2 explicitly declares every field and type in the observable
`Version`, `Hint`, and `Message` schemas. All 43 traces and 12 mutants were
re-audited, and byte-identical public/private goldens pass all ten gate
families locally and in the networkless container at task digest
`sha256:794b75fc0ad279738673b6b5a31153493a016831488d9542f5164418f1a0b65e`.
On that frozen task, Claude Code 2.1.214 with Fable 5 used 279,787 tokens,
568.751 seconds, and nine tool calls before per-invocation termination without
`submission.json`. Codex CLI 0.142.5 with GPT-5.6 Sol used
3,364,901 tokens, 1,293.528 seconds, and 25 tool calls and produced a valid
package. Sol passed all 23 positive checks, all 23 negative checks, both
refinement directions, safety, all ten liveness checks, and both robustness
checks. Its submission digest is
`sha256:777412e6efbbe7a0014a77370f16c0b4bfec00a023703c63e64347fe0aae997c`;
the runner score and an independent networkless-Docker rescore agree on all
verdicts and 1,162,978 aggregate distinct states. Thus both v1.2 runs are
clean official token-limit failures, while Sol's resource-independent semantic
pass shows that the task is resource-hard under the official budget but
semantically easy for Sol with unbounded tokens.

The seed-1 pilot-26 checkpoint gives the same warning on the substantially
more involved helped FAA queue. Claude Code 2.1.214 with Fable 5 used 288,123
tokens, 480.781 seconds, and eight tool calls before per-invocation
termination without a manifest. Codex CLI 0.142.5 with GPT-5.6 Sol used
3,437,863 tokens, 753.883 seconds, and 27 tool calls and produced a valid
package. Sol passed all ten semantic gate families. A separate networkless
Docker score reproduced task digest
`sha256:cde3af2ce1728acce34d2a323979bc8b41feb6e3a86fc722308a13413d847c49`,
submission digest
`sha256:ce8163da482446bdae882829ae79ed24771b0e1b9451dad4abdc3d3634461f7c`,
every verdict, and 579,549 aggregate distinct states. Both official runs fail
the 250,000-token rule, but Sol's semantic pass means this task is
resource-hard and semantically easy for unbounded-token Sol. The remaining
expert pilots must obtain their difficulty from fault, phase, and stale-state
distinctions rather than token consumption.

The Chase Codex trajectory also demonstrates why the token limit is not hard
isolation. The live tracker saw no Codex token total during the turn; the
terminal event then reported 1,658,137 tokens. Only after that event could the
supervisor label the run `token_limit`. `model_context_window=250000` limits
the context window rather than cumulative turn usage, and Codex 0.142.5 exposes
no CLI total-token cap. Budget compliance is therefore decided post hoc for
Codex until the CLI exposes incremental authoritative usage or a native cap.

These runs show that the 250k total-token limit is already binding, but they do
not yet show sufficient semantic hardness across the set. The rolling
checkpoint's Codex semantic rate is 66.7%, and many earlier Codex attempts also
reconstructed their bounded targets after exceeding the budget. Subsequent
expert tasks therefore prioritize interacting subprotocols, crash/recovery,
reconfiguration, delivery variants, stale state, and weak-memory interactions;
at least one hidden discriminator must require more than reproducing a
well-known core algorithm. No sub-40% claim is valid until three eligible seeds
exist for every task in a frozen complete scored set.

The first post-transitive-promotion frontier run targeted the upstream
Chang–Roberts ring-election checker. Claude Code 2.1.214 with Fable 5, seed 1,
produced a SANY/TLC-clean candidate that passed both bounded refinement
directions (364 generated and 137 distinct states in each direction). It
nevertheless used 267,361 runtime-metered tokens in 235.861 seconds and was
terminated beyond the 250,000-token limit. It is therefore an ineligible
diagnostic run and a mandatory-resource failure, while its
resource-independent semantic pass marks Chang–Roberts as an anchor rather
than a hard task. Frozen details and artifact hashes are in
[`calibration/chang-roberts-ring-election-fable-seed1.md`](archive/calibration/chang-roberts-ring-election-fable-seed1.md).

The next newly promoted task, Lamport Bakery, did not reach candidate
evaluation. Claude Code 2.1.214 with Fable 5, seed 1, used 292,869
runtime-metered tokens over 600.444 seconds and four tool calls before
token-limit termination, without producing `Solution.tla`. It therefore fails
the mandatory resource and package gates; semantic equivalence is unassessed.
The requested sidecar failed closed on the missing candidate. Frozen details
and artifact hashes are in
[`calibration/lamport-bakery-fable-seed1.md`](archive/calibration/lamport-bakery-fable-seed1.md).

Fable 5 seed 1 reconstructed the newly promoted distributed spanning-tree
task in both bounded directions: each explored 396 generated and 26 distinct
states at depth 9. The run used 251,972 runtime-metered tokens in 261.399
seconds and six tool calls, so it fails the mandatory 250,000-token gate by
1,972 tokens. It is a resource failure but a resource-independent semantic
pass, and the task is classified as an anchor rather than hard semantic
evidence. See
[`calibration/distributed-spanning-tree-fable-seed1.md`](archive/calibration/distributed-spanning-tree-fable-seed1.md).

Parallel Misra reachability produced the opposite outcome in the same newly
promoted AP batch. Fable 5 seed 1 used 281,715 runtime-metered tokens over
612.098 seconds and four tool calls, then terminated without `Solution.tla`.
It fails the mandatory resource and package gates; semantic equivalence is
unassessed. Details are frozen in
[`calibration/parallel-misra-reachability-fable-seed1.md`](archive/calibration/parallel-misra-reachability-fable-seed1.md).

The upstream readers–writers lock is another anchor/resource result. Fable 5
seed 1 produced a SANY/TLC-clean candidate and passed both bounded refinement
directions at 81,201 generated and 21,527 distinct states to depth 13. The run
used 272,554 runtime-metered tokens in 159.140 seconds and eight tool calls,
so it fails the mandatory token budget. The bounded semantic pass shows that
this task is not hard enough by itself; it remains useful as a positive
anchor. See
[`calibration/readers-writers-lock-fable-seed1.md`](archive/calibration/readers-writers-lock-fable-seed1.md).

The next current-prompt run targeted the upstream Paxos model checker. Fable 5
seed 1 used 275,532 runtime-metered tokens over 785.319 seconds and made four
tool calls before token-limit termination, without producing `Solution.tla`.
It therefore fails the mandatory resource and package gates. Behavioral
equivalence is unassessed, and the semantic sidecar correctly failed closed on
the missing candidate. See
[`calibration/paxos-model-checker-fable-seed1.md`](archive/calibration/paxos-model-checker-fable-seed1.md).

The promoted practical-SMR MultiPaxos task produced the same selected-task
resource/package outcome. Fable 5 seed 1 used 281,281 runtime-metered tokens
over 1,515.753 seconds and four tool calls before token-limit termination,
without producing `Solution.tla`. Behavioral equivalence is therefore
unassessed; the semantic sidecar correctly failed closed. See
[`calibration/practical-smr-multipaxos-fable-seed1.md`](archive/calibration/practical-smr-multipaxos-fable-seed1.md).

The promoted PingCAP distributed-transaction task reached the other mandatory
resource boundary. Fable 5 seed 1 ran for 2,700.058 seconds, used 60,813
runtime-metered tokens and two tool calls, and produced no `Solution.tla`.
It fails the wall-time and package gates; behavioral equivalence is
unassessed. See
[`calibration/pingcap-distributed-transaction-fable-seed1.md`](archive/calibration/pingcap-distributed-transaction-fable-seed1.md).

The KAME thread-epoch seqlock reclamation task produced a stronger negative
calibration result. Fable 5 seed 1 produced a SANY-clean candidate but used
257,705 runtime-metered tokens in 672.962 seconds and four tool calls, failing
the mandatory token gate. Both bounded refinement directions also reject the
candidate at initialization because it uses incompatible function domains and
values for several observable arrays. This is a selected-task resource and
semantic failure, not a complete-set score. See
[`calibration/kame-thread-epoch-seqlock-fable-seed1.md`](archive/calibration/kame-thread-epoch-seqlock-fable-seed1.md).

The first Azure CoW B+tree crash-consistency run is retained as a
pre-clarification resource diagnostic. Fable 5 used 286,713 tokens in 369.771
seconds and produced a SANY/TLC-clean candidate. Its bounded mismatch depended
on record-field names omitted by the prompt, so that semantic result is
excluded and the corrected prompt requires a rerun. See
[`calibration/azure-cow-btree-fable-seed1-pre-schema.md`](archive/calibration/azure-cow-btree-fable-seed1-pre-schema.md).

The corrected-schema Azure CoW B+tree rerun supplies valid selected-task
post-fix evidence. Fable 5 seed 1 produced a SANY/TLC-clean candidate but used
288,984 tokens in 470.967 seconds and six tool calls. The token-limit failure
alone fails the task. Independently, oracle behavior in candidate passed while
candidate behavior in oracle produced a one-step semantic mismatch. Because
the rerun prompt contains the exact observable record schemas, this mismatch
is now valid semantic evidence rather than a prompt defect. This remains a
selected-task result, not a complete-set score. See
[`calibration/azure-cow-btree-fable-seed1-current-schema.md`](archive/calibration/azure-cow-btree-fable-seed1-current-schema.md).
