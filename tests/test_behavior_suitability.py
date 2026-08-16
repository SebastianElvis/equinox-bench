from __future__ import annotations

from pathlib import Path
import shutil

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.io import load_model
from tla_agent_bench.models import DatasetPropertyState, TaskSpec
from tla_agent_bench.scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    evaluator_code_sha256,
    scored_profile_sha256,
)
from tla_dataset_curator import build_metadata
from tla_dataset_curator.calibrate_reference_candidates import _control_checks
from tla_dataset_curator.behavior_suitability import (
    BehaviorComparisonChecks,
    BoundedBehaviorComparisonRecord,
    behavior_comparison_inputs,
    current_provenance,
)


ROOT = Path(__file__).resolve().parents[1]
DIGEST = "a" * 64


def _payload(*, required: str = "pass", extra: str = "pass") -> dict:
    return {
        "schema_version": "2.0",
        "kind": "source_derived_bounded_behavior_comparison",
        "task_id": "transaction-commit",
        "inputs": {
            "source_record_sha256": DIGEST,
            "interface_sha256": DIGEST,
            "curator_model_sha256": DIGEST,
            "source_adapter_sha256": DIGEST,
            "behavior_config_sha256": DIGEST,
        },
        "profile": SCORED_EVALUATOR_PROFILE.model_dump(mode="json"),
        "provenance": {
            "tlaplus_jar_sha256": DIGEST,
            "evaluator_code_sha256": DIGEST,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_image": "control@sha256:" + "b" * 64,
            "evaluator_image_code_sha256": DIGEST,
            "control_candidate_sha256": DIGEST,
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


@pytest.mark.parametrize(
    ("required", "extra", "expected"),
    [
        ("pass", "pass", DatasetPropertyState.SATISFIED),
        ("resource_limit", "pass", DatasetPropertyState.NOT_SATISFIED),
        ("pass", "resource_limit", DatasetPropertyState.NOT_SATISFIED),
        ("behavior_mismatch", "pass", DatasetPropertyState.UNKNOWN),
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
        "src/tla",
        "docker",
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
    code_digest = evaluator_code_sha256(repository)
    record = BoundedBehaviorComparisonRecord(
        task_id=task.task_id,
        inputs=behavior_comparison_inputs(package, task),
        profile=SCORED_EVALUATOR_PROFILE,
        provenance=current_provenance(
            package,
            task,
            repository=repository,
            evaluator_image="control@sha256:" + "c" * 64,
            evaluator_image_code_sha256=code_digest,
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
    report = package / "analysis/bounded-behavior-comparison.yaml"
    monkeypatch.setattr(build_metadata, "ROOT", repository)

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

    record.checks.required_behavior = "resource_limit"
    write()
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.NOT_SATISFIED
    )

    record.checks.required_behavior = "pass"
    write()
    adapter = package / "hidden-eval-data/source-adapter.yaml"
    adapter.write_text(adapter.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert (
        build_metadata._bounded_behavior_comparison(package, task).state
        is DatasetPropertyState.UNKNOWN
    )
