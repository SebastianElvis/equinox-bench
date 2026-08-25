"""Official scored agent runs on a public task package.

This mode stages the public task, runs the agent through the executor, and
applies the official submission validation and the evaluator score. Everything
about the agent CLI itself lives in `executor`. The shared run steps live in
`workflow`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..evaluator import (
    SandboxFailure,
    ValidationFailure,
    redact_result,
    resolve_evaluator_image,
    score_in_docker,
    validate_submission,
    validate_task_package,
)
from ..executor import (
    AgentKind,
    AgentLimits,
    ExecutionRecord,
    TokenEnforcement,
    execute,
    get_executor,
    resolve_tool_jar,
)
from ..interface import declared_interface
from ..models import Category, Difficulty, Domain
from .public_task import prompt_text, stage_public_task
from .workflow import (
    RunRecordBase,
    budget_prose,
    save_workspace,
    open_run,
    write_run_record,
)


class AgentRunResult(RunRecordBase):
    """A supervised agent run that carries an official score claim.

    The record repeats the task facets that the aggregate report breaks down.
    Only a scored run enters a breakdown, so only this record carries them.
    The report then needs no join against the dataset index.
    """

    token_enforcement: TokenEnforcement = TokenEnforcement.UNRECORDED
    domain: Domain
    category: Category
    difficulty: Difficulty | None
    has_liveness: bool
    eligible_for_official_score: bool
    official_pass: bool
    submission_valid: bool
    submission_error: str | None = None
    #: What the evaluator could not complete, or nothing. An infrastructure
    #: failure is not a protocol failure, so a run that names one leaves the
    #: denominator instead of counting against the candidate.
    evaluator_error: str | None = None
    evaluator_image: str | None = None
    score: dict[str, Any] | None = None


def _official_eligibility(
    *,
    limit_termination: bool,
    normal_eligible: bool,
) -> bool:
    return limit_termination or normal_eligible


def _agent_prompt(task_root: Path, limits: AgentLimits) -> str:
    prompt = prompt_text(task_root)
    return f"""You are taking an offline formal-specification benchmark.

Read task/interface.yaml, task/configurations/, task/files/ when present,
docs/TLA_QUICK_REFERENCE.md, and the protocol
description below. Produce the final package under submission/. You must create
submission/Solution.tla, submission/Solution.cfg, and
submission/submission.json, plus only declared auxiliary files.

Use the pinned wrappers `../tools/run-sany Solution.tla` and
`../tools/run-tlc -cleanup -workers {limits.cpus} -config Solution.cfg Solution`
while working inside submission/. Write direct TLA+; the benchmark has no
PlusCal translation step.
Parse and model-check your work locally. Do not use the network, external repositories, remembered source
specifications, or files outside this workspace. Continue until the package is
as behaviorally faithful as possible. A prose answer is not a submission.

submission/submission.json must use exactly this public schema. List exactly
one configuration. List each remaining regular file, including a helper,
probe, or script, in auxiliary_files:

{{"schema_version":"1.0","entry_module":"Solution",
"configurations":["Solution.cfg"],"auxiliary_files":[]}}

Do not copy task metadata into this file.

{budget_prose(limits)}

--- protocol description ---

{prompt}
"""


def run_agent(
    task_root: Path,
    result_root: Path,
    *,
    agent: AgentKind,
    model: str | None = None,
    effort: str | None = None,
    run_seed: int = 1,
    limits: AgentLimits | None = None,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    score: bool = True,
) -> AgentRunResult:
    """Run an offline coding agent and apply the official score."""

    task_root = task_root.resolve()
    result_root = result_root.resolve()
    task = validate_task_package(task_root)
    interface = declared_interface(task_root)
    executor = get_executor(agent, model=model, effort=effort)
    limits = limits or AgentLimits()
    tool_jar = resolve_tool_jar(tool_jar)

    paths = open_run(
        task.task_id,
        result_root,
        agent=agent,
        run_seed=run_seed,
        workspace_prefix="tlabench-agent-",
    )
    stage_public_task(task_root, paths.workspace, tool_jar)

    record: ExecutionRecord = execute(
        executor,
        workspace=paths.workspace,
        prompt=_agent_prompt(task_root, limits),
        limits=limits,
        evaluator_image=evaluator_image,
        event_log_path=paths.event_log_path,
        stderr_path=paths.stderr_path,
    )

    save_workspace(paths)
    submission = paths.workspace / "submission"
    submission_valid = False
    submission_error: str | None = None
    evaluator_error: str | None = None
    public_score: dict[str, Any] | None = None
    resolved_evaluator_image: str | None = None
    try:
        if score:
            resolved_evaluator_image = resolve_evaluator_image(
                evaluator_image
            )
        validate_submission(task_root, submission)
        submission_valid = True
        if score:
            assert resolved_evaluator_image is not None
            public_score = redact_result(
                score_in_docker(
                    task_root,
                    submission,
                    image=resolved_evaluator_image,
                    workers=limits.cpus,
                )
            )
            evaluator_error = public_score.get("infrastructure_error")
    except SandboxFailure as exc:
        # The evaluator container itself failed. That is not a candidate
        # failure, so it must not reach the score.
        evaluator_error = str(exc)
    except (ValidationFailure, ValueError, RuntimeError, OSError) as exc:
        submission_error = str(exc)

    eligible = evaluator_error is None and _official_eligibility(
        limit_termination=record.limit_termination,
        normal_eligible=record.normal_eligible,
    )
    official_pass = bool(
        eligible
        and record.normal_eligible
        and record.budget_compliant
        and submission_valid
        and public_score is not None
        and public_score.get("passed")
    )

    result = AgentRunResult(
        **record.model_dump(),
        run_id=paths.run_id,
        task_id=task.task_id,
        run_seed=run_seed,
        domain=task.domain,
        category=task.category,
        difficulty=task.difficulty,
        has_liveness=bool(interface and "Liveness" in interface.operators),
        eligible_for_official_score=eligible,
        official_pass=official_pass,
        submission_valid=submission_valid,
        submission_error=submission_error,
        evaluator_error=evaluator_error,
        evaluator_image=resolved_evaluator_image,
        score=public_score,
        limits=limits,
        **paths.relative_record_paths(),
    )
    write_run_record(result, paths.destination)
    return result
