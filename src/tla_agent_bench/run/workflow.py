"""The part of a supervised agent run that every run mode shares.

A mode stages a workspace outside the repository, runs the agent through
`executor`, saves the candidate, and writes one `run.json`. A mode adds only
what it stages, which prompt it builds, and which check it applies after the
agent exits.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..executor import AgentKind, AgentLimits, TokenEnforcement
from ..models import StrictModel


class RunRecordBase(StrictModel):
    """Executor facts that every run record carries. It makes no claim."""

    schema_version: str = "1.0"
    run_id: str
    task_id: str
    agent: AgentKind
    model: str
    reasoning_effort: str = "unrecorded"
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
    event_log: str
    stderr_log: str
    workspace: str
    limits: AgentLimits
    cli_version: str
    sandbox_profile: str


@dataclass
class RunPaths:
    """Paths for one run. `save_workspace` moves the workspace."""

    run_id: str
    destination: Path
    workspace: Path
    event_log_path: Path
    stderr_path: Path
    anonymous_root: Path

    def relative_record_paths(self) -> dict[str, str]:
        """Name the run outputs relative to the result directory."""

        return {
            "event_log": str(self.event_log_path.relative_to(self.destination)),
            "stderr_log": str(self.stderr_path.relative_to(self.destination)),
            "workspace": str(self.workspace.relative_to(self.destination)),
        }


def run_id_for(
    task_id: str,
    agent: AgentKind,
    run_seed: int,
    run_id_suffix: str = "",
) -> str:
    """Name the result directory of one task, agent, and seed.

    `open_run` reserves the directory and the scored stages look it up again,
    so both must derive the name here. A second spelling would make a stage
    miss a finished run and pay for it twice.
    """

    return f"{task_id}-{agent.value}-seed{run_seed}{run_id_suffix}"


def open_run(
    task_id: str,
    result_root: Path,
    *,
    agent: AgentKind,
    run_seed: int,
    run_id_suffix: str = "",
    workspace_prefix: str,
) -> RunPaths:
    """Reserve the result directory and stage an anonymous workspace.

    A paid run must not overwrite an earlier one, so an existing result
    directory is an error.
    """

    run_id = run_id_for(task_id, agent, run_seed, run_id_suffix)
    destination = result_root / run_id
    if destination.exists():
        raise FileExistsError(f"result directory already exists: {destination}")
    destination.mkdir(parents=True)
    anonymous_root = Path(tempfile.mkdtemp(prefix=workspace_prefix)).resolve()
    workspace = anonymous_root / "workspace"
    workspace.mkdir()
    return RunPaths(
        run_id=run_id,
        destination=destination,
        workspace=workspace,
        event_log_path=destination / "event_log.jsonl",
        stderr_path=destination / "stderr.log",
        anonymous_root=anonymous_root,
    )


def save_workspace(paths: RunPaths) -> None:
    """Copy the candidate into the result record. The scorer starts after this."""

    final_workspace = paths.destination / "workspace"
    shutil.copytree(paths.workspace, final_workspace)
    shutil.rmtree(paths.anonymous_root)
    paths.workspace = final_workspace


def write_run_record(result: StrictModel, destination: Path) -> None:
    """Write one `run.json` with deterministic key order."""

    write_run_payload(result.model_dump(mode="json"), destination)


def write_run_payload(payload: dict[str, Any], destination: Path) -> None:
    """Replace one run record without exposing an incomplete JSON file.

    Put the temporary file beside the run directory. A raw-data checkpoint
    stages only complete run directories, so it cannot publish this file.
    The rename stays on one file system and is atomic.
    """

    final = destination / "run.json"
    temporary = destination.parent / (
        f".{destination.name}.run-{uuid.uuid4().hex}.tmp"
    )
    try:
        temporary.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        temporary.replace(final)
    finally:
        temporary.unlink(missing_ok=True)


def budget_prose(limits: AgentLimits) -> str:
    """State the budget. Fixed text can become inconsistent with the limits."""

    return (
        f"Budgets: {limits.wall_time_seconds} seconds, "
        f"{limits.token_limit} total tokens,\n"
        f"{limits.tool_call_limit} tool calls, {limits.cpus} CPUs, "
        f"{limits.memory_gb} GB RAM."
    )


# Compatibility name for clients that imported the old function.
freeze_workspace = save_workspace
