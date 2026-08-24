from __future__ import annotations

from pathlib import Path

from tla_agent_bench.executor import (
    AgentKind,
    AgentLimits,
    TokenEnforcement,
)
from tla_agent_bench.run.diagnostic import (
    TaskAgentRunResult,
    _stage_prompt,
    _task_agent_prompt,
)
from tla_dataset_curator.cli import _parser


ROOT = Path(__file__).resolve().parents[1]
TASK_ROOT = ROOT / "dataset/tasks/standard-raft"
MANIFEST = TASK_ROOT / "hidden-eval-data/manifest.yaml"


def test_staging_exposes_prompt_docs_and_tools_but_not_source_files(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test tool")

    prompt = _stage_prompt(TASK_ROOT, "task-input/prompt.md", workspace, jar)

    assert prompt.strip()
    assert (workspace / "task/prompt.md").is_file()
    assert (workspace / "docs/TLA_QUICK_REFERENCE.md").is_file()
    assert (workspace / "tools/run-sany").is_file()
    assert (workspace / "submission").is_dir()
    assert not (workspace / "task/hidden-eval-data/manifest.yaml").exists()
    assert not (workspace / "task/README.md").exists()
    assert not (workspace / "task/upstream").exists()


def test_agent_prompt_describes_only_diagnostic_claims() -> None:
    prompt = _task_agent_prompt("Protocol prose.", AgentLimits())

    assert "task/prompt.md" in prompt
    assert "docs/TLA_QUICK_REFERENCE.md" in prompt
    assert "submission/Solution.tla" in prompt
    assert "behavioral equivalence" in prompt
    assert "upstream" not in prompt


def test_result_schema_cannot_claim_official_or_behavior_score() -> None:
    result = TaskAgentRunResult(
        run_id="task-codex-seed1-task",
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
        event_log="event_log.jsonl",
        stderr_log="stderr.log",
        workspace="workspace",
        task_manifest="dataset/tasks/task/hidden-eval-data/manifest.yaml",
        limits=AgentLimits(),
        cli_version="test",
        sandbox_profile="test",
    )

    payload = result.model_dump(mode="json")
    assert payload["diagnostic_only"] is True
    assert payload["eligible_for_official_score"] is False
    assert payload["official_pass"] is None
    assert payload["behavior_score"] is None
    assert payload["behavior_equivalence_assessed"] is False


def test_cli_exposes_supervised_task_agent_path() -> None:
    args = _parser().parse_args(
        [
            "run-batch",
            "--task-id",
            "abstract-thread-barrier",
            "--agent",
            "claude",
            "--diagnostic-timeout-seconds",
            "33",
        ]
    )

    assert args.command == "run-batch"
    assert args.agent == "claude"
    assert args.diagnostic_timeout_seconds == 33
