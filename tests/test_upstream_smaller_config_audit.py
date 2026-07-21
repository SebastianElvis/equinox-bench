from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_upstream_smaller_config_audit.py"
REPORT = ROOT / "registry/upstream-smaller-config-audit-v1.json"
PROBE_SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def load_module():
    spec = importlib.util.spec_from_file_location("smaller_config_audit", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upstream_smaller_config_audit_is_exact_and_reproducible() -> None:
    subprocess.run(
        [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {
        "by_status": {
            "alternate_upstream_config_not_strictly_smaller": 3,
            "exact_strictly_smaller_upstream_config": 2,
            "no_alternate_upstream_config": 33,
        },
        "retryable_exact_smaller_configs": 2,
        "unique_timeout_tasks": 38,
    }
    assert report["policy"]["no_invented_finite_values"] is True

    exact = {item["task_id"]: item for item in report["ranking"][:2]}
    assert exact["snapshot-isolation-key-value-store"][
        "exact_smaller_config"
    ]["upstream_path"].endswith("MCKVSSafetySmall.cfg")
    assert exact["snapshot-isolation-key-value-store"]["strict_reduction"] == {
        "constant": "Key",
        "smaller_cardinality": 2,
        "timed_out_cardinality": 3,
    }
    assert exact["practical-smr-multipaxos"]["exact_smaller_config"][
        "upstream_path"
    ].endswith("MultiPaxos_MC_small.cfg")
    assert exact["practical-smr-multipaxos"]["strict_reduction"] == {
        "constant": "Writes",
        "smaller_cardinality": 1,
        "timed_out_cardinality": 2,
    }


def test_retry_subset_is_consumable_by_frozen_probe_loader() -> None:
    spec = importlib.util.spec_from_file_location("declared_probe", PROBE_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    probes = module.frozen_probe_inputs(REPORT)
    assert [probe["task_id"] for probe in probes] == [
        "snapshot-isolation-key-value-store",
        "practical-smr-multipaxos",
    ]
    assert probes[0]["config_upstream_path"].endswith("MCKVSSafetySmall.cfg")
    assert probes[1]["config_upstream_path"].endswith("MultiPaxos_MC_small.cfg")


def test_retry_outputs_do_not_feed_back_into_their_frozen_input() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    timeout_reports = {
        path
        for item in report["ranking"]
        for path in item["timeout_reports"]
    }
    assert not any("upstream-small-snapshot" in path for path in timeout_reports)
    assert not any("upstream-small-multipaxos" in path for path in timeout_reports)
    assert not any("timeout120" in path for path in timeout_reports)


def test_priority_direct_tasks_do_not_claim_invented_smaller_values() -> None:
    module = load_module()
    report = module.build_audit()
    ranking = {item["task_id"]: item for item in report["ranking"]}
    for task_id in module.DIRECT_PRIORITY:
        item = ranking[task_id]
        assert item["exact_smaller_config"] is None
        assert item["strict_reduction"] is None
