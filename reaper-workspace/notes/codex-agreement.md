# Agreement with Codex on the paper design

Two consultation rounds with the Codex CLI (`gpt-5.6-sol`, read-only sandbox).
Transcripts: `.context/codex-reply-1.md`, `.context/codex-reply-2.md`.
Prompts: `.context/codex-prompt-1.md`, `.context/codex-prompt-2.md`.

## Agreed plan: "Option A-plus"

Publish the source-pinning construction method, the behavioral evaluator, and a
six-task pilot. Do **not** expand the scored tier before this paper. An
expansion would delay the paper and add less-audited files exactly when
evaluator validity is the central claim.

Two checks must close before any official agent run:

1. **Bidirectional identity records for all six scored tasks.** Today they
   record `behavior_validation: unknown`, so the repository holds
   source-grounded golden specs but no proof that they preserve the pinned
   source transition system. Evaluator completeness and mutant discrimination
   do not establish that identity.
2. **All six independent expert submissions pass the complete evaluator.**
   Requirement: 0 confirmed false rejects out of 6. A confirmed false reject is
   a dataset defect. Repair or remove that task, rerun the release check, and
   disclose the calibration failure and its resolution.

Then calibrate the token budget on the development anchors, fix the limit,
and only then run the headline evaluation.

## Positions agreed

| Question | Agreed position |
|---|---|
| Six scored tasks as a benchmark comparison | Not sufficient. Present the work as construction method plus evaluator methodology plus a pilot. Six lineages cannot support a task-level generalization claim; seeds measure run variance, not task variance. |
| LLM-authored evaluator packages | Rejected for scored tasks. Deterministic wrapper generation, trace projection, mutant proposals, and record generation are acceptable assistance. Behavior authority must stay human: which source invariant becomes a check, how it maps to the observable interface, which finite bounds are representative, whether a mutant is genuinely wrong, and what verdict a trace deserves. |
| Contamination | Reporting it as a limitation is not a control. A future expansion must report non-canonical tasks as the primary estimate and canonical tasks as a separate development anchor. A mixed aggregate must never conceal the clean result. |
| False-reject evidence | 0/6 still leaves a one-sided 95% upper bound near 39%. State that bound. Predeclare a long-term target below 5%, which needs about 59 independent valid submissions with zero failures. |
| Token budget | 250,000 is a plausible pilot limit, not a validated one. Accept it only if fewer than 5 to 10 percent of development runs hit the cap, successful runs finish well below it, and success has plateaued before the cap. Otherwise the experiment measures censoring. |
| Statistical power | Task is the independent unit. Approximate 95% sampling margins at worst-case pass probability: plus or minus 25 points at 15 tasks, 22 at 20, 18 at 30. |

## Defects Codex found, all verified and fixed

| Defect | Evidence | Commit |
|---|---|---|
| `OFFICIAL_TOKEN_LIMIT` was 20,000,000 while `docs/EVALUATION.md:176` names 250,000 the official accounting limit | policy document is the source of truth | `3ca8fcb3` |
| `diagnose-task-candidate` and `evaluate-task-behavior` read each other's positional argument | both raised `AttributeError`; the second runs inside the evaluator container and would have made every behavior run record an orchestration error | `47c5ec5f` |
| `tests/test_task_batch.py` still asserted the former token default | suite failed after the budget fix | `be95ec10` |
| Six scored tasks record `behavior_validation: unknown` | blocks the preservation claim | open, check 1 above |

## Execution order

1. Finish the dataset bounded-execution re-run, adopt the records, run `tlacurator sync`.
2. Score the six expert submissions through the complete evaluator. Require 0 false rejects.
3. Produce the bidirectional identity records for the six scored tasks.
4. Calibrate the token budget on the development anchors and save it.
5. Run the headline evaluation: 4 agents times 6 tasks times 3 seeds.
6. Write the paper.

## Round 4: budget accounting (agreed)

Codex ruled on the pilot evidence: count fresh input, cache creation, and
output; exclude cache reads, because a cache read repeats computation the run
already paid for. Enforce the 20,000,000-token safety ceiling live. Score the
250,000-token accounting limit after the run. Implemented in `1a7419b8`.

The same pilot run measures 255,960 tokens under the inclusive rule and 61,014
under the exclusive rule. Under the inclusive rule the run died at 35.7
seconds after 10 tool calls with 152 output tokens. Under the exclusive rule
the same task completed in 104 seconds with 25,306 tokens and 24 tool calls.
Codex agreed this deserves a paragraph in the paper, not a footnote.

## Round 5: review of the complete draft (agreed)

Codex reviewed the assembled draft and found three overclaims in the abstract.
All three are fixed.

| Overclaim | Correction |
|---|---|
| "a private evaluator scores behaviour" implied all 207 tasks | the abstract now states that 6 of the 207 packages carry a complete evaluator and form the scored pilot |
| "bidirectional refinement against a reference specification" implied correspondence with the source protocol | renamed to "a committed scoring evaluator", with an explicit sentence that refinement validates a submission against that evaluator and not against the source protocol |
| "every reference specification is an externally maintained TLA+ file" contradicted the limitation that golden specs are hand-written | the abstract now says every task imports an externally maintained file, and separately that a curator writes the scoring evaluator from the pinned source module |

Also applied: "every independent expert submission" becomes "all three
independent expert submissions".

New title, agreed: *TLA-AgentBench: An Source-Pinning Benchmark and
Feasibility Study for Natural-Language-to-TLA+ Formalization*. The former
title promised a broad evaluation of coding-agent capability that six scored
tasks cannot support.

The two-evaluator design is a strength to foreground as a benchmark-design
contribution, not a gap to explain away. It must appear in the abstract, be
justified in the design section, be identified as a 4/2 split in the setup,
and be reported separately in the results. The cohorts must never be pooled
into one capability score.

### Codex's rejection prediction

> The most likely rejection is a mismatch between the paper's benchmark-scale
> language and its empirical evidence. Reviewers may see 207 packages but
> discover that only six have evaluators, all six come from a highly
> contaminated public source class, and none has a machine-checked
> behavior-correspondence record linking its golden evaluator to the source
> protocol.

The defence Codex names, and which the draft now follows: present the dataset,
the explicit-error records, the evaluator architecture, and the calibration
method as the contribution, and label the six-task experiment consistently as
feasibility evidence.

### Cut list for the 8-page body, in priority order

1. The whole additional design detail section stays in the appendix.
2. Detailed dataset results: keep one compact summary table in the body.
3. Most of the experimental setup: keep the agents, the six tasks, three
   seeds, the budget rule, and the primary metrics.
4. Analysis subsections for check survival, cohort comparison, and failure
   taxonomy: keep one outcome table and two or three observations.
5. Token-accounting detail: keep the 255,960 versus 61,014 example in one
   sentence.
6. Related work: keep positioning against the three closest benchmark classes.
7. Ethics detail moves to supplementary material where venue rules permit.

The body must retain the 207-versus-six distinction, source-pinning
construction with the file-identity boundary, the task interface, the two
evaluator designs, the isolation model, the pilot setup, one principal results
table, the calibration with n=3 and the 63% bound, the token-accounting
result, and a short "can and cannot answer" discussion. Limitations stays in
full, because ACL excludes it from the page limit.

## Round 6: review of the finished paper, and agreement

The reviewer read the complete draft with all results filled and returned six
required revisions. Transcripts: `transcripts/cx1.md`, `transcripts/cx1-reply.md`.

1. State the consequence of the reference-free result, not only the confound:
   the discriminative validity of that evaluator is not yet established.
2. Give every rate its denominator, and explain the unscored run wherever a
   total appears.
3. Word the failure headline as a six-task pilot result and drop the
   generalisation to specification synthesis.
4. Name the quantity that 63.2% bounds, and present the anchor as solvability
   evidence rather than a human pass rate.
5. Separate the 207-package collection from the six-task pilot in every
   benchmark-level sentence.
6. Say that comparable check counts rule out only the shorter-check-list
   explanation.

All six are applied in `7f8c707d`, and the body still ends at review line 685.

### One review point was wrong

The reviewer assumed that a first-failing-check analysis may mean later checks
were never reached. This evaluator runs every check on every submission. All 71
score records carry a verdict for all ten checks, and a run that fails negative
exclusion still records results for required-behavior, extra-behavior,
safety, liveness, and robustness. The reviewer accepted the correction. The
paper now states the property where the ladder is introduced.

### Final position

Transcripts: `transcripts/cx2.md`, `transcripts/cx2-reply.md`.

> A. Yes. I accept the correction. All ten checks were evaluated for all 71
> scored runs, so later-check pass rates use all scored runs as their
> denominator.
> B. Yes. All six revisions are adequate as worded. None remains insufficient.
> C. Yes. I agree that the paper is ready to submit to ACL Rolling Review.
