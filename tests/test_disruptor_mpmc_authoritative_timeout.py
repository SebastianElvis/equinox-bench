from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/declared-surface-upstream-small-disruptor-mpmc-timeout120-v2.json"
ATTESTATION = REPORT.with_suffix(".attestation.json")
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def test_serialized_disruptor_timeout_is_authoritative_and_exact() -> None:
    spec = importlib.util.spec_from_file_location("declared_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    task = report["tasks"][0]
    assert task["task_id"] == "disruptor-mpmc"
    assert task["classification"] == "timeout"
    assert task["config_sha256"] == (
        "5bea496c83bd65d69485969c53697e601b46f8bb854256f806e2041047c67610"
    )
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 120
        and direction["diagnostic"]["sany_exit_code"] == 0
        and "7,05" in direction["diagnostic"]["tlc_stdout_tail"]
        for direction in task["directions"].values()
    )

    attestation = json.loads(ATTESTATION.read_text(encoding="utf-8"))
    assert attestation["authoritative"] is True
    assert attestation["classification_use"] == "authoritative_runtime_non_promotion"
    assert attestation["serialization"] == {
        "semantic_containers_after": 0,
        "semantic_containers_before": 0,
        "semantic_containers_during": 1,
        "observed_completion_at": "2026-07-21T10:05:12+08:00",
    }
    assert attestation["report_sha256"] == hashlib.sha256(REPORT.read_bytes()).hexdigest()
