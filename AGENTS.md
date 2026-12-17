# Repository instructions

## Project

EQUINOX evaluates offline agents that translate natural-language
descriptions of concurrent and distributed protocols into TLA+.
Correctness, reproducibility, source records, and evaluator isolation are more
important than source-level similarity.

Use the current policy documents as the source of truth:

- `CONTRIBUTING.md` for the contribution rules. Read it before you make a
  change. It tells you which checks to run, when a change is
  architecture-level, and what such a change must include.
- `docs/ARCHITECTURE.md` for the blocks, the boundaries, and the two
  workflows.
- `docs/DATASET.md` for dataset strategy, source and task requirements,
  dataset-suitability properties, and curation rules.
- `docs/EVALUATION.md` for scoring, trust-boundary, and evaluator-image rules.
- `docs/LIMITATIONS.md` for every open limitation and what closes it.
- `REPRODUCE.md` for the claim-to-command map that an artifact reviewer runs.

## Environment and commands

- The project requires Python 3.12 or newer and uses `uv`.
- Install development dependencies with `uv sync --extra dev`.
- Run Python tools and tests through `uv run`.
- Fetch the pinned TLA+ Tools 1.7.4 JAR with `./scripts/fetch-tools` when a
  test or command needs TLC. `TLAPLUS_JAR` may point to an existing copy.
- Build the SANY exporter with `./scripts/build-sany-shim` after you fetch the
  JAR. It needs a JDK. Many tests fail without it.
- Run the narrowest relevant test while iterating, for example:
  `uv run pytest tests/test_intake.py`.
- Before finishing a broad Python change, run `uv run pytest`.
- Validate a task package with
  `uv run tlabench validate dataset/tasks/<task>`.

Some TLC and Docker checks are intentionally expensive. Do not launch broad
model-checking or container runs unless the change requires
them. State clearly when validation was limited to focused tests.

## Repository layout

- `src/tla_toolkit/`: the shared TLA+ reader. It parses TLA+ through SANY and
  runs the pinned TLA+ Tools. It holds no benchmark policy, so both other
  packages import it.
- `src/tla_agent_bench/`: Python package and the `tlabench` CLI. The command
  set follows the paper: `validate`, `score`, `run`, `resume`, `summarize`,
  `export`, `release`. The flat modules hold the public task schema
  (`models.py`), the dataset index (`dataset.py`), task package intake
  (`intake.py`), and shared file helpers (`io.py`).
- `src/tla_agent_bench/run/`: the run modes. Every mode shares one workflow.
  `scored` applies the evaluator, `diagnostic` applies the build probe only, and
  `batch` plans and executes many diagnostic runs. `evaluate` applies
  evaluators to saved candidates and reports the result, `records` holds the
  record contract between the stages, and `scheduler` resolves job
  counts. `reconcile` settles every planned run of one campaign, `finalize`
  rebuilds and audits that campaign's public record set, and `campaign` runs
  the whole finalization, including the two steps that other packages own.
- `src/tla_agent_bench/executor/`: agent CLI invocation, workspace staging,
  and budget supervision.
- `src/tla_agent_bench/report/`: aggregate finished runs. One reader settles
  run eligibility for every aggregation. `checks` classifies a diagnostic run
  as pass, fail, or excluded; its check names are the build probe's, not the
  five scored checks G1 to G5. `tlabench release` runs every export step, so
  no export has its own command. This package writes records, never a figure
  or a table.
- `src/tla_agent_bench/tla/`: build and probe behavior graphs for one task.
- `src/tla_agent_bench/evaluator/`: private scoring and the private evaluator
  schema. The rest of the evaluation system imports it only through
  `tla_agent_bench.evaluator`.
- `src/data_analysis/`: the paper analysis and the `tlaanalysis` command. It turns
  the audited records into the paper macros, tables, and figures. One module
  answers one question: `families` for the protocol split, `structure` for the
  candidate modules, `inventory` for the source tables, `macros` for every
  printed number, and `figures` for the artwork. The paper source is in a
  separate repository. That repository copies the macros and tables from
  `records/` and builds its figures with this package. No
  product code depends on it. Keep it apart from `report/`, which the
  command-line interface needs.
- `src/tla_dataset_curator/`: source import, source record checks, and dataset
  property derivation. `commands` adds the derivation
  and calibration commands to `tlacurator`. `build_probe` adds the commands
  that report whether a task builds and runs; they derive no benchmark score.
- `tests/`: pytest suite; keep tests focused and deterministic.
- `dataset/`: generated metadata and all task packages.
- `scripts/`: toolchain setup only. A script fetches a tool or builds a tool.
  It holds no derivation, export, analysis, or campaign logic. Such logic
  belongs in `src/`.
- `docs/`: current policy documents.
- `docker/`: network-disabled evaluator image and sandbox configuration.
- `results/`: generated or saved evaluation records.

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

- Preserve an executable source TLA+/PlusCal transition system. Never invent
  protocol transitions, invariants, repairs, or finite bounds to satisfy a
  suitability check.
- Treat files under `dataset/tasks/<task>/upstream/` as byte-for-byte imported
  source files. Do not reformat or hand-edit them. Re-import from the exact pinned
  revision and update manifest paths and hashes through the supported workflow.
- Keep source commits immutable and complete. New dependencies need pinned
  revisions, exact paths, hashes, and license records.
- Do not edit the generated dataset metadata by hand. Run
  `uv run tlacurator sync`.
- Preserve explicit-error validation. Missing, stale, ambiguous, or unsupported
  records should remain an error rather than receiving a permissive default.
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
- Public output must not leak private TLC traces, hidden module names, private
  evaluator paths, credentials, tokens, or local machine details.
- Do not weaken hash, path-traversal, symlink-escape, resource-limit, or
  redaction checks.

## Task-package work

- Read the task's `README.md`, `task-input/`, hidden manifest, source
  documentation, and source adapter before changing it.
- Keep prompt language source-grounded without leaking TLA+ fragments,
  protocol names, citations, or distinctive source identifiers into scored
  prompts.
- Keep `README.md`, bounded-execution records, source adapters, observable
  interfaces, and finite configurations consistent with the task manifest and
  source hashes.
- Use one TLC process by default for curator records; parallel TLC processes
  can contend for local liveness/RMI resources.
- Score submissions one at a time. Every check timeout is a wall-clock value, so
  a concurrent scoring container reports a false infrastructure error.
- A reference candidate that fails is a dataset defect to investigate, not a
  candidate failure to suppress. When no submission passes a task, examine the
  prompt and the task package before you call the task hard.

## Handoff

Summarize changed files, the behavioral or policy impact, and the exact checks
run. Call out expensive checks not run, generated files that may need
refreshing, and any remaining source record or security risk.
