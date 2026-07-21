from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_upstream_smaller_config_audit_v3.py"
REPORT = ROOT / "registry/upstream-smaller-config-audit-v3.json"
PROBE = ROOT / "scripts/run_declared_surface_gold_probe.py"


def test_safra_smaller_config_audit_is_exact_and_deterministic() -> None:
    subprocess.run(
        [str(ROOT / ".venv/bin/python"), str(SCRIPT), "--check"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["summary"] == {"audited": 1, "exact_smaller": 1}
    assert report["policy"]["no_invented_assignments"] is True
    proof = report["proofs"][0]
    assert proof["task_id"] == "safra-asynchronous-termination"
    assert proof["same_transition_entrypoint"] is True
    assert proof["strict_finite_scope_reduction"] == {
        "dimension": "N",
        "from_cardinality": 4,
        "to_cardinality": 3,
        "preserved": {"specification": "Spec"},
    }
    assert proof["smaller_config"]["sha256"] == (
        "f0869ebeddcdec5b0208014218a946532c01fdb34130579acff081ed6e883f2a"
    )


def test_safra_v3_is_consumable_as_one_frozen_probe() -> None:
    spec = importlib.util.spec_from_file_location("declared_probe", PROBE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    probes = module.frozen_probe_inputs(REPORT)
    assert len(probes) == 1
    assert probes[0]["task_id"] == "safra-asynchronous-termination"
    assert probes[0]["config_upstream_path"].endswith("EWD998Small.cfg")
    assert probes[0]["config_sha256"] == (
        "f0869ebeddcdec5b0208014218a946532c01fdb34130579acff081ed6e883f2a"
    )
