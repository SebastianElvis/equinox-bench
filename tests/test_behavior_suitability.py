from __future__ import annotations

import json
from pathlib import Path
import shutil

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.io import directory_digest, load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    evaluator_code_sha256,
    scored_profile_sha256,
)
from tla_dataset_curator import build_metadata
from tla_dataset_curator.calibrate_reference_candidates import (
    _behavior_equivalence_assessed,
    _control_checks,
)
from tla_dataset_curator.behavior_suitability import (
    BehaviorComparisonChecks,
    BoundedBehaviorComparisonRecord,
    behavior_comparison_inputs,
    control_submission_contents,
    control_submission_digest,
    control_task_digest,
    current_provenance,
    record_is_current,
    source_control_text,
    stage_control_task,
)
from tla_dataset_curator.rationales import synchronized_text as synchronized_rationale
from tla_dataset_curator.sync_properties import (
    synchronized_text as synchronized_properties,
)


ROOT = Path(__file__).resolve().parents[1]
DIGEST = "a" * 64


def _payload(*, required: str = "pass", extra: str = "pass") -> dict:
    return {
        "schema_version": "3.0",
        "kind": "source_derived_bounded_behavior_comparison",
        "task_id": "transaction-commit",
        "inputs": {
            "source_record_sha256": DIGEST,
            "interface_sha256": DIGEST,
            "curator_model_sha256": DIGEST,
            "source_adapter_sha256": DIGEST,
            "behavior_config_sha256": DIGEST,
            "small_configuration": {
                "id": "small",
                "config": "task-input/configurations/small.cfg",
                "kind": "small",
                "timeout_seconds": 60,
                "max_states": None,
            },
            "task_files_digest": "sha256:" + DIGEST,
        },
        "profile": SCORED_EVALUATOR_PROFILE.model_dump(mode="json"),
        "provenance": {
            "tlaplus_jar_sha256": DIGEST,
            "evaluator_code_sha256": DIGEST,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_image": "control@sha256:" + "b" * 64,
            "evaluator_image_source_commit": "c" * 40,
            "evaluator_image_code_sha256": DIGEST,
            "evaluator_image_rootfs_sha256": DIGEST,
            "evaluator_image_runtime_sha256": DIGEST,
            "control_writer_sha256": DIGEST,
            "control_candidate_sha256": DIGEST,
            "control_submission_digest": "sha256:" + DIGEST,
            "evaluator_submission_digest": "sha256:" + DIGEST,
            "control_task_digest": "sha256:" + DIGEST,
            "control_input_task_digest": "sha256:" + DIGEST,
            "evaluator_task_digest": "sha256:" + DIGEST,
        },
        "comparison_method": "shared_complete_state_monitor",
        "checks": {
            "package_build": "pass",
            "execution": "pass",
            "multiple_state": "pass",
            "required_behavior": required,
            "extra_behavior": extra,
        },
    }


def _derive(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    payload: dict,
) -> DatasetPropertyState:
    package = tmp_path / "task"
    report = package / "analysis/bounded-behavior-comparison.yaml"
    report.parent.mkdir(parents=True)
    report.write_text(yaml.safe_dump(payload), encoding="utf-8")
    task = load_model(
        ROOT / "dataset/tasks/transaction-commit/hidden-eval-data/manifest.yaml",
        TaskSpec,
    )
    monkeypatch.setattr(build_metadata, "ROOT", tmp_path)
    monkeypatch.setattr(build_metadata, "record_is_current", lambda *args, **kwargs: True)
    return build_metadata._bounded_behavior_comparison(package, task).state


def test_strict_record_rejects_an_unknown_field() -> None:
    payload = _payload()
    payload["unverified_claim"] = True

    with pytest.raises(ValidationError, match="Extra inputs"):
        BoundedBehaviorComparisonRecord.model_validate(payload)


def test_strict_record_rejects_a_different_scored_profile() -> None:
    payload = _payload()
    payload["profile"]["workers"] = 1

    with pytest.raises(ValidationError, match="workers"):
        BoundedBehaviorComparisonRecord.model_validate(payload)


def test_strict_record_rejects_a_different_evaluator_submission_digest() -> None:
    payload = _payload()
    payload["provenance"]["evaluator_submission_digest"] = (
        "sha256:" + "b" * 64
    )

    with pytest.raises(ValidationError, match="submission digest does not match"):
        BoundedBehaviorComparisonRecord.model_validate(payload)


def test_strict_record_rejects_a_different_evaluator_task_digest() -> None:
    payload = _payload()
    payload["provenance"]["evaluator_task_digest"] = "sha256:" + "b" * 64

    with pytest.raises(ValidationError, match="input task digest does not match"):
        BoundedBehaviorComparisonRecord.model_validate(payload)


@pytest.mark.parametrize(
    ("required", "extra", "expected"),
    [
        ("pass", "pass", DatasetPropertyState.SATISFIED),
        ("resource_limit", "pass", DatasetPropertyState.NOT_SATISFIED),
        ("pass", "resource_limit", DatasetPropertyState.NOT_SATISFIED),
        ("behavior_mismatch", "pass", DatasetPropertyState.UNKNOWN),
        ("not_run", "pass", DatasetPropertyState.UNKNOWN),
        ("infrastructure_error", "pass", DatasetPropertyState.UNKNOWN),
    ],
)
def test_property_state_uses_only_strict_control_verdicts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    required: str,
    extra: str,
    expected: DatasetPropertyState,
) -> None:
    assert _derive(
        tmp_path,
        monkeypatch,
        _payload(required=required, extra=extra),
    ) is expected


def test_failed_control_prerequisite_is_unknown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = _payload()
    payload["checks"]["execution"] = "fail"

    assert _derive(tmp_path, monkeypatch, payload) is DatasetPropertyState.UNKNOWN


def test_docker_control_record_requires_all_five_gates() -> None:
    result = {
        "checks": [
            {"check": "package_build", "verdict": "pass"},
            {"check": "execution", "verdict": "pass"},
            {"check": "multiple_state", "verdict": "pass"},
            {"check": "required_behavior", "verdict": "pass"},
            {"check": "extra_behavior", "verdict": "resource_limit"},
        ]
    }

    assert _control_checks(result) == BehaviorComparisonChecks(
        package_build="pass",
        execution="pass",
        multiple_state="pass",
        required_behavior="pass",
        extra_behavior="resource_limit",
    )


def test_docker_control_records_behavior_gates_that_did_not_run() -> None:
    result = {
        "checks": [
            {"check": "package_build", "verdict": "fail", "checks_run": 2},
            {"check": "execution", "verdict": "fail", "checks_run": 0},
            {"check": "multiple_state", "verdict": "fail", "checks_run": 0},
            {
                "check": "required_behavior",
                "verdict": "fail",
                "checks_run": 0,
            },
            {
                "check": "extra_behavior",
                "verdict": "fail",
                "checks_run": 0,
            },
        ]
    }

    checks = _control_checks(result)

    assert checks.required_behavior == "not_run"
    assert checks.extra_behavior == "not_run"
    assert not _behavior_equivalence_assessed(checks)


def test_docker_control_keeps_a_resource_limit_with_zero_checks_run() -> None:
    result = {
        "checks": [
            {"check": "package_build", "verdict": "resource_limit"},
            {"check": "execution", "verdict": "resource_limit"},
            {"check": "multiple_state", "verdict": "resource_limit"},
            {
                "check": "required_behavior",
                "verdict": "resource_limit",
                "checks_run": 0,
            },
            {
                "check": "extra_behavior",
                "verdict": "resource_limit",
                "checks_run": 0,
            },
        ]
    }

    checks = _control_checks(result)

    assert checks.required_behavior == "resource_limit"
    assert checks.extra_behavior == "resource_limit"


def test_malformed_evidence_is_an_explicit_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package = tmp_path / "task"
    report = package / "analysis/bounded-behavior-comparison.yaml"
    report.parent.mkdir(parents=True)
    report.write_text("checks: [", encoding="utf-8")
    task = load_model(
        ROOT / "dataset/tasks/transaction-commit/hidden-eval-data/manifest.yaml",
        TaskSpec,
    )
    monkeypatch.setattr(build_metadata, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="invalid YAML"):
        build_metadata._bounded_behavior_comparison(package, task)


def test_current_strict_record_derives_pass_resource_and_stale_states(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = tmp_path / "repository"
    for relative in (
        "src/tla_agent_bench",
        "src/tla_dataset_curator",
        "src/tla",
        "docker",
        "java",
        "pyproject.toml",
        "scripts/build-evaluator-image",
        "uv.lock",
        "dataset/tasks/asynchronous-termination-abstraction",
    ):
        source = ROOT / relative
        target = repository / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        elif source.is_file():
            shutil.copy2(source, target)
    package = repository / "dataset/tasks/asynchronous-termination-abstraction"
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)
    report = package / "analysis/bounded-behavior-comparison.yaml"
    report.unlink(missing_ok=True)
    monkeypatch.setattr(build_metadata, "ROOT", repository)
    code_digest = evaluator_code_sha256(repository)
    submission_digest = control_submission_digest(package, task)
    task_digest = control_task_digest(package)
    record = BoundedBehaviorComparisonRecord(
        task_id=task.task_id,
        inputs=behavior_comparison_inputs(package, task),
        profile=SCORED_EVALUATOR_PROFILE,
        provenance=current_provenance(
            package,
            task,
            repository=repository,
            evaluator_image="control@sha256:" + "c" * 64,
            evaluator_image_source_commit="b" * 40,
            evaluator_image_code_sha256=code_digest,
            evaluator_image_rootfs_sha256="d" * 64,
            evaluator_image_runtime_sha256="f" * 64,
            evaluator_submission_digest=submission_digest,
            control_input_task_digest=task_digest,
            evaluator_task_digest=task_digest,
        ),
        comparison_method="shared_complete_state_monitor",
        checks=BehaviorComparisonChecks(
            package_build="pass",
            execution="pass",
            multiple_state="pass",
            required_behavior="pass",
            extra_behavior="pass",
        ),
    )
    def write() -> None:
        report.write_text(
            yaml.safe_dump(record.model_dump(mode="json"), sort_keys=False),
            encoding="utf-8",
        )

    write()
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.SATISFIED
    )

    manifest = package / "hidden-eval-data/manifest.yaml"
    manifest.write_text(synchronized_properties(manifest), encoding="utf-8")
    rationale = package / "README.md"
    rationale.write_text(synchronized_rationale(manifest), encoding="utf-8")
    task = load_model(manifest, TaskSpec)
    assert record_is_current(record, package, task, repository=repository)
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.SATISFIED
    )

    record.checks.required_behavior = "resource_limit"
    write()
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.NOT_SATISFIED
    )

    record.checks.required_behavior = "pass"
    write()
    small = package / record.inputs.small_configuration.config
    original_small = small.read_bytes()
    small.write_bytes(original_small + b"\n")
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.UNKNOWN
    )
    small.write_bytes(original_small)

    writer = repository / "src/tla_dataset_curator/calibrate_reference_candidates.py"
    original_writer = writer.read_bytes()
    writer.write_bytes(original_writer + b"\n")
    assert evaluator_code_sha256(repository) == code_digest
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.UNKNOWN
    )
    writer.write_bytes(original_writer)

    current_digest = record.provenance.control_submission_digest
    record.provenance.control_submission_digest = "sha256:" + "e" * 64
    record.provenance.evaluator_submission_digest = "sha256:" + "e" * 64
    write()
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.UNKNOWN
    )
    record.provenance.control_submission_digest = current_digest
    record.provenance.evaluator_submission_digest = current_digest
    write()

    task_files = package / "task-input/files"
    task_files.mkdir(exist_ok=True)
    public_file = task_files / "Public.tla"
    public_file.write_text("---- MODULE Public ----\n====\n", encoding="utf-8")
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.UNKNOWN
    )
    public_file.unlink()
    task_files.rmdir()

    configurations = [
        item.model_copy(
            update={"timeout_seconds": item.timeout_seconds + 1}
        )
        if item.kind == "small"
        else item
        for item in task.configurations
    ]
    changed_task = task.model_copy(update={"configurations": configurations})
    assert (
        build_metadata._bounded_behavior_comparison(package, changed_task).state
        is DatasetPropertyState.UNKNOWN
    )


def test_control_submission_bytes_include_the_public_small_config() -> None:
    package = ROOT / "dataset/tasks/asynchronous-termination-abstraction"
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)
    contents = control_submission_contents(package, task)
    small = next(item for item in task.configurations if item.kind == "small")
    source = package / "upstream" / task.source_record.root

    assert set(contents) == {
        "AsyncTerminationDetection.tla",
        "Solution.tla",
        "Solution.cfg",
        "submission.json",
    }
    assert contents["AsyncTerminationDetection.tla"] == source.read_bytes()
    assert contents["Solution.cfg"] == (
        b"INIT Init\nNEXT Next\n\n" + (package / small.config).read_bytes()
    )
    assert json.loads(contents["submission.json"])["auxiliary_files"] == [
        "AsyncTerminationDetection.tla"
    ]


def test_source_control_declares_configuration_model_values() -> None:
    package = ROOT / "dataset/tasks/hazmat-secret-store-recovery"
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)

    assert "CONSTANTS claude, codex, v1, v2" in source_control_text(
        package, task
    )


def test_canonical_control_task_has_a_stable_no_record_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = tmp_path / "repository"
    (repository / "src/tla_dataset_curator").mkdir(parents=True)
    (repository / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    package = repository / "dataset/tasks/source"
    shutil.copytree(
        ROOT / "dataset/tasks/asynchronous-termination-abstraction",
        package,
    )
    monkeypatch.setattr(build_metadata, "ROOT", repository)
    first = tmp_path / "first"
    task = stage_control_task(package, first)

    assert not (first / "analysis/bounded-behavior-comparison.yaml").exists()
    assert (
        task.dataset_properties.bounded_behavior_comparison
        is DatasetPropertyState.UNKNOWN
    )
    assert "a bounded behavior comparison is not recorded" in (
        first / "README.md"
    ).read_text(encoding="utf-8")

    (package / "analysis/bounded-behavior-comparison.yaml").unlink()
    manifest = package / "hidden-eval-data/manifest.yaml"
    manifest.write_text(synchronized_properties(manifest), encoding="utf-8")
    rationale = package / "README.md"
    rationale.write_text(synchronized_rationale(manifest), encoding="utf-8")
    second = tmp_path / "second"
    stage_control_task(package, second)

    assert directory_digest(first) == directory_digest(second)


@pytest.mark.parametrize("task_id", ["disruptor-mpmc", "disruptor-spmc"])
def test_control_submission_includes_exact_source_dependencies(
    task_id: str,
) -> None:
    package = ROOT / "dataset/tasks" / task_id
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)
    contents = control_submission_contents(package, task)
    source = package / "upstream" / task.source_record.root
    dependency = package / "upstream/specifications/Disruptor/RingBuffer.tla"
    manifest = json.loads(contents["submission.json"])
    source_name = source.stem + ".tla"

    assert manifest["auxiliary_files"] == sorted([source_name, "RingBuffer.tla"])
    assert contents[source_name] == source.read_bytes()
    assert contents["RingBuffer.tla"] == dependency.read_bytes()


def test_control_submission_digest_includes_a_source_dependency(
    tmp_path: Path,
) -> None:
    source = ROOT / "dataset/tasks/disruptor-mpmc"
    package = tmp_path / "disruptor-mpmc"
    shutil.copytree(source, package)
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)
    before = control_submission_digest(package, task)
    dependency = package / "upstream/specifications/Disruptor/RingBuffer.tla"
    dependency.write_bytes(dependency.read_bytes() + b"\n")

    assert control_submission_digest(package, task) != before
