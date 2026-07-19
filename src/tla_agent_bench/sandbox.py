from __future__ import annotations

import json
import subprocess
import uuid
from pathlib import Path

from .io import load_model
from .models import PrivateTaskSpec, TaskSpec
from .traces import TraceCorpus


class SandboxFailure(RuntimeError):
    pass


def aggregate_timeout_seconds(task_root: Path) -> int:
    """Return a container deadline that cannot preempt declared inner stages."""

    task = load_model(task_root / "task.yaml", TaskSpec)
    private = load_model(task_root / "private" / "checks.yaml", PrivateTaskSpec)

    # PlusCal translation, candidate SANY, Docker startup, result encoding, and
    # cleanup. Direct submissions use less, but one deterministic bound keeps
    # the outer isolation policy independent of submission mode.
    declared = 180
    declared += sum(check.timeout_seconds for check in private.checks)

    # Bidirectional bounded refinement may run twice when a private oracle is
    # present and has no projected auxiliary state. Each evaluator-generated
    # two-model composition receives twice the small execution timeout.
    if (task_root / "private" / "oracle" / "Solution.tla").is_file():
        small = next(config for config in task.configurations if config.kind == "small")
        declared += 4 * small.timeout_seconds

    trace_path = task_root / "private" / "traces.yaml"
    if trace_path.is_file():
        traces = load_model(trace_path, TraceCorpus)
        config_timeouts = {
            config.kind: config.timeout_seconds for config in task.configurations
        }
        declared += sum(
            config_timeouts[witness.config] for witness in traces.witnesses
        )

    # Inner processes enforce every declared stage timeout. The outer deadline
    # is only a final containment backstop, with 10% scheduling/cleanup margin.
    return max(900, declared + max(120, declared // 10))


def score_in_docker(
    task_root: Path,
    submission_root: Path,
    *,
    image: str = "tla-agent-bench:local",
    timeout_seconds: int | None = None,
    curation: bool = False,
    workers: int = 1,
) -> dict:
    """Score an untrusted submission in a separate networkless container."""
    container_name = f"tlabench-{uuid.uuid4().hex}"
    command = [
        "docker",
        "run",
        "--rm",
        "--name",
        container_name,
        "--network",
        "none",
        "--read-only",
        "--cpus",
        "8",
        "--memory",
        "16g",
        "--pids-limit",
        "256",
        "--security-opt",
        "no-new-privileges:true",
        "--cap-drop",
        "ALL",
        "--tmpfs",
        "/tmp:size=2g,mode=1777",
        "--mount",
        f"type=bind,src={task_root.resolve()},dst=/input/task,readonly",
        "--mount",
        f"type=bind,src={submission_root.resolve()},dst=/input/submission,readonly",
        image,
        "score",
        "/input/task",
        "/input/submission",
        "--workers",
        str(workers),
    ]
    if curation:
        command.append("--curation")
    effective_timeout = (
        timeout_seconds
        if timeout_seconds is not None
        else aggregate_timeout_seconds(task_root)
    )
    try:
        process = subprocess.run(
            command,
            text=True,
            capture_output=True,
            timeout=effective_timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        # Killing the Docker CLI does not stop its daemon-owned container.
        # Explicitly remove it so timeout handling cannot leak an evaluator
        # with mounted task/private inputs.
        try:
            subprocess.run(
                ["docker", "rm", "--force", container_name],
                text=True,
                capture_output=True,
                timeout=30,
                check=False,
            )
        except (subprocess.SubprocessError, OSError):
            pass
        raise SandboxFailure("evaluator container timed out") from exc
    if process.returncode not in {0, 2}:
        raise SandboxFailure(
            f"evaluator container failed with exit {process.returncode}: "
            f"{process.stderr[-1000:]}"
        )
    try:
        return json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise SandboxFailure("evaluator returned invalid JSON") from exc


def redact_result(result: dict) -> dict:
    """Remove private check identities and per-check diagnostics."""
    return {
        "schema_version": result.get("schema_version"),
        "task_id": result.get("task_id"),
        "task_digest": result.get("task_digest"),
        "submission_digest": result.get("submission_digest"),
        "passed": result.get("passed"),
        "evaluator_version": result.get("evaluator_version"),
        "metrics": result.get("metrics", {}),
        "gates": [
            {
                "gate": gate.get("gate"),
                "passed": gate.get("passed"),
                "checks_run": gate.get("checks_run"),
                "summary": gate.get("summary"),
            }
            for gate in result.get("gates", [])
        ],
    }
