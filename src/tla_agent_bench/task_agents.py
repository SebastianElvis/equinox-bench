"""Diagnostic agent runs on an intake task.

This module stages the natural-language prompt, runs the agent through the
executor, and applies only the build diagnostic. It never claims a
benchmark score.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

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
from .intake import PROMPT_READY_STATUSES, _resolve_inside, validate_intake_task
from .models import StrictModel
from .tla.probe import (
    DEFAULT_TIMEOUT_SECONDS,
    MAX_TIMEOUT_SECONDS,
    diagnose_task_candidate,
    pinned_toolchain,
)


class TaskAgentRunResult(StrictModel):
    """A supervised agent run that makes build-only diagnostic claims."""

    schema_version: str = "1.0"
    kind: str = "task_agent_build_execution_diagnostic"
    diagnostic_only: bool = True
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
    token_enforcement: TokenEnforcement
    tool_calls: int
    usage_verified: bool
    agent_completed: bool
    budget_compliant: bool
    eligible_for_official_score: bool = False
    official_pass: None = None
    semantic_score: None = None
    semantic_equivalence_assessed: bool = False
    trajectory: str
    stderr_log: str
    workspace: str
    diagnostic: dict[str, Any] | None = None
    diagnostic_error: str | None = None
    limits: AgentLimits
    cli_version: str
    sandbox_profile: str


def _copy_task_agent_inputs(
    manifest_path: Path,
    workspace: Path,
    tool_jar: Path,
    *,
    package_root: Path | None = None,
) -> str:
    """Stage only the NL prompt, local quick reference, and tool wrappers."""

    root = (package_root or manifest_path.parent).resolve()
    task, _ = validate_intake_task(manifest_path, package_root=root)
    if task.curator_status not in PROMPT_READY_STATUSES:
        raise ValueError("task agent runs require a prompt-ready task")

    prompt_source = _resolve_inside(root, task.prompt_path, label="prompt")
    prompt = prompt_source.read_text(encoding="utf-8")
    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    (task_destination / "prompt.md").write_text(prompt, encoding="utf-8")
    stage_agent_workspace(workspace, tool_jar)
    return task.task_id


def _task_agent_prompt(prompt: str, limits: AgentLimits) -> str:
    return f"""You are taking an offline natural-language-to-TLA+ task diagnostic.

Read task/prompt.md and docs/TLA_QUICK_REFERENCE.md. Produce the final candidate
under submission/. Create submission/Solution.tla and, when the model is
executable under a finite configuration, submission/Solution.cfg. You may add
local helper .tla modules under submission/.

Use the pinned wrappers `../tools/run-sany Solution.tla` and
`../tools/run-tlc -cleanup -workers {limits.cpus} -config Solution.cfg Solution`
while working in submission/. Write direct TLA+.
Parse and model-check the candidate locally. Do not use the network, external
repositories, remembered source specifications, or files outside this
workspace. A prose answer is not a submission.

This run is diagnostic only. Parsing or model checking does not establish
behavioral equivalence.

Budgets: {limits.wall_time_seconds} seconds, {limits.token_limit} total tokens,
{limits.tool_call_limit} tool calls, {limits.cpus} CPUs, {limits.memory_gb} GB RAM.

--- protocol description ---

{prompt}
"""


def run_task_agent(
    manifest_path: Path,
    result_root: Path,
    *,
    agent: AgentKind,
    package_root: Path | None = None,
    model: str | None = None,
    effort: str | None = None,
    run_seed: int = 1,
    limits: AgentLimits | None = None,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    diagnostic_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> TaskAgentRunResult:
    """Run an offline coding agent and apply only the task build diagnostic."""

    manifest_path = manifest_path.resolve()
    root = (package_root or manifest_path.parent).resolve()
    result_root = result_root.resolve()
    executor = get_executor(agent, model=model, effort=effort)
    limits = limits or AgentLimits()
    tool_jar = resolve_tool_jar(tool_jar)
    if not 1 <= diagnostic_timeout_seconds <= MAX_TIMEOUT_SECONDS:
        raise ValueError(
            "diagnostic_timeout_seconds must be between 1 and "
            f"{MAX_TIMEOUT_SECONDS}"
        )
    diagnostic_toolchain = pinned_toolchain(tool_jar)

    # Validate and derive the stable run ID before creating paid-run outputs.
    task, _ = validate_intake_task(manifest_path, package_root=root)
    if task.curator_status not in PROMPT_READY_STATUSES:
        raise ValueError("task agent runs require a prompt-ready task")
    run_id = f"{task.task_id}-{agent.value}-seed{run_seed}-task"
    destination = result_root / run_id
    if destination.exists():
        raise FileExistsError(f"result directory already exists: {destination}")
    destination.mkdir(parents=True)

    anonymous_root = Path(
        tempfile.mkdtemp(prefix="tlabench-task-agent-")
    ).resolve()
    workspace = anonymous_root / "workspace"
    workspace.mkdir()
    _copy_task_agent_inputs(
        manifest_path,
        workspace,
        tool_jar,
        package_root=root,
    )
    trajectory_path = destination / "trajectory.jsonl"
    stderr_path = destination / "stderr.log"
    prompt_text = (workspace / "task/prompt.md").read_text(encoding="utf-8")

    record: ExecutionRecord = execute(
        executor,
        workspace=workspace,
        prompt=_task_agent_prompt(prompt_text, limits),
        limits=limits,
        evaluator_image=evaluator_image,
        trajectory_path=trajectory_path,
        stderr_path=stderr_path,
    )

    final_workspace = destination / "workspace"
    shutil.copytree(workspace, final_workspace)
    shutil.rmtree(anonymous_root)
    workspace = final_workspace

    diagnostic: dict[str, Any] | None = None
    diagnostic_error: str | None = None
    try:
        diagnostic = diagnose_task_candidate(
            manifest_path,
            workspace / "submission",
            diagnostic_toolchain,
            package_root=root,
            timeout_seconds=diagnostic_timeout_seconds,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        diagnostic_error = str(exc)

    result = TaskAgentRunResult(
        **record.model_dump(),
        run_id=run_id,
        task_id=task.task_id,
        run_seed=run_seed,
        trajectory=str(trajectory_path.relative_to(destination)),
        stderr_log=str(stderr_path.relative_to(destination)),
        workspace=str(workspace.relative_to(destination)),
        diagnostic=diagnostic,
        diagnostic_error=diagnostic_error,
        limits=limits,
    )
    (destination / "run.json").write_text(
        json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    return result
