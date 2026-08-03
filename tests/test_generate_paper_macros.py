from __future__ import annotations

import importlib.util
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import sys
from types import ModuleType

import pytest


def _module() -> ModuleType:
    path = Path("scripts/generate-paper-macros")
    loader = SourceFileLoader("generate_paper_macros", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module
    loader.exec_module(module)
    return module


def _record(name: str) -> dict[str, object]:
    return json.loads((Path("paper/records") / name).read_text(encoding="utf-8"))


def _inputs() -> dict[str, dict[str, object]]:
    summary = _record("clean-evaluation-summary.json")
    findings = _record("clean-task-mix-findings.json")
    if "all_task_effectiveness_efficiency" not in findings:
        findings["all_task_effectiveness_efficiency"] = {
            "overall": {},
            "by_model": {
                model: {
                    "total_tokens": record["resources"]["total_tokens"],
                    "successful_runs_per_million_tokens": record["resources"][
                        "successful_runs_per_million_tokens"
                    ],
                }
                for model, record in summary["by_agent"].items()
            },
        }
    return {
        "audit": _record("clean-evaluation-audit.json"),
        "summary": summary,
        "findings": findings,
        "insights": _record("clean-agent-behavior-insights.json"),
        "positive_controls": _record("reference-calibration.json"),
        "negative_controls": _record("behavior-control-calibration.json"),
    }


def test_generate_creates_the_required_result_macros() -> None:
    text = _module().generate(**_inputs())

    assert "\\newcommand{\\CampaignRuns}" in text
    assert "\\newcommand{\\OfficialPassRate}" in text
    assert "\\newcommand{\\CanonicalRate}" in text
    assert "\\newcommand{\\SolEfficiency}" in text


def test_generate_rejects_an_invalid_audit() -> None:
    inputs = _inputs()
    inputs["audit"]["valid"] = False

    with pytest.raises(ValueError, match="audit is not valid"):
        _module().generate(**inputs)
