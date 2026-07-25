"""Stage 1 merges the import and the bounded execution into one command."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tla_dataset_curator.admit import admit_source

from test_intake import _checkout, _payload
from test_tla_probe import FakeToolchain, _make_pinned_jar


def _inventory(tmp_path: Path, commit: str) -> Path:
    inventory = tmp_path / "inventory.yaml"
    inventory.write_text(yaml.safe_dump(_payload(commit)), encoding="utf-8")
    return inventory


def test_admit_imports_and_records_the_bounded_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch))

    result = admit_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=toolchain,
    )

    assert result["admitted"] is True
    record = package / "analysis" / "bounded-execution.yaml"
    assert yaml.safe_load(record.read_text(encoding="utf-8"))["diagnostic_passed"] is True
    assert (package / "task.yaml").is_file()
    assert (package / "upstream" / "spec" / "Protocol.tla").is_file()


def test_admit_records_a_failed_bounded_execution_rather_than_omitting_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkout, commit = _checkout(tmp_path)
    package = tmp_path / "package"
    toolchain = FakeToolchain(_make_pinned_jar(tmp_path, monkeypatch), fail_tlc=True)

    result = admit_source(
        _inventory(tmp_path, commit),
        checkout=checkout,
        output=package,
        toolchain=toolchain,
    )

    # A failed run must stay recorded as not_satisfied. An absent record would
    # derive `unknown` instead, which reads as "not checked yet".
    assert result["admitted"] is False
    record = package / "analysis" / "bounded-execution.yaml"
    assert yaml.safe_load(record.read_text(encoding="utf-8"))["diagnostic_passed"] is False
