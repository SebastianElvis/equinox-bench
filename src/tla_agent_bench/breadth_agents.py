from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .agents import (
    DEFAULT_MODELS,
    AgentKind,
    AgentLimits,
    DockerResourceAttestation,
    TokenEnforcement,
    _broker_wrapper,
    _command,
    _preflight_agent_sandbox,
    _reader,
    _require_official_docker_resources,
    _reasoning_effort,
    _sandbox_command,
    _token_enforcement,
    _ToolBroker,
    _UsageTracker,
    _version,
)
from .breadth import BreadthStatus, _resolve_inside, validate_breadth_task
from .breadth_eval import (
    DEFAULT_TIMEOUT_SECONDS,
    MAX_TIMEOUT_SECONDS,
    diagnose_breadth_candidate,
    pinned_toolchain,
)
from .models import StrictModel


class BreadthAgentRunResult(StrictModel):
    """A supervised agent run that makes build-only diagnostic claims."""

    schema_version: str = "1.0"
    kind: str = "breadth_agent_build_execution_diagnostic"
    diagnostic_only: bool = True
    run_id: str
    task_id: str
    agent: AgentKind
    model: str
    reasoning_effort: str = "max"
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
    docker_resources: DockerResourceAttestation
    cli_version: str
    sandbox_profile: str


def _copy_breadth_agent_inputs(
    manifest_path: Path,
    workspace: Path,
    tool_jar: Path,
    *,
    package_root: Path | None = None,
) -> str:
    """Stage only the NL prompt, local quick reference, and tool wrappers."""

    root = (package_root or manifest_path.parent).resolve()
    task, _ = validate_breadth_task(manifest_path, package_root=root)
    if task.status not in {BreadthStatus.PROMPT_READY, BreadthStatus.EVAL_READY}:
        raise ValueError(
            "breadth agent runs require status=prompt_ready or status=eval_ready"
        )

    prompt_source = _resolve_inside(root, task.prompt_path, label="prompt")
    prompt = prompt_source.read_text(encoding="utf-8")
    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    (task_destination / "prompt.md").write_text(prompt, encoding="utf-8")

    repository = Path(__file__).resolve().parents[2]
    docs = workspace / "docs"
    docs.mkdir()
    quick_reference = repository / "docs/agent/TLA_QUICK_REFERENCE.md"
    shutil.copy2(quick_reference, docs / quick_reference.name)

    tools = workspace / "tools"
    tools.mkdir()
    shutil.copy2(tool_jar, tools / "tla2tools.jar")
    for name, tool_name in {
        "run-sany": "sany",
        "run-tlc": "tlc",
        "run-pluscal": "pluscal",
    }.items():
        wrapper = tools / name
        wrapper.write_text(_broker_wrapper(tool_name), encoding="utf-8")
        wrapper.chmod(0o755)

    broker = workspace / ".tool-broker"
    (broker / "requests").mkdir(parents=True)
    (broker / "responses").mkdir()
    (workspace / "submission").mkdir()
    return task.task_id


def _breadth_agent_prompt(prompt: str, limits: AgentLimits) -> str:
    return f"""You are taking an offline natural-language-to-TLA+ breadth diagnostic.

Read task/prompt.md and docs/TLA_QUICK_REFERENCE.md. Produce the final candidate
under submission/. Create submission/Solution.tla and, when the model is
executable under a finite configuration, submission/Solution.cfg. You may add
local helper .tla modules under submission/.

Use the pinned wrappers `../tools/run-sany Solution.tla`,
`../tools/run-tlc -cleanup -workers {limits.cpus} -config Solution.cfg Solution`,
and `../tools/run-pluscal -nocfg Solution.tla` while working in submission/.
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


def run_breadth_agent(
    manifest_path: Path,
    result_root: Path,
    *,
    agent: AgentKind,
    package_root: Path | None = None,
    model: str | None = None,
    run_seed: int = 1,
    limits: AgentLimits | None = None,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    diagnostic_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> BreadthAgentRunResult:
    """Run an offline coding agent and apply only the breadth build diagnostic."""

    manifest_path = manifest_path.resolve()
    root = (package_root or manifest_path.parent).resolve()
    result_root = result_root.resolve()
    model = model or DEFAULT_MODELS[agent]
    limits = limits or AgentLimits()
    docker_resources = _require_official_docker_resources(limits)
    repository = Path(__file__).resolve().parents[2]
    tool_jar = (tool_jar or repository / "tools/tla2tools.jar").resolve()
    if not tool_jar.is_file():
        raise FileNotFoundError(
            "tools/tla2tools.jar is missing; run scripts/fetch-tools"
        )
    if not 1 <= diagnostic_timeout_seconds <= MAX_TIMEOUT_SECONDS:
        raise ValueError(
            "diagnostic_timeout_seconds must be between 1 and "
            f"{MAX_TIMEOUT_SECONDS}"
        )
    diagnostic_toolchain = pinned_toolchain(tool_jar)

    # Validate and derive the stable run ID before creating paid-run outputs.
    task, _ = validate_breadth_task(manifest_path, package_root=root)
    if task.status not in {BreadthStatus.PROMPT_READY, BreadthStatus.EVAL_READY}:
        raise ValueError(
            "breadth agent runs require status=prompt_ready or status=eval_ready"
        )
    run_id = f"{task.task_id}-{agent.value}-seed{run_seed}-breadth"
    destination = result_root / run_id
    if destination.exists():
        raise FileExistsError(f"result directory already exists: {destination}")
    destination.mkdir(parents=True)

    anonymous_root = Path(
        tempfile.mkdtemp(prefix="tlabench-breadth-agent-")
    ).resolve()
    workspace = anonymous_root / "workspace"
    workspace.mkdir()
    _copy_breadth_agent_inputs(
        manifest_path,
        workspace,
        tool_jar,
        package_root=root,
    )
    _preflight_agent_sandbox(agent, workspace, repository)

    trajectory_path = destination / "trajectory.jsonl"
    stderr_path = destination / "stderr.log"
    prompt_text = (workspace / "task/prompt.md").read_text(encoding="utf-8")
    prompt = _breadth_agent_prompt(prompt_text, limits)
    command, sandbox_profile = _sandbox_command(
        _command(agent, model, workspace),
        repository,
    )
    tracker = _UsageTracker(agent, model)
    started_wall = datetime.now(UTC)
    started = time.monotonic()
    termination_reason = "completed"

    env = os.environ.copy()
    env.update(
        {
            "TLAPLUS_JAR": str(workspace / "tools/tla2tools.jar"),
            "NO_COLOR": "1",
            "CI": "1",
        }
    )
    process = subprocess.Popen(
        command,
        cwd=workspace,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    assert process.stdin and process.stdout and process.stderr
    broker = _ToolBroker(
        workspace,
        evaluator_image,
        limits.cpus,
        limits.memory_gb,
    )
    broker.start()
    process.stdin.write(prompt)
    process.stdin.close()

    events: queue.Queue[tuple[str, str | None]] = queue.Queue()
    threads = [
        threading.Thread(
            target=_reader,
            args=(process.stdout, "stdout", events),
            daemon=True,
        ),
        threading.Thread(
            target=_reader,
            args=(process.stderr, "stderr", events),
            daemon=True,
        ),
    ]
    for thread in threads:
        thread.start()

    ended_streams: set[str] = set()
    with trajectory_path.open("w", encoding="utf-8") as trajectory, (
        stderr_path.open("w", encoding="utf-8")
    ) as error_log:
        while len(ended_streams) < 2 or process.poll() is None:
            elapsed = time.monotonic() - started
            running = process.poll() is None
            if running and elapsed > limits.wall_time_seconds:
                termination_reason = "wall_time_limit"
                process.kill()
            if running and tracker.tokens > limits.token_limit:
                termination_reason = "token_limit"
                process.kill()
            if running and tracker.tool_calls >= limits.tool_call_limit:
                termination_reason = "tool_call_limit"
                process.kill()
            try:
                label, line = events.get(timeout=0.25)
            except queue.Empty:
                continue
            if line is None:
                ended_streams.add(label)
            elif label == "stdout":
                trajectory.write(line)
                trajectory.flush()
                tracker.consume(line)
            else:
                error_log.write(line)
                error_log.flush()
        exit_code = process.wait(timeout=10)
    broker.stop()
    if termination_reason == "completed" and (
        exit_code != 0 or tracker.failed or not tracker.completed
    ):
        termination_reason = "agent_error"

    final_workspace = destination / "workspace"
    shutil.copytree(workspace, final_workspace)
    shutil.rmtree(anonymous_root)
    workspace = final_workspace
    duration = time.monotonic() - started
    finished_wall = datetime.now(UTC)

    diagnostic: dict[str, Any] | None = None
    diagnostic_error: str | None = None
    try:
        diagnostic = diagnose_breadth_candidate(
            manifest_path,
            workspace / "submission",
            diagnostic_toolchain,
            package_root=root,
            timeout_seconds=diagnostic_timeout_seconds,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        diagnostic_error = str(exc)

    budget_compliant = (
        duration <= limits.wall_time_seconds
        and tracker.tokens <= limits.token_limit
        and tracker.tool_calls <= limits.tool_call_limit
        and termination_reason
        not in {"wall_time_limit", "token_limit", "tool_call_limit"}
    )
    result = BreadthAgentRunResult(
        run_id=run_id,
        task_id=task.task_id,
        agent=agent,
        model=model,
        reasoning_effort=_reasoning_effort(agent),
        run_seed=run_seed,
        started_at=started_wall.isoformat(),
        finished_at=finished_wall.isoformat(),
        duration_seconds=round(duration, 3),
        exit_code=exit_code,
        termination_reason=termination_reason,
        tokens_used=tracker.tokens,
        token_enforcement=_token_enforcement(agent),
        tool_calls=tracker.tool_calls,
        usage_verified=tracker.usage_verified,
        agent_completed=tracker.completed,
        budget_compliant=budget_compliant,
        trajectory=str(trajectory_path.relative_to(destination)),
        stderr_log=str(stderr_path.relative_to(destination)),
        workspace=str(workspace.relative_to(destination)),
        diagnostic=diagnostic,
        diagnostic_error=diagnostic_error,
        limits=limits,
        docker_resources=docker_resources,
        cli_version=_version(agent.value),
        sandbox_profile=sandbox_profile,
    )
    (destination / "run.json").write_text(
        json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    return result
