from __future__ import annotations

import importlib.util
from importlib.machinery import SourceFileLoader
from pathlib import Path
import sys
from types import ModuleType

import pytest

pytest.importorskip("matplotlib")


def _load_script() -> ModuleType:
    path = Path("scripts/plot-effectiveness-efficiency")
    loader = SourceFileLoader("plot_effectiveness_efficiency", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module
    loader.exec_module(module)
    return module


def _record(eligible: int, passed: int, tokens: float) -> dict[str, object]:
    return {
        "eligible": eligible,
        "passed": passed,
        "rate": passed / eligible,
        "total_tokens": tokens,
        "successful_runs_per_million_tokens": 1_000_000 * passed / tokens,
    }


def _findings() -> dict[str, object]:
    records = {
        "claude-opus-5": _record(30, 9, 2_027_327),
        "claude-sonnet-5": _record(30, 8, 2_542_349),
        "gpt-5.6-sol": _record(30, 10, 3_578_247),
        "gpt-5.6-terra": _record(30, 7, 3_874_652),
    }
    return {
        "all_task_effectiveness_efficiency": {
            "by_model": records,
            "overall": _record(120, 34, 12_022_575),
        }
    }


def test_parse_findings_recomputes_plot_coordinates() -> None:
    module = _load_script()

    points = module.parse_findings(_findings())

    assert [point.name for point in points] == [
        "claude-opus-5",
        "claude-sonnet-5",
        "gpt-5.6-sol",
        "gpt-5.6-terra",
    ]
    assert points[0].solve_rate_percent == pytest.approx(30.0)
    assert points[0].successful_runs_per_million_tokens == pytest.approx(4.439343)


def test_parse_findings_rejects_an_inconsistent_rate() -> None:
    module = _load_script()
    findings = _findings()
    findings["all_task_effectiveness_efficiency"]["by_model"][
        "claude-opus-5"
    ]["rate"] = 0.5

    with pytest.raises(ValueError, match="inconsistent"):
        module.parse_findings(findings)


def test_parse_summary_supports_the_legacy_all_task_record() -> None:
    module = _load_script()
    findings = _findings()["all_task_effectiveness_efficiency"]["by_model"]
    summary = {
        "by_agent": {
            name: {
                "eligible": record["eligible"],
                "passed": record["passed"],
                "rate": record["rate"],
                "resources": {
                    "total_tokens": record["total_tokens"],
                    "successful_runs_per_million_tokens": record[
                        "successful_runs_per_million_tokens"
                    ],
                },
            }
            for name, record in findings.items()
        }
    }

    points = module.parse_summary(summary)

    assert points[0].solve_rate_percent == pytest.approx(30.0)
    assert points[0].successful_runs_per_million_tokens == pytest.approx(4.439343)


def test_parse_runs_uses_every_planned_attempt() -> None:
    module = _load_script()
    rows = []
    for model in module.AGENT_STYLES:
        rows.extend(
            [
                {
                    "model": model,
                    "official_pass": True,
                    "tokens_used": 400_000,
                },
                {
                    "model": model,
                    "official_pass": None,
                    "tokens_used": 600_000,
                },
            ]
        )

    points = module.parse_runs({"runs": rows})

    assert points[0].solve_rate_percent == pytest.approx(50.0)
    assert points[0].successful_runs_per_million_tokens == pytest.approx(1.0)


def test_render_figure_writes_a_pdf(tmp_path: Path) -> None:
    module = _load_script()
    points = module.parse_findings(_findings())
    output = tmp_path / "figure.pdf"

    module.render_figure(points, output)

    assert output.read_bytes().startswith(b"%PDF")
