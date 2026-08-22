from pathlib import Path

import pytest
import yaml

from tla_agent_bench.run.scored import (
    AgentRunResult,
    _agent_prompt,
    _official_eligibility,
)
from tla_agent_bench.run.public_task import (
    prompt_text,
    public_interface,
    stage_public_task,
)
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
        "event_log": "event_log.jsonl",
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
    assert result.evaluator_image is None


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
    staged_prompt = (tmp_path / "task/prompt.md").read_text()
    assert "## Source record" not in staged_prompt
    assert "https://" not in staged_prompt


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


def test_public_interface_file_reaches_the_agent(tmp_path: Path) -> None:
    """A migrated manifest interface reaches the agent from task input."""

    task = ROOT / "dataset/tasks/aiorwlock-current-production"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")

    stage_public_task(task, tmp_path, tool_jar)

    interface = yaml.safe_load((tmp_path / "task/interface.yaml").read_text())
    assert interface["observable"]["variables"] == [
        "V1",
        "V2",
        "V3",
    ]
    assert interface["allowed_modules"] == [
        "Naturals",
        "Sequences",
        "Integers",
        "FiniteSets",
    ]


def test_committed_interface_reaches_the_agent(tmp_path: Path) -> None:
    """A task that commits `task-input/interface.yaml` stages that declaration.

    Most task packages declare no manifest interface field at all. Staging used
    to read a fixed field list out of the manifest and failed on the first
    absent field. The agent now receives the committed names, and no absent
    optional field gets an invented default.
    """

    task = ROOT / "dataset/tasks/simple-resource-allocator"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")

    stage_public_task(task, tmp_path, tool_jar)

    interface_text = (tmp_path / "task/interface.yaml").read_text()
    interface = yaml.safe_load(interface_text)
    committed = yaml.safe_load((task / "task-input/interface.yaml").read_text())
    assert interface["observable"] == committed["interface"]
    # The manifest declares this field, so the agent receives it.
    assert interface["allowed_modules"] == ["FiniteSets", "TLC"]
    # The manifest declares none of these, so the agent receives none of them.
    assert "constants" not in interface
    assert "has_liveness" not in interface
    assert "task_id" not in interface_text
    assert (tmp_path / "task/configurations/small.cfg").is_file()


def test_promised_public_json_module_reaches_the_agent(tmp_path: Path) -> None:
    """The prompt promise and staged public dependency must agree."""

    task = ROOT / "dataset/tasks/alexander-dual-writes-vector-clock"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")

    stage_public_task(task, tmp_path, tool_jar)

    public_json = task / "task-input/files/Json.tla"
    imported_json = (
        task / "upstream/external/community-modules/modules/Json.tla"
    )
    assert public_json.read_bytes() == imported_json.read_bytes()
    assert "`task-input/files/Json.tla` is a byte-identical public copy" in (
        task / "README.md"
    ).read_text(encoding="utf-8")
    assert (tmp_path / "task/files/Json.tla").read_bytes() == public_json.read_bytes()
    interface = yaml.safe_load((tmp_path / "task/interface.yaml").read_text())
    assert interface["allowed_modules"] == ["Json"]
    prompt = " ".join(
        (tmp_path / "task/prompt.md").read_text(encoding="utf-8").split()
    )
    assert 'local module named "Json" is available' in prompt


def test_a_task_without_any_declared_interface_fails_closed(tmp_path: Path) -> None:
    """Neither shape is present, so staging must stop instead of guessing."""

    package = tmp_path / "task-package"
    package.mkdir()
    (package / "hidden-eval-data").mkdir()
    source = ROOT / "dataset/tasks/simple-resource-allocator"
    (package / "hidden-eval-data/manifest.yaml").write_bytes((source / "hidden-eval-data/manifest.yaml").read_bytes())

    with pytest.raises(ValueError, match="declares no observable interface"):
        public_interface(package)


def test_public_workspace_stages_the_shared_tool_interface(tmp_path: Path) -> None:
    task = ROOT / "dataset/tasks/ring-credit-termination"
    tool_jar = tmp_path / "source-tla2tools.jar"
    tool_jar.write_bytes(b"workspace-isolation-fixture")

    stage_public_task(task, tmp_path, tool_jar)

    assert (tmp_path / "docs/TLA_QUICK_REFERENCE.md").is_file()
    assert (tmp_path / "tools/run-sany").is_file()
    assert (tmp_path / "tools/run-tlc").is_file()
    assert (tmp_path / ".tool-requests/requests").is_dir()
    assert (tmp_path / ".tool-requests/responses").is_dir()
    assert (tmp_path / "submission").is_dir()
