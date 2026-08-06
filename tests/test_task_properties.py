from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.dataset import (
    DatasetMetadata,
    PropertyName,
    declared_property_map,
    select_task_records,
)
from tla_dataset_curator import build_metadata
from tla_dataset_curator.rationales import synchronized_text
from tla_dataset_curator.source_inventory import (
    collect_packages,
    collect_sources,
    render_inventory,
)


ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "dataset" / "metadata.yaml"
SOURCE_INVENTORY = ROOT / "paper" / "tables" / "source-inventory.tex"


def test_dataset_metadata_is_deterministic_builder_output() -> None:
    expected = build_metadata.render_metadata(build_metadata.build_metadata())
    assert METADATA.read_text(encoding="utf-8") == expected


def test_paper_source_inventory_is_deterministic_builder_output() -> None:
    assert SOURCE_INVENTORY.read_text(encoding="utf-8") == render_inventory()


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


def test_package_inventory_names_every_task_and_marks_the_scored_set() -> None:
    """The appendix must enumerate every package and agree with the property."""

    packages = collect_packages()
    manifests = sorted((ROOT / "dataset" / "tasks").glob("*/hidden-eval-data/manifest.yaml"))
    assert len(packages) == len(manifests)
    assert len({row.task_id for row in packages}) == len(manifests)

    scored = {row.task_id for row in packages if row.scored}
    expected = {
        task.task_id
        for task in (load_model(manifest, TaskSpec) for manifest in manifests)
        if task.dataset_properties.bounded_execution
        is DatasetPropertyState.SATISFIED
    }
    assert scored == expected

    # The rendered table must carry every package identifier, so a reader can
    # map a result record back to its source project.
    rendered = SOURCE_INVENTORY.read_text(encoding="utf-8")
    for row in packages:
        assert row.task_id.replace("_", "\\_") in rendered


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


def test_the_property_set_holds_only_the_three_derived_records() -> None:
    """Dropping a property must remove it from every generated record."""

    assert {name.value for name in PropertyName} == {
        "source_record",
        "bounded_execution",
        "task_definition",
    }
    metadata = load_model(METADATA, DatasetMetadata)
    assert all(
        set(record.properties) == set(PropertyName) for record in metadata.tasks
    )
