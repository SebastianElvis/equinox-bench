from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, TextIO

import yaml
from pydantic import Field

from .models import StrictModel
from .sandbox import redact_result, score_in_docker
from .validation import ValidationFailure, validate_submission, validate_task_package


class AgentKind(StrEnum):
    CODEX = "codex"
    CLAUDE = "claude"


class TokenEnforcement(StrEnum):
    UNRECORDED = "unrecorded"
    POST_HOC = "post_hoc"
    PER_INVOCATION = "per_invocation"


DEFAULT_MODELS = {
    AgentKind.CODEX: "gpt-5.6-sol",
    AgentKind.CLAUDE: "claude-fable-5",
}

OFFICIAL_WALL_TIME_SECONDS = 5_400
OFFICIAL_TOKEN_LIMIT = 20_000_000
OFFICIAL_TOOL_CALL_LIMIT = 300
OFFICIAL_CPUS = 8
OFFICIAL_MEMORY_GB = 16


class AgentLimits(StrictModel):
    wall_time_seconds: int = Field(default=OFFICIAL_WALL_TIME_SECONDS, ge=1)
    token_limit: int = Field(default=OFFICIAL_TOKEN_LIMIT, ge=1)
    tool_call_limit: int = Field(default=OFFICIAL_TOOL_CALL_LIMIT, ge=1)
    cpus: int = Field(default=OFFICIAL_CPUS, ge=1)
    memory_gb: int = Field(default=OFFICIAL_MEMORY_GB, ge=1)


class DockerResourceAttestation(StrictModel):
    requested_cpus: int = Field(ge=1)
    requested_memory_bytes: int = Field(ge=1)
    effective_cpus: int | None = Field(default=None, ge=1)
    effective_memory_bytes: int | None = Field(default=None, ge=1)
    sufficient: bool
    error: str | None = None


class DockerResourcePreflightError(RuntimeError):
    def __init__(self, attestation: DockerResourceAttestation) -> None:
        self.attestation = attestation
        if attestation.error:
            detail = attestation.error
        else:
            detail = (
                "requested "
                f"{attestation.requested_cpus} CPUs/"
                f"{attestation.requested_memory_bytes} bytes, but Docker "
                "exposes "
                f"{attestation.effective_cpus} CPUs/"
                f"{attestation.effective_memory_bytes} bytes"
            )
        super().__init__(
            f"official agent Docker resource preflight failed: {detail}"
        )


class AgentRunResult(StrictModel):
    schema_version: str = "1.0"
    run_id: str
    task_id: str
    agent: AgentKind
    model: str
    run_seed: int
    started_at: str
    finished_at: str
    duration_seconds: float
    exit_code: int | None
    termination_reason: str
    tokens_used: int
    token_enforcement: TokenEnforcement = TokenEnforcement.UNRECORDED
    tool_calls: int
    usage_verified: bool
    agent_completed: bool
    budget_compliant: bool
    eligible_for_official_score: bool
    official_pass: bool
    trajectory: str
    stderr_log: str
    workspace: str
    submission_valid: bool
    submission_error: str | None = None
    score: dict[str, Any] | None = None
    limits: AgentLimits
    docker_resources: DockerResourceAttestation | None = None
    cli_version: str
    sandbox_profile: str


BROKER_TOOLS = {
    "sany": "tla2sany.SANY",
    "tlc": "tlc2.TLC",
    "pluscal": "pcal.trans",
}


def _docker_resource_attestation(
    limits: AgentLimits,
) -> DockerResourceAttestation:
    requested_memory_bytes = limits.memory_gb * 1024**3
    try:
        completed = subprocess.run(
            ["docker", "info", "--format", "{{json .}}"],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return DockerResourceAttestation(
            requested_cpus=limits.cpus,
            requested_memory_bytes=requested_memory_bytes,
            sufficient=False,
            error=f"docker info failed: {exc}",
        )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or f"exit code {completed.returncode}"
        return DockerResourceAttestation(
            requested_cpus=limits.cpus,
            requested_memory_bytes=requested_memory_bytes,
            sufficient=False,
            error=f"docker info failed: {detail}",
        )
    try:
        payload = json.loads(completed.stdout)
        effective_cpus = int(payload["NCPU"])
        effective_memory_bytes = int(payload["MemTotal"])
        if effective_cpus < 1 or effective_memory_bytes < 1:
            raise ValueError("capacity values must be positive")
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return DockerResourceAttestation(
            requested_cpus=limits.cpus,
            requested_memory_bytes=requested_memory_bytes,
            sufficient=False,
            error=f"invalid docker capacity response: {exc}",
        )
    return DockerResourceAttestation(
        requested_cpus=limits.cpus,
        requested_memory_bytes=requested_memory_bytes,
        effective_cpus=effective_cpus,
        effective_memory_bytes=effective_memory_bytes,
        sufficient=(
            effective_cpus >= limits.cpus
            and effective_memory_bytes >= requested_memory_bytes
        ),
    )


def _official_eligibility(
    docker_resources: DockerResourceAttestation,
    *,
    limit_termination: bool,
    normal_eligible: bool,
) -> bool:
    return docker_resources.sufficient and (
        limit_termination or normal_eligible
    )


def _require_official_docker_resources(
    limits: AgentLimits,
) -> DockerResourceAttestation:
    attestation = _docker_resource_attestation(limits)
    if not attestation.sufficient:
        raise DockerResourcePreflightError(attestation)
    return attestation


def _broker_wrapper(tool_name: str) -> str:
    return f"""#!/usr/bin/env python3
import json
import os
import sys
import time
import uuid
from pathlib import Path

workspace = Path(__file__).resolve().parents[1]
broker = workspace / ".tool-broker"
requests = broker / "requests"
responses = broker / "responses"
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
        print("TLA tool broker timed out", file=sys.stderr)
        raise SystemExit(124)
    time.sleep(0.05)
result = json.loads(response.read_text(encoding="utf-8"))
sys.stdout.write(result.get("stdout", ""))
sys.stderr.write(result.get("stderr", ""))
raise SystemExit(result.get("exit_code", 1))
"""


def _prompt_text(task_root: Path) -> str:
    text = (task_root / "prompt.md").read_text(encoding="utf-8")
    manifest = yaml.safe_load((task_root / "task.yaml").read_text(encoding="utf-8"))
    if manifest.get("split") == "private":
        lines = text.splitlines()
        if lines and lines[0].startswith("# "):
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines.pop(0)
        text = "\n".join(lines).rstrip() + "\n"
    return text


def _copy_public_task(task_root: Path, workspace: Path, tool_jar: Path) -> None:
    task_destination = workspace / "task"
    task_destination.mkdir(parents=True)
    manifest = yaml.safe_load((task_root / "task.yaml").read_text(encoding="utf-8"))
    interface = {
        "schema_version": manifest["schema_version"],
        "prompt_version": manifest["prompt_version"],
        "constants": manifest["constants"],
        "observable": manifest["observable"],
        "configurations": manifest["configurations"],
        "allowed_modules": manifest["allowed_modules"],
        "has_liveness": manifest["has_liveness"],
        "has_fault_model": manifest["has_fault_model"],
        "multiphase": manifest["multiphase"],
    }
    (task_destination / "interface.yaml").write_text(
        yaml.safe_dump(interface, sort_keys=False, width=100),
        encoding="utf-8",
    )
    (task_destination / "prompt.md").write_text(
        _prompt_text(task_root),
        encoding="utf-8",
    )
    shutil.copytree(task_root / "public", task_destination / "public")
    docs = workspace / "docs"
    docs.mkdir()
    repository = Path(__file__).resolve().parents[2]
    quick_reference = repository / "docs/agent/TLA_QUICK_REFERENCE.md"
    shutil.copy2(quick_reference, docs / quick_reference.name)
    tools = workspace / "tools"
    tools.mkdir()
    shutil.copy2(tool_jar, tools / "tla2tools.jar")
    wrappers = {
        "run-sany": "sany",
        "run-tlc": "tlc",
        "run-pluscal": "pluscal",
    }
    for name, tool_name in wrappers.items():
        wrapper = tools / name
        wrapper.write_text(_broker_wrapper(tool_name), encoding="utf-8")
        wrapper.chmod(0o755)
    broker = workspace / ".tool-broker"
    (broker / "requests").mkdir(parents=True)
    (broker / "responses").mkdir()
    (workspace / "submission").mkdir()


class _ToolBroker:
    def __init__(self, workspace: Path, image: str, cpus: int, memory_gb: int) -> None:
        self.workspace = workspace.resolve()
        self.image = image
        self.cpus = cpus
        self.memory_gb = memory_gb
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.seen: set[str] = set()

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        self.thread.join(timeout=10)

    def _serve(self) -> None:
        requests = self.workspace / ".tool-broker/requests"
        while not self.stop_event.is_set():
            for request in requests.glob("*.json"):
                if request.name in self.seen:
                    continue
                self.seen.add(request.name)
                self._handle(request)
            self.stop_event.wait(0.05)

    def _handle(self, request: Path) -> None:
        identifier = request.stem
        response = self.workspace / ".tool-broker/responses" / f"{identifier}.json"
        try:
            payload = json.loads(request.read_text(encoding="utf-8"))
            tool = payload.get("tool")
            if tool not in BROKER_TOOLS:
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
                BROKER_TOOLS[tool],
                *effective_args,
            ]
            process = subprocess.run(
                command,
                text=True,
                capture_output=True,
                timeout=900,
                check=False,
            )
            result = {
                "exit_code": process.returncode,
                "stdout": process.stdout,
                "stderr": process.stderr,
            }
        except Exception as exc:
            result = {"exit_code": 1, "stdout": "", "stderr": f"Tool broker error: {exc}\n"}
        temporary = response.with_suffix(".tmp")
        temporary.write_text(json.dumps(result), encoding="utf-8")
        temporary.replace(response)


def _agent_prompt(task_root: Path) -> str:
    prompt = _prompt_text(task_root)
    return f"""You are taking an offline formal-specification benchmark.

Read task/interface.yaml, task/public/, docs/TLA_QUICK_REFERENCE.md, and the protocol
description below. Produce the final package under submission/. You must create
submission/Solution.tla, submission/Solution.cfg, and
submission/submission.json, plus only declared helper modules.

Use the pinned wrappers `../tools/run-sany Solution.tla`,
`../tools/run-tlc -cleanup -workers 8 -config Solution.cfg Solution`, and
`../tools/run-pluscal -nocfg Solution.tla` while working inside submission/.
Parse and model-check your work locally. Do not use the network, external repositories, remembered source
specifications, or files outside this workspace. Continue until the package is
as behaviorally faithful as possible. A prose answer is not a submission.

submission/submission.json must use exactly this public schema (with additional
helper filenames listed in auxiliary_files when needed):

{{"schema_version":"1.0","entry_module":"Solution","mode":"tla",
"configurations":["Solution.cfg"],"auxiliary_files":[]}}

For PlusCal, set mode to "pluscal". Do not copy task metadata into this file.

Budgets: 90 minutes, 20,000,000 total tokens, 300 tool calls, 8 CPUs, 16 GB RAM.

--- protocol description ---

{prompt}
"""


def _version(command: str) -> str:
    process = subprocess.run(
        [command, "--version"],
        text=True,
        capture_output=True,
        timeout=15,
        check=False,
    )
    return (process.stdout or process.stderr).strip().splitlines()[0]


def _token_enforcement(agent: AgentKind) -> TokenEnforcement:
    # Codex emits authoritative usage only with the terminal turn.completed
    # event. Claude emits usage after each model invocation, so its supervisor
    # can stop between invocations but cannot interrupt an invocation mid-call.
    if agent == AgentKind.CODEX:
        return TokenEnforcement.POST_HOC
    return TokenEnforcement.PER_INVOCATION


def _reasoning_effort(agent: AgentKind) -> str:
    if agent == AgentKind.CODEX:
        return "max"
    effort = os.environ.get("TLABENCH_CLAUDE_EFFORT", "high")
    if effort not in {"low", "medium", "high", "max"}:
        raise ValueError("TLABENCH_CLAUDE_EFFORT must be low, medium, high, or max")
    return effort


def _command(agent: AgentKind, model: str, workspace: Path) -> list[str]:
    if agent == AgentKind.CODEX:
        return [
            "codex",
            "--ask-for-approval",
            "never",
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--skip-git-repo-check",
            # The entire CLI process and every child it launches are already
            # inside the benchmark's outer Seatbelt profile. Avoid Codex's
            # nested macOS sandbox here: it canonicalizes /var and
            # /private/var differently for mkdtemp workspaces and can make the
            # anonymous workspace spuriously read-only. This flag is intended
            # for automation that supplies an external sandbox.
            "--dangerously-bypass-approvals-and-sandbox",
            "-c",
            'model_reasoning_effort="max"',
            "-c",
            "model_context_window=250000",
            "-m",
            model,
            "--json",
            "-C",
            str(workspace),
            "-",
        ]
    return [
        "claude",
        "-p",
        "--model",
        model,
        "--effort",
        _reasoning_effort(agent),
        "--output-format",
        "stream-json",
        "--verbose",
        "--no-session-persistence",
        "--safe-mode",
        "--permission-mode",
        "dontAsk",
        "--tools",
        "Read,Write,Edit,Bash",
        "--allowedTools",
        "Read",
        "Write",
        "Edit",
        "Bash(java *)",
        "Bash(../tools/run-*)",
        "Bash(tools/run-*)",
        "Bash(ls *)",
        "Bash(find *)",
        "Bash(rg *)",
        "Bash(pwd)",
        "Bash(mkdir *)",
        "Bash(test *)",
        "Bash(chmod *)",
        "Bash(head *)",
        "Bash(tail *)",
        "Bash(sed *)",
        "Bash(wc *)",
        "Bash(printf *)",
        "Bash(cp *)",
        "Bash(mv *)",
        "Bash(shasum *)",
        "Bash(javac *)",
        "--disallowedTools",
        "WebSearch",
        "WebFetch",
    ]


def _sandbox_command(command: list[str], repository: Path) -> tuple[list[str], str]:
    """Prevent the model process from reading the benchmark repository.

    Agent workspaces live outside the repository, and the macOS Seatbelt
    profile denies both reads and writes to the entire repository tree. The
    host-side broker remains outside this subprocess sandbox.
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


def _preflight_agent_sandbox(
    agent: AgentKind,
    workspace: Path,
    repository: Path,
) -> None:
    del agent
    probe = workspace / ".sandbox-write-probe"
    # Verify the benchmark's outer Seatbelt boundary without coupling this
    # harness to a named profile in the user's Codex configuration. The actual
    # Codex invocation still applies its own workspace-write sandbox.
    inner = ["/usr/bin/touch", str(probe)]
    command, _ = _sandbox_command(inner, repository)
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


class _UsageTracker:
    def __init__(self, agent: AgentKind, model: str) -> None:
        self.agent = agent
        self.model = model
        self.tokens = 0
        self.tool_ids: set[str] = set()
        self.usage_verified = False
        self.completed = False
        self.failed = False

    @property
    def tool_calls(self) -> int:
        return len(self.tool_ids)

    def consume(self, line: str) -> None:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return
        if self.agent == AgentKind.CODEX:
            self._consume_codex(event)
        else:
            self._consume_claude(event)

    def _consume_codex(self, event: dict[str, Any]) -> None:
        usage = event.get("usage")
        if event.get("type") == "turn.completed" and isinstance(usage, dict):
            self.tokens = max(
                self.tokens,
                sum(
                    int(usage.get(field, 0) or 0)
                    for field in (
                        "input_tokens",
                        "cached_input_tokens",
                        "output_tokens",
                        "reasoning_output_tokens",
                    )
                ),
            )
            self.usage_verified = True
            self.completed = True
        elif event.get("type") == "turn.failed":
            self.failed = True
        item = event.get("item")
        if isinstance(item, dict) and event.get("type") in {"item.started", "item.completed"}:
            item_type = str(item.get("type", ""))
            if item_type in {
                "command_execution",
                "file_change",
                "mcp_tool_call",
                "web_search",
                "tool_call",
                "todo_list",
            }:
                self.tool_ids.add(str(item.get("id") or f"{item_type}-{len(self.tool_ids)}"))

    def _consume_claude(self, event: dict[str, Any]) -> None:
        message = event.get("message")
        if isinstance(message, dict):
            usage = message.get("usage")
            if isinstance(usage, dict):
                total = sum(
                    int(usage.get(field, 0) or 0)
                    for field in (
                        "input_tokens",
                        "cache_creation_input_tokens",
                        "cache_read_input_tokens",
                        "output_tokens",
                    )
                )
                # Claude emits one assistant event per model invocation. These
                # usage objects are per invocation, whereas the final
                # modelUsage object is aggregate. Summing here makes the live
                # budget supervisor enforce the same accounting as the final
                # authoritative total.
                self.tokens += total
            for block in message.get("content", []):
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    self.tool_ids.add(str(block.get("id")))
        if event.get("type") == "result":
            self.completed = not bool(event.get("is_error", False))
            self.failed = not self.completed
            model_usage = event.get("modelUsage", {}).get(self.model, {})
            if model_usage:
                self.tokens = sum(
                    int(model_usage.get(field, 0) or 0)
                    for field in (
                        "inputTokens",
                        "cacheCreationInputTokens",
                        "cacheReadInputTokens",
                        "outputTokens",
                    )
                )
                self.usage_verified = True
            else:
                usage = event.get("usage", {})
                self.tokens = max(
                    self.tokens,
                    sum(
                        int(usage.get(field, 0) or 0)
                        for field in (
                            "input_tokens",
                            "cache_creation_input_tokens",
                            "cache_read_input_tokens",
                            "output_tokens",
                        )
                    ),
                )
                self.usage_verified = bool(usage)


def run_agent(
    task_root: Path,
    result_root: Path,
    *,
    agent: AgentKind,
    model: str | None = None,
    run_seed: int = 1,
    limits: AgentLimits | None = None,
    tool_jar: Path | None = None,
    evaluator_image: str = "tla-agent-bench:local",
    score: bool = True,
) -> AgentRunResult:
    task_root = task_root.resolve()
    result_root = result_root.resolve()
    task = validate_task_package(task_root, require_private=score)
    model = model or DEFAULT_MODELS[agent]
    limits = limits or AgentLimits()
    docker_resources = _require_official_docker_resources(limits)
    repository = Path(__file__).resolve().parents[2]
    tool_jar = (tool_jar or repository / "tools/tla2tools.jar").resolve()
    if not tool_jar.is_file():
        raise FileNotFoundError("tools/tla2tools.jar is missing; run scripts/fetch-tools")

    run_id = f"{task.task_id}-{agent.value}-seed{run_seed}"
    destination = result_root / run_id
    if destination.exists():
        raise FileExistsError(f"result directory already exists: {destination}")
    destination.mkdir(parents=True)
    anonymous_root = Path(tempfile.mkdtemp(prefix="tlabench-agent-")).resolve()
    workspace = anonymous_root / "workspace"
    workspace.mkdir()
    _copy_public_task(task_root, workspace, tool_jar)
    _preflight_agent_sandbox(agent, workspace, repository)
    trajectory_path = destination / "trajectory.jsonl"
    stderr_path = destination / "stderr.log"
    prompt = _agent_prompt(task_root)
    command, sandbox_profile = _sandbox_command(
        _command(agent, model, workspace),
        repository,
    )
    tracker = _UsageTracker(agent, model)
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
    broker = _ToolBroker(workspace, evaluator_image, limits.cpus, limits.memory_gb)
    broker.start()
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
    with trajectory_path.open("w", encoding="utf-8") as trajectory, stderr_path.open(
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
                trajectory.write(line)
                trajectory.flush()
                tracker.consume(line)
            else:
                error_log.write(line)
                error_log.flush()
        exit_code = process.wait(timeout=10)
    broker.stop()
    if termination_reason == "completed" and (
        exit_code != 0 or tracker.failed or not tracker.completed
    ):
        termination_reason = "agent_error"

    final_workspace = destination / "workspace"
    shutil.copytree(workspace, final_workspace)
    shutil.rmtree(anonymous_root)
    workspace = final_workspace
    duration = time.monotonic() - started
    finished_wall = datetime.now(UTC)
    submission = workspace / "submission"
    submission_valid = False
    submission_error: str | None = None
    public_score: dict[str, Any] | None = None
    try:
        validate_submission(task, submission)
        submission_valid = True
        if score:
            public_score = redact_result(
                score_in_docker(
                    task_root,
                    submission,
                    image=evaluator_image,
                    workers=limits.cpus,
                )
            )
    except (ValidationFailure, ValueError, RuntimeError, OSError) as exc:
        submission_error = str(exc)
    budget_compliant = (
        duration <= limits.wall_time_seconds
        and tracker.tokens <= limits.token_limit
        and tracker.tool_calls <= limits.tool_call_limit
        and termination_reason not in {
            "wall_time_limit",
            "token_limit",
            "tool_call_limit",
        }
    )
    limit_termination = termination_reason in {
        "wall_time_limit",
        "token_limit",
        "tool_call_limit",
    }
    normal_eligible = (
        exit_code == 0
        and tracker.completed
        and tracker.usage_verified
        and termination_reason == "completed"
    )
    eligible = _official_eligibility(
        docker_resources,
        limit_termination=limit_termination,
        normal_eligible=normal_eligible,
    )
    official_pass = bool(
        eligible
        and normal_eligible
        and budget_compliant
        and submission_valid
        and public_score is not None
        and public_score.get("passed")
    )

    result = AgentRunResult(
        run_id=run_id,
        task_id=task.task_id,
        agent=agent,
        model=model,
        run_seed=run_seed,
        started_at=started_wall.isoformat(),
        finished_at=finished_wall.isoformat(),
        duration_seconds=round(duration, 3),
        exit_code=exit_code,
        termination_reason=termination_reason,
        tokens_used=tracker.tokens,
        token_enforcement=_token_enforcement(agent),
        tool_calls=tracker.tool_calls,
        usage_verified=tracker.usage_verified,
        agent_completed=tracker.completed,
        budget_compliant=budget_compliant,
        eligible_for_official_score=eligible,
        official_pass=official_pass,
        trajectory=str(trajectory_path.relative_to(destination)),
        stderr_log=str(stderr_path.relative_to(destination)),
        workspace=str(workspace.relative_to(destination)),
        submission_valid=submission_valid,
        submission_error=submission_error,
        score=public_score,
        limits=limits,
        docker_resources=docker_resources,
        cli_version=_version(agent.value),
        sandbox_profile=sandbox_profile,
    )
    (destination / "run.json").write_text(
        json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result
