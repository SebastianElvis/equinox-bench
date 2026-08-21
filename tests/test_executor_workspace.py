from __future__ import annotations

import json
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path

import pytest

from tla_agent_bench.executor import workspace as workspace_module
from tla_agent_bench.executor.workspace import ToolRequestService, request_wrapper


class _FakeDockerProcess:
    """Model one Docker CLI that can stay open after the daemon finishes."""

    def __init__(
        self,
        command: list[str],
        *,
        stdout: str = "",
        stderr: str = "",
        returncode: int = 0,
        hangs: bool = False,
        on_communicate: Callable[[], None] | None = None,
    ) -> None:
        self.command = command
        self.stdout = stdout
        self.stderr = stderr
        self.final_returncode = returncode
        self.returncode: int | None = None
        self.hangs = hangs
        self.on_communicate = on_communicate
        self.terminated = False
        self.killed = False

    def poll(self) -> int | None:
        return self.returncode

    def communicate(self, timeout: float | None = None) -> tuple[str, str]:
        if self.on_communicate is not None:
            self.on_communicate()
        if self.hangs and not self.terminated and not self.killed:
            raise subprocess.TimeoutExpired(self.command, timeout)
        if self.returncode is None:
            self.returncode = self.final_returncode
        return self.stdout, self.stderr

    def terminate(self) -> None:
        self.terminated = True
        self.returncode = -15

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9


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


def _state(status: str, exit_code: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        ["docker", "inspect"],
        0,
        json.dumps({"Status": status, "ExitCode": exit_code}),
        "",
    )


def _response(responses: Path) -> dict[str, object]:
    return json.loads(
        (responses / "request-id.json").read_text(encoding="utf-8")
    )


def test_wrapper_deadline_includes_container_cleanup() -> None:
    wrapper = request_wrapper("tlc")

    assert "time.monotonic() + 1080" in wrapper
    assert workspace_module.TOOL_CONTAINER_TIMEOUT_SECONDS == 900


def test_detached_container_preserves_output_and_exit_status(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    states = iter([_state("created"), _state("running"), _state("exited", 7)])
    run_calls: list[list[str]] = []
    processes: list[_FakeDockerProcess] = []

    def fake_run(command: list[str], **kwargs):
        del kwargs
        run_calls.append(command)
        if command[:2] == ["docker", "inspect"]:
            return next(states)
        if command[:2] == ["docker", "logs"]:
            return subprocess.CompletedProcess(command, 0, "tool output", "tool error")
        return subprocess.CompletedProcess(command, 0, "", "")

    def fake_popen(command: list[str], **kwargs):
        del kwargs
        if command[:2] == ["docker", "start"]:
            process = _FakeDockerProcess(command, stdout="container-name\n")
        else:
            assert command[:2] == ["docker", "wait"]
            process = _FakeDockerProcess(command, stdout="7\n")
        processes.append(process)
        return process

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    service = ToolRequestService(
        tmp_path,
        image="tla-agent-bench:test",
        cpus=8,
        memory_gb=16,
    )

    service._handle(request)

    create = run_calls[0]
    assert create[:2] == ["docker", "create"]
    assert "--rm" not in create
    container_name = create[create.index("--name") + 1]
    assert ["docker", "logs", container_name] in run_calls
    assert ["docker", "rm", "--force", container_name] in run_calls
    assert [process.command[:2] for process in processes] == [
        ["docker", "start"],
        ["docker", "wait"],
    ]
    assert _response(responses) == {
        "exit_code": 7,
        "stdout": "tool output",
        "stderr": "tool error",
    }


def test_hung_start_cli_does_not_hide_fast_container_exit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    states = iter([_state("created"), _state("exited", 0)])
    start_process: _FakeDockerProcess | None = None

    def fake_run(command: list[str], **kwargs):
        del kwargs
        if command[:2] == ["docker", "inspect"]:
            return next(states)
        if command[:2] == ["docker", "logs"]:
            return subprocess.CompletedProcess(command, 0, "done", "")
        return subprocess.CompletedProcess(command, 0, "", "")

    def fake_popen(command: list[str], **kwargs):
        nonlocal start_process
        del kwargs
        assert command[:2] == ["docker", "start"]
        start_process = _FakeDockerProcess(command, hangs=True)
        return start_process

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    service = ToolRequestService(tmp_path, "tla-agent-bench:test", 8, 16)

    service._handle(request)

    assert start_process is not None
    assert start_process.terminated
    assert _response(responses) == {
        "exit_code": 0,
        "stdout": "done",
        "stderr": "",
    }


def test_hung_wait_cli_uses_terminal_container_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    states = iter([_state("created"), _state("running"), _state("exited", 137)])
    wait_process: _FakeDockerProcess | None = None

    def fake_run(command: list[str], **kwargs):
        del kwargs
        if command[:2] == ["docker", "inspect"]:
            return next(states)
        if command[:2] == ["docker", "logs"]:
            return subprocess.CompletedProcess(command, 0, "", "killed")
        return subprocess.CompletedProcess(command, 0, "", "")

    def fake_popen(command: list[str], **kwargs):
        nonlocal wait_process
        del kwargs
        if command[:2] == ["docker", "start"]:
            return _FakeDockerProcess(command, stdout="container-name\n")
        wait_process = _FakeDockerProcess(command, hangs=True)
        return wait_process

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    service = ToolRequestService(tmp_path, "tla-agent-bench:test", 8, 16)

    service._handle(request)

    assert wait_process is not None
    assert wait_process.terminated
    assert _response(responses) == {
        "exit_code": 137,
        "stdout": "",
        "stderr": "killed",
    }


def test_container_timeout_force_removes_named_container(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    remove_calls: list[list[str]] = []
    inspect_count = 0

    def fake_run(command: list[str], **kwargs):
        nonlocal inspect_count
        del kwargs
        if command[:2] == ["docker", "inspect"]:
            inspect_count += 1
            status = "created" if inspect_count == 1 else "running"
            return _state(status)
        if command[:3] == ["docker", "rm", "--force"]:
            remove_calls.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    def fake_popen(command: list[str], **kwargs):
        del kwargs
        if command[:2] == ["docker", "start"]:
            return _FakeDockerProcess(command, stdout="container-name\n")
        return _FakeDockerProcess(command, hangs=True)

    monkeypatch.setattr(workspace_module, "TOOL_CONTAINER_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(workspace_module, "DOCKER_WAIT_POLL_SECONDS", 0.001)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    service = ToolRequestService(tmp_path, "tla-agent-bench:test", 8, 16)

    service._handle(request)

    assert len(remove_calls) == 1
    assert _response(responses) == {
        "exit_code": 1,
        "stdout": "",
        "stderr": "Tool request service error: TLA tool container timed out\n",
    }


def test_stop_removes_container_and_does_not_start_queued_request(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    (request.parent / "z-request-id.json").write_text(
        request.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    wait_started = threading.Event()
    removed = threading.Event()
    create_count = 0
    inspect_count = 0

    def fake_run(command: list[str], **kwargs):
        nonlocal create_count, inspect_count
        del kwargs
        if command[:2] == ["docker", "create"]:
            create_count += 1
            return subprocess.CompletedProcess(command, 0, "", "")
        if command[:2] == ["docker", "inspect"]:
            if removed.is_set():
                return subprocess.CompletedProcess(command, 1, "", "not found")
            inspect_count += 1
            status = "created" if inspect_count == 1 else "running"
            return _state(status)
        if command[:3] == ["docker", "rm", "--force"]:
            removed.set()
        return subprocess.CompletedProcess(command, 0, "", "")

    def fake_popen(command: list[str], **kwargs):
        del kwargs
        if command[:2] == ["docker", "start"]:
            return _FakeDockerProcess(command, stdout="container-name\n")
        return _FakeDockerProcess(
            command,
            hangs=True,
            on_communicate=wait_started.set,
        )

    monkeypatch.setattr(workspace_module, "DOCKER_WAIT_POLL_SECONDS", 0.01)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    service = ToolRequestService(tmp_path, "tla-agent-bench:test", 8, 16)
    service.start()
    assert wait_started.wait(timeout=2)

    service.stop()

    assert removed.is_set()
    assert not service.thread.is_alive()
    assert create_count == 1
    assert (responses / "request-id.json").is_file()
    assert not (responses / "z-request-id.json").exists()


def test_create_failure_still_runs_named_cleanup(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    request, responses = _write_request(tmp_path)
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs):
        del kwargs
        calls.append(command)
        if command[:2] == ["docker", "create"]:
            return subprocess.CompletedProcess(command, 125, "", "create failed")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    service = ToolRequestService(tmp_path, "tla-agent-bench:test", 8, 16)

    service._handle(request)

    create = calls[0]
    container_name = create[create.index("--name") + 1]
    assert ["docker", "rm", "--force", container_name] in calls
    assert _response(responses) == {
        "exit_code": 1,
        "stdout": "",
        "stderr": (
            "Tool request service error: TLA tool container create failed "
            "with exit 125: create failed\n"
        ),
    }
