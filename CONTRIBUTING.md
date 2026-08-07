# Contributing

This project evaluates offline agents that translate natural-language
descriptions of concurrent and distributed protocols into TLA+.
Correctness, reproducibility, source records, and evaluator isolation matter more
than source-level similarity — please read `docs/DATASET.md` and
`docs/EVALUATION.md` before curating tasks or touching the evaluator.
`docs/ARCHITECTURE.md` has a diagram and walkthrough of how the pieces fit
together.

## Getting started

- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/) are required.
- Install dependencies: `uv sync --extra dev`.
- Run tools and tests through `uv run`, e.g. `uv run pytest tests/test_intake.py`.
- Fetch the pinned TLA+ Tools 1.7.4 JAR with `./scripts/fetch-tools` when a
  test or command needs TLC (or point `TLAPLUS_JAR` at an existing copy).
- Build the SANY semantic exporter with `./scripts/build-sany-shim` when you
  change how this project reads TLA+. It needs a JDK and the pinned JAR.
- Read TLA+ declarations, operator arities, and the instantiation graph through
  `tla_agent_bench.tla.semantics`. Do not match module text with a regular
  expression. SANY resolves EXTENDS, INSTANCE substitution, and definition
  scope, and a text reader gets all three wrong.

## Before opening a PR

- Run the narrowest relevant test while iterating, then run `uv run pytest`
  before finishing a broad Python change.
- Validate any task package you touched:
  `uv run tlabench validate-task dataset/tasks/<task>`.
- Do not launch broad model-checking or container runs unless
  the change requires them — these are intentionally expensive. State
  clearly in the PR description which expensive checks were skipped.
- Synchronize the observable interfaces, the task properties, the task
  rationales, and `dataset/metadata.yaml` with `uv run tlacurator sync`.
  Regenerate the paper source tables with `uv run tlaanalysis tables`. Never
  hand-edit the generated metadata or the generated tables.
- Treat `dataset/tasks/<task>/task-input/interface.yaml` as a generated record. The
  curator derives it from the semantic graph that SANY builds, so it states
  what the pinned source declares. Never hand-edit it. Change the source
  record or the generator instead, then run `uv run tlacurator sync`.
- Update the figures if you made an architecture-level change. See
  [Architecture-level changes](#architecture-level-changes).

## Change rules

- Preserve an executable source TLA+/PlusCal transition system. Never
  invent protocol transitions, invariants, repairs, or finite bounds to make
  a source qualify.
- Treat `dataset/tasks/<task>/upstream/` as byte-for-byte imported files.
  Do not reformat or hand-edit them.
- Keep source commits immutable and complete; new dependencies need pinned
  revisions, exact paths, hashes, and license records.
- Preserve explicit-error validation — missing, stale, ambiguous, or
  unsupported records stay an error, not a permissive default.
- Keep property meanings distinct. A bounded execution is not behavior
  validation. An infrastructure failure is not a protocol failure.
- Prefer small, reviewable changes. Add or update tests for behavior changes
  and avoid unrelated cleanup in the same patch.
- Follow the existing Python style: type annotations, `pathlib.Path`,
  deterministic ordering, explicit validation errors, and UTF-8 text I/O.

## Security and privacy

- Run untrusted submissions only through the provided network-disabled
  container sandbox.
- Never expose or mount private checks in an agent-generation environment.
- Public output must not expose private TLC traces, hidden module names,
  private evaluator paths, credentials, tokens, or local machine details.
- Do not weaken hash, path-traversal, symlink-escape, resource-limit, or
  redaction checks.

## Architecture-level changes

Most PRs are local: a new task package, a bug fix, a test, a doc update.
Some PRs instead change how the system's major blocks relate to each other —
see `docs/ARCHITECTURE.md` for the dataset construction and evaluation
workflows.

**Your PR description must say whether it contains an architecture-level
change.** As a guide, a change is architecture-level if it does any of the
following:

- changes a trust boundary (what the agent-under-test can see or reach, what
  the evaluator sandbox can access, network isolation, credential handling);
- changes what crosses a package boundary or in which direction;
- changes the meaning or required records of a task property;
- changes property filtering or the generated dataset metadata;
- changes the CLI's command interface, the evaluator image/sandbox contract,
  or the generated dataset metadata schema in a way other tooling depends on.

If the answer is **yes**, use the "Architecture-level change" section of the
PR template to describe the change and justify why it's necessary — what
alternative you considered, and why a narrower, local change would not do.
Reviewers will weight these PRs more heavily; expect a slower review than a
task-package or bug-fix PR.

**An architecture-level change must also update the figure.**
`docs/ARCHITECTURE.md`, `docs/DATASET.md`, and `docs/EVALUATION.md` each show a
figure of the blocks and the boundaries. Two TikZ files draw every figure:
`docs/assets/dataset-pipeline.tex` and `docs/assets/evaluation-flow.tex`. If
your change adds, removes, renames, or reroutes a block, an edge, or a boundary
in a figure, edit the related file. Then regenerate the PDF, the SVG, and the
PNG. Each document has an "Update the diagram" section with the exact commands.
Correct the text that describes the figure. Commit the `.tex` file, the PDF,
the SVG, and the PNG in the same PR.

If you are not sure whether your change qualifies, say so in the PR and
describe what boundary or block you touched — err on the side of flagging
it.

## Handoff

Summarize changed files, the behavioral or policy impact, and the exact
checks run. Call out expensive checks not run, generated files that may
need refreshing, and any remaining source or security risk.
