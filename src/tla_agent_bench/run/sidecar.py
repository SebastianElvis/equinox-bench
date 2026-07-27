"""Run the semantic evaluator for one slot as a separate process.

This sidecar is not the oracle. It compares a candidate against the public
semantic contract in `analysis/`, and it may not claim a benchmark score.

The host lock lives here because this is the only caller. Two semantic
evaluations on one host contend for local TLC liveness and RMI resources, so
they run one at a time.
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from ..executor import REPOSITORY, AgentLimits

SEMANTIC_CONTRACT = "analysis/semantic-validation/contract.yaml"
SEMANTIC_CONFIG = "analysis/semantic-validation/config.cfg"


HOST_PROBE_LOCK_ENV = "TLABENCH_GOLD_PROBE_LOCK"
DEFAULT_HOST_PROBE_LOCK = Path("/tmp/tla-agent-bench-gold-probe.lock")


@contextmanager
def exclusive_host_probe_lock(path: Path | None = None) -> Iterator[Path]:
    """Serialize resource-sensitive semantic evaluations on one host."""

    lock_path = path or Path(
        os.environ.get(HOST_PROBE_LOCK_ENV, str(DEFAULT_HOST_PROBE_LOCK))
    )
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def run_semantic_sidecar(
    *,
    manifest_path: str,
    candidate: Path,
    image: str,
    limits: AgentLimits,
    timeout_seconds: int,
) -> dict[str, Any]:
    """Run the semantic checker in a networkless evaluator container.

    The caller stores the payload. This function only produces it.
    """

    manifest = REPOSITORY / manifest_path
    task_dir = manifest.parent
    contract = task_dir / SEMANTIC_CONTRACT
    config = task_dir / SEMANTIC_CONFIG
    command = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--cpus",
        str(limits.cpus),
        "--memory",
        f"{limits.memory_gb}g",
        "-v",
        f"{REPOSITORY}:/workspace:ro",
        "-v",
        f"{candidate.resolve()}:/candidate:ro",
        image,
        "evaluate-task-semantics",
        f"/workspace/{manifest_path}",
        "/candidate",
        f"/workspace/{contract.relative_to(REPOSITORY).as_posix()}",
        f"/workspace/{config.relative_to(REPOSITORY).as_posix()}",
        "--root",
        f"/workspace/{task_dir.relative_to(REPOSITORY).as_posix()}",
        "--timeout-seconds",
        str(timeout_seconds),
    ]
    # The host lock already limits this evaluator to one process on this
    # host, so it needs no second concurrency control.
    with exclusive_host_probe_lock():
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds + 30,
        )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(
            f"semantic sidecar returned invalid JSON "
            f"(exit {completed.returncode}): {detail}"
        ) from exc
    if completed.returncode not in {0, 2}:
        raise RuntimeError(
            f"semantic sidecar failed with exit {completed.returncode}: "
            f"{completed.stderr.strip()}"
        )
    if (
        payload.get("official_pass") is not None
        or payload.get("semantic_score") is not None
    ):
        raise RuntimeError("semantic sidecar must not claim a benchmark score")
    return payload
