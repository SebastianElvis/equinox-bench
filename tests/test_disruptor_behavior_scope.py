"""The Disruptor controls must keep each source state constraint."""

from pathlib import Path

import pytest

from tla_agent_bench.io import load_model
from tla_agent_bench.tla.behavior import ObservableBehaviorContract


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset/tasks"


@pytest.mark.parametrize(
    ("task_id", "source_config_name", "public_constraint"),
    [
        ("disruptor-mpmc", "Disruptor_MPMC.cfg", "O12"),
        ("disruptor-spmc", "Disruptor_SPMC.cfg", "O8"),
    ],
)
def test_small_config_uses_the_public_source_constraint_alias(
    task_id: str,
    source_config_name: str,
    public_constraint: str,
) -> None:
    package = TASKS / task_id
    contract = load_model(
        package / "hidden-eval-data/source-adapter.yaml",
        ObservableBehaviorContract,
    )
    source_config = (
        package / "upstream/specifications/Disruptor" / source_config_name
    ).read_text(encoding="utf-8")
    small_config = (
        package / "task-input/configurations/small.cfg"
    ).read_text(encoding="utf-8")

    assert "CONSTRAINT\n  StateConstraint" in source_config
    assert contract.source_state_constraint == "StateConstraint"
    assert contract.source_operators["StateConstraint"] == public_constraint
    assert contract.wrapper_state_constraint == public_constraint
    assert f"CONSTRAINT {public_constraint}" in small_config
