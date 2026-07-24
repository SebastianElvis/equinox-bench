from pathlib import Path

from tla_agent_bench.inspect_adapter import (
    _inspect_delivery_id,
    _inspect_public_interface,
)


ROOT = Path(__file__).resolve().parents[1]


def test_private_inspect_delivery_uses_opaque_id_and_interface() -> None:
    task = ROOT / "dataset/tasks/ring-credit-termination"
    interface = _inspect_public_interface(task)
    delivery_id = _inspect_delivery_id(task)

    assert delivery_id.startswith("scored-")
    assert len(delivery_id) == len("scored-") + 16
    assert "quorum" not in delivery_id
    assert "task_id" not in interface
    assert "source_record" not in interface
    assert "difficulty" not in interface
