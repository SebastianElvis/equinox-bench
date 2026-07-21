from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "disruptor-mpmc": ROOT
    / "registry/declared-surface-upstream-small-disruptor-mpmc-v2.json",
    "pingcap-distributed-transaction": ROOT
    / "registry/declared-surface-upstream-small-pingcap-transaction-v2.json",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_v2_exact_upstream_results_are_frozen() -> None:
    module = probe_module()
    reports = {}
    for task_id, path in REPORTS.items():
        report = json.loads(path.read_text(encoding="utf-8"))
        module.validate_report(report)
        subprocess.run(
            [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--output", str(path), "--check"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        assert report["official_pass"] is None
        reports[task_id] = report["tasks"][0]

    disruptor = reports["disruptor-mpmc"]
    assert disruptor["config_sha256"] == (
        "5bea496c83bd65d69485969c53697e601b46f8bb854256f806e2041047c67610"
    )
    assert disruptor["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        and direction["diagnostic"]["sany_exit_code"] == 0
        for direction in disruptor["directions"].values()
    )

    pingcap = reports["pingcap-distributed-transaction"]
    assert pingcap["config_sha256"] == (
        "b79d5fd2fa3455f851ddca5597499fe524c0389b833ad6471cf2a8ebcdcc45f6"
    )
    assert pingcap["classification"] == "pass"
    assert pingcap["config_model_value_substitutions"] == {}
    assert all(
        (
            direction["verdict"],
            direction["states_generated"],
            direction["distinct_states"],
            direction["depth"],
        )
        == ("pass", 17691, 1722, 22)
        for direction in pingcap["directions"].values()
    )
