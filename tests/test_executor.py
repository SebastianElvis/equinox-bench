import json
import subprocess
import sys
from pathlib import Path

import pytest

from tla_agent_bench.executor import (
    OFFICIAL_ACCOUNTING_TOKENS,
    AgentKind,
    AgentLimits,
    ExecutionRecord,
    TokenEnforcement,
    accounting_budget_compliant,
    get_executor,
)
from tla_agent_bench.executor.claude import ClaudeExecutor
from tla_agent_bench.executor.codex import CodexExecutor
from tla_agent_bench.executor.opencode import OpenCodeExecutor
from tla_agent_bench.executor.supervisor import preflight_sandbox, sandbox_command

ROOT = Path(__file__).resolve().parents[1]


def _record(**overrides: object) -> ExecutionRecord:
    payload: dict[str, object] = {
        "agent": AgentKind.CODEX,
        "model": "gpt-5.6-sol",
        "reasoning_effort": "max",
        "token_enforcement": TokenEnforcement.POST_HOC,
        "started_at": "2026-01-01T00:00:00+00:00",
        "finished_at": "2026-01-01T00:00:01+00:00",
        "duration_seconds": 1.0,
        "exit_code": 0,
        "termination_reason": "completed",
        "tokens_used": 10,
        "tool_calls": 1,
        "usage_verified": True,
        "agent_completed": True,
        "budget_compliant": True,
        "cli_version": "test",
        "sandbox_profile": "test",
    }
    payload.update(overrides)
    return ExecutionRecord.model_validate(payload)


def test_official_agent_defaults_match_the_policy_document() -> None:
    # `docs/EVALUATION.md` names two token numbers. The enforced default is the
    # safety ceiling that terminates a run. The 250,000-token accounting limit
    # is scored after the run from the recorded total.
    limits = AgentLimits()

    assert limits.wall_time_seconds == 5_400
    assert limits.token_limit == 20_000_000
    assert OFFICIAL_ACCOUNTING_TOKENS == 250_000
    assert limits.tool_call_limit == 300
    assert limits.cpus == 8
    assert limits.memory_gb == 16


def test_accounting_budget_applies_the_lower_token_limit() -> None:
    limits = AgentLimits()

    assert accounting_budget_compliant(
        duration_seconds=1,
        tokens_used=OFFICIAL_ACCOUNTING_TOKENS,
        tool_calls=1,
        termination_reason="completed",
        limits=limits,
    )
    assert not accounting_budget_compliant(
        duration_seconds=1,
        tokens_used=OFFICIAL_ACCOUNTING_TOKENS + 1,
        tool_calls=1,
        termination_reason="completed",
        limits=limits,
    )
    assert not accounting_budget_compliant(
        duration_seconds=1,
        tokens_used=101,
        tool_calls=1,
        termination_reason="completed",
        limits=AgentLimits(token_limit=100),
    )


def test_registry_rejects_unknown_agents() -> None:
    with pytest.raises(ValueError, match="unsupported agent"):
        get_executor("gemini")


def test_registry_returns_the_recorded_defaults() -> None:
    codex = get_executor(AgentKind.CODEX)
    claude = get_executor(AgentKind.CLAUDE)
    opencode = get_executor(AgentKind.OPENCODE)

    assert codex.model == "gpt-5.6-sol"
    assert claude.model == "claude-fable-5"
    assert opencode.model == "zai-coding-plan/glm-5.3"
    assert opencode.effort == "high"
    assert codex.binary == "codex"
    assert claude.binary == "claude"
    assert opencode.binary == "opencode"


def test_token_enforcement_records_cli_observability() -> None:
    assert CodexExecutor.token_enforcement == TokenEnforcement.POST_HOC
    assert ClaudeExecutor.token_enforcement == TokenEnforcement.PER_INVOCATION
    assert OpenCodeExecutor.token_enforcement == TokenEnforcement.PER_INVOCATION


def test_opencode_sums_fresh_usage_and_unique_tool_events() -> None:
    tracker = OpenCodeExecutor().new_tracker()
    events = [
        {
            "type": "tool_use",
            "part": {"type": "tool", "callID": "call-1"},
        },
        {
            "type": "tool_use",
            "part": {"type": "tool", "callID": "call-1"},
        },
        {
            "type": "step_finish",
            "part": {
                "reason": "tool-calls",
                "tokens": {
                    "input": 100,
                    "output": 20,
                    "reasoning": 30,
                    "cache": {"write": 40, "read": 500},
                },
            },
        },
        {
            "type": "step_finish",
            "part": {
                "reason": "stop",
                "tokens": {
                    "input": 10,
                    "output": 5,
                    "reasoning": 0,
                    "cache": {"write": 0, "read": 600},
                },
            },
        },
    ]
    for event in events:
        tracker.consume(json.dumps(event))

    assert tracker.tool_calls == 1
    assert tracker.tokens == 205
    assert tracker.usage_verified
    assert tracker.completed

    tracker.consume(
        json.dumps(
            {
                "type": "step_finish",
                "part": {"reason": "length", "tokens": {}},
            }
        )
    )
    assert tracker.failed


def test_opencode_command_carries_model_effort_and_json_stream(
    tmp_path: Path,
) -> None:
    command = OpenCodeExecutor(effort="high").command(tmp_path)

    assert command[command.index("--model") + 1] == "zai-coding-plan/glm-5.3"
    assert command[command.index("--variant") + 1] == "high"
    assert command[command.index("--format") + 1] == "json"
    assert "--pure" in command


def test_opencode_environment_isolates_config_and_denies_network_tools(
    tmp_path: Path,
) -> None:
    environment = OpenCodeExecutor().environment(tmp_path)
    config = json.loads(environment["OPENCODE_CONFIG_CONTENT"])

    assert environment["PWD"] == str(tmp_path)
    assert environment["XDG_CONFIG_HOME"] == str(tmp_path.parent / ".opencode-config")
    assert environment["XDG_DATA_HOME"] == str(tmp_path.parent / ".opencode-data")
    assert environment["XDG_STATE_HOME"] == str(tmp_path.parent / ".opencode-state")
    assert environment["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1"
    assert environment["OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX"] == "131072"
    assert config["share"] == "disabled"
    assert config["permission"]["webfetch"] == "deny"
    assert config["permission"]["websearch"] == "deny"
    assert config["permission"]["bash"]["*"] == "deny"
    assert config["permission"]["bash"]["tools/run-tlc *"] == "allow"


def test_unsupported_effort_is_an_error() -> None:
    with pytest.raises(ValueError, match="reasoning effort"):
        get_executor(AgentKind.CLAUDE, effort="turbo")


def test_codex_usage_and_unique_tool_events() -> None:
    tracker = CodexExecutor().new_tracker()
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
    # Codex reports `input_tokens` as the whole prompt with
    # `cached_input_tokens` as the cached part of it, so the two overlap.
    # Fresh input is 100 - 20 = 80, plus 30 output and 40 reasoning.
    assert tracker.tokens == 150
    assert tracker.usage_verified
    assert tracker.completed


def test_claude_uses_exact_requested_model_usage() -> None:
    tracker = ClaudeExecutor(model="claude-fable-5").new_tracker()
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
    # cacheReadInputTokens are excluded from the accounting total.
    assert tracker.tokens == 70
    assert tracker.usage_verified
    assert tracker.completed


def test_claude_live_usage_sums_model_invocations() -> None:
    tracker = ClaudeExecutor(model="claude-fable-5").new_tracker()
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


def test_codex_uses_external_sandbox_mode(tmp_path: Path) -> None:
    command = CodexExecutor().command(tmp_path)

    assert "--dangerously-bypass-approvals-and-sandbox" in command
    assert "--sandbox" not in command


def test_codex_command_carries_the_recorded_effort(tmp_path: Path) -> None:
    command = CodexExecutor(effort="high").command(tmp_path)

    assert 'model_reasoning_effort="high"' in command


def test_claude_uses_high_effort_to_avoid_long_unstable_streams(
    tmp_path: Path,
) -> None:
    command = ClaudeExecutor(model="sonnet").command(tmp_path)

    effort_index = command.index("--effort")
    assert command[effort_index + 1] == "high"


def test_claude_effort_can_be_reduced_without_changing_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TLABENCH_CLAUDE_EFFORT", "medium")
    command = ClaudeExecutor(model="sonnet").command(tmp_path)

    effort_index = command.index("--effort")
    model_index = command.index("--model")
    assert command[effort_index + 1] == "medium"
    assert command[model_index + 1] == "sonnet"


def test_explicit_effort_overrides_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TLABENCH_CLAUDE_EFFORT", "medium")
    command = ClaudeExecutor(model="sonnet", effort="max").command(tmp_path)

    effort_index = command.index("--effort")
    assert command[effort_index + 1] == "max"


def test_limit_termination_is_not_normal_completion() -> None:
    record = _record(termination_reason="token_limit", budget_compliant=False)

    assert record.limit_termination
    assert not record.normal_eligible


def test_unverified_usage_is_not_normal_completion() -> None:
    record = _record(usage_verified=False)

    assert not record.limit_termination
    assert not record.normal_eligible


def test_completed_run_with_verified_usage_is_normal() -> None:
    assert _record().normal_eligible


def test_official_agent_sandbox_denies_repository_reads() -> None:
    if sys.platform != "darwin":
        return
    command, profile = sandbox_command(
        ["/bin/sh", "-c", f"test ! -r {ROOT / 'dataset/metadata.yaml'}"],
        ROOT,
    )
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    assert profile == "seatbelt-repository-deny-v1"
    assert result.returncode == 0


def test_preflight_does_not_invoke_agent_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    recorded: dict[str, list[str]] = {}

    def fake_sandbox_command(
        command: list[str], repository: Path
    ) -> tuple[list[str], str]:
        del repository
        recorded["command"] = command
        return command, "test-profile"

    monkeypatch.setattr(
        "tla_agent_bench.executor.supervisor.sandbox_command",
        fake_sandbox_command,
    )

    preflight_sandbox(tmp_path.resolve(), tmp_path.parent.resolve())

    assert recorded["command"] == [
        "/usr/bin/touch",
        str(tmp_path / ".sandbox-write-probe"),
    ]


def test_repository_root_resolves_to_the_project_root() -> None:
    from tla_agent_bench.executor.workspace import QUICK_REFERENCE, REPOSITORY

    assert REPOSITORY == ROOT
    assert QUICK_REFERENCE.is_file()


def test_claude_output_cap_marks_an_output_limited_attempt() -> None:
    """A response over the provider output cap ends the attempt at a limit."""

    tracker = ClaudeExecutor(model="claude-fable-5").new_tracker()
    tracker.consume(
        json.dumps(
            {
                "type": "result",
                "is_error": True,
                "api_error": "max_output_tokens",
                "modelUsage": {"claude-fable-5": {"outputTokens": 64000}},
            }
        )
    )

    assert tracker.output_limited
    assert not tracker.completed


def test_opencode_length_stop_marks_an_output_limited_attempt() -> None:
    tracker = OpenCodeExecutor().new_tracker()
    tracker.consume(
        json.dumps(
            {
                "type": "step_finish",
                "part": {"reason": "length", "tokens": {"output": 131072}},
            }
        )
    )

    assert tracker.output_limited
    assert tracker.failed
