from __future__ import annotations

import json
import subprocess
import uuid
from pathlib import Path

from ..io import load_model
from ..models import TaskSpec
from ..tla.probe import DEFAULT_TIMEOUT_SECONDS
from .scoring import execution_configuration

#: Each direction of the upstream comparison parses before it runs TLC.
#: `evaluate_task_semantics` caps that parse at 60 seconds.
_SEMANTIC_PARSE_SECONDS = 60


class SandboxFailure(RuntimeError):
    pass


def aggregate_timeout_seconds(
    task_root: Path,
    *,
    semantic_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> int:
    """Return a container deadline that cannot preempt declared inner stages."""

    task = load_model(task_root / "task.yaml", TaskSpec)

    # Candidate SANY, Docker startup, result encoding, and cleanup. One
    # deterministic bound keeps the outer isolation policy independent of the
    # submitted module.
    declared = 180

    # The execution gate runs TLC once, under the small configuration bound.
    declared += execution_configuration(task).timeout_seconds

    # The upstream comparison runs one parse and one TLC process for each of
    # the two directions.
    declared += 2 * (semantic_timeout_seconds + _SEMANTIC_PARSE_SECONDS)

    # Inner processes enforce every declared stage timeout. The outer deadline
    # is only a final containment backstop, with 10% scheduling/cleanup margin.
    return max(900, declared + max(120, declared // 10))


def score_in_docker(
    task_root: Path,
    submission_root: Path,
    *,
    image: str = "tla-agent-bench:local",
    timeout_seconds: int | None = None,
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
    """Remove the per-gate diagnostics that hold private evaluator output.

    A gate diagnostic carries TLC traces and evaluator-generated module names.
    Only the gate verdict, the count, and the fixed summary sentence cross the
    trust boundary. `infrastructure_error` names gates, not hosts or paths, so
    an aggregator can still tell an evaluator failure from a protocol failure.
    """

    return {
        "schema_version": result.get("schema_version"),
        "task_id": result.get("task_id"),
        "task_digest": result.get("task_digest"),
        "submission_digest": result.get("submission_digest"),
        "passed": result.get("passed"),
        "infrastructure_error": result.get("infrastructure_error"),
        "evaluator_version": result.get("evaluator_version"),
        "metrics": result.get("metrics", {}),
        "gates": [
            {
                "gate": gate.get("gate"),
                "passed": gate.get("passed"),
                "verdict": gate.get("verdict"),
                "checks_run": gate.get("checks_run"),
                "summary": gate.get("summary"),
            }
            for gate in result.get("gates", [])
        ],
    }
