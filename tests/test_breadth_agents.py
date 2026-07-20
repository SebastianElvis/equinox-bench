from __future__ import annotations

from pathlib import Path

from tla_agent_bench.agents import (
    AgentKind,
    AgentLimits,
    DockerResourceAttestation,
    TokenEnforcement,
)
from tla_agent_bench.breadth_agents import (
    BreadthAgentRunResult,
    _breadth_agent_prompt,
    _copy_breadth_agent_inputs,
)
from tla_agent_bench.cli import _parser


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "breadth-tasks/standard-raft/breadth-task.yaml"


def test_staging_exposes_prompt_docs_and_tools_but_not_upstream(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test tool")

    task_id = _copy_breadth_agent_inputs(MANIFEST, workspace, jar)

    assert task_id == "standard-raft"
    assert (workspace / "task/prompt.md").is_file()
    assert (workspace / "docs/TLA_QUICK_REFERENCE.md").is_file()
    assert (workspace / "tools/run-sany").is_file()
    assert (workspace / "submission").is_dir()
    assert not (workspace / "task/breadth-task.yaml").exists()
    assert not (workspace / "task/RATIONALE.md").exists()
    assert not (workspace / "task/upstream").exists()


def test_agent_prompt_describes_only_diagnostic_claims() -> None:
    prompt = _breadth_agent_prompt("Protocol prose.", AgentLimits())

    assert "task/prompt.md" in prompt
    assert "docs/TLA_QUICK_REFERENCE.md" in prompt
    assert "submission/Solution.tla" in prompt
    assert "behavioral equivalence" in prompt
    assert "upstream" not in prompt


def test_result_schema_cannot_claim_official_or_semantic_score() -> None:
    result = BreadthAgentRunResult(
        run_id="task-codex-seed1-breadth",
        task_id="task",
        agent=AgentKind.CODEX,
        model="gpt-5.6-sol",
        run_seed=1,
        started_at="2026-01-01T00:00:00+00:00",
        finished_at="2026-01-01T00:00:01+00:00",
        duration_seconds=1.0,
        exit_code=0,
        termination_reason="completed",
        tokens_used=10,
        token_enforcement=TokenEnforcement.POST_HOC,
        tool_calls=1,
        usage_verified=True,
        agent_completed=True,
        budget_compliant=True,
        trajectory="trajectory.jsonl",
        stderr_log="stderr.log",
        workspace="workspace",
        diagnostic={
            "diagnostic_passed": True,
            "official_pass": None,
            "semantic_score": None,
        },
        limits=AgentLimits(),
        docker_resources=DockerResourceAttestation(
            requested_cpus=8,
            requested_memory_bytes=16 * 1024**3,
            effective_cpus=8,
            effective_memory_bytes=16 * 1024**3,
            sufficient=True,
        ),
        cli_version="test",
        sandbox_profile="test",
    )

    payload = result.model_dump(mode="json")
    assert payload["diagnostic_only"] is True
    assert payload["eligible_for_official_score"] is False
    assert payload["official_pass"] is None
    assert payload["semantic_score"] is None
    assert payload["semantic_equivalence_assessed"] is False


def test_cli_exposes_supervised_breadth_agent_path() -> None:
    args = _parser().parse_args(
        [
            "run-breadth-agent",
            str(MANIFEST),
            "--agent",
            "claude",
            "--diagnostic-timeout-seconds",
            "33",
        ]
    )

    assert args.command == "run-breadth-agent"
    assert args.agent == "claude"
    assert args.diagnostic_timeout_seconds == 33
