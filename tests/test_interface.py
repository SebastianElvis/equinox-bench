"""The one rule that reads a declared observable interface."""

from __future__ import annotations

from pathlib import Path

import yaml

from tla_agent_bench.interface import declared_interface

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "dataset/tasks/simple-resource-allocator"


def test_committed_artifact_shape_reports_the_declared_names() -> None:
    interface = declared_interface(COMMITTED)

    assert interface is not None
    committed = yaml.safe_load((COMMITTED / "task-input/interface.yaml").read_text())
    assert interface.model_dump() == committed
    assert "A1(c, S)" in interface.actions
    assert interface.constants == ["Clients", "Resources"]


def test_a_package_without_an_interface_resolves_to_nothing(tmp_path: Path) -> None:
    package = tmp_path / "task-package"
    package.mkdir()

    assert declared_interface(package) is None


def test_a_missing_package_has_no_interface(tmp_path: Path) -> None:
    assert declared_interface(tmp_path / "absent") is None
