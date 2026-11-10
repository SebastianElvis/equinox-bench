"""The vendor-neutral supervision loop.

Every executor runs through this loop. The loop applies the filesystem
sandbox, streams the event_log, stops the agent at the first exceeded
budget, and reports the observed usage.
"""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from .base import (
    AgentLimits,
    ExecutionRecord,
    Executor,
    accounting_budget_compliant,
)
from .workspace import REPOSITORY, ToolRequestService


def sandbox_command(command: list[str], repository: Path = REPOSITORY) -> tuple[list[str], str]:
    """Prevent the model process from reading the benchmark repository.

    Agent workspaces live outside the repository, and the macOS Seatbelt
    profile denies both reads and writes to the entire repository tree. The
    host request service remains outside this subprocess sandbox.
    """
    if sys.platform != "darwin":
        raise RuntimeError(
            "official CLI runs require an external filesystem sandbox on this platform"
        )
    escaped = str(repository.resolve()).replace("\\", "\\\\").replace('"', '\\"')
    profile = (
        "(version 1)\n"
        "(allow default)\n"
        f'(deny file-read* file-write* (subpath "{escaped}"))\n'
    )
    return ["sandbox-exec", "-p", profile, *command], "seatbelt-repository-deny-v1"


def preflight_sandbox(workspace: Path, repository: Path = REPOSITORY) -> None:
    """Verify the outer Seatbelt boundary before a paid run starts."""

    probe = workspace / ".sandbox-write-probe"
    # Verify the benchmark's outer Seatbelt boundary without coupling this
    # evaluation system to a named profile in the user's Codex configuration. The actual
    # Codex invocation still applies its own workspace-write sandbox.
    inner = ["/usr/bin/touch", str(probe)]
    command, _ = sandbox_command(inner, repository)
    process = subprocess.run(
        command,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )
    if process.returncode != 0 or not probe.is_file():
        raise RuntimeError(
            "agent filesystem sandbox preflight failed: "
            + (process.stderr or process.stdout)[-500:]
        )
    probe.unlink()


def _reader(stream: TextIO, label: str, output: queue.Queue[tuple[str, str | None]]) -> None:
    try:
        for line in iter(stream.readline, ""):
            output.put((label, line))
    finally:
        output.put((label, None))


def execute(
    executor: Executor,
    *,
    workspace: Path,
    prompt: str,
    limits: AgentLimits,
    evaluator_image: str,
    event_log_path: Path,
    stderr_path: Path,
) -> ExecutionRecord:
    """Run one agent under the declared budgets and record what happened.

    The caller stages the workspace and owns every output file outside it. This
    function applies no benchmark score and reads no private task material.
    The denied repository tree is this package's own repository root, so a
    caller cannot widen the sandbox.
    """

    preflight_sandbox(workspace)
    command, sandbox_profile = sandbox_command(executor.command(workspace))
    tracker = executor.new_tracker()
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
    env.update(executor.environment(workspace))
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
    request_service = ToolRequestService(
        workspace, evaluator_image, limits.cpus, limits.memory_gb
    )
    request_service.start()
    process.stdin.write(prompt)
    process.stdin.close()
    events: queue.Queue[tuple[str, str | None]] = queue.Queue()
    threads = [
        threading.Thread(target=_reader, args=(process.stdout, "stdout", events), daemon=True),
        threading.Thread(target=_reader, args=(process.stderr, "stderr", events), daemon=True),
    ]
    for thread in threads:
        thread.start()
    ended_streams: set[str] = set()
    with event_log_path.open("w", encoding="utf-8") as event_log, stderr_path.open(
        "w", encoding="utf-8"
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
                event_log.write(line)
                event_log.flush()
                tracker.consume(line)
            else:
                error_log.write(line)
                error_log.flush()
        exit_code = process.wait(timeout=10)
        request_service.stop()
    # Measure the agent, not the host. File copying happens after this
    # point and must not count against the wall-clock budget.
    duration = time.monotonic() - started
    finished_wall = datetime.now(UTC)
    if termination_reason == "completed" and (
        exit_code != 0 or tracker.failed or not tracker.completed
    ):
        # A failed run that reached the provider output cap ended at a limit
        # that the agent caused. Any other failed run is an agent error.
        termination_reason = (
            "output_token_limit" if tracker.output_limited else "agent_error"
        )

    budget_compliant = accounting_budget_compliant(
        duration_seconds=duration,
        tokens_used=tracker.tokens,
        tool_calls=tracker.tool_calls,
        termination_reason=termination_reason,
        limits=limits,
    )
    return ExecutionRecord(
        agent=executor.kind,
        model=executor.model,
        reasoning_effort=executor.effort,
        token_enforcement=executor.token_enforcement,
        started_at=started_wall.isoformat(),
        finished_at=finished_wall.isoformat(),
        duration_seconds=round(duration, 3),
        exit_code=exit_code,
        termination_reason=termination_reason,
        tokens_used=tracker.tokens,
        tool_calls=tracker.tool_calls,
        usage_verified=tracker.usage_verified,
        agent_completed=tracker.completed,
        budget_compliant=budget_compliant,
        cli_version=executor.cli_version(),
        sandbox_profile=sandbox_profile,
    )
