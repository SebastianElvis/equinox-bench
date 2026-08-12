from __future__ import annotations

import json
import subprocess
import threading
from pathlib import Path

import pytest

from tla_agent_bench.executor.workspace import ToolRequestService


def _write_request(tmp_path: Path) -> tuple[Path, Path]:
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
    return request, responses


def test_tool_timeout_force_removes_named_container(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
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


def test_stop_force_removes_active_container_and_waits_for_response(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _, responses = _write_request(tmp_path)
    run_started = threading.Event()
    container_removed = threading.Event()
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs):
        del kwargs
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            run_started.set()
            assert container_removed.wait(timeout=2)
            return subprocess.CompletedProcess(command, 137, "", "removed")
        assert command[:3] == ["docker", "rm", "--force"]
        container_removed.set()
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    service = ToolRequestService(
        tmp_path,
        image="tla-agent-bench:test",
        cpus=8,
        memory_gb=16,
    )
    service.start()
    assert run_started.wait(timeout=2)

    service.stop()

    assert not service.thread.is_alive()
    run_command = next(command for command in calls if command[:2] == ["docker", "run"])
    container_name = run_command[run_command.index("--name") + 1]
    assert ["docker", "rm", "--force", container_name] in calls
    response = json.loads(
        (responses / "request-id.json").read_text(encoding="utf-8")
    )
    assert response == {
        "exit_code": 137,
        "stdout": "",
        "stderr": "removed",
    }


def test_stop_retries_removal_when_container_has_not_started(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _, responses = _write_request(tmp_path)
    run_started = threading.Event()
    container_removed = threading.Event()
    removal_count = 0

    def fake_run(command: list[str], **kwargs):
        nonlocal removal_count
        del kwargs
        if command[:2] == ["docker", "run"]:
            run_started.set()
            assert container_removed.wait(timeout=2)
            return subprocess.CompletedProcess(command, 137, "", "removed")
        removal_count += 1
        if removal_count == 2:
            container_removed.set()
        return subprocess.CompletedProcess(command, int(removal_count == 1), "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    service = ToolRequestService(
        tmp_path,
        image="tla-agent-bench:test",
        cpus=8,
        memory_gb=16,
    )
    service.start()
    assert run_started.wait(timeout=2)

    service.stop()

    assert removal_count == 2
    assert not service.thread.is_alive()
    assert (responses / "request-id.json").is_file()


def test_stop_does_not_start_a_queued_request(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    (request.parent / "z-request-id.json").write_text(
        request.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    run_started = threading.Event()
    container_removed = threading.Event()
    run_count = 0

    def fake_run(command: list[str], **kwargs):
        nonlocal run_count
        del kwargs
        if command[:2] == ["docker", "run"]:
            run_count += 1
            run_started.set()
            assert container_removed.wait(timeout=2)
            return subprocess.CompletedProcess(command, 137, "", "removed")
        container_removed.set()
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    service = ToolRequestService(
        tmp_path,
        image="tla-agent-bench:test",
        cpus=8,
        memory_gb=16,
    )
    service.start()
    assert run_started.wait(timeout=2)

    service.stop()

    assert run_count == 1
    assert (responses / "request-id.json").is_file()
    assert not (responses / "z-request-id.json").exists()
