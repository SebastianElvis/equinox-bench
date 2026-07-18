from __future__ import annotations

import json
import subprocess
from pathlib import Path


class SandboxFailure(RuntimeError):
    pass


def score_in_docker(
    task_root: Path,
    submission_root: Path,
    *,
    image: str = "tla-agent-bench:local",
    timeout_seconds: int = 900,
    curation: bool = False,
) -> dict:
    """Score an untrusted submission in a separate networkless container."""
    command = [
        "docker",
        "run",
        "--rm",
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
    ]
    if curation:
        command.append("--curation")
    try:
        process = subprocess.run(
            command,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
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
