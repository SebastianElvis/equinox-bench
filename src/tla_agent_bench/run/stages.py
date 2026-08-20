"""The scored evaluation as named stages that resume from what is on disk.

`batch` already plans and resumes the diagnostic mode. The scored mode had no
equivalent, so a scored evaluation was one long call and everything after it
was ad hoc: re-scoring an archived submission, or re-deriving the reported
rates, meant a separate script with its own rules. Those scripts disagreed with
the evaluation system once, and the wrong denominator reached a paper.

This module names the four stages of a scored evaluation and lets a caller run
any contiguous range of them:

    plan      select tasks and expand one planned_run for each task and seed
    generate  run the agent for each planned_run, and save its submission
    score     apply the evaluator to each saved submission
    report    aggregate every run record into the reported rates

Each stage is idempotent and reads its input from the result root, so
`--from score` re-scores archived submissions without regenerating them, and
`--from report` re-derives every number from records alone. Generation and
scoring stay separate here, which is what makes a re-score possible; `scored`
still offers the combined single-run entry point.

No stage invents a rule. Selection reuses the dataset index, eligibility reuses
`scored`, and the aggregation reuses `report.pilot`.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Callable, Literal

import yaml
from pydantic import Field, model_validator

from ..evaluator import (
    SandboxFailure,
    ValidationFailure,
    redact_result,
    resolve_control_image,
    resolve_evaluator_image,
    score_in_docker,
    validate_submission,
    validate_task_package,
)
from ..executor import (
    REPOSITORY,
    AgentKind,
    AgentLimits,
    accounting_budget_compliant,
    get_executor,
)
from ..io import sha256_file
from ..models import StrictModel
from ..scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    evaluator_code_sha256,
    scored_profile_sha256,
)
from ..task_package import (
    BEHAVIOR_CONFIG,
    BOUNDED_BEHAVIOR_COMPARISON,
    SOURCE_ADAPTER,
    package_root_from_manifest,
)
from ..report.pilot import REPORTED_K, summarize_pilot
from .scheduler import map_ordered
from ..report.runs import RESOURCE_TERMINATIONS, read_json
from .records import submission_dir
from .batch import DEFAULT_DATASET_METADATA, _load_selection
from .scored import AgentRunResult, _official_eligibility, run_agent
from .workflow import run_id_for, write_run_payload


class Stage(StrEnum):
    """The four stages, in the order a full evaluation runs them."""

    PLAN = "plan"
    GENERATE = "generate"
    SCORE = "score"
    REPORT = "report"


#: Stage order. A range is a contiguous slice of this tuple.
STAGE_ORDER: tuple[Stage, ...] = (
    Stage.PLAN,
    Stage.GENERATE,
    Stage.SCORE,
    Stage.REPORT,
)


def stage_range(start: Stage, through: Stage) -> tuple[Stage, ...]:
    """Return the contiguous stages from `start` through `through`."""

    first = STAGE_ORDER.index(start)
    last = STAGE_ORDER.index(through)
    if last < first:
        raise ValueError(f"--through {through} runs before --from {start}")
    return STAGE_ORDER[first : last + 1]


class PlannedScoredRun(StrictModel):
    """One planned run for one task and one seed."""

    task_id: str
    manifest_path: str
    agent: AgentKind
    model: str
    reasoning_effort: Literal["low", "medium", "high", "max"]
    run_seed: int
    run_id: str


class ScoredPlan(StrictModel):
    """A dry, resumable plan. It carries no score and claims none."""

    schema_version: Literal["4.0"] = "4.0"
    kind: Literal["scored_evaluation_plan"] = "scored_evaluation_plan"
    dataset_metadata_path: str
    dataset_metadata_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    agent: AgentKind
    model: str
    reasoning_effort: Literal["low", "medium", "high", "max"]
    seeds: list[int]
    behavior_suitability_required: bool = False
    evaluator_profile_sha256: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{64}$",
    )
    evaluator_rootfs_sha256: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{64}$",
    )
    evaluator_runtime_sha256: str | None = Field(
        default=None,
        pattern=r"^[0-9a-f]{64}$",
    )
    task_ids: list[str]
    runs: list[PlannedScoredRun]

    @model_validator(mode="after")
    def validate_run_configurations(self) -> ScoredPlan:
        """Require each run to use the configuration at the plan root."""

        expected = (self.agent, self.model, self.reasoning_effort)
        binding = (
            self.evaluator_profile_sha256,
            self.evaluator_rootfs_sha256,
            self.evaluator_runtime_sha256,
        )
        has_complete_binding = all(binding)
        has_any_binding = any(binding)
        if has_any_binding and not has_complete_binding:
            raise ValueError(
                "an evaluator binding must include the profile, rootfs, "
                "and runtime digests"
            )
        if self.behavior_suitability_required and not has_complete_binding:
            raise ValueError(
                "a behavior-suitability plan must bind one evaluator profile"
            )
        for run in self.runs:
            actual = (run.agent, run.model, run.reasoning_effort)
            if actual != expected:
                raise ValueError(
                    f"planned run {run.run_id} does not match the plan "
                    "configuration"
                )
        return self


@dataclass(frozen=True)
class StageOutcome:
    """What one stage did, in counts a caller can print or assert on."""

    stage: Stage
    ran: int = 0
    reused: int = 0
    failed: int = 0
    detail: dict[str, Any] | None = None


def _run_id(task_id: str, agent: AgentKind, seed: int) -> str:
    return run_id_for(task_id, agent, seed)


def _task_root(planned_run: PlannedScoredRun) -> Path:
    """Return the task package directory that holds this run manifest.

    The plan records the manifest file, because the dataset index addresses a
    task by its manifest. The generate and score stages both need the package
    directory that contains it.

    A canonical manifest sits at `<package>/hidden-eval-data/manifest.yaml`, so
    the parent directory is the hidden data and not the package.
    `package_root_from_manifest` reads both that layout and a standalone one.
    """

    return package_root_from_manifest(REPOSITORY / planned_run.manifest_path)


def _strict_evaluator_image_attestation(
    records: list[dict[str, Any]],
) -> tuple[str, str, str]:
    """Return the one image attestation that all controls share."""

    attestations: set[tuple[str, str, str]] = set()
    for item in records:
        task_root = package_root_from_manifest(
            REPOSITORY / item["manifest_path"]
        )
        evidence = yaml.safe_load(
            (task_root / BOUNDED_BEHAVIOR_COMPARISON).read_text(
                encoding="utf-8"
            )
        )
        profile = (
            evidence.get("provenance", {}).get(
                "evaluator_profile_sha256"
            )
            if isinstance(evidence, dict)
            else None
        )
        rootfs = (
            evidence.get("provenance", {}).get(
                "evaluator_image_rootfs_sha256"
            )
            if isinstance(evidence, dict)
            else None
        )
        runtime = (
            evidence.get("provenance", {}).get(
                "evaluator_image_runtime_sha256"
            )
            if isinstance(evidence, dict)
            else None
        )
        if not all(
            isinstance(value, str) and len(value) == 64
            for value in (profile, rootfs, runtime)
        ):
            raise ValueError(
                f"{item['task_id']} has no evaluator profile attestation"
            )
        attestations.add((profile, rootfs, runtime))
    if len(attestations) != 1:
        raise ValueError("strict tasks do not bind one common evaluator image")
    return attestations.pop()


def plan_scored_evaluation(
    *,
    metadata_path: Path = REPOSITORY / DEFAULT_DATASET_METADATA,
    agent: AgentKind,
    model: str | None = None,
    effort: str | None = None,
    seeds: list[int] | None = None,
    task_ids: list[str] | None = None,
    require_behavior_suitability: bool = False,
) -> ScoredPlan:
    """Select scored tasks and make one planned run for each task and seed.

    A scored task is one that reproduces its source result inside the
    declared budget and carries a prompt with an observable interface. The
    source module is the scoring reference, so no separate evaluator record
    accepts a task. `_load_selection` applies the dataset property filter, so the
    plan cannot select a task the index does not mark as ready for scoring.
    """

    seeds = sorted(seeds or [1])
    if any(seed < 1 for seed in seeds) or len(seeds) != len(set(seeds)):
        raise ValueError("seeds must be unique positive integers")
    executor = get_executor(agent, model=model, effort=effort)
    model = executor.model
    reasoning_effort = executor.effort

    from ..dataset import PropertyName
    from ..models import DatasetPropertyState

    # One property selects a task. The bounded-execution probe reads the
    # imported source files and the observable interface, and it records a
    # digest of each, so it cannot report `satisfied` unless `source_record`
    # and `task_definition` are also satisfied. Filtering on those two as well
    # removes nothing, and a silent filter that removes nothing hides the
    # dependency. Select on bounded execution and then assert the other two, so
    # a package that ever breaks the containment raises instead of vanishing.
    _, selected = _load_selection(
        metadata_path,
        {PropertyName.BOUNDED_EXECUTION: DatasetPropertyState.SATISFIED},
    )
    if require_behavior_suitability:
        selected = [
            item
            for item in selected
            if item["properties"][
                PropertyName.BOUNDED_BEHAVIOR_COMPARISON.value
            ]["state"]
            == DatasetPropertyState.SATISFIED.value
        ]
    elif not task_ids:
        selected = [
            item
            for item in selected
            if item["properties"][
                PropertyName.BOUNDED_BEHAVIOR_COMPARISON.value
            ]["state"]
            != DatasetPropertyState.NOT_SATISFIED.value
        ]
    implied = (PropertyName.SOURCE_RECORD, PropertyName.TASK_DEFINITION)
    for item in selected:
        unmet = sorted(
            name.value
            for name in implied
            if item["properties"][name.value]["state"]
            != DatasetPropertyState.SATISFIED.value
        )
        if unmet:
            raise ValueError(
                f"{item['task_id']} satisfies bounded execution but not "
                + ", ".join(unmet)
            )
    records_with_reference = []
    for item in selected:
        task_root = package_root_from_manifest(
            REPOSITORY / item["manifest_path"]
        )
        contract_path = task_root / SOURCE_ADAPTER
        config_path = task_root / BEHAVIOR_CONFIG
        if contract_path.is_file() and config_path.is_file():
            contract = yaml.safe_load(
                contract_path.read_text(encoding="utf-8")
            )
            if not isinstance(contract, dict) or not contract.get(
                "source_variables"
            ):
                continue
            records_with_reference.append(item)
    wanted = set(task_ids or [])
    records = sorted(
        [
            item
            for item in records_with_reference
            if not wanted or item["task_id"] in wanted
        ],
        key=lambda item: item["task_id"],
    )
    missing = wanted - {item["task_id"] for item in records}
    if missing:
        raise ValueError(
            "requested tasks are not ready for scoring: " + ", ".join(sorted(missing))
        )

    evaluator_profile_sha256: str | None = None
    evaluator_rootfs_sha256: str | None = None
    evaluator_runtime_sha256: str | None = None
    if require_behavior_suitability:
        (
            evaluator_profile_sha256,
            evaluator_rootfs_sha256,
            evaluator_runtime_sha256,
        ) = _strict_evaluator_image_attestation(records)

    runs = [
        PlannedScoredRun(
            task_id=item["task_id"],
            manifest_path=item["manifest_path"],
            agent=agent,
            model=model,
            reasoning_effort=reasoning_effort,
            run_seed=seed,
            run_id=_run_id(item["task_id"], agent, seed),
        )
        for item in records
        for seed in seeds
    ]
    return ScoredPlan(
        dataset_metadata_path=str(metadata_path),
        dataset_metadata_sha256=sha256_file(metadata_path),
        agent=agent,
        model=model,
        reasoning_effort=reasoning_effort,
        seeds=seeds,
        behavior_suitability_required=require_behavior_suitability,
        evaluator_profile_sha256=evaluator_profile_sha256,
        evaluator_rootfs_sha256=evaluator_rootfs_sha256,
        evaluator_runtime_sha256=evaluator_runtime_sha256,
        task_ids=sorted(item["task_id"] for item in records),
        runs=runs,
    )


def validate_frozen_plan(
    frozen: ScoredPlan,
    *,
    metadata_path: Path = REPOSITORY / DEFAULT_DATASET_METADATA,
    agent: AgentKind,
    model: str | None,
    effort: str | None,
    seeds: list[int] | None,
) -> ScoredPlan:
    """Validate one frozen plan without using its checkout-specific path."""

    current = plan_scored_evaluation(
        metadata_path=metadata_path,
        agent=agent,
        model=model,
        effort=effort,
        seeds=seeds,
        task_ids=frozen.task_ids,
        require_behavior_suitability=frozen.behavior_suitability_required,
    )
    if (
        not frozen.behavior_suitability_required
        and frozen.evaluator_profile_sha256 is not None
    ):
        current = current.model_copy(
            update={
                "evaluator_profile_sha256": frozen.evaluator_profile_sha256,
                "evaluator_rootfs_sha256": frozen.evaluator_rootfs_sha256,
                "evaluator_runtime_sha256": frozen.evaluator_runtime_sha256,
            }
        )
    frozen_identity = frozen.model_dump(exclude={"dataset_metadata_path"})
    current_identity = current.model_dump(exclude={"dataset_metadata_path"})
    if frozen_identity != current_identity:
        raise ValueError(
            "the existing plan differs from the current task contracts"
        )
    return frozen


def _terminal_generation(path: Path, planned_run: PlannedScoredRun) -> dict[str, Any] | None:
    """Return an existing terminal record for this planned run, or nothing.

    A record that names a different run is an error. A changed plan cannot
    silently reuse another run.
    """

    if not path.is_file():
        return None
    payload = read_json(path)
    expected = {
        "task_id": planned_run.task_id,
        "agent": planned_run.agent.value,
        "model": planned_run.model,
        "reasoning_effort": planned_run.reasoning_effort,
        "run_seed": planned_run.run_seed,
    }
    mismatch = [key for key, value in expected.items() if payload.get(key) != value]
    if mismatch:
        raise ValueError(
            f"existing run record does not match planned run {planned_run.run_id}: "
            + ", ".join(sorted(mismatch))
        )
    if not isinstance(payload.get("termination_reason"), str):
        raise ValueError(f"existing run record is not terminal: {path}")
    return payload


def _discard_partial_run(destination: Path) -> None:
    """Remove a result directory that holds no terminal record.

    An interrupted run leaves its directory behind without `run.json`.
    `workflow.open_run` refuses to reuse an existing directory, so that leftover
    stops every later resume. A directory with no terminal record names no
    finished run, so removing it loses no measurement. A directory that does
    hold a record never reaches here, because the caller reuses it first.
    """

    if not destination.exists():
        return
    if (destination / "run.json").exists():
        raise ValueError(f"refusing to discard a run record: {destination}")
    shutil.rmtree(destination)


AgentRunner = Callable[..., AgentRunResult]


def run_generate_stage(
    plan: ScoredPlan,
    *,
    result_root: Path,
    limits: AgentLimits,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    agent_runner: AgentRunner = run_agent,
    jobs: int = 1,
) -> StageOutcome:
    """Generate a submission for each planned run.

    Generation does not score. The score stage applies the evaluator, so a caller
    can re-score without paying for generation again.

    `jobs` runs several agents at once. A run holds `limits.cpus` processors for
    a wall-clock budget, so more concurrent agents than the host can seat makes
    every run slower while its budget still expires. `fair_generation_jobs`
    reports the largest count that the host seats.
    """

    result_root = result_root.resolve()
    pending = []
    reused = 0
    for planned_run in plan.runs:
        record_path = result_root / planned_run.run_id / "run.json"
        if _terminal_generation(record_path, planned_run) is not None:
            reused += 1
            continue
        pending.append(planned_run)

    def generate(planned_run: PlannedRun) -> None:
        record_path = result_root / planned_run.run_id / "run.json"
        _discard_partial_run(record_path.parent)
        agent_runner(
            _task_root(planned_run),
            result_root,
            agent=planned_run.agent,
            model=planned_run.model,
            effort=planned_run.reasoning_effort,
            run_seed=planned_run.run_seed,
            limits=limits,
            tool_jar=tool_jar,
            evaluator_image=evaluator_image,
            score=False,
        )

    map_ordered(pending, generate, jobs=max(1, jobs))
    return StageOutcome(stage=Stage.GENERATE, ran=len(pending), reused=reused)


def _preflight_plan(plan: ScoredPlan, count: int) -> ScoredPlan:
    """Keep an even sample of the planned tasks.

    A preflight reports early, so it must represent the whole plan. Sorted
    task IDs put one source next to its siblings, so taking the first N
    samples one corner of the dataset. This walks the sorted list at a fixed
    stride instead, and it selects the same tasks for the same plan.
    """

    if count < 1:
        raise ValueError("preflight count must be at least one")
    task_ids = sorted({run.task_id for run in plan.runs})
    if count >= len(task_ids):
        return plan
    # Sample the midpoint of each stride window. Taking the window start
    # clusters the selection at the front when the count is small.
    stride = len(task_ids) / count
    chosen = {
        task_ids[min(len(task_ids) - 1, int(index * stride + stride / 2))]
        for index in range(count)
    }
    return plan.model_copy(
        update={"runs": [run for run in plan.runs if run.task_id in chosen]}
    )


def fair_generation_jobs(limits: AgentLimits) -> int:
    """Return the largest agent count that the host seats at full allocation.

    A scored run declares `limits.cpus` processors. Beyond this count the runs
    share processors while each wall-clock budget keeps running, so a slower
    run reports a budget failure that the host caused.
    """

    return max(1, (os.cpu_count() or 1) // max(1, limits.cpus))


def score_archived_run(
    record_path: Path,
    *,
    task_root: Path,
    evaluator_image: str = "tla-agent-bench:local",
    workers: int = SCORED_EVALUATOR_PROFILE.workers,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
) -> dict[str, Any]:
    """Apply the evaluator to one saved submission and update its record.

    This is the same sequence `scored.run_agent` applies after the agent exits:
    validate the submission against the published contract, score it in the
    network-disabled container, redact the result, and settle eligibility with
    `scored._official_eligibility`. Keeping one implementation of that sequence
    is the point; a second one would be a second rule.

    `records.submission_dir` locates the saved candidate, so this stage
    applies the same path-escape check as the deferred evaluation batch.
    """

    payload = read_json(record_path)
    submission = submission_dir(record_path.parent, payload)
    if not submission.is_dir():
        raise ValueError(f"no saved submission beside {record_path}")

    task = validate_task_package(task_root)
    if payload.get("task_id") != task.task_id:
        raise ValueError(
            f"record {record_path} is not a run of {task.task_id}"
        )

    submission_valid = False
    submission_error: str | None = None
    evaluator_error: str | None = None
    public_score: dict[str, Any] | None = None
    resolved_evaluator_image = evaluator_image
    try:
        resolved_evaluator_image = resolve_evaluator_image(evaluator_image)
        validate_submission(task_root, submission)
        submission_valid = True
        public_score = redact_result(
            score_in_docker(
                task_root,
                submission,
                image=resolved_evaluator_image,
                workers=workers,
                behavior_timeout_seconds=behavior_timeout_seconds,
            )
        )
        evaluator_error = public_score.get("infrastructure_error")
    except SandboxFailure as exc:
        # The evaluator container itself failed. That is not a candidate
        # failure, so it must not reach the score.
        evaluator_error = str(exc)
    except (ValidationFailure, ValueError, RuntimeError, OSError) as exc:
        submission_error = str(exc)

    reason = payload.get("termination_reason")
    normal_eligible = (
        payload.get("exit_code") == 0
        and bool(payload.get("agent_completed"))
        and bool(payload.get("usage_verified"))
        and reason == "completed"
    )
    limits = AgentLimits.model_validate(payload.get("limits") or {})
    budget_compliant = accounting_budget_compliant(
        duration_seconds=float(payload.get("duration_seconds") or 0),
        tokens_used=int(payload.get("tokens_used") or 0),
        tool_calls=int(payload.get("tool_calls") or 0),
        termination_reason=str(reason),
        limits=limits,
    )
    eligible = evaluator_error is None and _official_eligibility(
        limit_termination=reason in RESOURCE_TERMINATIONS,
        normal_eligible=normal_eligible,
    )
    payload.update(
        {
            "submission_valid": submission_valid,
            "submission_error": submission_error,
            "evaluator_error": evaluator_error,
            "evaluator_image": resolved_evaluator_image,
            "score": public_score,
            "budget_compliant": budget_compliant,
            "eligible_for_official_score": eligible,
            "official_pass": bool(
                eligible
                and normal_eligible
                and budget_compliant
                and submission_valid
                and public_score is not None
                and public_score.get("passed")
            ),
        }
    )
    write_run_payload(payload, record_path.parent)
    return payload


def run_score_stage(
    plan: ScoredPlan,
    *,
    result_root: Path,
    evaluator_image: str = "tla-agent-bench:local",
    workers: int = SCORED_EVALUATOR_PROFILE.workers,
    rescore: bool = False,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
) -> StageOutcome:
    """Score every generated submission that does not already carry a score.

    `rescore` forces the evaluator to run again on records that already hold one,
    which is what a changed evaluator or a re-imported source module needs.
    """

    result_root = result_root.resolve()
    if plan.evaluator_profile_sha256 is not None:
        if (
            workers != SCORED_EVALUATOR_PROFILE.workers
            or behavior_timeout_seconds
            != SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
        ):
            raise ValueError(
                "strict scoring requires the scored resource profile"
            )
        if plan.evaluator_profile_sha256 != scored_profile_sha256():
            raise ValueError(
                "the plan evaluator profile differs from the scored profile"
            )
        (
            resolved,
            code_digest,
            rootfs_digest,
            runtime_digest,
        ) = resolve_control_image(
            evaluator_image
        )
        if code_digest != evaluator_code_sha256(REPOSITORY):
            raise ValueError(
                "the evaluator image code digest differs from the checkout"
            )
        if rootfs_digest != plan.evaluator_rootfs_sha256:
            raise ValueError(
                "the evaluator image rootfs differs from strict control evidence"
            )
        if runtime_digest != plan.evaluator_runtime_sha256:
            raise ValueError(
                "the evaluator image runtime differs from strict control evidence"
            )
        evaluator_image = resolved
    ran = reused = failed = 0
    for planned_run in plan.runs:
        record_path = result_root / planned_run.run_id / "run.json"
        payload = _terminal_generation(record_path, planned_run)
        if payload is None:
            failed += 1
            continue
        if not rescore and payload.get("score") is not None:
            reused += 1
            continue
        score_archived_run(
            record_path,
            task_root=_task_root(planned_run),
            evaluator_image=evaluator_image,
            workers=workers,
            behavior_timeout_seconds=behavior_timeout_seconds,
        )
        ran += 1
    return StageOutcome(stage=Stage.SCORE, ran=ran, reused=reused, failed=failed)


def run_report_stage(
    *,
    result_root: Path,
    k: int = REPORTED_K,
    bootstrap_replicates: int = 10_000,
) -> StageOutcome:
    """Aggregate every run record under the result root."""

    summary = summarize_pilot(
        result_root, k=k, bootstrap_replicates=bootstrap_replicates
    )
    return StageOutcome(
        stage=Stage.REPORT, ran=1, detail=summary
    )


def run_evaluation(
    *,
    result_root: Path,
    agent: AgentKind,
    model: str | None = None,
    seeds: list[int] | None = None,
    task_ids: list[str] | None = None,
    metadata_path: Path = REPOSITORY / DEFAULT_DATASET_METADATA,
    start: Stage = Stage.PLAN,
    through: Stage = Stage.REPORT,
    limits: AgentLimits | None = None,
    effort: str | None = None,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    workers: int = SCORED_EVALUATOR_PROFILE.workers,
    rescore: bool = False,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
    bootstrap_replicates: int = 10_000,
    preflight: int | None = None,
    generate_jobs: int | None = None,
    write_plan: bool = True,
    preserve_existing_plan: bool = False,
    require_behavior_suitability: bool = False,
    reported_k: int = REPORTED_K,
) -> dict[str, Any]:
    """Run a contiguous range of stages over one result root.

    The command always derives the plan. Every later stage needs the run list.
    Starting at a later stage skips the *work* of the earlier ones, not their
    bookkeeping, so `--from report` reads records without touching an agent.
    """

    stages = stage_range(start, through)
    result_root = result_root.resolve()
    result_root.mkdir(parents=True, exist_ok=True)
    if require_behavior_suitability and (
        workers != SCORED_EVALUATOR_PROFILE.workers
        or behavior_timeout_seconds
        != SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ):
        raise ValueError(
            "--require-behavior-suitability requires the scored resource profile"
        )

    plan_path = result_root / "plan.json"
    if preserve_existing_plan:
        if task_ids:
            raise ValueError(
                "--preserve-existing-plan cannot select a task subset"
            )
        if not plan_path.is_file():
            raise ValueError(f"the existing plan is missing: {plan_path}")
        frozen = ScoredPlan.model_validate(read_json(plan_path))
        if (
            frozen.behavior_suitability_required
            != require_behavior_suitability
        ):
            raise ValueError(
                "the existing plan uses a different behavior-suitability policy"
            )
        plan = validate_frozen_plan(
            frozen,
            metadata_path=metadata_path,
            agent=agent,
            model=model,
            effort=effort,
            seeds=seeds,
        )
    else:
        plan = plan_scored_evaluation(
            metadata_path=metadata_path,
            agent=agent,
            model=model,
            effort=effort,
            seeds=seeds,
            task_ids=task_ids,
            require_behavior_suitability=require_behavior_suitability,
        )
    if preflight is not None:
        if preserve_existing_plan:
            raise ValueError(
                "--preserve-existing-plan cannot use --preflight"
            )
        plan = _preflight_plan(plan, preflight)
    if write_plan and not preserve_existing_plan:
        excluded = (
            {
                "evaluator_profile_sha256",
                "evaluator_rootfs_sha256",
                "evaluator_runtime_sha256",
            }
            if plan.evaluator_profile_sha256 is None
            else set()
        )
        if not plan.behavior_suitability_required:
            excluded.add("behavior_suitability_required")
        plan_path.write_text(
            plan.model_dump_json(indent=2, exclude=excluded) + "\n",
            encoding="utf-8",
        )
    elif not write_plan and not preserve_existing_plan and not task_ids:
        raise ValueError(
            "--no-write-plan requires --preserve-existing-plan or --task-id"
        )

    outcomes: list[StageOutcome] = []
    if Stage.PLAN in stages:
        outcomes.append(
            StageOutcome(stage=Stage.PLAN, ran=len(plan.runs))
        )
    if Stage.GENERATE in stages:
        outcomes.append(
            run_generate_stage(
                plan,
                result_root=result_root,
                limits=limits or AgentLimits(),
                tool_jar=tool_jar,
                evaluator_image=evaluator_image,
                jobs=(
                    generate_jobs
                    if generate_jobs is not None
                    else fair_generation_jobs(limits or AgentLimits())
                ),
            )
        )
    if Stage.SCORE in stages:
        outcomes.append(
            run_score_stage(
                plan,
                result_root=result_root,
                evaluator_image=evaluator_image,
                workers=workers,
                rescore=rescore,
                behavior_timeout_seconds=behavior_timeout_seconds,
            )
        )
    if Stage.REPORT in stages:
        outcomes.append(
            run_report_stage(
                result_root=result_root,
                k=reported_k,
                bootstrap_replicates=bootstrap_replicates,
            )
        )

    return {
        "result_root": str(result_root),
        "stages_run": [item.value for item in stages],
        "run_count": len(plan.runs),
        "outcomes": [
            {
                "stage": outcome.stage.value,
                "ran": outcome.ran,
                "reused": outcome.reused,
                "failed": outcome.failed,
                **({"detail": outcome.detail} if outcome.detail else {}),
            }
            for outcome in outcomes
        ],
    }
