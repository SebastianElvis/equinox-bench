import hashlib
import json
from pathlib import Path
import re
import shutil

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.models import InterfaceRecord, SubmissionManifest, TaskSpec
from tla_agent_bench.evaluator.validation import (
    ValidationFailure,
    validate_submission,
    validate_task_package,
)

ROOT = Path(__file__).resolve().parents[1]


def _alexander_submission(root: Path) -> Path:
    """Write a minimal package for the public dependency checks."""

    task = ROOT / "dataset/tasks/alexander-dual-writes-vector-clock"
    interface = yaml.safe_load(
        (task / "task-input/interface.yaml").read_text(encoding="utf-8")
    )
    names = [
        *interface["constants"],
        *interface["variables"],
        *interface["actions"],
        *interface["operators"],
    ]
    root.mkdir()
    (root / "Solution.tla").write_text(
        "---- MODULE Solution ----\n"
        "EXTENDS Json\n"
        + "\n".join(f"\\* {name}" for name in names)
        + "\n====\n",
        encoding="utf-8",
    )
    (root / "Solution.cfg").write_text("", encoding="utf-8")
    (root / "Json.tla").write_bytes(
        (task / "task-input/files/Json.tla").read_bytes()
    )
    (root / "submission.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "entry_module": "Solution",
                "configurations": ["Solution.cfg"],
                "auxiliary_files": ["Json.tla"],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return root


def test_task_manifest_loads() -> None:
    payload = yaml.safe_load(
        (ROOT / "dataset/tasks/chang-roberts-election/hidden-eval-data/manifest.yaml").read_text()
    )
    task = TaskSpec.model_validate(payload)
    assert task.task_id == "chang-roberts-election"
    assert len(task.configurations) == 3


def test_task_manifest_rejects_curator_authored_golden() -> None:
    payload = yaml.safe_load(
        (ROOT / "dataset/tasks/chang-roberts-election/hidden-eval-data/manifest.yaml").read_text()
    )
    payload["source_record"]["golden_kind"] = "new_golden"

    with pytest.raises(ValidationError):
        TaskSpec.model_validate(payload)


def test_task_manifest_rejects_a_second_source_mapping() -> None:
    payload = yaml.safe_load(
        (ROOT / "dataset/tasks/chang-roberts-election/hidden-eval-data/manifest.yaml").read_text()
    )
    payload["source"] = dict(payload["source_record"])

    with pytest.raises(ValidationError):
        TaskSpec.model_validate(payload)


def test_interface_artifact_rejects_repeated_source_records() -> None:
    payload = yaml.safe_load(
        (
            ROOT / "dataset/tasks/auxiliary-variable-lock/task-input/interface.yaml"
        ).read_text()
    )
    payload["source_records"] = [{"commit": "not-part-of-the-interface"}]

    with pytest.raises(ValidationError):
        InterfaceRecord.model_validate(payload)


def test_submission_manifest_rejects_traversal() -> None:
    with pytest.raises(ValueError):
        SubmissionManifest.model_validate(
            {
                "configurations": ["../private/secret.cfg"],
            }
        )


def test_submission_manifest_rejects_a_different_schema_version() -> None:
    with pytest.raises(ValueError):
        SubmissionManifest.model_validate({"schema_version": "2.0"})


@pytest.mark.parametrize(
    "configurations",
    [[], ["Solution.cfg", "Second.cfg"], ["Solution.tla"]],
)
def test_submission_manifest_requires_one_cfg_configuration(
    configurations: list[str],
) -> None:
    with pytest.raises(ValueError):
        SubmissionManifest.model_validate(
            {"configurations": configurations}
        )


def test_submission_manifest_rejects_a_core_path_as_an_auxiliary() -> None:
    with pytest.raises(ValueError, match="reserved core path"):
        SubmissionManifest.model_validate(
            {"auxiliary_files": ["Solution.tla"]}
        )


def test_submission_rejects_undeclared_file(tmp_path: Path) -> None:
    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    (tmp_path / "probe.tla").write_text("---- MODULE probe ----\n====\n")
    task_root = ROOT / "dataset/tasks/chang-roberts-election"
    validate_task_package(task_root)
    with pytest.raises(ValidationFailure, match="undeclared"):
        validate_submission(task_root, tmp_path)


def test_submission_accepts_a_declared_non_tla_auxiliary_file(
    tmp_path: Path,
) -> None:
    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    script = tmp_path / "probe.py"
    script.write_text("print('not executed by the scorer')\n", encoding="utf-8")
    manifest_path = tmp_path / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [script.name]
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    validate_submission(
        ROOT / "dataset/tasks/chang-roberts-election",
        tmp_path,
    )


@pytest.mark.parametrize("relative", ["probe.pyc", "__pycache__/probe.bin"])
def test_submission_rejects_a_reserved_runtime_artifact(
    tmp_path: Path,
    relative: str,
) -> None:
    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    artifact = tmp_path / relative
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_bytes(b"runtime artifact")
    manifest_path = tmp_path / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [relative]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValidationFailure, match="runtime artifact"):
        validate_submission(
            ROOT / "dataset/tasks/chang-roberts-election",
            tmp_path,
        )


def test_submission_rejects_a_standard_module_shadow(tmp_path: Path) -> None:
    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    helper = tmp_path / "Naturals.tla"
    helper.write_text("---- MODULE Naturals ----\n====\n", encoding="utf-8")
    manifest_path = tmp_path / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [helper.name]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValidationFailure, match="reserved module"):
        validate_submission(
            ROOT / "dataset/tasks/chang-roberts-election",
            tmp_path,
        )


def test_submission_may_import_the_standard_library(tmp_path: Path) -> None:
    """A standard library import is a style choice, not a protocol choice.

    The pinned source of this task extends Naturals and not Integers. A
    candidate that extends Integers states the same protocol, so the allowlist
    must accept it. Only a non-standard module stays outside the allowlist.
    """

    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    task_root = ROOT / "dataset/tasks/chang-roberts-election"
    solution = tmp_path / "Solution.tla"
    text = solution.read_text(encoding="utf-8")

    solution.write_text(
        text.replace(
            "EXTENDS Naturals",
            "EXTENDS Integers, Bags \\* LOCAL INSTANCE when fixed",
            1,
        ),
        encoding="utf-8",
    )
    validate_submission(task_root, tmp_path)

    solution.write_text(
        text.replace("EXTENDS Naturals", "EXTENDS Naturals, ChangRoberts \\* x", 1),
        encoding="utf-8",
    )
    with pytest.raises(ValidationFailure, match="ChangRoberts"):
        validate_submission(task_root, tmp_path)

    solution.write_text(
        text.replace("EXTENDS Naturals", "EXTENDS Naturals, ChangRoberts", 1),
        encoding="utf-8",
    )
    with pytest.raises(ValidationFailure, match="ChangRoberts"):
        validate_submission(task_root, tmp_path)


@pytest.mark.parametrize(
    "module",
    [
        "CandidateInterface",
        "BehaviorUpstreamToWrapper",
        "BehaviorWrapperToUpstream",
        "BehaviorUpstreamGraph",
        "BehaviorWrapperGraph",
        "BehaviorCandidateAlone",
        "BehaviorSourceAlone",
        "SolutionTlaAgentBenchCache",
        "HelperTlaAgentBenchCache",
    ],
)
def test_submission_rejects_an_evaluator_module_name(
    tmp_path: Path, module: str
) -> None:
    """The evaluator writes these modules beside the candidate modules.

    A helper with one of these names would be overwritten inside the
    evaluator container, and the comparison would fail as an evaluator
    error. Validation rejects it before scoring, as a candidate failure.
    """

    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    helper = tmp_path / f"{module}.tla"
    helper.write_text(f"---- MODULE {module} ----\n====\n", encoding="utf-8")
    manifest_path = tmp_path / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [helper.name]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(ValidationFailure, match="collides with an evaluator module"):
        validate_submission(ROOT / "dataset/tasks/chang-roberts-election", tmp_path)


def test_evaluator_module_names_cover_every_generated_wrapper() -> None:
    """Every module that the comparison writes is a reserved name."""

    import inspect

    import tla_agent_bench.tla.behavior as behavior

    text = inspect.getsource(behavior)
    written = set(re.findall(r'module_name=(_[A-Z_]+_WRAPPER)', text))
    written |= set(re.findall(r'^\s+(_[A-Z_]+_WRAPPER),$', text, re.M))
    assert written
    assert {getattr(behavior, name) for name in written} <= (
        behavior.GENERATED_MODULE_NAMES
    )


def test_submission_rejects_a_private_module_name_collision(
    tmp_path: Path,
) -> None:
    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    helper = tmp_path / "ChangRoberts.tla"
    helper.write_text("---- MODULE ChangRoberts ----\n====\n", encoding="utf-8")
    manifest_path = tmp_path / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [helper.name]
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValidationFailure,
        match="collides with a private task module",
    ):
        validate_submission(
            ROOT / "dataset/tasks/chang-roberts-election",
            tmp_path,
        )


def test_submission_accepts_one_exact_private_module(
    tmp_path: Path,
) -> None:
    task = ROOT / "dataset/tasks/chang-roberts-election"
    source = ROOT / "tests/fixtures/submissions/chang-roberts-election"
    for path in source.iterdir():
        (tmp_path / path.name).write_bytes(path.read_bytes())
    helper = tmp_path / "ChangRoberts.tla"
    helper.write_bytes(
        (
            task
            / "upstream/specifications/chang_roberts/ChangRoberts.tla"
        ).read_bytes()
    )
    manifest_path = tmp_path / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [helper.name]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    validate_submission(task, tmp_path)

    helper.write_bytes(helper.read_bytes() + b"\n")
    with pytest.raises(
        ValidationFailure,
        match="collides with a private task module",
    ):
        validate_submission(task, tmp_path)


def test_submission_rejects_an_ambiguous_exact_private_module(
    tmp_path: Path,
) -> None:
    source_task = ROOT / "dataset/tasks/chang-roberts-election"
    task = tmp_path / "task"
    shutil.copytree(source_task, task)
    original = task / "upstream/specifications/chang_roberts/ChangRoberts.tla"
    duplicate = task / "upstream/specifications/chang_roberts/duplicate.tla"
    duplicate.write_bytes(original.read_bytes())
    manifest_path = task / "hidden-eval-data/manifest.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    manifest["local_files"].append(
        {
            "source_path": "specifications/chang_roberts/duplicate.tla",
            "sha256": hashlib.sha256(duplicate.read_bytes()).hexdigest(),
        }
    )
    manifest_path.write_text(yaml.safe_dump(manifest), encoding="utf-8")
    submission = tmp_path / "submission"
    source_submission = (
        ROOT / "tests/fixtures/submissions/chang-roberts-election"
    )
    for path in source_submission.iterdir():
        submission.mkdir(exist_ok=True)
        (submission / path.name).write_bytes(path.read_bytes())
    helper = submission / "ChangRoberts.tla"
    helper.write_bytes(original.read_bytes())
    submission_manifest = submission / "submission.json"
    payload = json.loads(submission_manifest.read_text(encoding="utf-8"))
    payload["auxiliary_files"] = [helper.name]
    submission_manifest.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(
        ValidationFailure,
        match="collides with a private task module",
    ):
        validate_submission(task, submission)


def test_submission_accepts_only_the_public_copy_of_an_imported_module(
    tmp_path: Path,
) -> None:
    task = ROOT / "dataset/tasks/alexander-dual-writes-vector-clock"
    submission = _alexander_submission(tmp_path / "submission")

    validate_submission(task, submission)

    helper = submission / "Json.tla"
    helper.write_bytes(helper.read_bytes() + b"\\* changed\n")
    with pytest.raises(
        ValidationFailure,
        match="collides with a private task module",
    ):
        validate_submission(task, submission)


def test_public_imported_module_must_keep_the_pinned_bytes(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/alexander-dual-writes-vector-clock"
    task = tmp_path / "alexander-dual-writes-vector-clock"
    shutil.copytree(source, task)
    public_module = task / "task-input/files/Json.tla"
    public_module.write_bytes(public_module.read_bytes() + b"\\* changed\n")

    with pytest.raises(
        ValidationFailure,
        match="public task module differs from the imported module",
    ):
        validate_task_package(task)


def test_every_dataset_task_has_a_valid_package() -> None:
    task_roots = sorted(
        path.parent.parent
        for path in (ROOT / "dataset" / "tasks").glob(
            "*/hidden-eval-data/manifest.yaml"
        )
    )
    assert task_roots
    for task_root in task_roots:
        validate_task_package(task_root)


def test_task_rationale_requires_a_reference_link(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/chang-roberts-election"
    task_root = tmp_path / "token-ring-mutex"
    shutil.copytree(source, task_root)
    rationale = task_root / "README.md"
    without_links = re.sub(
        r"\[([^\]]+)\]\(https?://[^)]+\)",
        r"\1",
        rationale.read_text(encoding="utf-8"),
    )
    without_links = re.sub(r"https?://\S+", "reference-removed", without_links)
    rationale.write_text(without_links, encoding="utf-8")
    with pytest.raises(ValidationFailure, match="source link"):
        validate_task_package(task_root)


def test_task_rationale_uses_fixed_section_order(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/chang-roberts-election"
    task_root = tmp_path / "token-ring-mutex"
    shutil.copytree(source, task_root)
    rationale = task_root / "README.md"
    text = rationale.read_text(encoding="utf-8")
    text = text.replace("## Why selected", "## Selection reason")
    rationale.write_text(text, encoding="utf-8")
    with pytest.raises(ValidationFailure, match="fixed section order"):
        validate_task_package(task_root)


def test_task_rationale_is_required_during_intake(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/write-through-cache-refinement"
    task_root = tmp_path / "cache"
    shutil.copytree(source, task_root)
    (task_root / "README.md").unlink()
    with pytest.raises(ValidationFailure, match="README.md is required"):
        validate_task_package(task_root)


def test_task_package_rejects_a_missing_configuration(tmp_path: Path) -> None:
    source = ROOT / "dataset/tasks/transaction-commit"
    task_root = tmp_path / "transaction-commit"
    shutil.copytree(source, task_root)
    (task_root / "task-input/configurations/small.cfg").unlink()
    with pytest.raises(ValidationFailure, match="missing task configuration"):
        validate_task_package(task_root)
