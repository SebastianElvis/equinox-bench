from __future__ import annotations

from pathlib import Path

import pytest

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.executor import AgentKind
from tla_agent_bench.run.stages import plan_scored_evaluation
from tla_agent_bench.dataset import (
    DatasetMetadata,
    PropertyName,
    declared_property_map,
    select_task_records,
)
from tla_dataset_curator import build_metadata
from tla_dataset_curator.build_metadata import _bounded_behavior_comparison
from tla_dataset_curator.rationales import synchronized_text
from tla_dataset_curator.source_inventory import collect_packages, collect_sources


ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "dataset" / "metadata.yaml"


def test_dataset_metadata_is_deterministic_builder_output() -> None:
    expected = build_metadata.render_metadata(build_metadata.build_metadata())
    assert METADATA.read_text(encoding="utf-8") == expected


def test_source_inventory_covers_every_task_package() -> None:
    """The appendix must name the source of every committed package."""

    primary, modules = collect_sources()
    manifests = sorted((ROOT / "dataset" / "tasks").glob("*/hidden-eval-data/manifest.yaml"))
    assert sum(row.task_count for row in primary) == len(manifests)
    pinned = {(row.name, row.revision) for row in primary} | {
        (row.name, row.revision) for row in modules
    }
    for manifest in manifests:
        record = load_model(manifest, TaskSpec).source_record
        assert any(
            name in str(record.repository) and revision == record.commit
            for name, revision in pinned
        )
        for external in record.external_sources:
            assert any(
                name in str(external.repository) and revision == external.commit
                for name, revision in pinned
            )


def test_package_inventory_names_every_task_and_marks_the_bounded_set() -> None:
    """The appendix must enumerate every package and agree with the property."""

    packages = collect_packages()
    manifests = sorted((ROOT / "dataset" / "tasks").glob("*/hidden-eval-data/manifest.yaml"))
    assert len(packages) == len(manifests)
    assert len({row.task_id for row in packages}) == len(manifests)

    bounded = {row.task_id for row in packages if row.bounded}
    expected = {
        task.task_id
        for task in (load_model(manifest, TaskSpec) for manifest in manifests)
        if task.dataset_properties.bounded_execution
        is DatasetPropertyState.SATISFIED
    }
    assert bounded == expected

    scored = {row.task_id for row in packages if row.scored}
    plan = plan_scored_evaluation(agent=AgentKind.CODEX, seeds=[1])
    assert scored == set(plan.task_ids)
    assert bounded - scored == {
        "asynchronous-termination-abstraction",
        "bosco-one-step-core",
        "disruptor-mpmc",
        "disruptor-spmc",
        "linux-qspinlock",
        "practical-smr-multipaxos",
        "unodb-olc-upsert-erase",
    }


def test_task_rationales_are_deterministic_builder_output() -> None:
    for manifest in sorted((ROOT / "dataset" / "tasks").glob("*/hidden-eval-data/manifest.yaml")):
        rationale = manifest.parent.parent / "README.md"
        assert rationale.is_file()
        assert rationale.read_text(encoding="utf-8") == synchronized_text(manifest)


def test_every_task_declares_the_compact_property_set() -> None:
    metadata = load_model(METADATA, DatasetMetadata)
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
    _, scorable = select_task_records(
        ROOT,
        METADATA,
        {
            PropertyName.SOURCE_RECORD:
                DatasetPropertyState.SATISFIED,
            PropertyName.TASK_DEFINITION:
                DatasetPropertyState.SATISFIED,
            PropertyName.BOUNDED_EXECUTION:
                DatasetPropertyState.SATISFIED,
        },
    )
    assert source_defined
    assert scorable
    assert {task.task_id for task in scorable}.issubset(
        {task.task_id for task in source_defined}
    )


def test_the_property_set_holds_only_the_four_derived_records() -> None:
    """Dropping a property must remove it from every generated record."""

    assert {name.value for name in PropertyName} == {
        "source_record",
        "bounded_execution",
        "bounded_behavior_comparison",
        "task_definition",
    }
    metadata = load_model(METADATA, DatasetMetadata)
    assert all(
        set(record.properties) == set(PropertyName) for record in metadata.tasks
    )


def test_behavior_comparison_property_records_the_six_budget_failures() -> None:
    metadata = load_model(METADATA, DatasetMetadata)
    not_satisfied = {
        task.task_id
        for task in metadata.tasks
        if task.properties[PropertyName.BOUNDED_BEHAVIOR_COMPARISON].state
        is DatasetPropertyState.NOT_SATISFIED
    }
    assert not_satisfied == {
        "asynchronous-termination-abstraction",
        "bosco-one-step-core",
        "disruptor-mpmc",
        "disruptor-spmc",
        "linux-qspinlock",
        "unodb-olc-upsert-erase",
    }


def test_behavior_comparison_record_becomes_unknown_after_an_input_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package = ROOT / "dataset/tasks/linux-qspinlock"
    manifest = package / "hidden-eval-data/manifest.yaml"
    task = load_model(manifest, TaskSpec)

    assert (
        _bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.NOT_SATISFIED
    )
    current = build_metadata._behavior_comparison_inputs(package, task)
    changed = {**current, "behavior_config_sha256": "0" * 64}
    monkeypatch.setattr(
        build_metadata,
        "_behavior_comparison_inputs",
        lambda _package, _task: changed,
    )
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.UNKNOWN
    )


def test_scored_planner_rejects_a_known_comparison_budget_failure() -> None:
    try:
        plan_scored_evaluation(
            agent=AgentKind.CODEX,
            seeds=[1],
            task_ids=["linux-qspinlock"],
        )
    except ValueError as exc:
        assert "not ready for scoring" in str(exc)
    else:
        raise AssertionError("the scored planner selected an unsuitable task")
