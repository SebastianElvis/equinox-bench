# Repository instructions

## Project

TLA-AgentBench evaluates offline agents that translate natural-language
descriptions of concurrent and distributed protocols into TLA+ or PlusCal.
Correctness, reproducibility, provenance, and evaluator isolation are more
important than source-level similarity.

Use the current policy documents as the source of truth:

- `docs/ARTIFACT-FIRST-DATASET.md` for dataset strategy.
- `docs/SOURCE-ADMISSION.md` and `docs/BREADTH_TASK_SCHEMA.md` for source and
  breadth-task requirements.
- `docs/TASK-STATE.md` for lifecycle semantics.
- `docs/CURATOR_GUIDE.md`, `docs/SCORING.md`, and `docs/SECURITY.md` for
  curation, scoring, and trust-boundary rules.

The long pilot history in `README.md` is historical context, not current
policy.

## Environment and commands

- The project requires Python 3.12 or newer and uses `uv`.
- Install development dependencies with `uv sync --extra dev`.
- Run Python tools and tests through `uv run`.
- Fetch the pinned TLA+ Tools 1.7.4 JAR with `./scripts/fetch-tools` when a
  test or command needs TLC. `TLAPLUS_JAR` may point to an existing copy.
- Run the narrowest relevant test while iterating, for example:
  `uv run pytest tests/test_breadth.py`.
- Before finishing a broad Python change, run `uv run pytest`.
- Validate a breadth package with
  `uv run tlabench validate-breadth-task breadth-tasks/<task>/breadth-task.yaml`.
- Regenerate JSON schemas after changing their Pydantic models with
  `uv run ./scripts/export-schemas`, and commit the matching schema changes.

Some TLC and Docker checks are intentionally expensive. Do not launch broad
model-checking, calibration, or container runs unless the change requires
them. State clearly when validation was limited to focused tests.

## Repository layout

- `src/tla_agent_bench/`: Python package, CLI, schemas, validation, runners,
  scoring, and statistics.
- `tests/`: pytest suite; keep tests focused and deterministic.
- `breadth-tasks/<task>/`: imported upstream artifact plus benchmark metadata,
  prompt, and semantic evidence.
- `registry/`: source, slate, readiness, and calibration registries.
- `scripts/`: deterministic generation, audit, promotion, and maintenance
  commands.
- `schemas/`: generated JSON schemas.
- `docs/`: current policy documents.
- `calibration/`: generated calibration gold-probe evidence.
- `docker/`: network-disabled evaluator image and sandbox configuration.
- `results/`: generated or frozen evaluation evidence.

## Documentation style

Write all documentation (README, docs/, code comments, commit messages) in
Simplified Technical English (ASD-STE100, https://www.asd-ste100.org/).
Follow these rules:

- Write short sentences. Use one idea per sentence.
- Use active voice. Name the actor.
- Use simple verb tenses: simple present, simple past, simple future.
- Use approved, consistent terms. Do not use two different words for the
  same thing.
- Avoid long noun strings. Add articles and prepositions for clarity.
- Write instructions as direct commands ("Run the tests", not "The tests
  should be run" or "You may want to run the tests").
- Keep lists and tables simple. Do not nest more than one level.

## Change rules

- Preserve an executable upstream TLA+/PlusCal transition system. Never invent
  protocol transitions, invariants, repairs, or finite bounds to make a source
  qualify.
- Treat files under `breadth-tasks/<task>/upstream/` as byte-for-byte imported
  artifacts. Do not reformat or hand-edit them. Re-import from the exact pinned
  revision and update manifest paths and hashes through the supported workflow.
- Keep source commits immutable and complete. New dependencies need pinned
  revisions, exact paths, hashes, and license records.
- Do not edit generated readiness registries or frozen evidence casually.
  Change their inputs, run the documented builder, and review the resulting
  diff. In particular, regenerate `registry/semantic-readiness.yaml` with
  `uv run python scripts/build_semantic_readiness_inventory.py`.
- Preserve fail-closed validation. Missing, stale, ambiguous, or unsupported
  evidence should remain an error rather than receiving a permissive default.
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
- Public output must not leak private TLC traces, hidden module names, private
  evaluator paths, credentials, tokens, or local machine details.
- Do not weaken hash, path-traversal, symlink-escape, resource-limit, or
  redaction checks.

## Task-package work

- Read the task's `breadth-task.yaml`, prompt, rationale, source documentation,
  and semantic contract before changing it.
- Keep prompt language source-grounded without leaking TLA+ fragments,
  protocol names, citations, or distinctive upstream identifiers into scored
  prompts.
- Keep `RATIONALE.md`, smoke evidence, semantic contracts, observable
  interfaces, trace bases, and calibration records consistent with the task
  manifest and source hashes.
- Use one TLC process by default for curator evidence; parallel TLC processes
  can contend for local liveness/RMI resources.
- A failed golden run is a dataset defect to investigate, not a candidate
  failure to suppress.

## Handoff

Summarize changed files, the behavioral or policy impact, and the exact checks
run. Call out expensive checks not run, generated artifacts that may need
refreshing, and any remaining provenance, security, or calibration risk.
