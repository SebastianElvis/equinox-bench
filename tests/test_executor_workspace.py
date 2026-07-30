from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tla_agent_bench.executor.workspace import ToolRequestService


def test_tool_timeout_force_removes_named_container(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request_root = tmp_path / ".tool-requests"
    requests = request_root / "requests"
    responses = request_root / "responses"
    requests.mkdir(parents=True)
    responses.mkdir()
    request = requests / "request-id.json"
    request.write_text(
        json.dumps({"tool": "tlc", "args": [], "cwd": "."}),
        encoding="utf-8",
    )
    calls: list[tuple[list[str], int | float | None]] = []

    def fake_run(command: list[str], **kwargs):
        calls.append((command, kwargs.get("timeout")))
        if command[:2] == ["docker", "run"]:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    service = ToolRequestService(
        tmp_path,
        image="tla-agent-bench:test",
        cpus=8,
        memory_gb=16,
    )

    service._handle(request)

    run_command, run_timeout = calls[0]
    container_name = run_command[run_command.index("--name") + 1]
    assert run_timeout == 900
    assert calls[1] == (
        ["docker", "rm", "--force", container_name],
        30,
    )
    response = json.loads(
        (responses / "request-id.json").read_text(encoding="utf-8")
    )
    assert response == {
        "exit_code": 1,
        "stdout": "",
        "stderr": "Tool request service error: TLA tool container timed out\n",
    }
