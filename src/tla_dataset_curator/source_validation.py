"""Stage 1 of the import process: import and validate one source.

The stage imports a recorded source root byte-for-byte, runs its bounded
execution, and writes the bounded-execution record into the task package. A
root becomes a validated transition system only when both steps pass. If the
bounded execution fails, the stage records the failed process result. It does
not omit the result or use a permissive default.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from tla_agent_bench.intake import import_task_source
from tla_agent_bench.task_package import BOUNDED_EXECUTION, TASK_MANIFEST
from tla_agent_bench.tla.probe import (
    DEFAULT_TIMEOUT_SECONDS,
    pinned_toolchain,
    smoke_task,
    source_execution_receipt,
)


def validate_source(
    manifest_path: Path,
    *,
    checkout: Path,
    output: Path,
    external_checkouts: dict[str, Path] | None = None,
    jar: Path | None = None,
    configs: list[str] | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    workers: int = 1,
    max_heap_gb: int | None = None,
    toolchain: Any | None = None,
) -> dict[str, Any]:
    """Import a recorded source, then record its bounded execution."""

    # Attest the toolchain before the import writes anything. An absent or
    # unverified JAR must not leave a partial package on disk.
    if toolchain is None:
        toolchain = pinned_toolchain(jar, max_heap_gb=max_heap_gb)

    _, imported = import_task_source(
        manifest_path,
        checkout=checkout,
        output=output,
        external_checkouts=external_checkouts,
    )

    package_manifest = output / TASK_MANIFEST
    execution = smoke_task(
        package_manifest,
        toolchain,
        package_root=output,
        configs=configs,
        timeout_seconds=timeout_seconds,
        workers=workers,
    )

    record = output / BOUNDED_EXECUTION
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(
        yaml.safe_dump(source_execution_receipt(execution), sort_keys=False),
        encoding="utf-8",
    )

    return {
        "source_validated": bool(execution["diagnostic_passed"]),
        "package": output.as_posix(),
        "import": imported,
        "bounded_execution": execution,
        "bounded_execution_record": BOUNDED_EXECUTION.as_posix(),
    }
