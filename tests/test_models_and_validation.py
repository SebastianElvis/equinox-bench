from pathlib import Path
import re
import shutil

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.models import InterfaceArtifact, SubmissionManifest, TaskSpec
from tla_agent_bench.validation import (
    ValidationFailure,
    validate_submission,
    validate_task_package,
)

ROOT = Path(__file__).resolve().parents[1]


def test_task_manifest_loads() -> None:
    payload = yaml.safe_load(
        (ROOT / "dataset/tasks/chang-roberts-election/task.yaml").read_text()
    )
    task = TaskSpec.model_validate(payload)
    assert task.task_id == "chang-roberts-election"
    assert task.has_liveness
    assert len(task.configurations) == 3


def test_task_manifest_rejects_curator_authored_golden() -> None:
    payload = yaml.safe_load(
        (ROOT / "dataset/tasks/chang-roberts-election/task.yaml").read_text()
    )
    payload["source_record"]["golden_kind"] = "new_golden"

    with pytest.raises(ValidationError):
        TaskSpec.model_validate(payload)


def test_task_manifest_rejects_a_second_source_mapping() -> None:
    payload = yaml.safe_load(
        (ROOT / "dataset/tasks/chang-roberts-election/task.yaml").read_text()
    )
    payload["source"] = dict(payload["source_record"])

    with pytest.raises(ValidationError):
        TaskSpec.model_validate(payload)


def test_interface_artifact_rejects_repeated_source_records() -> None:
    payload = yaml.safe_load(
        (
            ROOT / "dataset/tasks/auxiliary-variable-lock/interface.yaml"
        ).read_text()
    )
    payload["source_records"] = [{"commit": "not-part-of-the-interface"}]

    with pytest.raises(ValidationError):
        InterfaceArtifact.model_validate(payload)


def test_submission_manifest_rejects_traversal() -> None:
    with pytest.raises(ValueError):
        SubmissionManifest.model_validate(
            {
                "mode": "tla",
                "configurations": ["../private/secret.cfg"],
            }
        )


def test_submission_rejects_undeclared_file(tmp_path: Path) -> None:
    source = ROOT / "examples/submissions/chang-roberts-election/direct"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    (tmp_path / "probe.tla").write_text("---- MODULE probe ----\n====\n")
    task = validate_task_package(ROOT / "dataset/tasks/chang-roberts-election")
    with pytest.raises(ValidationFailure, match="undeclared"):
        validate_submission(task, tmp_path)


def test_pluscal_mode_requires_an_algorithm_block(tmp_path: Path) -> None:
    source = ROOT / "examples/submissions/chang-roberts-election/direct"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    manifest = tmp_path / "submission.json"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace('"tla"', '"pluscal"'),
        encoding="utf-8",
    )
    task = validate_task_package(ROOT / "dataset/tasks/chang-roberts-election")
    with pytest.raises(ValidationFailure, match="requires a PlusCal"):
        validate_submission(task, tmp_path)


def test_pluscal_marker_in_tla_string_is_not_an_algorithm(tmp_path: Path) -> None:
    source = ROOT / "examples/submissions/chang-roberts-election/direct"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    solution = tmp_path / "Solution.tla"
    solution.write_text(
        solution.read_text(encoding="utf-8").replace(
            "TypeOK ==",
            'DeceptiveMarker == "--algorithm NotReal {"\n\nTypeOK ==',
        ),
        encoding="utf-8",
    )
    manifest = tmp_path / "submission.json"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace('"tla"', '"pluscal"'),
        encoding="utf-8",
    )
    task = validate_task_package(ROOT / "dataset/tasks/chang-roberts-election")
    with pytest.raises(ValidationFailure, match="requires a PlusCal"):
        validate_submission(task, tmp_path)


def test_fair_pluscal_algorithm_is_accepted(tmp_path: Path) -> None:
    source = ROOT / "examples/submissions/chang-roberts-election/pluscal"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    solution = tmp_path / "Solution.tla"
    solution.write_text(
        solution.read_text(encoding="utf-8").replace(
            "--algorithm WorkerCycle",
            "--fair algorithm WorkerCycle",
        ),
        encoding="utf-8",
    )
    task = validate_task_package(ROOT / "dataset/tasks/chang-roberts-election")
    assert validate_submission(task, tmp_path).mode.value == "pluscal"


def test_every_dataset_task_has_a_valid_package() -> None:
    task_roots = sorted(path.parent for path in (ROOT / "dataset" / "tasks").glob("*/task.yaml"))
    assert task_roots
    for task_root in task_roots:
        task = TaskSpec.model_validate(
            yaml.safe_load((task_root / "task.yaml").read_text())
        )
        validate_task_package(
            task_root,
            require_private=task.split.value == "private",
            require_records=False,
        )


def test_task_rationale_requires_a_reference_link(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/chang-roberts-election"
    task_root = tmp_path / "token-ring-mutex"
    shutil.copytree(source, task_root)
    rationale = task_root / "RATIONALE.md"
    without_links = re.sub(
        r"\[([^\]]+)\]\(https?://[^)]+\)",
        r"\1",
        rationale.read_text(encoding="utf-8"),
    )
    without_links = re.sub(r"https?://\S+", "reference-removed", without_links)
    rationale.write_text(without_links, encoding="utf-8")
    with pytest.raises(ValidationFailure, match="source link"):
        validate_task_package(task_root)


def test_task_rationale_records_must_match_manifest(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/chang-roberts-election"
    task_root = tmp_path / "token-ring-mutex"
    shutil.copytree(source, task_root)
    rationale = task_root / "RATIONALE.md"
    rationale.write_text(
        rationale.read_text(encoding="utf-8").replace(
            "| `task_definition` | `satisfied` |",
            "| `task_definition` | `unknown` |",
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValidationFailure, match="differs from task.yaml"):
        validate_task_package(task_root)


def test_task_rationale_uses_fixed_section_order(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/chang-roberts-election"
    task_root = tmp_path / "token-ring-mutex"
    shutil.copytree(source, task_root)
    rationale = task_root / "RATIONALE.md"
    text = rationale.read_text(encoding="utf-8")
    text = text.replace("## Why selected", "## Selection reason")
    rationale.write_text(text, encoding="utf-8")
    with pytest.raises(ValidationFailure, match="fixed section order"):
        validate_task_package(task_root)


def test_task_rationale_is_required_during_intake(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/write-through-cache-refinement"
    task_root = tmp_path / "cache"
    shutil.copytree(source, task_root)
    (task_root / "RATIONALE.md").unlink()
    with pytest.raises(ValidationFailure, match="RATIONALE.md is required"):
        validate_task_package(task_root)


def test_development_record_counts_are_validated(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/transaction-commit"
    task_root = tmp_path / "transaction-commit"
    shutil.copytree(source, task_root)
    checks = task_root / "evaluator/checks.yaml"
    checks.write_text(
        checks.read_text(encoding="utf-8").replace(
            "positive_trace_count: 20",
            "positive_trace_count: 21",
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValidationFailure, match="declared trace counts"):
        validate_task_package(task_root, require_private=True)


def test_minimum_mutants_is_a_lower_bound(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/transaction-commit"
    task_root = tmp_path / "transaction-commit"
    shutil.copytree(source, task_root)
    task = validate_task_package(task_root, require_private=True)
    assert task.task_id == "transaction-commit"
