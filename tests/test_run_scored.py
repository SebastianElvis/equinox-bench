from pathlib import Path

import yaml

from tla_agent_bench.run.scored import (
    AgentRunResult,
    _agent_prompt,
    _official_eligibility,
)
from tla_agent_bench.run.public_task import prompt_text, stage_public_task
from tla_agent_bench.executor import AgentLimits, TokenEnforcement

ROOT = Path(__file__).resolve().parents[1]


def test_legacy_run_result_has_unrecorded_token_enforcement_and_effort() -> None:
    payload = {
        "run_id": "legacy",
        "task_id": "task",
        "agent": "codex",
        "model": "gpt-5.6-sol",
        "run_seed": 1,
        "domain": "distributed",
        "category": "consensus_smr",
        "difficulty": "medium",
        "has_liveness": False,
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
    assert result.reasoning_effort == "unrecorded"


def test_budget_limit_termination_stays_eligible() -> None:
    assert _official_eligibility(limit_termination=True, normal_eligible=False)


def test_normal_completion_stays_eligible() -> None:
    assert _official_eligibility(limit_termination=False, normal_eligible=True)


def test_abnormal_termination_is_ineligible() -> None:
    assert not _official_eligibility(
        limit_termination=False,
        normal_eligible=False,
    )


def test_private_agent_workspace_excludes_source_record_and_title(tmp_path: Path) -> None:
    task = ROOT / "dataset/tasks/ring-credit-termination"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")
    stage_public_task(task, tmp_path, tool_jar)
    interface_text = (tmp_path / "task/interface.yaml").read_text()
    interface = yaml.safe_load(interface_text)
    assert "source_record" not in interface
    assert "task_id" not in interface
    assert "difficulty" not in interface
    assert "safra-ring-termination-detection" not in interface_text
    assert not prompt_text(task).lstrip().startswith("# Safra")


def test_scored_prompt_states_the_enforced_budget() -> None:
    """The prompt must quote the limits the supervisor actually applies.

    The budget prose was fixed text. A run with a non-default budget told the
    agent the official numbers while the supervisor enforced the requested
    ones.
    """

    task = ROOT / "dataset/tasks/ring-credit-termination"
    limits = AgentLimits(
        wall_time_seconds=600,
        token_limit=50_000,
        tool_call_limit=7,
        cpus=2,
        memory_gb=4,
    )

    prompt = _agent_prompt(task, limits)

    assert "600 seconds" in prompt
    assert "50000 total tokens" in prompt
    assert "7 tool calls" in prompt
    assert "-workers 2" in prompt
    assert "2 CPUs" in prompt
    assert "4 GB RAM" in prompt
    assert "90 minutes" not in prompt
    assert "20,000,000" not in prompt


def test_public_workspace_stages_the_shared_tool_surface(tmp_path: Path) -> None:
    task = ROOT / "dataset/tasks/ring-credit-termination"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")

    stage_public_task(task, tmp_path, tool_jar)

    assert (tmp_path / "docs/TLA_QUICK_REFERENCE.md").is_file()
    assert (tmp_path / "tools/run-sany").is_file()
    assert (tmp_path / "tools/run-tlc").is_file()
    assert (tmp_path / ".tool-broker/requests").is_dir()
    assert (tmp_path / ".tool-broker/responses").is_dir()
    assert (tmp_path / "submission").is_dir()
