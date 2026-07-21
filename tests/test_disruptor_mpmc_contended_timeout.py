from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/declared-surface-upstream-small-disruptor-mpmc-timeout120-contended-v2.json"
ATTESTATION = REPORT.with_suffix(".attestation.json")
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def test_contended_timeout_is_valid_but_explicitly_non_authoritative() -> None:
    spec = importlib.util.spec_from_file_location("declared_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    module.validate_report(report)
    task = report["tasks"][0]
    assert task["task_id"] == "disruptor-mpmc"
    assert task["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 120
        for direction in task["directions"].values()
    )

    attestation = json.loads(ATTESTATION.read_text(encoding="utf-8"))
    assert attestation["authoritative"] is False
    assert attestation["classification_use"] == (
        "diagnostic_only_do_not_promote_or_classify"
    )
    assert attestation["observation"]["concurrent_semantic_containers"] == 2
    assert attestation["report_sha256"] == hashlib.sha256(REPORT.read_bytes()).hexdigest()
