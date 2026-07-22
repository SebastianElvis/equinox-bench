from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("run_projected_trace_batch.py", "projected-trace-smallest10-v1.json"),
    ("run_projected_trace_batch_2.py", "projected-trace-smallest10-batch2-v1.json"),
    ("run_projected_trace_batch_3.py", "projected-trace-cap2500-batch3-v1.json"),
    ("run_projected_trace_batch_4.py", "projected-trace-cap5000-batch4-v1.json"),
    ("run_projected_trace_batch_5.py", "projected-trace-cap5000-batch5-v1.json"),
]


def load_runner(script_name: str):
    path = ROOT / "scripts" / script_name
    spec = importlib.util.spec_from_file_location(f"historical_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(("script_name", "report_name"), CASES)
def test_validation_does_not_recompute_selection_from_current_inventory(
    script_name: str, report_name: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = load_runner(script_name)
    report = json.loads((ROOT / "registry" / report_name).read_text(encoding="utf-8"))

    def unexpected_recomputation(*args, **kwargs):
        raise AssertionError("historical validation recomputed today's candidate inventory")

    monkeypatch.setattr(runner, "audit_candidates", unexpected_recomputation)
    monkeypatch.setattr(runner, "selection", unexpected_recomputation)
    runner.validate_report(report)


@pytest.mark.parametrize(("script_name", "report_name"), CASES)
def test_all_historical_tool_hashes_remain_frozen_snapshots(
    script_name: str, report_name: str,
) -> None:
    report = json.loads((ROOT / "registry" / report_name).read_text(encoding="utf-8"))
    current_runner = hashlib.sha256((ROOT / "scripts" / script_name).read_bytes()).hexdigest()
    assert report["inputs"]["batch_runner"]["sha256"] != current_runner
    for label in ("batch_runner", "extractor", "projection_library"):
        record = report["inputs"][label]
        assert len(record["sha256"]) == 64
        assert set(record["sha256"]) <= set("0123456789abcdef")


def test_validation_rejects_a_changed_historical_selection() -> None:
    runner = load_runner(CASES[0][0])
    report = json.loads((ROOT / "registry" / CASES[0][1]).read_text(encoding="utf-8"))
    report["selected_task_ids"] = list(reversed(report["selected_task_ids"]))
    with pytest.raises(ValueError, match="committed snapshot"):
        runner.validate_report(report)


@pytest.mark.parametrize(("script_name", "report_name"), CASES)
def test_refresh_is_refused_and_registry_bytes_do_not_change(
    script_name: str, report_name: str,
) -> None:
    report = ROOT / "registry" / report_name
    before = report.read_bytes()
    run = subprocess.run(
        ["uv", "run", "python", str(ROOT / "scripts" / script_name),
         "--output", str(report), "--refresh-report"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert run.returncode != 0
    assert "immutable" in run.stderr
    assert report.read_bytes() == before
