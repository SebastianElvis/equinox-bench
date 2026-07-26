# Agreement with Codex on the paper design

Two consultation rounds with the Codex CLI (`gpt-5.6-sol`, read-only sandbox).
Transcripts: `.context/codex-reply-1.md`, `.context/codex-reply-2.md`.
Prompts: `.context/codex-prompt-1.md`, `.context/codex-prompt-2.md`.

## Agreed plan: "Option A-plus"

Publish the artifact-first construction method, the behavioral evaluator, and a
six-task pilot. Do **not** expand the scored tier before this paper. An
expansion would delay the paper and add less-audited artifacts exactly when
evaluator validity is the central claim.

Two gates must close before any official agent run:

1. **Bidirectional identity records for all six scored tasks.** Today they
   record `semantic_validation: unknown`, so the repository holds
   source-grounded golden specs but no proof that they preserve the pinned
   upstream transition system. Evaluator completeness and mutant discrimination
   do not establish that identity.
2. **All six independent expert submissions pass the complete evaluator.**
   Requirement: 0 confirmed false rejects out of 6. A confirmed false reject is
   a dataset defect. Repair or remove that task, rerun the release gate, and
   disclose the calibration failure and its resolution.

Then calibrate the token budget on the development anchors, freeze the limit,
and only then run the headline evaluation.

## Positions agreed

| Question | Agreed position |
|---|---|
| Six scored tasks as a benchmark comparison | Not sufficient. Present the work as construction method plus evaluator methodology plus a pilot. Six lineages cannot support a task-level generalization claim; seeds measure run variance, not task variance. |
| LLM-authored evaluator packages | Rejected for scored tasks. Deterministic wrapper generation, trace projection, mutant proposals, and record generation are acceptable assistance. Semantic authority must stay human: which upstream invariant becomes a gate, how it maps to the observable interface, which finite bounds are representative, whether a mutant is genuinely wrong, and what verdict a trace deserves. |
| Contamination | Reporting it as a limitation is not a control. A future expansion must report non-canonical tasks as the primary estimate and canonical tasks as a separate development anchor. A mixed aggregate must never conceal the clean result. |
| False-reject evidence | 0/6 still leaves a one-sided 95% upper bound near 39%. State that bound. Predeclare a long-term target below 5%, which needs about 59 independent valid submissions with zero failures. |
| Token budget | 250,000 is a plausible pilot limit, not a validated one. Accept it only if fewer than 5 to 10 percent of development runs hit the cap, successful runs finish well below it, and success has plateaued before the cap. Otherwise the experiment measures censoring. |
| Statistical power | Task is the independent unit. Approximate 95% sampling margins at worst-case pass probability: plus or minus 25 points at 15 tasks, 22 at 20, 18 at 30. |

## Defects Codex found, all verified and fixed

| Defect | Evidence | Commit |
|---|---|---|
| `OFFICIAL_TOKEN_LIMIT` was 20,000,000 while `docs/HARNESS.md:176` names 250,000 the official accounting limit | policy document is the source of truth | `3ca8fcb3` |
| `diagnose-task-candidate` and `evaluate-task-semantics` read each other's positional argument | both raised `AttributeError`; the second runs inside the evaluator container and would have made every semantic slot record an orchestration error | `47c5ec5f` |
| `tests/test_task_batch.py` still asserted the former token default | suite failed after the budget fix | `be95ec10` |
| Six scored tasks record `semantic_validation: unknown` | blocks the preservation claim | open, gate 1 above |

## Execution order

1. Finish the corpus bounded-execution re-run, adopt the records, run `tlacurator sync`.
2. Score the six expert submissions through the complete evaluator. Require 0 false rejects.
3. Produce the bidirectional identity records for the six scored tasks.
4. Calibrate the token budget on the development anchors and freeze it.
5. Run the headline evaluation: 4 agents times 6 tasks times 3 seeds.
6. Write the paper.
