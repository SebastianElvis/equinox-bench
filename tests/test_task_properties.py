from __future__ import annotations

import importlib.util
from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.task_properties import (
    PropertyName,
    TaskPropertyRegistry,
    declared_property_map,
    load_yaml_model,
    select_task_records,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "registry" / "task-properties.yaml"
BUILDER = ROOT / "scripts" / "build_task_property_registry.py"


def _builder_module():
    spec = importlib.util.spec_from_file_location("task_property_builder", BUILDER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_property_registry_is_deterministic_builder_output() -> None:
    module = _builder_module()
    expected = module.render_registry(module.build_registry())
    assert REGISTRY.read_text(encoding="utf-8") == expected


def test_every_task_declares_the_compact_property_set() -> None:
    registry = load_yaml_model(REGISTRY, TaskPropertyRegistry)
    assert len(registry.tasks) == 207
    for record in registry.tasks:
        task = load_model(ROOT / record.manifest_path, TaskSpec)
        declared = declared_property_map(task.dataset_properties)
        observed = {
            name: observation.state
            for name, observation in record.properties.items()
        }
        assert declared == observed
        assert set(declared) == set(PropertyName)


def test_profiles_select_reproducible_subsets() -> None:
    _, source_defined = select_task_records(
        ROOT,
        REGISTRY,
        {
            PropertyName.SOURCE_PROVENANCE:
                DatasetPropertyState.SATISFIED,
            PropertyName.TASK_DEFINITION:
                DatasetPropertyState.SATISFIED,
        },
    )
    _, semantic = select_task_records(
        ROOT,
        REGISTRY,
        {
            PropertyName.SOURCE_PROVENANCE:
                DatasetPropertyState.SATISFIED,
            PropertyName.TASK_DEFINITION:
                DatasetPropertyState.SATISFIED,
            PropertyName.SEMANTIC_VALIDATION:
                DatasetPropertyState.SATISFIED,
        },
    )
    _, evaluator = select_task_records(
        ROOT,
        REGISTRY,
        {
            PropertyName.SOURCE_PROVENANCE:
                DatasetPropertyState.SATISFIED,
            PropertyName.TASK_DEFINITION:
                DatasetPropertyState.SATISFIED,
            PropertyName.EVALUATOR_VALIDATION:
                DatasetPropertyState.SATISFIED,
        },
    )
    assert source_defined
    assert semantic
    assert evaluator
    assert {task.task_id for task in semantic}.issubset(
        {task.task_id for task in source_defined}
    )
    assert {task.task_id for task in evaluator}.issubset(
        {task.task_id for task in source_defined}
    )


def test_missing_evidence_is_unknown_not_a_failure() -> None:
    registry = load_yaml_model(REGISTRY, TaskPropertyRegistry)
    task = next(
        record
        for record in registry.tasks
        if record.task_id == "abstract-thread-barrier"
    )
    assert (
        task.properties[PropertyName.BOUNDED_EXECUTION].state
        is DatasetPropertyState.UNKNOWN
    )
