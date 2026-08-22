from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.task_package import TASK_INTERFACE
from tla_dataset_curator import build_metadata
from tla_dataset_curator.task_definition import (
    TASK_DEFINITION_REVIEW,
    TaskDefinitionReview,
    task_definition_inputs,
    task_definition_review_is_current,
)


ROOT = Path(__file__).resolve().parents[1]


def _package(tmp_path: Path) -> tuple[Path, TaskSpec]:
    task = load_model(
        ROOT / "dataset/tasks/transaction-commit/hidden-eval-data/manifest.yaml",
        TaskSpec,
    )
    package = tmp_path / "dataset/tasks/transaction-commit"
    files = {
        task.prompt_path: "A complete public prompt.\n",
        TASK_INTERFACE.as_posix(): "interface: {}\n",
    }
    for relative, content in files.items():
        path = package / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return package, task


def _record(package: Path, task: TaskSpec) -> TaskDefinitionReview:
    return TaskDefinitionReview(
        task_id=task.task_id,
        verdict="not_satisfied",
        reason="prompt_not_self_contained",
        explanation="The prompt omits required observable meanings.",
        inputs=task_definition_inputs(package, task),
    )


def _write_record(
    package: Path,
    record: TaskDefinitionReview,
) -> Path:
    path = package / TASK_DEFINITION_REVIEW
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(record.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )
    return path


def test_current_negative_review_sets_task_definition_not_satisfied(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package, task = _package(tmp_path)
    _write_record(package, _record(package, task))
    monkeypatch.setattr(build_metadata, "ROOT", tmp_path)

    observation = build_metadata._task_definition(package, task)

    assert observation.state is DatasetPropertyState.NOT_SATISFIED
    assert observation.reason == (
        "the current prompt-to-reference audit is not_satisfied"
    )
    assert any(
        record.path.endswith("analysis/task-definition.yaml")
        for record in observation.records
    )


def test_changed_input_makes_review_stale(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package, task = _package(tmp_path)
    _write_record(package, _record(package, task))
    path = package / task.prompt_path
    path.write_bytes(path.read_bytes() + b"changed\n")
    monkeypatch.setattr(build_metadata, "ROOT", tmp_path)

    observation = build_metadata._task_definition(package, task)

    assert observation.state is DatasetPropertyState.UNKNOWN
    assert observation.reason == "the task definition review is stale"


def test_changed_source_record_makes_review_stale(tmp_path: Path) -> None:
    package, task = _package(tmp_path)
    record = _record(package, task)
    changed = task.model_copy(deep=True)
    changed.source_record.lineage += "-changed"

    assert not task_definition_review_is_current(record, package, changed)


def test_positive_review_sets_task_definition_satisfied(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package, task = _package(tmp_path)
    record = TaskDefinitionReview(
        task_id=task.task_id,
        verdict="satisfied",
        reason="prompt_matches_reference",
        explanation="The prompt matches the pinned TLA+ reference.",
        inputs=task_definition_inputs(package, task),
    )
    _write_record(package, record)
    monkeypatch.setattr(build_metadata, "ROOT", tmp_path)

    observation = build_metadata._task_definition(package, task)

    assert observation.state is DatasetPropertyState.SATISFIED


def test_review_rejects_a_mismatched_verdict(tmp_path: Path) -> None:
    package, task = _package(tmp_path)
    payload = _record(package, task).model_dump(mode="json")
    payload.update(verdict="satisfied", reason="prompt_reference_mismatch")

    with pytest.raises(ValidationError, match="do not match"):
        TaskDefinitionReview.model_validate(payload)


def test_review_rejects_a_blank_explanation(tmp_path: Path) -> None:
    package, task = _package(tmp_path)
    payload = _record(package, task).model_dump(mode="json")
    payload["explanation"] = "  \n"

    with pytest.raises(ValidationError, match="must contain text"):
        TaskDefinitionReview.model_validate(payload)


def test_malformed_review_is_an_explicit_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package, task = _package(tmp_path)
    path = package / TASK_DEFINITION_REVIEW
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("inputs: [", encoding="utf-8")
    monkeypatch.setattr(build_metadata, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="invalid YAML"):
        build_metadata._task_definition(package, task)
