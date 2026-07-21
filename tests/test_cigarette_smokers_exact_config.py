from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-cigarette-smokers-exact-config-v1.json"


def test_standard_sany_exports_allow_exact_config_paths() -> None:
    spec = importlib.util.spec_from_file_location("cigarette_exact_probe", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = json.loads(REPORT.read_text(encoding="utf-8"))

    module.validate_report(report)

    assert report["execution"]["audited_exact_config_semantics"] is True
    task = report["tasks"][0]
    assert task["task_id"] == "cigarette-smokers-synchronization"
    assert task["classification"] == "pass"
    assert task["oracle_init_operator_path"] == ["Init"]
    assert task["oracle_next_operator_path"] == ["Next"]
    assert all(
        direction["verdict"] == "pass" for direction in task["directions"].values()
    )
