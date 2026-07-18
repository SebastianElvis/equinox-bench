from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from .models import ProcessResult


class ApalacheUnavailable(RuntimeError):
    pass


def cross_check_with_apalache(
    module: Path,
    *,
    config: Path | None = None,
    binary: Path | None = None,
    timeout_seconds: int = 600,
) -> ProcessResult:
    """Run optional Apalache 0.57-compatible oracle cross-checking.

    This result is intentionally separate from mandatory correctness scoring.
    """
    executable = binary or (
        Path(os.environ["APALACHE_MC"]) if "APALACHE_MC" in os.environ else None
    )
    if executable is None or not executable.is_file():
        raise ApalacheUnavailable("set APALACHE_MC to an Apalache 0.57 apalache-mc binary")
    command = [str(executable), "check"]
    if config:
        command.extend(["--config-file", str(config.resolve())])
    command.append(str(module.resolve()))
    started = time.monotonic()
    try:
        process = subprocess.run(
            command,
            cwd=module.parent,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
        return ProcessResult(
            command=command,
            exit_code=process.returncode,
            duration_seconds=time.monotonic() - started,
            stdout=process.stdout,
            stderr=process.stderr,
        )
    except subprocess.TimeoutExpired as exc:
        return ProcessResult(
            command=command,
            exit_code=None,
            timed_out=True,
            duration_seconds=time.monotonic() - started,
            stdout=exc.stdout or "",
            stderr=exc.stderr or "",
        )

