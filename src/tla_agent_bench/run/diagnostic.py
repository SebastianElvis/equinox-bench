"""Diagnostic agent runs on an intake task.

This mode stages the natural-language prompt, runs the agent through the
executor, and applies only the build diagnostic. It never claims a benchmark
score. A bounded execution is not semantic validation, so the record pins
`official_pass` to `None`.
"""

from __future__ import annotations

from pathlib import Path
import yaml

from ..executor import (
    REPOSITORY,
    AgentKind,
    AgentLimits,
    ExecutionRecord,
    execute,
    get_executor,
    resolve_tool_jar,
    stage_agent_workspace,
)
from ..intake import PROMPT_READY_STATUSES, resolve_inside, validate_intake_task


def _safe_repository_path(path: Path) -> str:
    """Name a task manifest relative to the repository.

    A later stage joins this name onto the repository root, so a manifest
    outside the repository is an error here rather than a `None` that the
    evaluator would have to guess about.
    """

    try:
        return path.resolve().relative_to(REPOSITORY).as_posix()
    except ValueError as exc:
        raise ValueError(f"task manifest is outside the repository: {path}") from exc
from ..io import load_model
from ..models import TaskSpec
from .spine import (
    RunRecordBase,
    budget_prose,
    freeze_workspace,
    open_run,
    write_run_record,
)



class TaskAgentRunResult(RunRecordBase):
    """A supervised agent run that makes build-only diagnostic claims.

    `task_manifest` names the task package that produced this run. A later
    evaluation stage reads the frozen candidate alone, so the record has to
    say which task it answers instead of making the stage guess from an
    index that may have moved.

    The record carries no verdict. `tlabench evaluate` writes one evaluator
    record for each check under `eval/`, so this record stays what the agent
    did and nothing rewrites it.
    """

    kind: str = "task_agent_build_execution_diagnostic"
    diagnostic_only: bool = True
    eligible_for_official_score: bool = False
    official_pass: None = None
    semantic_score: None = None
    semantic_equivalence_assessed: bool = False
    task_manifest: str


def _stage_prompt(
    task_root: Path,
    prompt_path: str,
    workspace: Path,
    tool_jar: Path,
) -> str:
    """Stage only the NL prompt, local quick reference, and tool wrappers."""

    prompt = resolve_inside(task_root, prompt_path, label="prompt").read_text(
        encoding="utf-8"
    )
    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    (task_destination / "prompt.md").write_text(prompt, encoding="utf-8")
    # The prompt tells the agent to match the declared observable interface,
    # and the scorer rejects a submission that omits one of those names. Stage
    # the declaration so the agent does not have to guess it. The observable
    # interface is public task material; the scoring oracle stays private.
    interface = _observable_interface(task_root)
    if interface is not None:
        (task_destination / "interface.yaml").write_text(interface, encoding="utf-8")
    stage_agent_workspace(workspace, tool_jar)
    return prompt



def _observable_interface(task_root: Path) -> str | None:
    """Render the declared observable interface for the agent workspace.

    A task declares its interface either in `interface.yaml` or in the
    `observable` block of its manifest. Both reach the agent in one shape.
    """

    committed = task_root / "interface.yaml"
    if committed.is_file():
        return committed.read_text(encoding="utf-8")
    task = load_model(task_root / "task.yaml", TaskSpec)
    if task.observable is None:
        return None
    return yaml.safe_dump(
        {
            "schema_version": "1.0",
            "task_id": task.task_id,
            "interface": {
                "variables": [item.name for item in task.observable.variables],
                "actions": [
                    f"{item.name}({', '.join(item.parameters)})" if item.parameters
                    else item.name
                    for item in task.observable.actions
                ],
                "operators": list(task.observable.required_operators),
            },
        },
        sort_keys=False,
    )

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

{budget_prose(limits)}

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
) -> TaskAgentRunResult:
    """Run an offline coding agent and freeze the candidate it wrote.

    This mode applies no check. `tlabench evaluate` reads the frozen
    candidate afterwards.
    """

    manifest_path = manifest_path.resolve()
    root = (package_root or manifest_path.parent).resolve()
    result_root = result_root.resolve()
    executor = get_executor(agent, model=model, effort=effort)
    limits = limits or AgentLimits()
    tool_jar = resolve_tool_jar(tool_jar)

    # Validate the task before creating paid-run outputs.
    task, _ = validate_intake_task(manifest_path, package_root=root)
    if task.curator_status not in PROMPT_READY_STATUSES:
        raise ValueError("task agent runs require a prompt-ready task")

    paths = open_run(
        task.task_id,
        result_root,
        agent=agent,
        run_seed=run_seed,
        run_id_suffix="-task",
        workspace_prefix="tlabench-task-agent-",
    )
    prompt = _stage_prompt(root, task.prompt_path, paths.workspace, tool_jar)

    record: ExecutionRecord = execute(
        executor,
        workspace=paths.workspace,
        prompt=_task_agent_prompt(prompt, limits),
        limits=limits,
        evaluator_image=evaluator_image,
        trajectory_path=paths.trajectory_path,
        stderr_path=paths.stderr_path,
    )

    freeze_workspace(paths)


    result = TaskAgentRunResult(
        **record.model_dump(),
        run_id=paths.run_id,
        task_id=task.task_id,
        run_seed=run_seed,
        task_manifest=_safe_repository_path(manifest_path),
        limits=limits,
        **paths.relative_record_paths(),
    )
    write_run_record(result, paths.destination)
    return result
