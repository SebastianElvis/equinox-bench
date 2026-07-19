from pathlib import Path

from tla_agent_bench.registry import validate_allocation_registry

ROOT = Path(__file__).resolve().parents[1]


def test_private_allocation_satisfies_predeclared_targets() -> None:
    result = validate_allocation_registry(ROOT / "registry/private-allocation.yaml")
    assert result["valid"], result["errors"]
    assert result["task_count"] == 150
    assert result["lineage_count"] == 120


def test_development_allocation_has_thirty_distinct_artifacts() -> None:
    result = validate_allocation_registry(ROOT / "registry/dev-allocation.yaml")
    assert result["valid"], result["errors"]
    assert result["task_count"] == 30
    assert result["split"] == "dev"


def test_complete_pilot_breakdowns_are_json_sortable() -> None:
    import json

    result = validate_allocation_registry(ROOT / "registry/private-pilot.yaml")
    json.dumps(result, sort_keys=True)
    assert result["task_count"] == 30
    assert result["counts"]["domain"] == {
        "concurrent": 12,
        "distributed": 18,
    }
    assert "unspecified" not in result["counts"]["domain"]
