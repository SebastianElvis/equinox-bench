"""Apply evaluators to saved candidates that a generation run already wrote.

This is the second stage of the evaluation system. It reads a result directory, not a
dataset plan. It never starts an agent, so it can run while a generation batch
is still going, after it, or months later when a new evaluator exists.

The stage is CPU bound, so `--jobs` decides how many evaluators run at once.
A build probe runs one TLC worker, so `auto` gives one job per host CPU. The
behavior evaluator process holds a host lock and runs one at a time whatever `--jobs`
says, because concurrent behavior evaluations contend for local TLC liveness
and RMI resources.

The stage derives no benchmark score. A build probe is a bounded execution
check and the behavior evaluator process compares against the private source adapter, so every
record here sets `official_pass` and `behavior_score` to `None`.
"""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Literal, Sequence

from ..dataset import select_task_records, task_manifest_path
from ..executor import REPOSITORY, AgentLimits, resolve_tool_jar
from ..io import sha256_file
from ..models import StrictModel
from ..report.runs import read_json
from ..tla.probe import (
    DEFAULT_TIMEOUT_SECONDS,
    diagnose_task_candidate,
    pinned_toolchain,
)
from ..task_package import package_root_from_manifest
from .records import (
    EvalKind,
    EvalRecord,
    StaleEvaluation,
    submission_dir,
    submission_digest,
    terminal_eval_record,
    write_eval_record,
)
from ..report.checks import CheckSummary, summarize_checks
from .scheduler import map_ordered
from .evaluator_process import (
    BEHAVIOR_CONFIG_PATH,
    SOURCE_ADAPTER_PATH,
    run_behavior_evaluator,
)

DEFAULT_DATASET_METADATA = Path("dataset/metadata.yaml")


class EvaluationOutcome(StrictModel):
    """What the batch did with one run and one evaluator."""

    run_id: str
    task_id: str
    evaluator: EvalKind
    status: Literal[
        "completed",
        "skipped_terminal",
        "skipped_no_candidate",
        "skipped_not_applicable",
        "evaluator_error",
    ]
    error: str | None = None
    official_pass: None = None
    behavior_score: None = None


class EvaluationBatch(StrictModel):
    """One pass of one or more evaluators over a result directory.

    `summary` is the point of the stage: after the evaluators run, the same
    command reports what the result directory now says. An operator needs no
    second command to see the answer.
    """

    schema_version: Literal["2.0"] = "2.0"
    kind: Literal["task_agent_evaluation_batch"] = "task_agent_evaluation_batch"
    diagnostic_only: bool = True
    evaluators: list[EvalKind]
    run_count: int
    completed_count: int
    skipped_count: int
    evaluator_error_count: int
    outcomes: list[EvaluationOutcome]
    summary: CheckSummary
    official_pass: None = None
    behavior_score: None = None


class DiscoveredRun(StrictModel):
    """One saved generation run that the batch can evaluate."""

    run_id: str
    task_id: str
    run_dir: str
    manifest_path: str
    submission: str


class _ManifestIndex:
    """Map a task ID to its manifest path, and build the map only if asked.

    Building the map validates the whole dataset, which hashes every task
    manifest. A results tree written after generation started stamping
    `task_manifest` never needs it, and an evaluator must still work when the
    dataset moved on. So the batch pays for the index only when a record
    does not name its own manifest.
    """

    def __init__(self, metadata_path: Path) -> None:
        self._metadata_path = metadata_path
        self._index: dict[str, str] | None = None

    def get(self, task_id: str) -> str | None:
        if self._index is None:
            _, tasks = select_task_records(REPOSITORY, self._metadata_path)
            self._index = {
                task_id: task_manifest_path(task_id).as_posix()
                for task_id, _ in tasks
            }
        return self._index.get(task_id)


def _safe_manifest_path(value: str, *, source: Path) -> str:
    """Accept a task manifest path only when it stays inside the repository.

    A result directory can come from another host, so the manifest name in a
    run record is untrusted input. The evaluator opens this path and mounts
    the repository for it, and it must not be able to reach the private
    evaluator data or anything outside the dataset.
    """

    pure = PurePosixPath(value)
    if pure.is_absolute() or ".." in pure.parts:
        raise ValueError(f"unsafe task manifest in {source}: {value}")
    resolved = (REPOSITORY / pure).resolve()
    try:
        resolved.relative_to(REPOSITORY)
    except ValueError as exc:
        raise ValueError(
            f"task manifest escapes the repository in {source}: {value}"
        ) from exc
    if not resolved.is_file():
        raise ValueError(f"task manifest does not exist for {source}: {value}")
    return pure.as_posix()


def discover_runs(
    results_root: Path,
    *,
    metadata_path: Path | None = None,
    run_ids: Sequence[str] = (),
) -> tuple[list[DiscoveredRun], list[EvaluationOutcome]]:
    """Find every saved run below `results_root`, in deterministic order.

    A run that the batch cannot read becomes a reported failure for that run
    alone. One unreadable record must not discard the work that every other
    run in the tree still needs, and a batch that is still generating writes
    records while this walk reads them.
    """

    results_root = results_root.resolve()
    if not results_root.is_dir():
        raise ValueError(f"results directory does not exist: {results_root}")
    index = _ManifestIndex(
        metadata_path or REPOSITORY / DEFAULT_DATASET_METADATA
    )
    wanted = set(run_ids)
    discovered: list[DiscoveredRun] = []
    failures: list[EvaluationOutcome] = []
    for path in sorted(results_root.glob("*/run.json")):
        run_dir = path.parent
        run_id = run_dir.name
        task_id = "unknown-task"
        try:
            record = read_json(path)
            raw_run_id = record.get("run_id")
            raw_task_id = record.get("task_id")
            if not isinstance(raw_run_id, str) or not isinstance(raw_task_id, str):
                raise ValueError(f"run record lacks run_id or task_id: {path}")
            run_id, task_id = raw_run_id, raw_task_id
            if wanted and run_id not in wanted:
                continue
            manifest = record.get("task_manifest")
            if not isinstance(manifest, str) or not manifest:
                manifest = index.get(task_id)
            if not manifest:
                raise ValueError(
                    f"cannot resolve a task manifest for {task_id} in {path}; "
                    "the task is absent from the dataset metadata"
                )
            discovered.append(
                DiscoveredRun(
                    run_id=run_id,
                    task_id=task_id,
                    run_dir=str(run_dir),
                    manifest_path=_safe_manifest_path(manifest, source=path),
                    submission=str(submission_dir(run_dir, record)),
                )
            )
        except (OSError, ValueError) as exc:
            failures.append(
                EvaluationOutcome(
                    run_id=run_id,
                    task_id=task_id,
                    evaluator=EvalKind.BUILD_PROBE,
                    status="evaluator_error",
                    error=str(exc),
                )
            )
    seen = [run.run_id for run in discovered]
    if len(seen) != len(set(seen)):
        raise ValueError("result directory contains duplicate run IDs")
    unknown = sorted(wanted - set(seen))
    if unknown:
        raise ValueError("run ID is absent from the results: " + ", ".join(unknown))
    return discovered, failures


def _build_probe_verdict(
    run: DiscoveredRun,
    *,
    limits: AgentLimits,
    tool_jar: Path | None,
    timeout_seconds: int,
) -> dict[str, Any]:
    """Apply the build probe to one saved candidate."""

    toolchain = pinned_toolchain(resolve_tool_jar(tool_jar))
    manifest = REPOSITORY / run.manifest_path
    return diagnose_task_candidate(
        manifest,
        Path(run.submission),
        toolchain,
        package_root=package_root_from_manifest(manifest),
        timeout_seconds=timeout_seconds,
    )


def _behavior_verdict(
    run: DiscoveredRun,
    *,
    limits: AgentLimits,
    image: str,
    timeout_seconds: int,
) -> dict[str, Any]:
    return run_behavior_evaluator(
        manifest_path=run.manifest_path,
        candidate=Path(run.submission),
        image=image,
        limits=limits,
        timeout_seconds=timeout_seconds,
    )


def _behavior_applicable(run: DiscoveredRun) -> bool:
    task_dir = package_root_from_manifest(REPOSITORY / run.manifest_path)
    return all(
        (task_dir / name).is_file()
        for name in (SOURCE_ADAPTER_PATH, BEHAVIOR_CONFIG_PATH)
    )


VerdictRunner = Callable[..., dict[str, Any]]


def evaluate_runs(
    results_root: Path,
    *,
    evaluators: Sequence[EvalKind],
    metadata_path: Path | None = None,
    run_ids: Sequence[str] = (),
    limits: AgentLimits | None = None,
    jobs: int | None = None,
    tool_jar: Path | None = None,
    diagnostic_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    behavior_image: str = "tla-agent-bench:behavior-current",
    behavior_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    refresh: bool = False,
    build_probe_runner: VerdictRunner = _build_probe_verdict,
    behavior_runner: VerdictRunner = _behavior_verdict,
) -> EvaluationBatch:
    """Run the requested evaluators over every saved candidate.

    The batch is idempotent. An evaluator that already wrote a record for the
    same candidate does not run again unless `refresh` is set. A record that
    scored a different candidate is stale and fails the run rather than
    reporting an old verdict for a new candidate.
    """

    if not evaluators:
        raise ValueError("at least one evaluator is required")
    ordered_evaluators = [kind for kind in EvalKind if kind in set(evaluators)]
    limits = limits or AgentLimits()

    # The build probe reads the recorded TLA+ Tools JAR. Hash it once, before the pool,
    # and only when a probe is actually requested. The digest is provenance
    # for the record; the runner itself reports a missing JAR as its error.
    jar_digest: str | None = None
    if EvalKind.BUILD_PROBE in ordered_evaluators:
        try:
            jar_digest = sha256_file(resolve_tool_jar(tool_jar))
        except OSError:
            jar_digest = None

    runs, discovery_failures = discover_runs(
        results_root,
        metadata_path=metadata_path,
        run_ids=run_ids,
    )

    def _apply(
        run: DiscoveredRun,
        kind: EvalKind,
        digest: str,
    ) -> EvaluationOutcome:
        run_dir = Path(run.run_dir)
        if kind is EvalKind.BEHAVIOR and not _behavior_applicable(run):
            return EvaluationOutcome(
                run_id=run.run_id,
                task_id=run.task_id,
                evaluator=kind,
                status="skipped_not_applicable",
            )
        if not refresh and terminal_eval_record(
            run_dir, kind, submission_sha256=digest
        ):
            return EvaluationOutcome(
                run_id=run.run_id,
                task_id=run.task_id,
                evaluator=kind,
                status="skipped_terminal",
            )
        started = datetime.now(UTC)
        verdict: dict[str, Any] | None = None
        error: str | None = None
        try:
            if kind is EvalKind.BUILD_PROBE:
                verdict = build_probe_runner(
                    run,
                    limits=limits,
                    tool_jar=tool_jar,
                    timeout_seconds=diagnostic_timeout_seconds,
                )
            else:
                verdict = behavior_runner(
                    run,
                    limits=limits,
                    image=behavior_image,
                    timeout_seconds=behavior_timeout_seconds,
                )
        except (
            OSError,
            RuntimeError,
            ValueError,
            subprocess.SubprocessError,
        ) as exc:
            error = str(exc)
        finished = datetime.now(UTC)
        write_eval_record(
            run_dir,
            EvalRecord(
                evaluator=kind,
                run_id=run.run_id,
                task_id=run.task_id,
                submission_sha256=digest,
                started_at=started.isoformat(),
                finished_at=finished.isoformat(),
                duration_seconds=(finished - started).total_seconds(),
                status="completed" if error is None else "evaluator_error",
                evaluator_image=(
                    behavior_image if kind is EvalKind.BEHAVIOR else None
                ),
                tool_jar_sha256=(
                    jar_digest if kind is EvalKind.BUILD_PROBE else None
                ),
                verdict=verdict,
                error=error,
            ),
        )
        return EvaluationOutcome(
            run_id=run.run_id,
            task_id=run.task_id,
            evaluator=kind,
            status="completed" if error is None else "evaluator_error",
            error=error,
        )

    def _evaluate(run: DiscoveredRun) -> list[EvaluationOutcome]:
        """Apply every requested evaluator to one candidate.

        One worker owns one run, so the candidate is digested once and two
        evaluators for the same run never race over it.
        """

        try:
            if not Path(run.submission).is_dir():
                return [
                    EvaluationOutcome(
                        run_id=run.run_id,
                        task_id=run.task_id,
                        evaluator=kind,
                        status="skipped_no_candidate",
                    )
                    for kind in ordered_evaluators
                ]
            digest = submission_digest(Path(run.submission))
            return [
                _apply(run, kind, digest) for kind in ordered_evaluators
            ]
        except (OSError, StaleEvaluation, ValueError) as exc:
            return [
                EvaluationOutcome(
                    run_id=run.run_id,
                    task_id=run.task_id,
                    evaluator=kind,
                    status="evaluator_error",
                    error=str(exc),
                )
                for kind in ordered_evaluators
            ]

    # A run the batch could not read is reported, not dropped. It must reach
    # the exit code, or an operator would read "no evaluator errors" from a
    # batch that skipped part of the tree.
    outcomes = discovery_failures + [
        outcome
        for group in map_ordered(runs, _evaluate, jobs=jobs)
        for outcome in group
    ]
    return EvaluationBatch(
        evaluators=ordered_evaluators,
        run_count=len(runs),
        completed_count=sum(item.status == "completed" for item in outcomes),
        skipped_count=sum(
            item.status.startswith("skipped_") for item in outcomes
        ),
        evaluator_error_count=sum(
            item.status == "evaluator_error" for item in outcomes
        ),
        outcomes=outcomes,
        summary=summarize_checks(results_root),
    )


__all__ = [
    "DEFAULT_DATASET_METADATA",
    "DiscoveredRun",
    "EvaluationOutcome",
    "EvaluationBatch",
    "discover_runs",
    "evaluate_runs",
    "read_eval_record",
]
