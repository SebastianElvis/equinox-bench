from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.dataset import (
    DatasetMetadata,
    PropertyName,
    declared_property_map,
    load_yaml_model,
    select_task_records,
)
from tla_dataset_curator import build_metadata
from tla_dataset_curator.rationales import synchronized_text


ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "dataset" / "metadata.yaml"


def test_dataset_metadata_is_deterministic_builder_output() -> None:
    expected = build_metadata.render_metadata(build_metadata.build_metadata())
    assert METADATA.read_text(encoding="utf-8") == expected


def test_task_rationales_are_deterministic_builder_output() -> None:
    for manifest in sorted((ROOT / "dataset" / "tasks").glob("*/task.yaml")):
        rationale = manifest.parent / "RATIONALE.md"
        assert rationale.is_file()
        assert rationale.read_text(encoding="utf-8") == synchronized_text(manifest)


def test_every_task_declares_the_compact_property_set() -> None:
    metadata = load_yaml_model(METADATA, DatasetMetadata)
    assert len(metadata.tasks) == 207
    for record in metadata.tasks:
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
        METADATA,
        {
            PropertyName.SOURCE_RECORD:
                DatasetPropertyState.SATISFIED,
            PropertyName.TASK_DEFINITION:
                DatasetPropertyState.SATISFIED,
        },
    )
    _, semantic = select_task_records(
        ROOT,
        METADATA,
        {
            PropertyName.SOURCE_RECORD:
                DatasetPropertyState.SATISFIED,
            PropertyName.TASK_DEFINITION:
                DatasetPropertyState.SATISFIED,
            PropertyName.SEMANTIC_VALIDATION:
                DatasetPropertyState.SATISFIED,
        },
    )
    _, evaluator = select_task_records(
        ROOT,
        METADATA,
        {
            PropertyName.SOURCE_RECORD:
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
    # Every package now records a bounded execution, so the invariant is
    # stated on a property whose analysis is still absent for most tasks.
    metadata = load_yaml_model(METADATA, DatasetMetadata)
    task = next(
        record
        for record in metadata.tasks
        if record.task_id == "alpha-memory-barrier"
    )
    observation = task.properties[PropertyName.SEMANTIC_VALIDATION]
    assert observation.state is DatasetPropertyState.UNKNOWN
    assert not observation.records
