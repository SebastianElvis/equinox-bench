from __future__ import annotations

import json
import re
import subprocess
import uuid
from pathlib import Path

from ..io import load_model
from ..models import TaskSpec
from ..task_package import TASK_MANIFEST
from ..tla.probe import DEFAULT_TIMEOUT_SECONDS
from .scoring import execution_configuration

#: Each direction of the source comparison parses before it runs TLC.
#: `evaluate_task_behavior` caps that parse at 60 seconds.
_BEHAVIOR_PARSE_SECONDS = 60
_IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")


class SandboxFailure(RuntimeError):
    pass


def resolve_evaluator_image(image: str) -> str:
    """Resolve a local image reference to one immutable image ID."""

    try:
        process = subprocess.run(
            [
                "docker",
                "image",
                "inspect",
                image,
                "--format",
                "{{.Id}}",
            ],
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SandboxFailure("cannot inspect the evaluator image") from exc
    image_id = process.stdout.strip()
    if process.returncode != 0 or not _IMAGE_ID.fullmatch(image_id):
        raise SandboxFailure("cannot resolve the evaluator image to an ID")
    name = image.split("@", maxsplit=1)[0]
    return f"{name}@{image_id}"


def total_evaluator_timeout_seconds(
    task_root: Path,
    *,
    behavior_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> int:
    """Return a container deadline that cannot preempt declared inner stages."""

    task = load_model(task_root / TASK_MANIFEST, TaskSpec)

    # Candidate SANY, Docker startup, result encoding, and cleanup. One
    # deterministic bound keeps the outer isolation policy independent of the
    # submitted module.
    declared = 180

    # The execution check runs TLC once under the small configuration bound.
    declared += execution_configuration(task).timeout_seconds

    # The source comparison runs one parse and one TLC process for each of
    # the two directions.
    declared += 2 * (behavior_timeout_seconds + _BEHAVIOR_PARSE_SECONDS)

    # Inner processes enforce every declared stage timeout. The outer deadline
    # is only a final time limit. It includes a 10% scheduling and cleanup margin.
    return max(900, declared + max(120, declared // 10))


def score_in_docker(
    task_root: Path,
    submission_root: Path,
    *,
    image: str = "tla-agent-bench:local",
    timeout_seconds: int | None = None,
    workers: int = 1,
    behavior_timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict:
    """Score an untrusted submission in a network-disabled container."""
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
        "--behavior-timeout-seconds",
        str(behavior_timeout_seconds),
    ]
    # The outer deadline must never preempt an inner stage, so it grows with
    # the behavior budget that the inner command receives.
    effective_timeout = (
        timeout_seconds
        if timeout_seconds is not None
        else total_evaluator_timeout_seconds(
            task_root, behavior_timeout_seconds=behavior_timeout_seconds
        )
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
        # Explicitly remove it so timeout handling cannot leave an evaluator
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
    """Remove private diagnostics from each evaluator check.

    A check diagnostic contains TLC traces and generated module names. Only the
    verdict, count, and fixed summary cross the trust boundary.
    """

    checks = result.get("checks") or []
    return {
        "schema_version": result.get("schema_version"),
        "task_id": result.get("task_id"),
        "task_digest": result.get("task_digest"),
        "submission_digest": result.get("submission_digest"),
        "passed": result.get("passed"),
        "infrastructure_error": result.get("infrastructure_error"),
        "evaluator_version": result.get("evaluator_version"),
        "metrics": result.get("metrics", {}),
        "checks": [
            {
                "check": check.get("check"),
                "passed": check.get("passed"),
                "verdict": check.get("verdict"),
                "checks_run": check.get("checks_run"),
                "summary": check.get("summary"),
            }
            for check in checks
        ],
    }
