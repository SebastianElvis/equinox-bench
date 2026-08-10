from __future__ import annotations

import json
from pathlib import Path

import pytest

from data_analysis.macros import generate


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
        "structure": _record("clean-candidate-structure.json"),
        "positive_controls": _record("reference-calibration.json"),
        "negative_controls": _record("behavior-control-calibration.json"),
    }


def test_generate_creates_the_required_result_macros() -> None:
    text = generate(**_inputs())

    assert "\\newcommand{\\CampaignRuns}" in text
    assert "\\newcommand{\\OfficialPassRate}" in text
    assert "\\newcommand{\\CanonicalRate}" in text
    assert "\\newcommand{\\SolEfficiency}" in text
    assert "\\newcommand{\\BehaviorCheckFailures}" in text
    assert "\\newcommand{\\PositiveControlsBuilt}" in text
    assert "\\newcommand{\\CompleteProcessTraces}" in text
    assert "\\newcommand{\\OpusEquivalencePasses}{24}" in text
    assert "\\newcommand{\\OpusRuns}{118}" in text
    assert "\\newcommand{\\SonnetRuns}{118}" in text
    assert "\\newcommand{\\SolRuns}{118}" in text
    assert "\\newcommand{\\TerraRuns}{118}" in text
    assert "\\newcommand{\\OfficialPassRate}{12.1}" in text
    assert "\\newcommand{\\BuildSurvivors}{302}" in text
    assert "\\newcommand{\\CompletedGenerationRuns}{456}" in text
    assert "\\newcommand{\\HardLimitRuns}{16}" in text
    assert "\\newcommand{\\BehaviorVerdictFailures}{109}" in text
    assert "\\newcommand{\\BehaviorBothMismatch}{92}" in text
    assert "\\newcommand{\\BehaviorExtraOnly}{11}" in text
    assert "\\newcommand{\\BehaviorMissingOnly}{6}" in text
    assert "\\newcommand{\\TotalTokens}{82,423,160}" in text
    assert "\\newcommand{\\OpusEvaluatorErrors}{20}" in text
    assert "\\newcommand{\\SolEvaluatorErrors}{26}" in text
    assert "\\newcommand{\\ProtocolFamilies}{11}" in text
    assert "\\newcommand{\\LeaderZeroFamilies}{3}" in text
    assert "\\newcommand{\\PairedStructureTasks}{24}" in text
    assert "\\newcommand{\\PairedDefinitionsFailLarger}{5}" in text
    assert "\\ResultPreviewfalse" in text


def test_generate_supports_a_draft_preview() -> None:
    inputs = _inputs()
    inputs["findings"].pop("all_task_effectiveness_efficiency")

    text = generate(**inputs, preview=True)

    assert "\\ResultPreviewtrue" in text
    assert "\\newcommand{\\OpusEfficiency}" in text


def test_generate_reports_evaluator_errors_as_failed_attempts() -> None:
    text = generate(**_inputs())

    assert "\\newcommand{\\EvaluatorErrors}{73}" in text
    assert "\\newcommand{\\OfficialPasses}{57}" in text


def test_generate_rejects_an_invalid_audit() -> None:
    inputs = _inputs()
    inputs["audit"]["valid"] = False

    with pytest.raises(ValueError, match="audit is not valid"):
        generate(**inputs)
