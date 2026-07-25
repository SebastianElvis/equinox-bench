"""Official scored agent runs on a public task package.

This module stages the public task, runs the agent through the executor,
and applies the official submission validation and score. Everything about
the agent CLI itself lives in `executor`.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

import yaml

from .executor import (
    AgentKind,
    AgentLimits,
    ExecutionRecord,
    TokenEnforcement,
    execute,
    get_executor,
    resolve_tool_jar,
    stage_agent_workspace,
)
from .models import StrictModel
from .evaluator import (
    ValidationFailure,
    redact_result,
    score_in_docker,
    validate_submission,
    validate_task_package,
)


class AgentRunResult(StrictModel):
    schema_version: str = "1.0"
    run_id: str
    task_id: str
    agent: AgentKind
    model: str
    reasoning_effort: str = "unrecorded"
    run_seed: int
    started_at: str
    finished_at: str
    duration_seconds: float
    exit_code: int | None
    termination_reason: str
    tokens_used: int
    token_enforcement: TokenEnforcement = TokenEnforcement.UNRECORDED
    tool_calls: int
    usage_verified: bool
    agent_completed: bool
    budget_compliant: bool
    eligible_for_official_score: bool
    official_pass: bool
    trajectory: str
    stderr_log: str
    workspace: str
    submission_valid: bool
    submission_error: str | None = None
    score: dict[str, Any] | None = None
    limits: AgentLimits
    cli_version: str
    sandbox_profile: str


def _official_eligibility(
    *,
    limit_termination: bool,
    normal_eligible: bool,
) -> bool:
    return limit_termination or normal_eligible


def _prompt_text(task_root: Path) -> str:
    text = (task_root / "prompt.md").read_text(encoding="utf-8")
    manifest = yaml.safe_load((task_root / "task.yaml").read_text(encoding="utf-8"))
    if manifest.get("split") == "private":
        lines = text.splitlines()
        if lines and lines[0].startswith("# "):
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines.pop(0)
        text = "\n".join(lines).rstrip() + "\n"
    return text


def _copy_public_task(task_root: Path, workspace: Path, tool_jar: Path) -> None:
    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    manifest = yaml.safe_load((task_root / "task.yaml").read_text(encoding="utf-8"))
    interface = {
        "schema_version": manifest["schema_version"],
        "prompt_version": manifest["prompt_version"],
        "constants": manifest["constants"],
        "observable": manifest["observable"],
        "configurations": manifest["configurations"],
        "allowed_modules": manifest["allowed_modules"],
        "has_liveness": manifest["has_liveness"],
        "has_fault_model": manifest["has_fault_model"],
        "multiphase": manifest["multiphase"],
    }
    (task_destination / "interface.yaml").write_text(
        yaml.safe_dump(interface, sort_keys=False, width=100),
        encoding="utf-8",
    )
    (task_destination / "prompt.md").write_text(
        _prompt_text(task_root),
        encoding="utf-8",
    )
    shutil.copytree(task_root / "public", task_destination / "public")
    stage_agent_workspace(workspace, tool_jar)


def _agent_prompt(task_root: Path, limits: AgentLimits) -> str:
    prompt = _prompt_text(task_root)
    return f"""You are taking an offline formal-specification benchmark.

Read task/interface.yaml, task/public/, docs/TLA_QUICK_REFERENCE.md, and the protocol
description below. Produce the final package under submission/. You must create
submission/Solution.tla, submission/Solution.cfg, and
submission/submission.json, plus only declared helper modules.

Use the pinned wrappers `../tools/run-sany Solution.tla` and
`../tools/run-tlc -cleanup -workers {limits.cpus} -config Solution.cfg Solution`
while working inside submission/. Write direct TLA+; the benchmark has no
PlusCal translation step.
Parse and model-check your work locally. Do not use the network, external repositories, remembered source
specifications, or files outside this workspace. Continue until the package is
as behaviorally faithful as possible. A prose answer is not a submission.

submission/submission.json must use exactly this public schema (with additional
helper filenames listed in auxiliary_files when needed):

{{"schema_version":"1.0","entry_module":"Solution",
"configurations":["Solution.cfg"],"auxiliary_files":[]}}

Do not copy task metadata into this file.

Budgets: {limits.wall_time_seconds} seconds, {limits.token_limit} total tokens,
{limits.tool_call_limit} tool calls, {limits.cpus} CPUs, {limits.memory_gb} GB RAM.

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
    task_root = task_root.resolve()
    result_root = result_root.resolve()
    task = validate_task_package(task_root, require_private=score)
    executor = get_executor(agent, model=model, effort=effort)
    limits = limits or AgentLimits()
    tool_jar = resolve_tool_jar(tool_jar)

    run_id = f"{task.task_id}-{agent.value}-seed{run_seed}"
    destination = result_root / run_id
    if destination.exists():
        raise FileExistsError(f"result directory already exists: {destination}")
    destination.mkdir(parents=True)
    anonymous_root = Path(tempfile.mkdtemp(prefix="tlabench-agent-")).resolve()
    workspace = anonymous_root / "workspace"
    workspace.mkdir()
    _copy_public_task(task_root, workspace, tool_jar)
    trajectory_path = destination / "trajectory.jsonl"
    stderr_path = destination / "stderr.log"

    record: ExecutionRecord = execute(
        executor,
        workspace=workspace,
        prompt=_agent_prompt(task_root, limits),
        limits=limits,
        evaluator_image=evaluator_image,
        trajectory_path=trajectory_path,
        stderr_path=stderr_path,
    )

    final_workspace = destination / "workspace"
    shutil.copytree(workspace, final_workspace)
    shutil.rmtree(anonymous_root)
    workspace = final_workspace
    submission = workspace / "submission"
    submission_valid = False
    submission_error: str | None = None
    public_score: dict[str, Any] | None = None
    try:
        validate_submission(task, submission)
        submission_valid = True
        if score:
            public_score = redact_result(
                score_in_docker(
                    task_root,
                    submission,
                    image=evaluator_image,
                    workers=limits.cpus,
                )
            )
    except (ValidationFailure, ValueError, RuntimeError, OSError) as exc:
        submission_error = str(exc)
    eligible = _official_eligibility(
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
        run_id=run_id,
        task_id=task.task_id,
        run_seed=run_seed,
        eligible_for_official_score=eligible,
        official_pass=official_pass,
        trajectory=str(trajectory_path.relative_to(destination)),
        stderr_log=str(stderr_path.relative_to(destination)),
        workspace=str(workspace.relative_to(destination)),
        submission_valid=submission_valid,
        submission_error=submission_error,
        score=public_score,
        limits=limits,
    )
    (destination / "run.json").write_text(
        json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result
