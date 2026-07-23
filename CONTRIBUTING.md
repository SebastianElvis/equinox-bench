# Contributing

This project evaluates offline agents that translate natural-language
descriptions of concurrent and distributed protocols into TLA+ or PlusCal.
Correctness, reproducibility, provenance, and evaluator isolation matter more
than source-level similarity — please read `docs/ARTIFACT-FIRST-DATASET.md`,
`docs/SOURCE-ADMISSION.md`, `docs/TASK-STATE.md`, `docs/CURATOR_GUIDE.md`,
`docs/SCORING.md`, and `docs/SECURITY.md` before curating tasks or touching
the evaluator. `docs/ARCHITECTURE.md` has a diagram and walkthrough of how
the pieces fit together.

## Getting started

- Python 3.12+ and [`uv`](https://docs.astral.sh/uv/) are required.
- Install dependencies: `uv sync --extra dev`.
- Run tools and tests through `uv run`, e.g. `uv run pytest tests/test_breadth.py`.
- Fetch the pinned TLA+ Tools 1.7.4 JAR with `./scripts/fetch-tools` when a
  test or command needs TLC (or point `TLAPLUS_JAR` at an existing copy).

## Before opening a PR

- Run the narrowest relevant test while iterating, then run `uv run pytest`
  before finishing a broad Python change.
- Validate any breadth-task package you touched:
  `uv run tlabench validate-breadth-task breadth-tasks/<task>/breadth-task.yaml`.
- Regenerate JSON schemas after changing their Pydantic models:
  `uv run ./scripts/export-schemas`, and commit the resulting diff.
- Do not launch broad model-checking, calibration, or container runs unless
  the change requires them — these are intentionally expensive. State
  clearly in the PR description which expensive checks were skipped.
- Regenerate any registry you changed the inputs of through its documented
  builder script (e.g. `registry/semantic-readiness.yaml` via
  `scripts/build_semantic_readiness_inventory.py`). Never hand-edit a
  generated registry.

## Change rules

- Preserve an executable upstream TLA+/PlusCal transition system. Never
  invent protocol transitions, invariants, repairs, or finite bounds to make
  a source qualify.
- Treat `breadth-tasks/<task>/upstream/` as byte-for-byte imported artifacts.
  Do not reformat or hand-edit them.
- Keep source commits immutable and complete; new dependencies need pinned
  revisions, exact paths, hashes, and license records.
- Preserve fail-closed validation — missing, stale, ambiguous, or
  unsupported evidence stays an error, not a permissive default.
- Keep lifecycle axes distinct: a syntax/smoke pass is not semantic
  correctness, exact-source identity is not calibration, and infrastructure
  failures are not protocol failures.
- Prefer small, reviewable changes. Add or update tests for behavior changes
  and avoid unrelated cleanup in the same patch.
- Follow the existing Python style: type annotations, `pathlib.Path`,
  deterministic ordering, explicit validation errors, and UTF-8 text I/O.

## Security and privacy

- Run untrusted submissions only through the provided network-disabled
  container sandbox.
- Never expose or mount private checks in an agent-generation environment.
- Public output must not leak private TLC traces, hidden module names,
  private evaluator paths, credentials, tokens, or local machine details.
- Do not weaken hash, path-traversal, symlink-escape, resource-limit, or
  redaction checks.

## Architecture-level changes

Most PRs are local: a new task package, a bug fix, a test, a doc update.
Some PRs instead change how the system's major blocks relate to each other —
see `docs/ARCHITECTURE.md` for what those blocks are (curation, task
package, agent sandbox, evaluator, calibration gate, registries, scoring).

**Your PR description must say whether it contains an architecture-level
change.** As a guide, a change is architecture-level if it does any of the
following:

- changes a trust boundary (what the agent-under-test can see or reach, what
  the evaluator sandbox can access, network isolation, credential handling);
- changes what crosses a module boundary or in which direction (new data
  flowing from the evaluator back into curation, a new producer/consumer of
  an existing registry, a new stage inserted into the pipeline);
- changes the meaning, required fields, or independence of a task-state axis
  (source readiness, diagnostics, mechanical binding, exact-source identity,
  calibration, official-score eligibility);
- changes the calibration gate itself (required checks, reviewer count,
  what evidence can satisfy a check, fail-closed vs. permissive defaults);
- changes the CLI's command surface, the evaluator image/sandbox contract,
  or a generated registry's schema in a way other tooling depends on.

If the answer is **yes**, use the "Architecture-level change" section of the
PR template to describe the change and justify why it's necessary — what
alternative you considered, and why a narrower, local change would not do.
Reviewers will weight these PRs more heavily; expect a slower review than a
task-package or bug-fix PR.

If you are not sure whether your change qualifies, say so in the PR and
describe what boundary or block you touched — err on the side of flagging
it.

## Handoff

Summarize changed files, the behavioral or policy impact, and the exact
checks run. Call out expensive checks not run, generated artifacts that may
need refreshing, and any remaining provenance, security, or calibration
risk.
