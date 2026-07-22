import json
import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "freeze_frontier_diagnostics",
    ROOT / "scripts/freeze_frontier_diagnostics.py",
)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
build_diagnostic = MODULE.build_diagnostic


def _write(path: Path, value: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")
    return path


def test_semantic_candidate_is_completed_even_after_old_token_limit(tmp_path: Path) -> None:
    candidate = _write(tmp_path / "Solution.tla", "---- MODULE Solution ----\n====\n")
    trajectory = _write(tmp_path / "trajectory.jsonl", "{}\n")
    stderr = _write(tmp_path / "stderr.log", "")
    run = {
        "task_id": "task",
        "run_id": "run",
        "agent": "claude",
        "model": "claude-fable-5",
        "run_seed": 1,
        "termination_reason": "token_limit",
        "duration_seconds": 10,
        "tokens_used": 260000,
        "tool_calls": 4,
        "usage_verified": True,
        "budget_compliant": False,
        "limits": {},
        "docker_resources": {},
    }
    semantic_path = _write(tmp_path / "semantic.json", "{}\n")
    result = build_diagnostic(
        run,
        raw_run_path="registry/raw.json",
        raw_run_sha256="a" * 64,
        semantic={
            "semantic_pass": True,
            "semantic_equivalence_assessed": True,
            "gates": {"candidate_behavior_in_oracle": {"verdict": "pass"}},
        },
        semantic_path=semantic_path,
        trajectory_path=trajectory,
        stderr_path=stderr,
        candidate_path=candidate,
    )

    assert result["status"] == "completed"
    assert result["official_pass"] is None
    assert result["bounded_semantic_diagnostic"]["semantic_pass"] is True


def test_provider_error_is_infrastructure(tmp_path: Path) -> None:
    trajectory = _write(
        tmp_path / "trajectory.jsonl",
        json.dumps({"terminal_reason": "api_error"}) + "\n",
    )
    stderr = _write(tmp_path / "stderr.log", "")
    run = {
        "task_id": "task",
        "run_id": "run",
        "agent": "claude",
        "model": "claude-fable-5",
        "run_seed": 1,
        "termination_reason": "agent_error",
        "duration_seconds": 10,
        "tokens_used": 1,
        "tool_calls": 1,
        "usage_verified": True,
        "budget_compliant": True,
        "limits": {},
        "docker_resources": {},
    }
    result = build_diagnostic(
        run,
        raw_run_path="registry/raw.json",
        raw_run_sha256="a" * 64,
        semantic=None,
        semantic_path=None,
        trajectory_path=trajectory,
        stderr_path=stderr,
        candidate_path=tmp_path / "missing.tla",
    )

    assert result["status"] == "infrastructure_error"
    assert result["failure"]["code"] == "provider_api_error"
    assert result["official_pass"] is None


def test_claude_econnreset_is_infrastructure(tmp_path: Path) -> None:
    trajectory = _write(
        tmp_path / "trajectory.jsonl",
        json.dumps(
            {
                "type": "result",
                "is_error": True,
                "result": "API Error: Unable to connect to API (ECONNRESET)",
                "terminal_reason": "api_error",
            }
        )
        + "\n",
    )
    stderr = _write(tmp_path / "stderr.log", "")
    run = {
        "task_id": "minimalstdlib-lockfree-skiplist-reclamation",
        "run_id": "skiplist-claude-seed1",
        "agent": "claude",
        "model": "claude-fable-5",
        "run_seed": 1,
        "termination_reason": "agent_error",
        "duration_seconds": 3867,
        "tokens_used": 162570,
        "tool_calls": 2,
        "usage_verified": True,
        "budget_compliant": True,
        "limits": {
            "wall_time_seconds": 5400,
            "token_limit": 20_000_000,
            "tool_call_limit": 300,
        },
        "docker_resources": {},
    }

    result = build_diagnostic(
        run,
        raw_run_path="registry/raw.json",
        raw_run_sha256="a" * 64,
        semantic=None,
        semantic_path=None,
        trajectory_path=trajectory,
        stderr_path=stderr,
        candidate_path=tmp_path / "missing.tla",
    )

    assert result["status"] == "infrastructure_error"
    assert result["failure"] == {
        "stage": "agent_generation",
        "code": "provider_api_error",
        "message": (
            "The provider connection closed before a candidate was produced."
        ),
    }
    assert result["official_pass"] is None


def test_token_limit_with_unassessed_semantic_file_is_agent_error(
    tmp_path: Path,
) -> None:
    candidate = _write(tmp_path / "Solution.tla", "---- MODULE Solution ----\n====\n")
    trajectory = _write(tmp_path / "trajectory.jsonl", "{}\n")
    stderr = _write(tmp_path / "stderr.log", "")
    semantic_path = _write(tmp_path / "semantic.json", "{}\n")
    run = {
        "task_id": "task",
        "run_id": "run",
        "agent": "claude",
        "model": "claude-fable-5",
        "run_seed": 1,
        "agent_completed": False,
        "termination_reason": "token_limit",
        "duration_seconds": 10,
        "tokens_used": 2_000_001,
        "tool_calls": 15,
        "usage_verified": False,
        "budget_compliant": False,
        "limits": {"token_limit": 2_000_000},
        "docker_resources": {},
    }
    result = build_diagnostic(
        run,
        raw_run_path="registry/raw.json",
        raw_run_sha256="a" * 64,
        semantic={
            "semantic_pass": None,
            "semantic_equivalence_assessed": False,
            "gates": {
                "candidate_behavior_in_oracle": {
                    "verdict": "infrastructure_error"
                }
            },
        },
        semantic_path=semantic_path,
        trajectory_path=trajectory,
        stderr_path=stderr,
        candidate_path=candidate,
    )

    assert result["status"] == "agent_error"
    assert result["semantic_equivalence_assessed"] is False
    assert result["failure"] == {
        "stage": "resource_budget",
        "code": "token_limit",
        "message": (
            "The agent reached its resource limit before producing a "
            "semantically assessable candidate."
        ),
    }
    assert result["bounded_semantic_diagnostic"]["semantic_pass"] is None


@pytest.mark.parametrize(
    ("termination_reason", "expected_status"),
    [
        ("token_limit", "agent_error"),
        ("tool_call_limit", "agent_error"),
        ("wall_time", "timeout"),
        ("wall_time_limit", "timeout"),
    ],
)
def test_agent_completed_does_not_override_unassessed_resource_limit(
    tmp_path: Path,
    termination_reason: str,
    expected_status: str,
) -> None:
    candidate = _write(tmp_path / "Solution.tla", "---- MODULE Solution ----\n====\n")
    trajectory = _write(tmp_path / "trajectory.jsonl", "{}\n")
    stderr = _write(tmp_path / "stderr.log", "")
    run = {
        "task_id": "task",
        "run_id": "run",
        "agent": "codex",
        "model": "gpt-5.6-sol",
        "run_seed": 1,
        "agent_completed": True,
        "termination_reason": termination_reason,
        "duration_seconds": 10,
        "tokens_used": 2_000_001,
        "tool_calls": 301,
        "usage_verified": True,
        "budget_compliant": False,
        "limits": {},
        "docker_resources": {},
    }

    result = build_diagnostic(
        run,
        raw_run_path="registry/raw.json",
        raw_run_sha256="a" * 64,
        semantic=None,
        semantic_path=None,
        trajectory_path=trajectory,
        stderr_path=stderr,
        candidate_path=candidate,
    )

    assert result["status"] == expected_status
    assert result["semantic_equivalence_assessed"] is False
    assert result["failure"]["stage"] == "resource_budget"
    assert result["failure"]["code"] == termination_reason
