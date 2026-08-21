from __future__ import annotations

import hashlib
import json
import re
import subprocess
import uuid
from pathlib import Path

from .. import __version__
from ..io import directory_digest, load_model
from ..models import TaskSpec
from ..scored_profile import SCORED_EVALUATOR_PROFILE
from ..task_package import TASK_MANIFEST
from .schema import Check, CheckResult, TaskResult
from .scoring import execution_configuration

#: Each direction of the source comparison parses before it runs TLC.
#: `evaluate_task_behavior` caps that parse at 60 seconds.
_BEHAVIOR_PARSE_SECONDS = 60
_IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")
EVALUATOR_CODE_LABEL = "org.tla-agent-bench.evaluator-code-sha256"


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


def resolve_control_image(image: str) -> tuple[str, str, str, str]:
    """Resolve an image and return its code, rootfs, and runtime digests."""

    try:
        process = subprocess.run(
            [
                "docker",
                "image",
                "inspect",
                image,
                "--format",
                "{{json .}}",
            ],
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SandboxFailure("cannot inspect the evaluator image") from exc
    try:
        inspected = json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise SandboxFailure("evaluator image inspection is invalid") from exc
    if process.returncode != 0 or not isinstance(inspected, dict):
        raise SandboxFailure("cannot inspect the evaluator image")
    image_id = inspected.get("Id")
    config = inspected.get("Config")
    rootfs = inspected.get("RootFS")
    layers = rootfs.get("Layers") if isinstance(rootfs, dict) else None
    labels = config.get("Labels") if isinstance(config, dict) else None
    code_digest = (
        labels.get(EVALUATOR_CODE_LABEL) if isinstance(labels, dict) else None
    )
    if (
        not isinstance(image_id, str)
        or _IMAGE_ID.fullmatch(image_id) is None
        or not isinstance(code_digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", code_digest) is None
    ):
        raise SandboxFailure("evaluator image has no evaluator-code digest")
    if not isinstance(layers, list) or not layers or not all(
        isinstance(layer, str) and _IMAGE_ID.fullmatch(layer)
        for layer in layers
    ):
        raise SandboxFailure("evaluator image has invalid rootfs layers")
    rootfs_sha256 = hashlib.sha256(
        json.dumps(layers, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    normalized_config = dict(config)
    normalized_labels = dict(labels)
    normalized_labels.pop("org.opencontainers.image.revision", None)
    normalized_config["Labels"] = normalized_labels
    runtime_record = {
        "architecture": inspected.get("Architecture"),
        "config": normalized_config,
        "os": inspected.get("Os"),
        "rootfs_layers": layers,
    }
    if not all(
        isinstance(runtime_record[name], str)
        for name in ("architecture", "os")
    ):
        raise SandboxFailure("evaluator image has no platform attestation")
    runtime_sha256 = hashlib.sha256(
        json.dumps(
            runtime_record,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    name = image.split("@", maxsplit=1)[0]
    return f"{name}@{image_id}", code_digest, rootfs_sha256, runtime_sha256


def total_evaluator_timeout_seconds(
    task_root: Path,
    *,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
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


def _remove_container(container_name: str) -> None:
    """Force removal of one evaluator container."""

    try:
        process = subprocess.run(
            ["docker", "rm", "--force", container_name],
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        raise SandboxFailure("cannot remove the evaluator container") from exc
    if process.returncode != 0:
        raise SandboxFailure("cannot remove the evaluator container")


def _cleanup_after_failed_run(
    container_name: str,
    message: str,
    original: BaseException,
) -> None:
    """Remove a failed container and keep the first failure as the cause."""

    try:
        _remove_container(container_name)
    except SandboxFailure:
        raise SandboxFailure(
            f"{message} and cannot remove the evaluator container"
        ) from original


def _container_oom_killed(container_name: str) -> bool | None:
    """Read the Docker OOM state, or return nothing when it is unavailable."""

    try:
        process = subprocess.run(
            [
                "docker",
                "container",
                "inspect",
                "--format",
                "{{.State.OOMKilled}}",
                container_name,
            ],
            text=True,
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (subprocess.SubprocessError, OSError):
        return None
    state = process.stdout.strip()
    if process.returncode != 0 or state not in {"true", "false"}:
        return None
    return state == "true"


def _container_oom_result(task_root: Path, submission_root: Path) -> dict:
    """Return a conservative result after a confirmed container OOM kill."""

    task = load_model(task_root / TASK_MANIFEST, TaskSpec)
    summary = "The evaluator container reached its memory limit."
    result = TaskResult(
        task_id=task.task_id,
        task_digest=directory_digest(task_root),
        submission_digest=directory_digest(
            submission_root,
            include_runtime_artifacts=True,
        ),
        passed=False,
        infrastructure_error=None,
        checks=[
            CheckResult(
                check=check,
                passed=False,
                verdict="resource_limit",
                checks_run=0,
                summary=summary,
            )
            for check in Check
        ],
        metrics={},
        evaluator_version=__version__,
    )
    return result.model_dump(mode="json")


def score_in_docker(
    task_root: Path,
    submission_root: Path,
    *,
    image: str = "tla-agent-bench:local",
    timeout_seconds: int | None = None,
    workers: int = SCORED_EVALUATOR_PROFILE.workers,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
) -> dict:
    """Score an untrusted submission in a network-disabled container."""
    container_name = f"tlabench-{uuid.uuid4().hex}"
    command = [
        "docker",
        "run",
        "--name",
        container_name,
        "--network",
        "none",
        "--read-only",
        "--cpus",
        str(SCORED_EVALUATOR_PROFILE.container_cpus),
        "--memory",
        f"{SCORED_EVALUATOR_PROFILE.container_memory_gb}g",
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
        "--max-heap-gb",
        str(SCORED_EVALUATOR_PROFILE.java_heap_gb),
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
        _cleanup_after_failed_run(
            container_name,
            "evaluator container timed out",
            exc,
        )
        raise SandboxFailure("evaluator container timed out") from exc
    except (subprocess.SubprocessError, OSError) as exc:
        _cleanup_after_failed_run(
            container_name,
            "cannot run the evaluator container",
            exc,
        )
        raise SandboxFailure("cannot run the evaluator container") from exc
    except BaseException as exc:
        _cleanup_after_failed_run(
            container_name,
            "evaluator container execution was interrupted",
            exc,
        )
        raise
    try:
        oom_killed = _container_oom_killed(container_name)
    finally:
        _remove_container(container_name)
    if oom_killed is None:
        raise SandboxFailure("cannot inspect the evaluator container state")
    if oom_killed:
        return _container_oom_result(task_root, submission_root)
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
