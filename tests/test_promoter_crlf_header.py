from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/promote_declared_surface_gold_probe.py"
REPORT = ROOT / "registry/declared-surface-upstream-small-pingcap-transaction-v2.json"


def promoter_module():
    spec = importlib.util.spec_from_file_location("gold_promoter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_promoter_accepts_pinned_crlf_outer_header() -> None:
    module = promoter_module()
    source = (
        ROOT
        / "breadth-tasks/pingcap-distributed-transaction/upstream/DistributedTransaction/DistributedTransaction.tla"
    ).read_bytes()
    matches = list(module.MODULE_HEADER.finditer(source))
    assert len(matches) == 1
    assert matches[0].group(1) == b"DistributedTransaction"


def test_pingcap_promotion_plan_is_valid() -> None:
    module = promoter_module()
    planned, summary = module.plan_promotions(
        REPORT,
        root=ROOT,
        calibration_stubs=True,
    )
    assert summary["promoted_task_ids"] == ["pingcap-distributed-transaction"]
    assert {item.kind for item in planned} == {
        "semantic_contract",
        "semantic_small_config",
        "calibration_stub",
    }
