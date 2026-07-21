from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
TIMEOUT_REPORT = ROOT / "registry/declared-surface-broad-thirteenth1-v1.json"
PASS_REPORT = ROOT / "registry/declared-surface-configured-spec-second5-v1.json"


def probe_module():
    spec = importlib.util.spec_from_file_location("audited_timeout_retry", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_default_remains_60_seconds_and_retry_disabled(monkeypatch) -> None:
    module = probe_module()
    monkeypatch.setattr(
        module,
        "run_one",
        lambda probe, **_kwargs: {
            "task_id": probe["task_id"],
            "source_bytes": probe["source_bytes"],
            "classification": "timeout",
        },
    )
    report = module.build_report(
        image="unused",
        timeout_seconds=module.TIMEOUT_SECONDS,
        frozen_input=TIMEOUT_REPORT,
        frozen_task_ids=["sailfish-dag-consensus-checker"],
        probe_count=1,
    )
    assert module.TIMEOUT_SECONDS == 60
    assert report["execution"]["timeout_seconds_per_direction"] == 60
    assert report["execution"]["audited_timeout_retry"] is False
    assert report["execution"]["timeout_retry_policy"] == "disabled"


def test_timeout_above_120_is_rejected() -> None:
    result = subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--timeout-seconds",
            "121",
            "--audited-timeout-retry",
            "--frozen-input",
            str(TIMEOUT_REPORT),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "between 1 and 120" in result.stderr


def test_timeout_above_default_without_opt_in_is_rejected() -> None:
    result = subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--timeout-seconds",
            "61",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "requires --audited-timeout-retry" in result.stderr


def test_non_timeout_frozen_input_is_rejected() -> None:
    module = probe_module()
    payload = json.loads(PASS_REPORT.read_text(encoding="utf-8"))
    task_id = next(
        task["task_id"]
        for task in payload["tasks"]
        if task["classification"] == "pass"
    )
    with pytest.raises(ValueError, match="requires a frozen timeout"):
        module.validate_audited_timeout_retry_input(PASS_REPORT, [task_id])


def test_tampered_timeout_retry_policy_is_rejected() -> None:
    module = probe_module()
    report = json.loads(TIMEOUT_REPORT.read_text(encoding="utf-8"))
    tampered = copy.deepcopy(report)
    tampered["execution"]["timeout_seconds_per_direction"] = 120
    tampered["execution"]["audited_timeout_retry"] = True
    tampered["execution"]["timeout_retry_policy"] = "allow_any_timeout_v1"
    with pytest.raises(ValueError, match="timeout retry policy differs"):
        module.validate_report(tampered)


def test_frozen_sany_clean_timeout_is_eligible() -> None:
    module = probe_module()
    module.validate_audited_timeout_retry_input(
        TIMEOUT_REPORT, ["sailfish-dag-consensus-checker"]
    )
