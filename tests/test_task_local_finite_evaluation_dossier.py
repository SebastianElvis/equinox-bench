from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_finite_evaluation_dossiers.py"
TASK_ID = "cactus-double-buffer"
DOSSIER = ROOT / "breadth-tasks" / TASK_ID / "finite-evaluation-dossier.yaml"


def load_module():
    spec = importlib.util.spec_from_file_location("finite_dossiers_task_local", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_cactus_task_local_dossier_is_deterministic_and_exact() -> None:
    module = load_module()
    path, content = module.build_task_local_dossier(TASK_ID)

    assert path == "breadth-tasks/cactus-double-buffer/finite-evaluation-dossier.yaml"
    assert DOSSIER.read_bytes() == content
    dossier = yaml.safe_load(content)
    assert dossier["generation"] == {
        "mode": "mechanical_exact_gold_promotion_v1",
        "generator": "scripts/build_finite_evaluation_dossiers.py",
        "no_new_execution": True,
    }
    assert dossier["evidence"]["gold_report"]["path"] == (
        "breadth-tasks/cactus-double-buffer/exact-source-identity.json"
    )
    assert dossier["claims"] == {
        "bounded_bidirectional_equivalence": True,
        "unbounded_equivalence": False,
        "official_benchmark_pass": None,
    }
    assert {
        direction["verdict"]
        for direction in dossier["execution"]["directions"].values()
    } == {"pass"}


def test_task_local_mode_rejects_unsafe_task_identifier() -> None:
    module = load_module()
    try:
        module.build_task_local_dossier("../cactus-double-buffer")
    except ValueError as error:
        assert "normalized benchmark identifier" in str(error)
    else:
        raise AssertionError("unsafe task identifier was accepted")
