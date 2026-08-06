"""The one rule that resolves a declared observable interface.

A task states its interface in a committed `task-input/interface.yaml` or in the
`observable` block of its manifest. The public task reader and the private
evaluator must read the same names, so both read them from here.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tla_agent_bench.interface import declared_interface, signature

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "dataset/tasks/simple-resource-allocator"
INLINE = ROOT / "dataset/tasks/aiorwlock-current-production"


def test_committed_artifact_shape_reports_the_declared_names() -> None:
    interface = declared_interface(COMMITTED)

    assert interface is not None
    committed = yaml.safe_load((COMMITTED / "task-input/interface.yaml").read_text())
    assert interface.model_dump() == committed["interface"]
    assert "A1(c, S)" in interface.actions
    assert interface.constants == ["Clients", "Resources"]


def test_manifest_block_shape_reports_the_declared_names() -> None:
    """The manifest block carries a type and a description. Neither reaches
    the resolved value, because the other shape declares neither."""

    interface = declared_interface(INLINE)

    assert interface is not None
    manifest = yaml.safe_load((INLINE / "hidden-eval-data/manifest.yaml").read_text())["observable"]
    assert interface.variables == [item["name"] for item in manifest["variables"]]
    assert interface.operators == manifest["required_operators"]
    assert interface.actions == [
        signature(item["name"], item["parameters"]) for item in manifest["actions"]
    ]
    # The manifest block declares no constant, so the resolver invents none.
    assert interface.constants == []


def test_a_package_with_neither_shape_resolves_to_nothing(tmp_path: Path) -> None:
    """Neither shape is present, so the resolver reports no interface."""

    package = tmp_path / "task-package"
    package.mkdir()
    manifest = yaml.safe_load((COMMITTED / "hidden-eval-data/manifest.yaml").read_text())
    manifest.pop("observable", None)
    path = package / "hidden-eval-data/manifest.yaml"
    path.parent.mkdir()
    path.write_text(yaml.safe_dump(manifest), encoding="utf-8")

    assert declared_interface(package) is None


def test_a_missing_package_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        declared_interface(tmp_path / "absent")
