"""The tool interface that an agent workspace gets.

The agent process never runs the TLA+ tools itself. It calls a tool script.
The script writes a request file. A host request service reads the file and
runs the tool in a network-disabled container. This module contains the tool
script, request service, and shared workspace layout.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]
QUICK_REFERENCE = REPOSITORY / "src/tla_agent_bench/assets/TLA_QUICK_REFERENCE.md"

REQUEST_TOOLS = {
    "sany": "tla2sany.SANY",
    "tlc": "tlc2.TLC",
}

WRAPPERS = {
    "run-sany": "sany",
    "run-tlc": "tlc",
}

# A tool can run for 900 seconds inside its container. The wrapper gets an
# additional response interval for four bounded Docker control operations and
# scheduling overhead. This interval does not increase the execution budget.
TOOL_CONTAINER_TIMEOUT_SECONDS = 900
TOOL_RESPONSE_TIMEOUT_SECONDS = 1080
DOCKER_COMMAND_TIMEOUT_SECONDS = 30
DOCKER_START_POLL_SECONDS = 0.1
DOCKER_WAIT_POLL_SECONDS = 1.0
TERMINAL_CONTAINER_STATES = {"dead", "exited"}


def request_wrapper(tool_name: str) -> str:
    """Return the workspace script for one TLA+ tool."""

    return f"""#!/usr/bin/env python3
import json
import os
import sys
import time
import uuid
from pathlib import Path

workspace = Path(__file__).resolve().parents[1]
request_service = workspace / ".tool-requests"
requests = request_service / "requests"
responses = request_service / "responses"
identifier = str(uuid.uuid4())
cwd = Path.cwd().resolve()
try:
    relative_cwd = cwd.relative_to(workspace).as_posix()
except ValueError:
    print("TLA tool must be run inside the benchmark workspace", file=sys.stderr)
    raise SystemExit(2)
payload = {{"id": identifier, "tool": "{tool_name}", "args": sys.argv[1:], "cwd": relative_cwd}}
temporary = requests / (identifier + ".tmp")
request = requests / (identifier + ".json")
temporary.write_text(json.dumps(payload), encoding="utf-8")
temporary.replace(request)
response = responses / (identifier + ".json")
deadline = time.monotonic() + {TOOL_RESPONSE_TIMEOUT_SECONDS}
while not response.exists():
    if time.monotonic() >= deadline:
        print("TLA tool request service timed out", file=sys.stderr)
        raise SystemExit(124)
    time.sleep(0.05)
result = json.loads(response.read_text(encoding="utf-8"))
sys.stdout.write(result.get("stdout", ""))
sys.stderr.write(result.get("stderr", ""))
raise SystemExit(result.get("exit_code", 1))
"""


def stage_agent_workspace(workspace: Path, tool_jar: Path) -> None:
    """Create the agent tool interface that every run mode shares.

    The caller stages the task material. This function adds the quick
    reference, the recorded TLA+ Tools JAR, the tool scripts, the request
    directories, and the empty submission directory.
    """

    docs = workspace / "docs"
    docs.mkdir()
    shutil.copy2(QUICK_REFERENCE, docs / QUICK_REFERENCE.name)
    tools = workspace / "tools"
    tools.mkdir()
    shutil.copy2(tool_jar, tools / "tla2tools.jar")
    for name, tool_name in WRAPPERS.items():
        wrapper = tools / name
        wrapper.write_text(request_wrapper(tool_name), encoding="utf-8")
        wrapper.chmod(0o755)
    request_service = workspace / ".tool-requests"
    (request_service / "requests").mkdir(parents=True)
    (request_service / "responses").mkdir()
    (workspace / "submission").mkdir()


class ToolRequestService:
    """Run TLA+ tool requests in a network-disabled container."""

    def __init__(
        self,
        workspace: Path,
        image: str,
        cpus: int,
        memory_gb: int,
    ) -> None:
        self.workspace = workspace.resolve()
        self.image = image
        self.cpus = cpus
        self.memory_gb = memory_gb
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.seen: set[str] = set()
        self._active_lock = threading.Lock()
        self._active_container: str | None = None

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        """Stop the active tool container and wait for the service thread."""

        self.stop_event.set()
        while self.thread.is_alive():
            self._force_remove_active_container()
            self.thread.join(timeout=0.1)

    def _force_remove_active_container(self) -> None:
        """Remove the active Docker container when one request is running."""

        with self._active_lock:
            container_name = self._active_container
        if container_name is None:
            return
        try:
            subprocess.run(
                ["docker", "rm", "--force", container_name],
                text=True,
                capture_output=True,
                timeout=30,
                check=False,
            )
        except (subprocess.SubprocessError, OSError):
            pass

    @staticmethod
    def _terminate_cli(process: subprocess.Popen[str]) -> None:
        """Stop and reap one Docker CLI process."""

        if process.poll() is not None:
            process.communicate()
            return
        try:
            process.terminate()
        except OSError:
            pass
        try:
            process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
            except OSError:
                pass
            process.communicate()

    @staticmethod
    def _inspect_container_state(container_name: str) -> dict[str, object] | None:
        """Return a named container state, or None when it does not exist."""

        try:
            process = subprocess.run(
                [
                    "docker",
                    "inspect",
                    "--format",
                    "{{json .State}}",
                    container_name,
                ],
                text=True,
                capture_output=True,
                timeout=DOCKER_COMMAND_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("TLA tool container state check timed out") from exc
        if process.returncode != 0:
            return None
        try:
            state = json.loads(process.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError("TLA tool container returned invalid state") from exc
        if not isinstance(state, dict) or not isinstance(state.get("Status"), str):
            raise RuntimeError("TLA tool container returned invalid state")
        return state

    def _create_container(self, command: list[str], container_name: str) -> None:
        """Create the named container and verify its daemon-owned state."""

        try:
            process = subprocess.run(
                command,
                text=True,
                capture_output=True,
                timeout=DOCKER_COMMAND_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            # The daemon can create the object before the Docker CLI hangs.
            # The named object is the source of truth in that case.
            if self._inspect_container_state(container_name) is None:
                raise RuntimeError("TLA tool container create timed out") from exc
            return
        if process.returncode != 0:
            detail = (process.stderr or process.stdout)[-1000:]
            raise RuntimeError(
                f"TLA tool container create failed with exit {process.returncode}: "
                f"{detail}"
            )
        if self._inspect_container_state(container_name) is None:
            raise RuntimeError("TLA tool container disappeared after create")

    def _start_container(
        self,
        container_name: str,
        execution_deadline: float,
    ) -> dict[str, object]:
        """Start a container without trusting the Docker CLI to close."""

        process = subprocess.Popen(
            ["docker", "start", container_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        start_deadline = min(
            execution_deadline,
            time.monotonic() + DOCKER_COMMAND_TIMEOUT_SECONDS,
        )
        cli_output: tuple[str, str] | None = None
        try:
            while True:
                if self.stop_event.is_set():
                    raise RuntimeError("TLA tool request service stopped")
                if cli_output is None:
                    try:
                        cli_output = process.communicate(
                            timeout=DOCKER_START_POLL_SECONDS
                        )
                    except subprocess.TimeoutExpired:
                        pass
                state = self._inspect_container_state(container_name)
                if state is None:
                    raise RuntimeError("TLA tool container disappeared during start")
                status = state["Status"]
                if status == "running" or status in TERMINAL_CONTAINER_STATES:
                    return state
                if cli_output is not None and process.returncode != 0:
                    detail = (cli_output[1] or cli_output[0])[-1000:]
                    raise RuntimeError(
                        "TLA tool container start failed with exit "
                        f"{process.returncode}: {detail}"
                    )
                if time.monotonic() >= start_deadline:
                    raise RuntimeError("TLA tool container start timed out")
                if cli_output is not None:
                    self.stop_event.wait(DOCKER_START_POLL_SECONDS)
        finally:
            self._terminate_cli(process)

    @staticmethod
    def _exit_code(state: dict[str, object]) -> int:
        """Return the verified exit code from one terminal state."""

        exit_code = state.get("ExitCode")
        if isinstance(exit_code, bool) or not isinstance(exit_code, int):
            raise RuntimeError("TLA tool container returned invalid exit status")
        return exit_code

    def _wait_for_container(
        self,
        container_name: str,
        deadline: float,
    ) -> int:
        """Wait for a terminal state and tolerate a hung Docker wait client."""

        process = subprocess.Popen(
            ["docker", "wait", container_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            while True:
                if self.stop_event.is_set():
                    raise RuntimeError("TLA tool request service stopped")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeError("TLA tool container timed out")
                cli_output: tuple[str, str] | None = None
                try:
                    cli_output = process.communicate(
                        timeout=min(DOCKER_WAIT_POLL_SECONDS, remaining)
                    )
                except subprocess.TimeoutExpired:
                    pass
                state = self._inspect_container_state(container_name)
                if state is None:
                    raise RuntimeError("TLA tool container disappeared while running")
                if state["Status"] in TERMINAL_CONTAINER_STATES:
                    exit_code = self._exit_code(state)
                    if cli_output is not None:
                        if process.returncode != 0:
                            detail = (cli_output[1] or cli_output[0])[-1000:]
                            raise RuntimeError(
                                "TLA tool container wait failed with exit "
                                f"{process.returncode}: {detail}"
                            )
                        try:
                            waited_exit_code = int(cli_output[0].strip())
                        except ValueError as exc:
                            raise RuntimeError(
                                "TLA tool container wait returned invalid exit status"
                            ) from exc
                        if waited_exit_code != exit_code:
                            raise RuntimeError(
                                "TLA tool container exit status did not match its state"
                            )
                    return exit_code
                if cli_output is not None:
                    if process.returncode != 0:
                        detail = (cli_output[1] or cli_output[0])[-1000:]
                        raise RuntimeError(
                            "TLA tool container wait failed with exit "
                            f"{process.returncode}: {detail}"
                        )
                    raise RuntimeError(
                        "TLA tool container wait ended before the container exited"
                    )
        finally:
            self._terminate_cli(process)

    @staticmethod
    def _container_logs(container_name: str) -> tuple[str, str]:
        """Read separate standard output and standard error container logs."""

        try:
            process = subprocess.run(
                ["docker", "logs", container_name],
                text=True,
                capture_output=True,
                timeout=DOCKER_COMMAND_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("TLA tool container logs timed out") from exc
        if process.returncode != 0:
            detail = (process.stderr or process.stdout)[-1000:]
            raise RuntimeError(
                f"TLA tool container logs failed with exit {process.returncode}: "
                f"{detail}"
            )
        return process.stdout, process.stderr

    def _serve(self) -> None:
        requests = self.workspace / ".tool-requests/requests"
        while not self.stop_event.is_set():
            for request in sorted(requests.glob("*.json")):
                if request.name in self.seen:
                    continue
                self.seen.add(request.name)
                self._handle(request)
                if self.stop_event.is_set():
                    return
            self.stop_event.wait(0.05)

    def _handle(self, request: Path) -> None:
        identifier = request.stem
        response = self.workspace / ".tool-requests/responses" / f"{identifier}.json"
        container_name = f"tlabench-tool-{uuid.uuid4().hex}"
        try:
            payload = json.loads(request.read_text(encoding="utf-8"))
            tool = payload.get("tool")
            if tool not in REQUEST_TOOLS:
                raise ValueError("unsupported TLA tool")
            args = payload.get("args")
            if (
                not isinstance(args, list)
                or len(args) > 128
                or any(not isinstance(arg, str) or len(arg) > 4096 for arg in args)
            ):
                raise ValueError("invalid TLA tool arguments")
            relative_cwd = Path(str(payload.get("cwd", ".")))
            if relative_cwd.is_absolute() or ".." in relative_cwd.parts:
                raise ValueError("tool cwd escapes workspace")
            host_cwd = (self.workspace / relative_cwd).resolve()
            host_cwd.relative_to(self.workspace)
            container_cwd = f"/workspace/{relative_cwd.as_posix()}".rstrip("/")
            effective_args = list(args)
            if tool == "tlc" and "-metadir" not in effective_args:
                effective_args = ["-metadir", "/tmp/tlc", *effective_args]
            command = [
                "docker",
                "create",
                "--name",
                container_name,
                "--network",
                "none",
                "--read-only",
                "--cpus",
                str(self.cpus),
                "--memory",
                f"{self.memory_gb}g",
                "--pids-limit",
                "256",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges:true",
                "--tmpfs",
                "/tmp:size=2g,mode=1777",
                "--user",
                f"{os.getuid()}:{os.getgid()}",
                "--mount",
                f"type=bind,src={self.workspace},dst=/workspace",
                "--workdir",
                container_cwd or "/workspace",
                "--entrypoint",
                "java",
                self.image,
                "-cp",
                "/opt/tla/tla2tools.jar",
                REQUEST_TOOLS[tool],
                *effective_args,
            ]
            with self._active_lock:
                self._active_container = container_name
            try:
                self._create_container(command, container_name)
                if self.stop_event.is_set():
                    raise RuntimeError("TLA tool request service stopped")
                execution_deadline = (
                    time.monotonic() + TOOL_CONTAINER_TIMEOUT_SECONDS
                )
                state = self._start_container(container_name, execution_deadline)
                if state["Status"] in TERMINAL_CONTAINER_STATES:
                    exit_code = self._exit_code(state)
                else:
                    exit_code = self._wait_for_container(
                        container_name,
                        execution_deadline,
                    )
                stdout, stderr = self._container_logs(container_name)
            finally:
                self._force_remove_active_container()
                with self._active_lock:
                    self._active_container = None
            result = {
                "exit_code": exit_code,
                "stdout": stdout,
                "stderr": stderr,
            }
        except Exception as exc:
            result = {
                "exit_code": 1,
                "stdout": "",
                "stderr": f"Tool request service error: {exc}\n",
            }
        temporary = response.with_suffix(".tmp")
        temporary.write_text(json.dumps(result), encoding="utf-8")
        temporary.replace(response)


# Compatibility name for clients that import the former class.
ToolBroker = ToolRequestService
