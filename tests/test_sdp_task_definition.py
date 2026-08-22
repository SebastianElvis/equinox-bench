from __future__ import annotations

from pathlib import Path

import yaml

from tla_agent_bench.io import load_model, sha256_file
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.tla.modules import stage1_input_digests
from tla_dataset_curator import build_metadata
from tla_dataset_curator.task_definition import task_definition_inputs


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dataset/tasks/sdp-zero-trust-access-protocol"
MANIFEST = PACKAGE / "hidden-eval-data/manifest.yaml"
REVIEW = PACKAGE / "analysis/task-definition.yaml"


def test_sdp_negative_review_binds_the_current_task_definition() -> None:
    """The negative review must describe the current public task input."""

    task = load_model(MANIFEST, TaskSpec)
    review = yaml.safe_load(REVIEW.read_text(encoding="utf-8"))
    inputs = review["inputs"]

    assert review["schema_version"] == "1.0"
    assert review["kind"] == "task_definition_review"
    assert review["task_id"] == task.task_id
    assert review["verdict"] == "not_satisfied"
    assert review["reason"] == "prompt_not_self_contained"
    assert review["explanation"]
    assert inputs["source_record_sha256"] == stage1_input_digests(
        task, PACKAGE
    )["source_record_sha256"]
    for field, relative in {
        "prompt_sha256": task.prompt_path,
        "interface_sha256": "task-input/interface.yaml",
        "source_adapter_sha256": "hidden-eval-data/source-adapter.yaml",
        "behavior_config_sha256": "hidden-eval-data/behavior.cfg",
    }.items():
        assert inputs[field] == sha256_file(PACKAGE / relative)
    assert inputs["source_documents"] == [
        item.model_dump(mode="json")
        for item in task_definition_inputs(PACKAGE, task).source_documents
    ]


def test_sdp_negative_review_sets_task_definition_not_satisfied() -> None:
    """The current negative review must override the presence-only check."""

    task = load_model(MANIFEST, TaskSpec)

    assert (
        build_metadata._task_definition(PACKAGE, task).state
        is DatasetPropertyState.NOT_SATISFIED
    )
