"""Stage 1 merges the import and the bounded execution into one command."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tla_agent_bench.io import load_model
from tla_agent_bench.models import TaskSpec
from tla_dataset_curator import build_metadata
from tla_dataset_curator.source_validation import validate_source

from tla_agent_bench.tla.probe import smoke_task

from test_intake import _checkout, _payload
from test_tla_probe import FakeToolchain, _make_pinned_jar


def _inventory(tmp_path: Path, commit: str) -> Path:
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    return inventory


def test_validate_source_imports_and_records_the_bounded_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = validate_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=toolchain,
    )

    assert result["source_validated"] is True
    record = package / "analysis" / "bounded-execution.yaml"
    assert yaml.safe_load(record.read_text(encoding="utf-8"))["diagnostic_passed"] is True
    assert (package / "hidden-eval-data/manifest.yaml").is_file()
    assert (package / "upstream" / "spec" / "Protocol.tla").is_file()


def test_validate_source_records_a_failed_bounded_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch), fail_tlc=True)

    result = validate_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=toolchain,
    )

    # A failed run must stay recorded as not_satisfied. An absent record would
    # derive `unknown` instead, which reads as "not checked yet".
    assert result["source_validated"] is False
    record = package / "analysis" / "bounded-execution.yaml"
    assert yaml.safe_load(record.read_text(encoding="utf-8"))["diagnostic_passed"] is False


def _bounded_execution_state(
    package: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[str, str]:
    # The record paths of an observation are relative to the repository root.
    monkeypatch.setattr(build_metadata, "ROOT", package.parent)
    task = load_model(package / "hidden-eval-data/manifest.yaml", TaskSpec)
    observation = build_metadata._bounded_execution(package, task)
    return observation.state.value, observation.reason


_EMPTY_INTERFACE = (
    "schema_version: '1.0'\n"
    "task_id: sample-protocol\n"
    "interface:\n"
    "  constants: []\n"
    "  variables: []\n"
    "  actions: []\n"
    "  operators: []\n"
)


def test_a_record_without_an_observable_interface_stays_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A bounded execution that no interface constrains measures no action.

    The reachability check reads the observable interface. Without that file
    the check reports nothing, so the record describes an unmeasured task. It
    must not satisfy the property on the strength of the checks that did run.
    """

    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    validate_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch)),
    )

    state, reason = _bounded_execution_state(package, monkeypatch)

    assert state == "unknown"
    assert "observable interface is missing" in reason


def test_a_current_record_supports_the_bounded_execution_property(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))
    validate_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=toolchain,
    )
    (package / "task-input").mkdir()
    # A curator adds the observable interface after the import, then runs the
    # bounded execution again. The record hashes the interface, so the second
    # run is what makes the property current.
    (package / "task-input/interface.yaml").write_text(_EMPTY_INTERFACE, encoding="utf-8")
    record = smoke_task(
        package / "hidden-eval-data/manifest.yaml", toolchain, package_root=package
    )
    (package / "analysis" / "bounded-execution.yaml").write_text(
        yaml.safe_dump(record, sort_keys=True), encoding="utf-8"
    )

    state, _ = _bounded_execution_state(package, monkeypatch)

    assert state == "satisfied"


def test_a_stale_record_returns_the_property_to_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    validate_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch)),
    )
    (package / "task-input").mkdir()

    # An observable interface that arrives after the execution changes the
    # required API check, so the record no longer describes the package.
    (package / "task-input/interface.yaml").write_text(
        "schema_version: '1.0'\n"
        "task_id: sample-protocol\n"
        "interface:\n"
        "  constants: []\n"
        "  variables: []\n"
        "  actions: []\n"
        "  operators: []\n",
        encoding="utf-8",
    )

    state, reason = _bounded_execution_state(package, monkeypatch)

    assert state == "unknown"
    assert "does not match" in reason


def test_a_source_without_a_config_cannot_satisfy_the_property(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    payload = _payload(commit)
    source = payload["source_record"]
    assert isinstance(source, dict)
    source["configs"] = []
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(payload), encoding="utf-8")
    package = tmp_path / "package"

    result = validate_source(
        inventory,
        checkout=checkout,
        output=package,
        toolchain=FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch)),
    )

    state, reason = _bounded_execution_state(package, monkeypatch)

    assert result["source_validated"] is False
    assert state == "not_satisfied"
    assert reason == "the pinned source executed no finite configuration"
