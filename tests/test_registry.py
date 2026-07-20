from pathlib import Path

import yaml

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


def test_pilot_uses_its_own_target_and_requirement_counts() -> None:
    import json

    result = validate_allocation_registry(ROOT / "registry/private-pilot.yaml")
    json.dumps(result, sort_keys=True)
    assert not result["valid"]
    assert result["task_count"] == 30
    assert result["target_task_count"] == 30
    assert result["counts"]["domain"] == {
        "concurrent": 12,
        "distributed": 18,
    }
    assert result["counts"]["provenance_kind"] == {
        "artifact": 11,
        "new_oracle": 15,
        "semantic_variant": 4,
    }
    assert result["requirement_counts"] == {
        "distributed_tasks": 18,
        "concurrent_tasks": 12,
        "artifact_backed": 11,
        "new_oracle": 15,
        "semantic_variant": 4,
    }
    assert "unspecified" not in result["counts"]["domain"]
    assert result["errors"] == [
        "requirement artifact_backed: expected 9, found 11",
        "requirement semantic_variant: expected 6, found 4",
    ]
    assert all("expected 150" not in error for error in result["errors"])


def test_pilot_provenance_matches_task_manifests() -> None:
    payload = yaml.safe_load(
        (ROOT / "registry/private-pilot.yaml").read_text(encoding="utf-8")
    )

    for task in payload["tasks"]:
        manifest = yaml.safe_load(
            (
                ROOT
                / "tasks"
                / "private"
                / task["task_id"]
                / "task.yaml"
            ).read_text(encoding="utf-8")
        )
        assert (
            task["provenance_kind"]
            == manifest["provenance"]["oracle_kind"]
        ), task["task_id"]


def test_pilot_count_error_uses_declared_target(
    tmp_path: Path,
) -> None:
    payload = yaml.safe_load(
        (ROOT / "registry/private-pilot.yaml").read_text(encoding="utf-8")
    )
    payload["tasks"].pop()
    registry = tmp_path / "pilot.yaml"
    registry.write_text(
        yaml.safe_dump(payload, sort_keys=False),
        encoding="utf-8",
    )

    result = validate_allocation_registry(registry)

    assert not result["valid"]
    assert "pilot target: expected 30 tasks, found 29" in result["errors"]
    assert all("expected 150" not in error for error in result["errors"])
