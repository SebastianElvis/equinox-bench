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
        "runs": _record("clean-evaluation-runs.json"),
        "process": _record("clean-agent-process.json"),
        "positive_controls": _record("reference-calibration.json"),
        "negative_controls": _record("behavior-control-calibration.json"),
    }


def test_generate_creates_the_required_result_macros() -> None:
    text = _module().generate(**_inputs())

    assert "\\newcommand{\\CampaignRuns}" in text
    assert "\\newcommand{\\OfficialPassRate}" in text
    assert "\\newcommand{\\CanonicalRate}" in text
    assert "\\newcommand{\\SolEfficiency}" in text
    assert "\\newcommand{\\BehaviorCheckFailures}" in text
    assert "\\newcommand{\\PositiveControlsBuilt}" in text
    assert "\\newcommand{\\CompleteProcessTraces}" in text
    assert "\\newcommand{\\OpusExtraBehaviorSurvivors}" in text
    assert "\\newcommand{\\OpusExtraBehaviorRate}" in text
    assert "\\newcommand{\\OpusFiveCheckBudgetExclusions}{1}" in text
    assert "\\newcommand{\\SolFiveCheckBudgetExclusions}{8}" in text
    assert "\\newcommand{\\OpusRuns}{118}" in text
    assert "\\newcommand{\\SonnetRuns}{118}" in text
    assert "\\newcommand{\\SolRuns}{118}" in text
    assert "\\newcommand{\\TerraRuns}{118}" in text
    assert "\\newcommand{\\OfficialPassRate}{12.1}" in text
    assert "\\newcommand{\\BuildSurvivors}{302}" in text
    assert "\\newcommand{\\TotalTokens}{82,423,160}" in text
    assert "\\newcommand{\\OpusEvaluatorErrors}{20}" in text
    assert "\\newcommand{\\SolEvaluatorErrors}{26}" in text
    assert "\\ResultPreviewfalse" in text


def test_generate_supports_a_draft_preview() -> None:
    inputs = _inputs()
    inputs["findings"].pop("all_task_effectiveness_efficiency")

    text = _module().generate(**inputs, preview=True)

    assert "\\ResultPreviewtrue" in text
    assert "\\newcommand{\\OpusEfficiency}" in text


def test_generate_reports_evaluator_errors_as_failed_attempts() -> None:
    text = _module().generate(**_inputs())

    assert "\\newcommand{\\EvaluatorErrors}{73}" in text
    assert "\\newcommand{\\FailedAttempts}{415}" in text


def test_generate_rejects_an_invalid_audit() -> None:
    inputs = _inputs()
    inputs["audit"]["valid"] = False

    with pytest.raises(ValueError, match="audit is not valid"):
        _module().generate(**inputs)
