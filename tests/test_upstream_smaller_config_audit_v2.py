from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_upstream_smaller_config_audit_v2.py"
REPORT = ROOT / "registry/upstream-smaller-config-audit-v2.json"
PROBE_SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def test_v2_audit_is_deterministic_and_proves_exact_reductions() -> None:
    subprocess.run(
        [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {"audited": 2, "exact_smaller": 2}
    assert report["policy"]["no_invented_assignments"] is True
    proofs = {item["task_id"]: item for item in report["proofs"]}
    assert proofs["pingcap-distributed-transaction"]["strict_finite_scope_reduction"] == {
        "dimension": "clients",
        "from_cardinality": 3,
        "to_cardinality": 2,
        "preserved": {"keys": 2},
    }
    assert proofs["disruptor-mpmc"]["strict_finite_scope_reduction"] == {
        "dimension": "Readers",
        "from_cardinality": 3,
        "to_cardinality": 2,
        "preserved": {"MaxPublished": 10, "Size": 4, "Writers": 2},
    }
    assert all(item["same_transition_entrypoint"] is True for item in proofs.values())
    assert all(
        item["root_transition_module"]["immutable_url"].startswith("https://github.com/")
        for item in proofs.values()
    )


def test_v2_retry_subset_is_consumable_by_frozen_probe_loader() -> None:
    spec = importlib.util.spec_from_file_location("declared_probe", PROBE_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    probes = module.frozen_probe_inputs(REPORT)
    assert [probe["task_id"] for probe in probes] == [
        "disruptor-mpmc",
        "pingcap-distributed-transaction",
    ]
    assert probes[0]["config_upstream_path"].endswith("Disruptor_MPMC_liveliness.cfg")
    assert probes[1]["config_upstream_path"] == "DistributedTransaction/Test3.cfg"
