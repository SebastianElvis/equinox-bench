import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tla_agent_bench.agents import (
    AgentKind,
    AgentLimits,
    AgentRunResult,
    DockerResourcePreflightError,
    TokenEnforcement,
    _UsageTracker,
    _command,
    _copy_public_task,
    _docker_resource_attestation,
    _official_eligibility,
    _preflight_agent_sandbox,
    _prompt_text,
    _require_official_docker_resources,
    _sandbox_command,
    _token_enforcement,
    run_agent,
)

ROOT = Path(__file__).resolve().parents[1]


def test_official_agent_defaults_are_generous() -> None:
    limits = AgentLimits()

    assert limits.wall_time_seconds == 5_400
    assert limits.token_limit == 20_000_000
    assert limits.tool_call_limit == 300
    assert limits.cpus == 8
    assert limits.memory_gb == 16


def test_codex_usage_and_unique_tool_events() -> None:
    tracker = _UsageTracker(AgentKind.CODEX, "gpt-5.6-sol")
    events = [
        {
            "type": "item.started",
            "item": {"id": "tool-1", "type": "command_execution"},
        },
        {
            "type": "item.completed",
            "item": {"id": "tool-1", "type": "command_execution"},
        },
        {
            "type": "item.started",
            "item": {"id": "plan-1", "type": "todo_list"},
        },
        {
            "type": "turn.completed",
            "usage": {
                "input_tokens": 100,
                "cached_input_tokens": 20,
                "output_tokens": 30,
                "reasoning_output_tokens": 40,
            },
        },
    ]
    for event in events:
        tracker.consume(json.dumps(event))
    assert tracker.tool_calls == 2
    assert tracker.tokens == 190
    assert tracker.usage_verified
    assert tracker.completed


def test_token_enforcement_records_cli_observability() -> None:
    assert _token_enforcement(AgentKind.CODEX) == TokenEnforcement.POST_HOC
    assert (
        _token_enforcement(AgentKind.CLAUDE)
        == TokenEnforcement.PER_INVOCATION
    )


def test_legacy_run_result_has_unrecorded_token_enforcement() -> None:
    payload = {
        "run_id": "legacy",
        "task_id": "task",
        "agent": "codex",
        "model": "gpt-5.6-sol",
        "run_seed": 1,
        "started_at": "2026-01-01T00:00:00+00:00",
        "finished_at": "2026-01-01T00:00:01+00:00",
        "duration_seconds": 1.0,
        "exit_code": 0,
        "termination_reason": "completed",
        "tokens_used": 1,
        "tool_calls": 0,
        "usage_verified": True,
        "agent_completed": True,
        "budget_compliant": True,
        "eligible_for_official_score": True,
        "official_pass": False,
        "trajectory": "trajectory.jsonl",
        "stderr_log": "stderr.log",
        "workspace": "workspace",
        "submission_valid": False,
        "limits": {},
        "cli_version": "legacy",
        "sandbox_profile": "legacy",
    }
    result = AgentRunResult.model_validate(payload)
    assert result.token_enforcement == TokenEnforcement.UNRECORDED
    assert result.docker_resources is None


def test_docker_resource_attestation_records_effective_capacity(
    monkeypatch,
) -> None:
    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        return subprocess.CompletedProcess(
            ["docker", "info"],
            0,
            stdout=json.dumps(
                {"NCPU": 10, "MemTotal": 8_321_515_520}
            ),
            stderr="",
        )

    monkeypatch.setattr("tla_agent_bench.agents.subprocess.run", fake_run)
    attestation = _docker_resource_attestation(
        AgentLimits(cpus=8, memory_gb=16)
    )

    assert attestation.requested_cpus == 8
    assert attestation.requested_memory_bytes == 17_179_869_184
    assert attestation.effective_cpus == 10
    assert attestation.effective_memory_bytes == 8_321_515_520
    assert not attestation.sufficient
    assert attestation.error is None


def test_docker_resource_attestation_fails_closed(
    monkeypatch,
) -> None:
    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        return subprocess.CompletedProcess(
            ["docker", "info"],
            1,
            stdout="",
            stderr="daemon unavailable",
        )

    monkeypatch.setattr("tla_agent_bench.agents.subprocess.run", fake_run)
    attestation = _docker_resource_attestation(AgentLimits())

    assert not attestation.sufficient
    assert attestation.effective_cpus is None
    assert attestation.effective_memory_bytes is None
    assert attestation.error == "docker info failed: daemon unavailable"


def test_underprovisioned_docker_is_ineligible_even_for_budget_failure(
    monkeypatch,
) -> None:
    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        return subprocess.CompletedProcess(
            ["docker", "info"],
            0,
            stdout=json.dumps(
                {"NCPU": 10, "MemTotal": 8_321_515_520}
            ),
            stderr="",
        )

    monkeypatch.setattr("tla_agent_bench.agents.subprocess.run", fake_run)
    attestation = _docker_resource_attestation(AgentLimits())

    assert not _official_eligibility(
        attestation,
        limit_termination=True,
        normal_eligible=False,
    )


def test_underprovisioned_docker_fails_official_preflight(
    monkeypatch,
) -> None:
    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        return subprocess.CompletedProcess(
            ["docker", "info"],
            0,
            stdout=json.dumps(
                {"NCPU": 10, "MemTotal": 8_321_515_520}
            ),
            stderr="",
        )

    monkeypatch.setattr("tla_agent_bench.agents.subprocess.run", fake_run)

    with pytest.raises(
        DockerResourcePreflightError,
        match="official agent Docker resource preflight failed",
    ) as raised:
        _require_official_docker_resources(AgentLimits())

    assert raised.value.attestation.effective_cpus == 10
    assert raised.value.attestation.effective_memory_bytes == 8_321_515_520
    assert not raised.value.attestation.sufficient


def test_run_agent_preflight_precedes_result_directory_and_paid_cli(
    tmp_path: Path,
    monkeypatch,
) -> None:
    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        return subprocess.CompletedProcess(
            ["docker", "info"],
            0,
            stdout=json.dumps(
                {"NCPU": 10, "MemTotal": 8_321_515_520}
            ),
            stderr="",
        )

    def forbidden_popen(*args, **kwargs):
        del args, kwargs
        raise AssertionError("paid model CLI must not be launched")

    monkeypatch.setattr("tla_agent_bench.agents.subprocess.run", fake_run)
    monkeypatch.setattr("tla_agent_bench.agents.subprocess.Popen", forbidden_popen)
    result_root = tmp_path / "results"

    with pytest.raises(DockerResourcePreflightError):
        run_agent(
            ROOT / "dataset/tasks/ring-credit-termination",
            result_root,
            agent=AgentKind.CODEX,
            tool_jar=ROOT / "tools/tla2tools.jar",
        )

    assert not result_root.exists()


def test_adequate_docker_preserves_normal_official_eligibility(
    monkeypatch,
) -> None:
    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        return subprocess.CompletedProcess(
            ["docker", "info"],
            0,
            stdout=json.dumps(
                {"NCPU": 8, "MemTotal": 17_179_869_184}
            ),
            stderr="",
        )

    monkeypatch.setattr("tla_agent_bench.agents.subprocess.run", fake_run)
    attestation = _require_official_docker_resources(AgentLimits())

    assert attestation.sufficient
    assert _official_eligibility(
        attestation,
        limit_termination=False,
        normal_eligible=True,
    )


def test_codex_uses_external_sandbox_mode(tmp_path: Path) -> None:
    command = _command(AgentKind.CODEX, "gpt-5.6-sol", tmp_path)

    assert "--dangerously-bypass-approvals-and-sandbox" in command
    assert "--sandbox" not in command


def test_claude_uses_high_effort_to_avoid_long_unstable_streams(
    tmp_path: Path,
) -> None:
    command = _command(AgentKind.CLAUDE, "sonnet", tmp_path)

    effort_index = command.index("--effort")
    assert command[effort_index + 1] == "high"


def test_claude_effort_can_be_reduced_without_changing_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TLABENCH_CLAUDE_EFFORT", "medium")
    command = _command(AgentKind.CLAUDE, "sonnet", tmp_path)

    effort_index = command.index("--effort")
    model_index = command.index("--model")
    assert command[effort_index + 1] == "medium"
    assert command[model_index + 1] == "sonnet"


def test_claude_uses_exact_requested_model_usage() -> None:
    tracker = _UsageTracker(AgentKind.CLAUDE, "claude-fable-5")
    tracker.consume(
        json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {"type": "tool_use", "id": "x", "name": "Write"},
                    ]
                },
            }
        )
    )
    tracker.consume(
        json.dumps(
            {
                "type": "result",
                "modelUsage": {
                    "claude-fable-5": {
                        "inputTokens": 10,
                        "cacheCreationInputTokens": 20,
                        "cacheReadInputTokens": 30,
                        "outputTokens": 40,
                    },
                    "claude-haiku-4-5": {
                        "inputTokens": 999,
                        "outputTokens": 999,
                    },
                },
            }
        )
    )
    assert tracker.tool_calls == 1
    assert tracker.tokens == 100
    assert tracker.usage_verified
    assert tracker.completed


def test_claude_live_usage_sums_model_invocations() -> None:
    tracker = _UsageTracker(AgentKind.CLAUDE, "claude-fable-5")
    for value in (40, 60):
        tracker.consume(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "usage": {
                            "input_tokens": value,
                            "cache_creation_input_tokens": 0,
                            "cache_read_input_tokens": 0,
                            "output_tokens": 5,
                        },
                        "content": [],
                    },
                }
            )
        )
    assert tracker.tokens == 110


def test_private_agent_workspace_excludes_source_record_and_title(tmp_path: Path) -> None:
    task = ROOT / "dataset/tasks/ring-credit-termination"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")
    _copy_public_task(task, tmp_path, tool_jar)
    interface_text = (tmp_path / "task/interface.yaml").read_text()
    interface = yaml.safe_load(interface_text)
    assert "source_record" not in interface
    assert "task_id" not in interface
    assert "difficulty" not in interface
    assert "safra-ring-termination-detection" not in interface_text
    assert not _prompt_text(task).lstrip().startswith("# Safra")


def test_official_agent_sandbox_denies_repository_reads() -> None:
    if sys.platform != "darwin":
        return
    command, profile = _sandbox_command(
        ["/bin/sh", "-c", f"test ! -r {ROOT / 'dataset/metadata.yaml'}"],
        ROOT,
    )
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    assert profile == "seatbelt-repository-deny-v1"
    assert result.returncode == 0


def test_preflight_does_not_invoke_agent_cli(
    tmp_path: Path, monkeypatch
) -> None:
    recorded: dict[str, list[str]] = {}

    def fake_sandbox_command(
        command: list[str], repository: Path
    ) -> tuple[list[str], str]:
        del repository
        recorded["command"] = command
        return command, "test-profile"

    monkeypatch.setattr(
        "tla_agent_bench.agents._sandbox_command",
        fake_sandbox_command,
    )

    _preflight_agent_sandbox(
        AgentKind.CODEX,
        tmp_path.resolve(),
        tmp_path.parent.resolve(),
    )

    assert recorded["command"] == [
        "/usr/bin/touch",
        str(tmp_path / ".sandbox-write-probe"),
    ]
