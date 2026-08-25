from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping

from pydantic import Field

from ..dataset import PropertyName, select_task_records, task_manifest_path
from ..io import sha256_file
from ..executor import (
    DEFAULT_MODELS,
    REPOSITORY,
    AgentKind,
    AgentLimits,
)
from ..models import DatasetPropertyState, StrictModel
from .diagnostic import TaskAgentRunResult, run_task_agent
from .scheduler import map_ordered
from .evaluator_process import BEHAVIOR_CONFIG_PATH, SOURCE_ADAPTER_PATH


DEFAULT_DATASET_METADATA = Path("dataset/metadata.yaml")


class EvaluatorName(StrEnum):
    """Stable names for post-generation evaluator profiles."""

    SIMPLE = "simple"
    BEHAVIOR = "behavior"


@dataclass(frozen=True)
class EvaluatorProfile:
    """Which tasks one evaluator can score.

    A profile selects tasks before a paid run starts. It dispatches nothing:
    `tlabench evaluate` applies every evaluator after generation.
    """

    name: EvaluatorName
    selection_policy: Literal["property_filter"]
    required_files: tuple[str, ...] = ()


EVALUATOR_PROFILES = MappingProxyType(
    {
        EvaluatorName.SIMPLE: EvaluatorProfile(
            name=EvaluatorName.SIMPLE,
            selection_policy="property_filter",
        ),
        EvaluatorName.BEHAVIOR: EvaluatorProfile(
            name=EvaluatorName.BEHAVIOR,
            selection_policy="property_filter",
            required_files=(SOURCE_ADAPTER_PATH, BEHAVIOR_CONFIG_PATH),
        ),
    }
)


def evaluator_profile(
    evaluator: EvaluatorName | str | None = None,
) -> EvaluatorProfile:
    """Resolve a named evaluator profile."""

    requested = EvaluatorName(evaluator or EvaluatorName.SIMPLE)
    return EVALUATOR_PROFILES[requested]


class PlannedRun(StrictModel):
    """One resumable agent/seed/task run in deterministic execution order."""

    task_id: str
    manifest_path: str
    agent: AgentKind
    model: str
    run_seed: int
    run_id: str
    result_path: str
    terminal_run_exists: bool
    evaluator: EvaluatorName
    official_pass: None = None
    behavior_score: None = None


class TaskBatchPlan(StrictModel):
    schema_version: Literal["4.0", "5.0"] = "5.0"
    kind: Literal["task_agent_batch_plan"] = "task_agent_batch_plan"
    diagnostic_only: bool = True
    selection_policy: Literal["property_filter"]
    dataset_metadata_path: str
    dataset_metadata_sha256: str
    property_requirements: dict[PropertyName, DatasetPropertyState]
    dataset_task_count: int = Field(ge=0)
    selected_task_count: int = Field(ge=0)
    run_count: int = Field(ge=0)
    agent: AgentKind
    model: str
    seeds: list[int]
    limit: int | None
    requested_task_ids: list[str]
    evaluator: EvaluatorName
    shard_count: int = Field(ge=1)
    shard_index: int = Field(ge=0)
    unsharded_selected_task_count: int = Field(ge=0)
    runs: list[PlannedRun]
    official_pass: None = None
    behavior_score: None = None


class BatchRunOutcome(StrictModel):
    task_id: str
    run_id: str
    evaluator: EvaluatorName
    status: Literal[
        "completed",
        "skipped_terminal",
        "orchestration_error",
    ]
    run_json: str
    eligible_for_official_score: bool | None = None
    error: str | None = None
    official_pass: None = None
    behavior_score: None = None


class TaskBatchResult(StrictModel):
    """The record of one batch execution.

    `outcomes` always follows plan order. Concurrent runs finish in host
    timing order, so the executor places every outcome by its plan index and
    a concurrent batch produces the same record as a serial one.
    """

    schema_version: Literal["4.0", "5.0"] = "5.0"
    kind: Literal["task_agent_batch_execution"] = (
        "task_agent_batch_execution"
    )
    diagnostic_only: bool = True
    dataset_metadata_sha256: str
    property_requirements: dict[PropertyName, DatasetPropertyState]
    run_count: int
    completed_count: int
    skipped_terminal_count: int
    orchestration_error_count: int
    outcomes: list[BatchRunOutcome]
    official_pass: None = None
    behavior_score: None = None


AgentRunner = Callable[..., TaskAgentRunResult]

def _safe_repository_path(path: Path, *, label: str) -> str:
    try:
        relative = path.resolve().relative_to(REPOSITORY).as_posix()
    except ValueError as exc:
        raise ValueError(f"{label} must be inside the repository") from exc
    pure = PurePosixPath(relative)
    if not relative or ".." in pure.parts:
        raise ValueError(f"unsafe {label}: {path}")
    return relative


def _load_selection(
    metadata_path: Path,
    requirements: Mapping[PropertyName, DatasetPropertyState],
) -> tuple[int, list[dict[str, Any]]]:
    metadata, selected = select_task_records(
        REPOSITORY,
        metadata_path,
        requirements,
    )
    return (
        len(metadata.tasks),
        [
            {
                "task_id": task_id,
                "manifest_path": task_manifest_path(task_id).as_posix(),
                **task.model_dump(mode="json"),
            }
            for task_id, task in selected
        ],
    )


def _terminal_run(path: Path, run: PlannedRun) -> dict[str, Any] | None:
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"run record is not a file: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid existing run record {path}: {exc}") from exc
    expected = {
        "run_id": run.run_id,
        "task_id": run.task_id,
        "agent": run.agent.value,
        "model": run.model,
        "run_seed": run.run_seed,
    }
    mismatches = [
        key for key, value in expected.items() if payload.get(key) != value
    ]
    if mismatches:
        raise ValueError(
            f"existing run record does not match run {run.run_id}: "
            + ", ".join(mismatches)
        )
    if not isinstance(payload.get("finished_at"), str) or not isinstance(
        payload.get("termination_reason"), str
    ):
        raise ValueError(f"existing run record is not terminal: {path}")
    try:
        validated = TaskAgentRunResult.model_validate(payload)
    except ValueError as exc:
        raise ValueError(f"invalid task run schema {path}: {exc}") from exc
    return validated.model_dump(mode="json")


def parse_seeds(value: str) -> list[int]:
    """Parse a deterministic, de-duplicated comma-separated seed schedule."""

    seeds: list[int] = []
    for raw in value.split(","):
        raw = raw.strip()
        if not raw:
            raise ValueError("--seeds must be a comma-separated list of integers")
        try:
            seed = int(raw)
        except ValueError as exc:
            raise ValueError(f"invalid run seed: {raw}") from exc
        if seed < 1:
            raise ValueError("run seeds must be positive integers")
        if seed not in seeds:
            seeds.append(seed)
    if not seeds:
        raise ValueError("at least one run seed is required")
    return seeds


def parse_property_requirements(
    values: list[str],
) -> dict[PropertyName, DatasetPropertyState]:
    """Parse repeated PROPERTY=STATE filters."""

    requirements: dict[PropertyName, DatasetPropertyState] = {}
    for value in values:
        name_text, separator, state_text = value.partition("=")
        if not separator:
            raise ValueError("--require must use PROPERTY=STATE")
        try:
            name = PropertyName(name_text)
        except ValueError as exc:
            raise ValueError(f"unknown dataset property: {name_text}") from exc
        try:
            state = DatasetPropertyState(state_text)
        except ValueError as exc:
            raise ValueError(f"unknown dataset property state: {state_text}") from exc
        if name in requirements and requirements[name] is not state:
            raise ValueError(f"conflicting --require values for {name.value}")
        requirements[name] = state
    return requirements


def plan_task_batch(
    *,
    metadata_path: Path = REPOSITORY / DEFAULT_DATASET_METADATA,
    property_requirements: Mapping[
        PropertyName, DatasetPropertyState
    ] | None = None,
    result_root: Path,
    agent: AgentKind,
    model: str | None = None,
    seeds: list[int] | None = None,
    limit: int | None = None,
    task_ids: list[str] | None = None,
    evaluator: EvaluatorName | str | None = None,
    shard_count: int = 1,
    shard_index: int = 0,
) -> TaskBatchPlan:
    """Build a dry, resumable plan from a dataset property filter."""

    if limit is not None and limit < 1:
        raise ValueError("--limit must be positive")
    if shard_count < 1:
        raise ValueError("--shard-count must be positive")
    if shard_index < 0 or shard_index >= shard_count:
        raise ValueError(
            "--shard-index must be zero-based and less than --shard-count"
        )
    profile = evaluator_profile(evaluator)
    seeds = seeds or [1]
    if any(seed < 1 for seed in seeds) or len(seeds) != len(set(seeds)):
        raise ValueError("seeds must be unique positive integers")
    task_ids = task_ids or []
    if len(task_ids) != len(set(task_ids)):
        raise ValueError("duplicate --task-id")
    model = model or DEFAULT_MODELS[agent]
    property_requirements = dict(property_requirements or {})
    dataset_task_count, filtered_tasks = _load_selection(
        metadata_path,
        property_requirements,
    )

    known: dict[str, dict[str, Any]] = {}
    for row in filtered_tasks:
        task_id = row.get("task_id")
        manifest = row.get("manifest_path")
        if not isinstance(task_id, str) or not isinstance(manifest, str):
            raise ValueError("selected tasks require task_id and manifest_path")
        if task_id in known:
            raise ValueError(f"duplicate selected task_id: {task_id}")
        known[task_id] = row

    unknown = [task_id for task_id in task_ids if task_id not in known]
    if unknown:
        raise ValueError(
            "task ID does not match the property filter: " + ", ".join(unknown)
        )
    selected = (
        [row for row in filtered_tasks if row["task_id"] in set(task_ids)]
        if task_ids
        else filtered_tasks
    )
    if limit is not None:
        selected = selected[:limit]
    if profile.required_files:
        unavailable = []
        for row in selected:
            task_dir = PurePosixPath(row["manifest_path"]).parent.parent
            if not all(
                (REPOSITORY / task_dir / name).is_file()
                for name in profile.required_files
            ):
                unavailable.append(row["task_id"])
        if unavailable:
            raise ValueError(
                "selected task(s) lack required evaluator files: "
                + ", ".join(unavailable)
            )
    unsharded_selected_task_count = len(selected)
    selected = [
        row
        for position, row in enumerate(selected)
        if position % shard_count == shard_index
    ]

    result_root = result_root.resolve()
    runs: list[PlannedRun] = []
    for row in selected:
        for seed in seeds:
            run_id = f"{row['task_id']}-{agent.value}-seed{seed}-task"
            destination = result_root / run_id
            run_json = destination / "run.json"
            probe = PlannedRun(
                task_id=row["task_id"],
                manifest_path=row["manifest_path"],
                agent=agent,
                model=model,
                run_seed=seed,
                run_id=run_id,
                result_path=str(run_json),
                terminal_run_exists=False,
                evaluator=profile.name,
            )
            terminal = _terminal_run(run_json, probe)
            runs.append(
                probe.model_copy(update={"terminal_run_exists": terminal is not None})
            )

    return TaskBatchPlan(
        selection_policy=profile.selection_policy,
        dataset_metadata_path=_safe_repository_path(
            metadata_path,
            label="dataset metadata",
        ),
        dataset_metadata_sha256=sha256_file(metadata_path),
        property_requirements=property_requirements,
        dataset_task_count=dataset_task_count,
        selected_task_count=len(selected),
        run_count=len(runs),
        agent=agent,
        model=model,
        seeds=seeds,
        limit=limit,
        requested_task_ids=task_ids,
        evaluator=profile.name,
        shard_count=shard_count,
        shard_index=shard_index,
        unsharded_selected_task_count=unsharded_selected_task_count,
        runs=runs,
    )


def execute_task_batch(
    plan: TaskBatchPlan,
    *,
    result_root: Path,
    limits: AgentLimits,
    effort: str | None = None,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    diagnostic_timeout_seconds: int,
    behavior_image: str = "tla-agent-bench:behavior-current",
    behavior_timeout_seconds: int = 120,
    agent_runner: AgentRunner = run_task_agent,
    jobs: int | None = None,
) -> TaskBatchResult:
    """Generate one candidate for each run. Apply no evaluator.

    `tlabench evaluate` scores the saved candidates afterward. Keeping the
    two stages apart lets an operator re-score without paying for generation
    again, and lets each stage pick its own concurrency.

    `jobs` bounds how many agents run at once. An agent waits on a remote
    model service, so many can wait at the same time.
    """

    if jobs is not None and jobs < 1:
        raise ValueError("jobs must be at least one")
    result_root = result_root.resolve()
    profile = evaluator_profile(plan.evaluator)
    for run in plan.runs:
        if run.evaluator is not profile.name:
            raise ValueError(
                f"run {run.run_id} evaluator does not match batch profile"
            )

    def _run_planned(run: PlannedRun) -> BatchRunOutcome:
        run_json = result_root / run.run_id / "run.json"
        try:
            existing = _terminal_run(run_json, run)
            if existing is None:
                result = agent_runner(
                    REPOSITORY / run.manifest_path,
                    result_root,
                    agent=run.agent,
                    model=run.model,
                    effort=effort,
                    run_seed=run.run_seed,
                    limits=limits,
                    tool_jar=tool_jar,
                    evaluator_image=evaluator_image,
                )
                payload = result.model_dump(mode="json")
                status = "completed"
            else:
                payload = existing
                status = "skipped_terminal"

            return BatchRunOutcome(
                task_id=run.task_id,
                run_id=run.run_id,
                evaluator=profile.name,
                status=status,
                run_json=str(run_json),
                eligible_for_official_score=payload.get(
                    "eligible_for_official_score"
                ),
            )
        except (
            OSError,
            RuntimeError,
            ValueError,
            subprocess.SubprocessError,
        ) as exc:
            return BatchRunOutcome(
                task_id=run.task_id,
                run_id=run.run_id,
                evaluator=profile.name,
                status="orchestration_error",
                run_json=str(run_json),
                error=str(exc),
            )

    outcomes = map_ordered(plan.runs, _run_planned, jobs=jobs)

    return TaskBatchResult(
        dataset_metadata_sha256=plan.dataset_metadata_sha256,
        property_requirements=plan.property_requirements,
        run_count=len(outcomes),
        completed_count=sum(item.status == "completed" for item in outcomes),
        skipped_terminal_count=sum(
            item.status == "skipped_terminal" for item in outcomes
        ),
        orchestration_error_count=sum(
            item.status == "orchestration_error" for item in outcomes
        ),
        outcomes=outcomes,
    )
