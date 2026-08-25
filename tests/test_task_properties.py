from __future__ import annotations

from pathlib import Path

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.executor import AgentKind
from tla_agent_bench.run.stages import plan_scored_evaluation
from tla_agent_bench.dataset import (
    DatasetMetadata,
    PropertyName,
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
    metadata = build_metadata.build_metadata()
    expected = {
        task_id
        for task_id, record in metadata.tasks.items()
        if record.properties[PropertyName.BOUNDED_EXECUTION]
        is DatasetPropertyState.SATISFIED
    }
    assert bounded == expected

    scored = {row.task_id for row in packages if row.scored}
    plan = plan_scored_evaluation(agent=AgentKind.CODEX, seeds=[1])
    assert scored == set(plan.task_ids)
    assert bounded - scored == {
        "bosco-one-step-core",
        "linux-qspinlock",
        "practical-smr-multipaxos",
    }


def test_task_rationales_are_deterministic_builder_output() -> None:
    for manifest in sorted((ROOT / "dataset" / "tasks").glob("*/hidden-eval-data/manifest.yaml")):
        rationale = manifest.parent.parent / "README.md"
        assert rationale.is_file()
        assert rationale.read_text(encoding="utf-8") == synchronized_text(manifest)


def test_every_metadata_record_has_the_compact_property_set() -> None:
    metadata = load_model(METADATA, DatasetMetadata)
    assert len(metadata.tasks) == 207
    for record in metadata.tasks.values():
        assert set(record.properties) == set(PropertyName)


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
    assert {task_id for task_id, _ in scorable}.issubset(
        {task_id for task_id, _ in source_defined}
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
        set(record.properties) == set(PropertyName)
        for record in metadata.tasks.values()
    )


def test_behavior_comparison_records_have_the_expected_task_set() -> None:
    metadata = load_model(METADATA, DatasetMetadata)
    legacy = {
        task_id
        for task_id in metadata.tasks
        if (
            ROOT
            / "dataset/tasks"
            / task_id
            / "analysis/bounded-behavior-comparison.yaml"
        ).is_file()
    }
    assert legacy == {
        "alexander-dual-writes-vector-clock",
        "armonik-object-processing-2",
        "armonik-session-processing-1",
        "asynchronous-termination-abstraction",
        "asyncio-lock-cancel-holder-bug",
        "asyncio-lock-canceled-waiter-bug",
        "asyncio-lock-canceled-waiter-fix",
        "authenticated-byzantine-broadcast",
        "azure-cow-btree-crash-consistency",
        "bosco-one-step-core",
        "bounded-btree-operations",
        "chameneos-concurrency-game",
        "disruptor-mpmc",
        "disruptor-spmc",
        "fortress-rollback-input-queue",
        "hazmat-secret-store-recovery",
        "kame-chunk-allocation",
        "kame-separate-counts-orphan-chain",
        "linux-qspinlock",
        "paxos-commit-protocol",
        "scalecube-self-electing-quorum",
        "serverbox-mcsp-queue",
        "unodb-olc-upsert-erase",
        "wasp-bracha-reliable-broadcast",
    }


def test_legacy_scored_planner_preserves_a_frozen_task_identity() -> None:
    plan = plan_scored_evaluation(
        agent=AgentKind.CODEX,
        seeds=[1],
        task_ids=["linux-qspinlock"],
    )

    assert plan.task_ids == ["linux-qspinlock"]
