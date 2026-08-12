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
import uuid
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]
QUICK_REFERENCE = REPOSITORY / "docs/agent/TLA_QUICK_REFERENCE.md"

REQUEST_TOOLS = {
    "sany": "tla2sany.SANY",
    "tlc": "tlc2.TLC",
}

WRAPPERS = {
    "run-sany": "sany",
    "run-tlc": "tlc",
}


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
deadline = time.monotonic() + 900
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
                "run",
                "--rm",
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
                try:
                    process = subprocess.run(
                        command,
                        text=True,
                        capture_output=True,
                        timeout=900,
                        check=False,
                    )
                except subprocess.TimeoutExpired as exc:
                    # Killing the Docker CLI does not stop its daemon-owned
                    # container. Remove the named container before the service
                    # accepts another request.
                    self._force_remove_active_container()
                    raise RuntimeError("TLA tool container timed out") from exc
            finally:
                with self._active_lock:
                    self._active_container = None
            result = {
                "exit_code": process.returncode,
                "stdout": process.stdout,
                "stderr": process.stderr,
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
