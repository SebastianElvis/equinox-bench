from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.report import plan as module


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def test_completion_status_requires_a_valid_audit_and_all_artifacts(
    tmp_path: Path,
) -> None:
    plan_path = tmp_path / "paper/records/plan.json"
    audit_path = tmp_path / "paper/records/audit.json"
    artifact_path = tmp_path / "paper/records/runs.json"
    _write(
        plan_path,
        {
            "status": "running_ai_only",
            "run_count": 192,
            "expected_artifacts": ["paper/records/runs.json"],
        },
    )
    _write(audit_path, {"valid": True, "run_count": 192})
    _write(artifact_path, {"run_count": 192})

    result = module.complete_plan(
        plan_path=plan_path,
        audit_path=audit_path,
        repository=tmp_path,
    )

    assert result["status"] == "complete"
    assert result["completion_audit"] == "paper/records/audit.json"
    assert json.loads(plan_path.read_text(encoding="utf-8")) == result


def test_completion_status_rejects_a_missing_artifact(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.json"
    audit_path = tmp_path / "audit.json"
    _write(
        plan_path,
        {
            "status": "running_ai_only",
            "run_count": 192,
            "expected_artifacts": ["missing.json"],
        },
    )
    _write(audit_path, {"valid": True, "run_count": 192})

    with pytest.raises(ValueError, match="artifacts are missing"):
        module.complete_plan(
            plan_path=plan_path,
            audit_path=audit_path,
            repository=tmp_path,
        )
    assert (
        json.loads(plan_path.read_text(encoding="utf-8"))["status"]
        == "running_ai_only"
    )
