import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from tla_agent_bench.evaluator.sandbox import (
    EVALUATOR_CODE_LABEL,
    SandboxFailure,
    resolve_control_image,
    resolve_evaluator_image,
    total_evaluator_timeout_seconds,
    redact_result,
    score_in_docker,
)
from tla_agent_bench.evaluator.scoring import execution_configuration
from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import TaskSpec


ROOT = Path(__file__).resolve().parents[1]


def test_evaluator_image_resolves_to_an_immutable_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image_id = "sha256:" + "a" * 64

    def fake_run(command: list[str], **kwargs):
        assert command == [
            "docker",
            "image",
            "inspect",
            "tla-agent-bench:local",
            "--format",
            "{{.Id}}",
        ]
        assert kwargs["timeout"] == 30
        return subprocess.CompletedProcess(command, 0, image_id + "\n", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert resolve_evaluator_image("tla-agent-bench:local") == (
        f"tla-agent-bench:local@{image_id}"
    )


def test_evaluator_image_resolution_rejects_an_invalid_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(
            command, 0, "not-an-image-id\n", ""
        ),
    )

    with pytest.raises(SandboxFailure, match="resolve"):
        resolve_evaluator_image("tla-agent-bench:local")


def test_control_image_requires_the_evaluator_code_digest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image_id = "sha256:" + "a" * 64
    code_digest = "b" * 64
    layers = ["sha256:" + "c" * 64, "sha256:" + "d" * 64]
    config = {
        "Cmd": ["tlabench"],
        "Labels": {
            EVALUATOR_CODE_LABEL: code_digest,
            "org.opencontainers.image.revision": "revision-a",
        },
        "User": "65532",
    }
    inspected = {
        "Architecture": "arm64",
        "Config": config,
        "Id": image_id,
        "Os": "linux",
        "RootFS": {"Layers": layers},
    }

    def fake_run(command: list[str], **kwargs):
        assert command[-1] == "{{json .}}"
        return subprocess.CompletedProcess(
            command,
            0,
            json.dumps(inspected) + "\n",
            "",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    assert resolve_control_image("tla-agent-bench:local") == (
        f"tla-agent-bench:local@{image_id}",
        code_digest,
        hashlib.sha256(
            json.dumps(layers, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        hashlib.sha256(
            json.dumps(
                {
                    "architecture": "arm64",
                    "config": {
                        **config,
                        "Labels": {EVALUATOR_CODE_LABEL: code_digest},
                    },
                    "os": "linux",
                    "rootfs_layers": layers,
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest(),
    )


def test_public_result_redacts_diagnostics() -> None:
    result = {
        "schema_version": "2.0",
        "task_id": "x",
        "submission_digest": "sha256:" + "0" * 64,
        "passed": False,
        "evaluator_version": "0.1.0",
        "metrics": {},
        "checks": [
            {
                "check": "extra_behavior",
                "passed": False,
                "verdict": "fail",
                "checks_run": 1,
                "summary": "The source comparison found a behavior difference.",
                "diagnostics": {"tlc": {"stdout_tail": "/private/trace"}},
            }
        ],
    }
    public = redact_result(result)
    assert "diagnostics" not in public["checks"][0]
    assert "/private/trace" not in str(public)


def test_total_timeout_covers_all_declared_sequential_stages() -> None:
    """The container deadline cannot preempt a declared inner stage."""

    task_root = ROOT / "dataset/tasks/transaction-commit"
    task = load_model(task_root / "hidden-eval-data/manifest.yaml", TaskSpec)
    inner = execution_configuration(task).timeout_seconds + 2 * (60 + 60)

    timeout = total_evaluator_timeout_seconds(
        task_root, behavior_timeout_seconds=60
    )

    assert timeout > inner
    assert timeout >= 900


def test_docker_deadline_grows_with_the_behavior_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A larger inner behavior budget must not hit the outer deadline."""

    task_root = ROOT / "dataset/tasks/transaction-commit"
    seen: list[int | float | None] = []

    def fake_run(command: list[str], **kwargs):
        if command[:2] == ["docker", "run"]:
            seen.append(kwargs.get("timeout"))
            return subprocess.CompletedProcess(
                command, 0, '{"passed": true}', ""
            )
        if command[:3] == ["docker", "container", "inspect"]:
            return subprocess.CompletedProcess(command, 0, "false\n", "")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    score_in_docker(task_root, task_root, behavior_timeout_seconds=120)
    score_in_docker(task_root, task_root, behavior_timeout_seconds=600)

    assert seen[1] > seen[0]
    assert seen[1] >= total_evaluator_timeout_seconds(
        task_root, behavior_timeout_seconds=600
    )


def test_timeout_force_removes_named_container(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls: list[tuple[list[str], int | float | None]] = []

    def fake_run(command: list[str], **kwargs):
        calls.append((command, kwargs.get("timeout")))
        if command[:2] == ["docker", "run"]:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(SandboxFailure, match="timed out"):
        score_in_docker(
            tmp_path / "task",
            tmp_path / "submission",
            timeout_seconds=17,
        )

    run_command, run_timeout = calls[0]
    container_name = run_command[run_command.index("--name") + 1]
    assert run_timeout == 17
    assert calls[1] == (
        ["docker", "rm", "--force", container_name],
        30,
    )


def test_timeout_reports_a_container_cleanup_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fake_run(command: list[str], **kwargs):
        if command[:2] == ["docker", "run"]:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return subprocess.CompletedProcess(command, 1, "", "remove failed")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(
        SandboxFailure,
        match="timed out and cannot remove",
    ) as error:
        score_in_docker(
            tmp_path / "task",
            tmp_path / "submission",
            timeout_seconds=17,
        )

    assert isinstance(error.value.__cause__, subprocess.TimeoutExpired)


def test_interrupt_force_removes_named_container_and_propagates(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            raise KeyboardInterrupt
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(KeyboardInterrupt):
        score_in_docker(
            tmp_path / "task",
            tmp_path / "submission",
            timeout_seconds=17,
        )

    run_command = calls[0]
    container_name = run_command[run_command.index("--name") + 1]
    assert calls[1] == ["docker", "rm", "--force", container_name]


def test_interrupt_reports_a_container_cleanup_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fake_run(command: list[str], **kwargs):
        if command[:2] == ["docker", "run"]:
            raise KeyboardInterrupt
        return subprocess.CompletedProcess(command, 1, "", "remove failed")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(
        SandboxFailure,
        match="interrupted and cannot remove",
    ) as error:
        score_in_docker(
            tmp_path / "task",
            tmp_path / "submission",
            timeout_seconds=17,
        )

    assert isinstance(error.value.__cause__, KeyboardInterrupt)


def test_docker_score_forwards_tlc_workers(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    command_seen: list[str] = []
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            command_seen.extend(command)
            return subprocess.CompletedProcess(
                command,
                0,
                '{"passed": true}',
                "",
            )
        if command[:3] == ["docker", "container", "inspect"]:
            return subprocess.CompletedProcess(command, 0, "false\n", "")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = score_in_docker(
        tmp_path / "task",
        tmp_path / "submission",
        timeout_seconds=17,
        workers=4,
        behavior_timeout_seconds=300,
    )

    image_index = command_seen.index("tla-agent-bench:local")
    inner_command = command_seen[image_index + 1 :]
    assert inner_command[-6:] == [
        "--workers",
        "4",
        "--max-heap-gb",
        "12",
        "--behavior-timeout-seconds",
        "300",
    ]
    assert result["passed"] is True
    container_name = command_seen[command_seen.index("--name") + 1]
    assert calls[-1] == ["docker", "rm", "--force", container_name]


def test_confirmed_container_oom_returns_a_resource_limit_result(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    task_root = ROOT / "dataset/tasks/transaction-commit"
    submission_root = tmp_path / "submission"
    submission_root.mkdir()
    (submission_root / "Solution.tla").write_text(
        "---- MODULE Solution ----\n====\n",
        encoding="utf-8",
    )
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            return subprocess.CompletedProcess(command, 137, "", "killed")
        if command[:3] == ["docker", "container", "inspect"]:
            return subprocess.CompletedProcess(command, 0, "true\n", "")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    result = score_in_docker(
        task_root,
        submission_root,
        timeout_seconds=17,
    )

    run_command = calls[0]
    container_name = run_command[run_command.index("--name") + 1]
    assert "--rm" not in run_command
    assert calls[1] == [
        "docker",
        "container",
        "inspect",
        "--format",
        "{{.State.OOMKilled}}",
        container_name,
    ]
    assert calls[2] == ["docker", "rm", "--force", container_name]
    assert result["task_id"] == "transaction-commit"
    assert result["task_digest"] == directory_digest(task_root)
    assert result["submission_digest"] == directory_digest(
        submission_root,
        include_runtime_artifacts=True,
    )
    assert result["passed"] is False
    assert result["infrastructure_error"] is None
    assert [check["check"] for check in result["checks"]] == [
        "package_build",
        "execution",
        "multiple_state",
        "required_behavior",
        "extra_behavior",
    ]
    assert all(check["verdict"] == "resource_limit" for check in result["checks"])
    assert all(check["checks_run"] == 0 for check in result["checks"])


def test_generic_exit_137_remains_a_sandbox_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls: list[list[str]] = []

    def fake_run(command: list[str], **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            return subprocess.CompletedProcess(command, 137, "", "killed")
        if command[:3] == ["docker", "container", "inspect"]:
            return subprocess.CompletedProcess(command, 0, "false\n", "")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(SandboxFailure, match="exit 137"):
        score_in_docker(
            tmp_path / "task",
            tmp_path / "submission",
            timeout_seconds=17,
        )

    run_command = calls[0]
    container_name = run_command[run_command.index("--name") + 1]
    assert calls[-1] == ["docker", "rm", "--force", container_name]


def test_successful_score_rejects_a_container_cleanup_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def fake_run(command: list[str], **kwargs):
        if command[:2] == ["docker", "run"]:
            return subprocess.CompletedProcess(command, 0, '{"passed": true}', "")
        if command[:3] == ["docker", "container", "inspect"]:
            return subprocess.CompletedProcess(command, 0, "false\n", "")
        return subprocess.CompletedProcess(command, 1, "", "remove failed")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(SandboxFailure, match="cannot remove"):
        score_in_docker(
            tmp_path / "task",
            tmp_path / "submission",
            timeout_seconds=17,
        )
