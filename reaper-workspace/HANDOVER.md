# Handover

This branch does two things. It repairs the dataset and the evaluation system, and it
writes an ACL Rolling Review submission from the repaired system.

Read this file first, then `notes/codex-agreement.md` for the design decisions
and the reasons behind them.

## 1. The paper

`paper/main.pdf` builds with `cd paper && latexmk -pdf main.tex`. Run it twice
from a clean directory: BibTeX needs the first pass to produce `main.aux`.

- 8-page body, which is the ARR limit. The body ends at review line 685.
  Limitations, the ethics statement, the references, and two appendices follow.
- 19 pages in total.
- No `\TODO` and no placeholder. Every number comes from a committed record.
- Anonymous, `\usepackage[review]{acl}`. Remove the `review` option for a
  camera-ready version.
- Figure 1 has two panels. They come from `docs/assets/dataset-pipeline.tex`
  and `docs/assets/evaluation-flow.tex`, which are also the source of the two
  figures in `docs/ARCHITECTURE.md`. Two files, two consumers each.

### What the paper claims, and what it refuses to claim

| Claim | Support |
|---|---|
| Imported source files are preserved byte-for-byte | recorded SHA-256, recomputed by validation |
| A scoring evaluator preserves its source transition system | **not claimed.** No record supports it; all six scored tasks record `behavior_validation: unknown` |
| The dataset holds 207 pinned task packages | `dataset/metadata.yaml` |
| The scored pilot is 6 tasks | only 6 packages carry a complete evaluator |
| Agent capability ranking | **not claimed.** Six tasks cannot rank four agents |
| Reference-free tasks are easier | **not claimed.** 24 of 24 is consistent with a weaker evaluator |

## 2. The evaluation

Four agents, six tasks, three seeds: 72 runs generated, 71 scored, on
2026-07-26. Evidence in `records/`.

| File | Content |
|---|---|
| `records/evaluation-runs.json` | one record per run: model, task, cohort, seed, termination, tool calls, duration, and the verdict of all ten checks |
| `records/evaluation-summary.txt` | the aggregate tables that the paper reports |
| `records/build_results.py` | derives every reported number from the run and score records |
| `records/run_evaluation.sh` | the wave itself, generation and scoring |
| `records/measure_prompt_overlap.py` | the prompt-to-source lexical comparison |

The raw run directories are 360 MB and stay out of the repository. They hold
the agent event logs and workspaces at `.context/eval/`. Keep that directory
if you want to re-derive token totals; `build_results.py` recomputes them from
the event logs rather than trusting `run.json`.

### Headline results

pass@1 on the refinement cohort: gpt-5.6-terra 83.3% (10 of 12), gpt-5.6-sol
75.0% (9 of 12), claude-opus-5 41.7% (5 of 12), claude-sonnet-5 18.2% (2 of
11). The reference-free cohort passed 24 of 24 for every agent.

Of 71 scored runs, 50 pass every check. Of the 21 failures, 17 stop at negative
exclusion: the specification parses, exhausts its state space, admits every
intended trace, and satisfies the hidden safety and liveness checks, and still
admits behaviour that the protocol forbids.

Every check runs on every submission, so a later check's rate is measured over
all scored runs and not only over the runs that reached it.

## 3. Repairs to the system

The evaluation could not run until these were fixed. None would have appeared
from reading the code.

| Defect | Effect if unfixed | Commit |
|---|---|---|
| `diagnose-task-candidate` and `evaluate-task-behavior` read each other's positional argument | `AttributeError` inside the evaluator container; every behavior run records an orchestration error | `47c5ec5f` |
| Token accounting counted cache reads | a run died at 35.7 s having produced 152 output tokens | `1a7419b8` |
| Codex `input_tokens` contains `cached_input_tokens` | Codex runs read 8 to 10 times their real cost and would all be ineligible | `af300f02` |
| The submission manifest contract was never published | 46 distinct manifest shapes over 72 submissions; every one failed the package check | `c6b9d6ce` |
| The observable interface was not staged into the workspace | the agent had to guess names the scorer requires, such as `StateConstraint` | `26aaa5c4` |
| `golden_digest` had no reader | three packages carried an unverifiable or wrong digest | `484d2c4e` |
| A record that executed nothing could pass | 15 config-less packages would derive `satisfied` | `0b2f4ac1` |
| A config could override the declared root module | one scored task ran the wrong entry module | `0b2f4ac1` |

## 4. Dataset state

All 207 bounded-execution records were re-run and adopted. `bounded_execution`
moved from 83 satisfied / 92 not satisfied / 32 unknown to **97 / 110 / 0**.
`uv run tlacurator sync --check` is clean and idempotent.

Records now carry a digest of the package state that produced them, so a later
change to the source record or the observable interface returns the property to
`unknown` instead of leaving a stale pass.

## 5. Open work, in priority order

1. **Provenance records for the six scored tasks.** They record
   `behavior_validation: unknown`. `notes/identity-record-scope.md` shows the
   work is larger than it looks: two scored tasks have no golden spec at all,
   so the relation is not even well-formed for them, and the 20 satisfied
   records elsewhere in the dataset validate only a module-header rename.
2. **Grow the scored tier.** Six tasks cannot support a ranking. The external
   review asks for 30, with 20 from non-canonical sources.
   `notes/evaluator-generation-scope.md` estimates about one curator-day per
   package and says hidden checks are not mechanically generable.
3. **Contamination.** All six scored tasks come from the most public source
   class. The prompts are clean, measured at 0.00% eight-gram overlap, but the
   specifications themselves are public.
4. **Two golden specs sit in `examples/submissions/*/golden/`.** Publishing the
   repository as-is exposes the reference for those two tasks.
5. **`test_scoring_integration.py::test_equivalent_submission_may_rename_auxiliary_state`**
   fails, and failed before this branch. It appears once a real TLA+ Tools JAR
   is present, so it was previously skipped.

## 6. Reproducing the work

```sh
uv sync --extra dev
./scripts/fetch-tools
docker build -f docker/Dockerfile -t tla-agent-bench:local .
uv run pytest                      # one pre-existing failure, see above
uv run tlacurator sync --check     # generated records are current
cd paper && latexmk -pdf main.tex  # run twice from clean
```

To repeat the evaluation, run `records/run_evaluation.sh`. It skips runs that
already have a record, so it resumes. Scoring stages each submission to `/tmp`
because Docker Desktop does not share a dot-directory.

## 7. External review

Two models reviewed this work. `notes/codex-agreement.md` records the
decisions; `transcripts/` holds the exchanges. The reviewer rejected the first
framing, named the rejection risk, and returned six required revisions on the
finished draft. All six are applied, and the reviewer then agreed the paper is
ready to submit.

One review point was wrong and the paper says so: a first-failing-check analysis
does not mean later checks went unevaluated. All 71 score records carry a
verdict for all ten checks.
