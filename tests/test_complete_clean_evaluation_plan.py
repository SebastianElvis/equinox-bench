from __future__ import annotations

import importlib.util
import json
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import ModuleType

import pytest


def _module() -> ModuleType:
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "complete-clean-evaluation-plan"
    )
    loader = SourceFileLoader("complete_clean_evaluation_plan", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module
    loader.exec_module(module)
    return module


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def test_completion_status_requires_a_valid_audit_and_all_artifacts(
    tmp_path: Path,
) -> None:
    module = _module()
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
    module = _module()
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
