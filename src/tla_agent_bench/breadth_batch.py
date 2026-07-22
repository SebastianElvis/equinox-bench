from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Any, Callable, Literal, Mapping

import yaml
from pydantic import Field

from .agents import DEFAULT_MODELS, AgentKind, AgentLimits
from .breadth_agents import BreadthAgentRunResult, run_breadth_agent
from .host_lock import exclusive_host_probe_lock
from .models import StrictModel


REPOSITORY = Path(__file__).resolve().parents[2]
DEFAULT_SLATE = Path("registry/scored-slate.yaml")
SEMANTIC_CONTRACT = "semantic-contract.yaml"
SEMANTIC_CONFIG = "semantic-small.cfg"


class EvaluatorName(StrEnum):
    """Stable names for post-generation evaluator profiles."""

    SIMPLE = "simple"
    SEMANTIC = "semantic"


@dataclass(frozen=True)
class EvaluatorProfile:
    """Data needed to plan and dispatch one evaluator profile.

    Agent supervision is intentionally absent. Every profile uses the same
    agent runner; profiles only control task eligibility and post-processing.
    """

    name: EvaluatorName
    selection_policy: Literal[
        "committed_scored_slate_all_tasks_diagnostic",
        "committed_scored_slate_with_semantic_contract",
    ]
    required_sidecars: tuple[str, ...] = ()
    result_filename: str | None = None
    runs_post_agent: bool = False


EVALUATOR_PROFILES = MappingProxyType(
    {
        EvaluatorName.SIMPLE: EvaluatorProfile(
            name=EvaluatorName.SIMPLE,
            selection_policy="committed_scored_slate_all_tasks_diagnostic",
        ),
        EvaluatorName.SEMANTIC: EvaluatorProfile(
            name=EvaluatorName.SEMANTIC,
            selection_policy="committed_scored_slate_with_semantic_contract",
            required_sidecars=(SEMANTIC_CONTRACT, SEMANTIC_CONFIG),
            result_filename="semantic-small.json",
            runs_post_agent=True,
        ),
    }
)


def evaluator_profile(
    evaluator: EvaluatorName | str | None = None,
    *,
    semantic: bool | None = None,
) -> EvaluatorProfile:
    """Resolve a named profile, including the old semantic boolean API."""

    requested = EvaluatorName(evaluator or EvaluatorName.SIMPLE)
    if semantic is not None:
        legacy = EvaluatorName.SEMANTIC if semantic else EvaluatorName.SIMPLE
        if evaluator is not None and requested is not legacy:
            raise ValueError("evaluator conflicts with legacy semantic setting")
        requested = legacy
    return EVALUATOR_PROFILES[requested]


class BatchSlot(StrictModel):
    """One resumable agent/seed/task slot in deterministic execution order."""

    task_id: str
    manifest_path: str
    agent: AgentKind
    model: str
    run_seed: int
    run_id: str
    result_path: str
    terminal_run_exists: bool
    evaluator: EvaluatorName
    evaluator_result_exists: bool
    # Kept in result schemas for readers written before evaluator profiles.
    semantic_requested: bool
    semantic_result_exists: bool
    official_pass: None = None
    semantic_score: None = None


class BreadthBatchPlan(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["breadth_agent_batch_plan"] = "breadth_agent_batch_plan"
    diagnostic_only: bool = True
    selection_policy: Literal[
        "committed_scored_slate_all_tasks_diagnostic",
        "committed_scored_slate_with_semantic_contract",
    ]
    execution_order: Literal["sequential"] = "sequential"
    slate_path: str
    slate_version: str
    committed_scored_task_count: int = Field(ge=0)
    committed_contract_mapped_task_count: int = Field(ge=0)
    selected_task_count: int = Field(ge=0)
    slot_count: int = Field(ge=0)
    agent: AgentKind
    model: str
    seeds: list[int]
    limit: int | None
    requested_task_ids: list[str]
    evaluator: EvaluatorName
    shard_count: int = Field(ge=1)
    shard_index: int = Field(ge=0)
    unsharded_selected_task_count: int = Field(ge=0)
    # Kept in result schemas for readers written before evaluator profiles.
    semantic_requested: bool
    slots: list[BatchSlot]
    official_pass: None = None
    semantic_score: None = None


class BatchSlotOutcome(StrictModel):
    task_id: str
    run_id: str
    evaluator: EvaluatorName
    status: Literal[
        "completed",
        "skipped_terminal",
        "orchestration_error",
    ]
    run_json: str
    evaluator_result_json: str | None = None
    semantic_json: str | None = None
    eligible_for_official_score: bool | None = None
    error: str | None = None
    official_pass: None = None
    semantic_score: None = None


class BreadthBatchResult(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    kind: Literal["breadth_agent_batch_execution"] = (
        "breadth_agent_batch_execution"
    )
    diagnostic_only: bool = True
    execution_order: Literal["sequential"] = "sequential"
    slot_count: int
    completed_count: int
    skipped_terminal_count: int
    orchestration_error_count: int
    outcomes: list[BatchSlotOutcome]
    official_pass: None = None
    semantic_score: None = None


AgentRunner = Callable[..., BreadthAgentRunResult]
SemanticRunner = Callable[..., dict[str, Any]]
EvaluatorRunner = SemanticRunner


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


def _safe_repository_path(path: Path, *, label: str) -> str:
    try:
        relative = path.resolve().relative_to(REPOSITORY).as_posix()
    except ValueError as exc:
        raise ValueError(f"{label} must be inside the repository") from exc
    pure = PurePosixPath(relative)
    if not relative or ".." in pure.parts:
        raise ValueError(f"unsafe {label}: {path}")
    return relative


def _git_show(path: str) -> bytes:
    completed = subprocess.run(
        ["git", "show", f"HEAD:{path}"],
        cwd=REPOSITORY,
        check=False,
        capture_output=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"cannot read committed {path}: {detail}")
    return completed.stdout


def _git_has(path: str) -> bool:
    completed = subprocess.run(
        ["git", "cat-file", "-e", f"HEAD:{path}"],
        cwd=REPOSITORY,
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return completed.returncode == 0


def _load_committed_slate(slate_path: Path) -> tuple[str, list[dict[str, Any]]]:
    relative = _safe_repository_path(slate_path, label="slate")
    try:
        payload = yaml.safe_load(_git_show(relative))
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid committed slate YAML: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("tasks"), list):
        raise ValueError("committed slate must contain a tasks list")
    version = payload.get("slate_version")
    if not isinstance(version, str) or not version:
        raise ValueError("committed slate is missing slate_version")
    return version, payload["tasks"]


def _terminal_run(path: Path, slot: BatchSlot) -> dict[str, Any] | None:
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"run record is not a file: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid existing run record {path}: {exc}") from exc
    expected = {
        "run_id": slot.run_id,
        "task_id": slot.task_id,
        "agent": slot.agent.value,
        "model": slot.model,
        "run_seed": slot.run_seed,
    }
    mismatches = [
        key for key, value in expected.items() if payload.get(key) != value
    ]
    if mismatches:
        raise ValueError(
            f"existing run record does not match slot {slot.run_id}: "
            + ", ".join(mismatches)
        )
    if not isinstance(payload.get("finished_at"), str) or not isinstance(
        payload.get("termination_reason"), str
    ):
        raise ValueError(f"existing run record is not terminal: {path}")
    try:
        validated = BreadthAgentRunResult.model_validate(payload)
    except ValueError as exc:
        raise ValueError(f"invalid breadth run schema {path}: {exc}") from exc
    return validated.model_dump(mode="json")


def _terminal_semantic(path: Path) -> bool:
    if not path.exists():
        return False
    if not path.is_file():
        raise ValueError(f"semantic result is not a file: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid existing semantic result {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"existing semantic result is not an object: {path}")
    if (
        payload.get("official_pass") is not None
        or payload.get("semantic_score") is not None
    ):
        raise ValueError(
            f"diagnostic semantic result claims a benchmark score: {path}"
        )
    semantic_pass = payload.get("semantic_pass")
    if semantic_pass is not None and not isinstance(semantic_pass, bool):
        raise ValueError(f"invalid semantic_pass in existing result: {path}")
    return True


def plan_breadth_batch(
    *,
    slate_path: Path = REPOSITORY / DEFAULT_SLATE,
    result_root: Path,
    agent: AgentKind,
    model: str | None = None,
    seeds: list[int] | None = None,
    limit: int | None = None,
    task_ids: list[str] | None = None,
    evaluator: EvaluatorName | str | None = None,
    semantic: bool | None = None,
    shard_count: int = 1,
    shard_index: int = 0,
) -> BreadthBatchPlan:
    """Build a dry, resumable plan from the committed scored slate.

    Simple diagnostic runs include every scored task. Semantic runs remain
    fail-closed and include only tasks with committed contract and config
    sidecars.
    """

    if limit is not None and limit < 1:
        raise ValueError("--limit must be positive")
    if shard_count < 1:
        raise ValueError("--shard-count must be positive")
    if shard_index < 0 or shard_index >= shard_count:
        raise ValueError(
            "--shard-index must be zero-based and less than --shard-count"
        )
    profile = evaluator_profile(evaluator, semantic=semantic)
    seeds = seeds or [1]
    if any(seed < 1 for seed in seeds) or len(seeds) != len(set(seeds)):
        raise ValueError("seeds must be unique positive integers")
    task_ids = task_ids or []
    if len(task_ids) != len(set(task_ids)):
        raise ValueError("duplicate --task-id")
    model = model or DEFAULT_MODELS[agent]
    slate_version, slate = _load_committed_slate(slate_path)

    known: dict[str, dict[str, Any]] = {}
    mapped: list[dict[str, Any]] = []
    for row in slate:
        if not isinstance(row, dict):
            raise ValueError("each committed slate task must be an object")
        task_id = row.get("task_id")
        manifest = row.get("manifest_path")
        if not isinstance(task_id, str) or not isinstance(manifest, str):
            raise ValueError("slate tasks require task_id and manifest_path")
        if task_id in known:
            raise ValueError(f"duplicate slate task_id: {task_id}")
        known[task_id] = row
        if not _git_has(manifest):
            raise ValueError(
                f"scored task manifest is not committed: {manifest}"
            )
        task_dir = str(PurePosixPath(manifest).parent)
        semantic_required = [
            f"{task_dir}/{name}" for name in EVALUATOR_PROFILES[
                EvaluatorName.SEMANTIC
            ].required_sidecars
        ]
        if all(_git_has(path) for path in semantic_required):
            mapped.append(row)

    unknown = [task_id for task_id in task_ids if task_id not in known]
    if unknown:
        raise ValueError("unknown scored task ID(s): " + ", ".join(unknown))
    eligible = mapped if profile.required_sidecars else slate
    if profile.required_sidecars:
        mapped_ids = {row["task_id"] for row in mapped}
        unavailable = [task_id for task_id in task_ids if task_id not in mapped_ids]
        if unavailable:
            raise ValueError(
                "task ID(s) lack committed semantic contract/config sidecars: "
                + ", ".join(unavailable)
            )
    selected = (
        [row for row in eligible if row["task_id"] in set(task_ids)]
        if task_ids
        else eligible
    )
    if limit is not None:
        selected = selected[:limit]
    unsharded_selected_task_count = len(selected)
    selected = [
        row
        for position, row in enumerate(selected)
        if position % shard_count == shard_index
    ]

    result_root = result_root.resolve()
    slots: list[BatchSlot] = []
    for row in selected:
        for seed in seeds:
            run_id = f"{row['task_id']}-{agent.value}-seed{seed}-breadth"
            destination = result_root / run_id
            run_json = destination / "run.json"
            evaluator_result_exists = bool(
                profile.result_filename
                and _terminal_semantic(destination / profile.result_filename)
            )
            probe = BatchSlot(
                task_id=row["task_id"],
                manifest_path=row["manifest_path"],
                agent=agent,
                model=model,
                run_seed=seed,
                run_id=run_id,
                result_path=str(run_json),
                terminal_run_exists=False,
                evaluator=profile.name,
                evaluator_result_exists=evaluator_result_exists,
                semantic_requested=profile.name is EvaluatorName.SEMANTIC,
                semantic_result_exists=(
                    evaluator_result_exists
                    if profile.name is EvaluatorName.SEMANTIC
                    else False
                ),
            )
            terminal = _terminal_run(run_json, probe)
            slots.append(
                probe.model_copy(update={"terminal_run_exists": terminal is not None})
            )

    return BreadthBatchPlan(
        selection_policy=profile.selection_policy,
        slate_path=_safe_repository_path(slate_path, label="slate"),
        slate_version=slate_version,
        committed_scored_task_count=len(slate),
        committed_contract_mapped_task_count=len(mapped),
        selected_task_count=len(selected),
        slot_count=len(slots),
        agent=agent,
        model=model,
        seeds=seeds,
        limit=limit,
        requested_task_ids=task_ids,
        evaluator=profile.name,
        shard_count=shard_count,
        shard_index=shard_index,
        unsharded_selected_task_count=unsharded_selected_task_count,
        semantic_requested=profile.name is EvaluatorName.SEMANTIC,
        slots=slots,
    )


def run_semantic_sidecar(
    *,
    slot: BatchSlot,
    candidate: Path,
    output: Path,
    image: str,
    limits: AgentLimits,
    timeout_seconds: int,
) -> dict[str, Any]:
    """Run the semantic checker in a networkless evaluator container."""

    manifest = REPOSITORY / slot.manifest_path
    task_dir = manifest.parent
    contract = task_dir / SEMANTIC_CONTRACT
    config = task_dir / SEMANTIC_CONFIG
    command = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--cpus",
        str(limits.cpus),
        "--memory",
        f"{limits.memory_gb}g",
        "-v",
        f"{REPOSITORY}:/workspace:ro",
        "-v",
        f"{candidate.resolve()}:/candidate:ro",
        image,
        "evaluate-breadth-semantics",
        f"/workspace/{slot.manifest_path}",
        "/candidate",
        f"/workspace/{contract.relative_to(REPOSITORY).as_posix()}",
        f"/workspace/{config.relative_to(REPOSITORY).as_posix()}",
        "--root",
        f"/workspace/{task_dir.relative_to(REPOSITORY).as_posix()}",
        "--timeout-seconds",
        str(timeout_seconds),
    ]
    with exclusive_host_probe_lock():
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds + 30,
        )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(
            f"semantic sidecar returned invalid JSON "
            f"(exit {completed.returncode}): {detail}"
        ) from exc
    if completed.returncode not in {0, 2}:
        raise RuntimeError(
            f"semantic sidecar failed with exit {completed.returncode}: "
            f"{completed.stderr.strip()}"
        )
    if (
        payload.get("official_pass") is not None
        or payload.get("semantic_score") is not None
    ):
        raise RuntimeError("semantic sidecar must not claim a benchmark score")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return payload


def execute_breadth_batch(
    plan: BreadthBatchPlan,
    *,
    result_root: Path,
    limits: AgentLimits,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    diagnostic_timeout_seconds: int,
    semantic_image: str = "tla-agent-bench:semantic-current",
    semantic_timeout_seconds: int = 120,
    agent_runner: AgentRunner = run_breadth_agent,
    semantic_runner: SemanticRunner = run_semantic_sidecar,
    evaluator_runners: Mapping[EvaluatorName, EvaluatorRunner] | None = None,
) -> BreadthBatchResult:
    """Execute slots sequentially without deriving any benchmark score.

    Candidate generation always uses the same supervised agent runner. The
    selected profile may dispatch a separate post-agent evaluator runner.
    """

    outcomes: list[BatchSlotOutcome] = []
    result_root = result_root.resolve()
    profile = evaluator_profile(plan.evaluator)
    runners: dict[EvaluatorName, EvaluatorRunner] = {
        EvaluatorName.SEMANTIC: semantic_runner,
    }
    if evaluator_runners:
        runners.update(evaluator_runners)
    for slot in plan.slots:
        if slot.evaluator is not profile.name:
            raise ValueError(
                f"slot {slot.run_id} evaluator does not match batch profile"
            )
        run_json = result_root / slot.run_id / "run.json"
        evaluator_json = (
            result_root / slot.run_id / profile.result_filename
            if profile.result_filename
            else None
        )
        try:
            existing = _terminal_run(run_json, slot)
            if existing is None:
                result = agent_runner(
                    REPOSITORY / slot.manifest_path,
                    result_root,
                    agent=slot.agent,
                    model=slot.model,
                    run_seed=slot.run_seed,
                    limits=limits,
                    tool_jar=tool_jar,
                    evaluator_image=evaluator_image,
                    diagnostic_timeout_seconds=diagnostic_timeout_seconds,
                )
                payload = result.model_dump(mode="json")
                status = "completed"
            else:
                payload = existing
                status = "skipped_terminal"

            if (
                profile.runs_post_agent
                and evaluator_json is not None
                and not _terminal_semantic(evaluator_json)
            ):
                candidate = result_root / slot.run_id / "workspace/submission"
                if not (candidate / "Solution.tla").is_file():
                    raise RuntimeError(
                        f"{profile.name.value} evaluator requested but candidate "
                        f"Solution.tla is missing: {candidate}"
                    )
                runner = runners.get(profile.name)
                if runner is None:
                    raise RuntimeError(
                        f"no runner registered for evaluator {profile.name.value}"
                    )
                runner(
                    slot=slot,
                    candidate=candidate,
                    output=evaluator_json,
                    image=semantic_image,
                    limits=limits,
                    timeout_seconds=semantic_timeout_seconds,
                )
            outcomes.append(
                BatchSlotOutcome(
                    task_id=slot.task_id,
                    run_id=slot.run_id,
                    evaluator=profile.name,
                    status=status,
                    run_json=str(run_json),
                    evaluator_result_json=(
                        str(evaluator_json) if evaluator_json else None
                    ),
                    semantic_json=(
                        str(evaluator_json)
                        if profile.name is EvaluatorName.SEMANTIC
                        else None
                    ),
                    eligible_for_official_score=payload.get(
                        "eligible_for_official_score"
                    ),
                )
            )
        except (
            OSError,
            RuntimeError,
            ValueError,
            subprocess.SubprocessError,
        ) as exc:
            outcomes.append(
                BatchSlotOutcome(
                    task_id=slot.task_id,
                    run_id=slot.run_id,
                    evaluator=profile.name,
                    status="orchestration_error",
                    run_json=str(run_json),
                    evaluator_result_json=(
                        str(evaluator_json) if evaluator_json else None
                    ),
                    semantic_json=(
                        str(evaluator_json)
                        if profile.name is EvaluatorName.SEMANTIC
                        else None
                    ),
                    error=str(exc),
                )
            )

    return BreadthBatchResult(
        slot_count=len(outcomes),
        completed_count=sum(item.status == "completed" for item in outcomes),
        skipped_terminal_count=sum(
            item.status == "skipped_terminal" for item in outcomes
        ),
        orchestration_error_count=sum(
            item.status == "orchestration_error" for item in outcomes
        ),
        outcomes=outcomes,
    )
