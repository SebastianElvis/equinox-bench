"""The Linux qspinlock task must keep the source symmetry reduction."""

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import ObservableBehaviorContract


ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "dataset/tasks/linux-qspinlock"


def test_small_config_uses_the_public_source_symmetry_alias() -> None:
    contract = load_model(
        TASK / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    source_config = (TASK / "upstream/qspinlock.cfg").read_text(encoding="utf-8")
    small_config = (
        TASK / "task-input/configurations/small.cfg"
    ).read_text(encoding="utf-8")

    assert contract.source_operators["Perms"] == "O13"
    assert "SYMMETRY\tPerms" in source_config
    assert "SYMMETRY O13" in small_config
