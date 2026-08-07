"""The committed paper tables must equal the generator output."""

from __future__ import annotations

from pathlib import Path

from data_analysis.inventory import render_families, render_inventory
from tla_dataset_curator.source_inventory import collect_packages


ROOT = Path(__file__).resolve().parents[1]
SOURCE_INVENTORY = ROOT / "paper" / "tables" / "source-inventory.tex"
TASK_FAMILIES = ROOT / "paper" / "tables" / "task-families.tex"


def test_source_inventory_is_deterministic_builder_output() -> None:
    assert SOURCE_INVENTORY.read_text(encoding="utf-8") == render_inventory()


def test_task_families_is_deterministic_builder_output() -> None:
    expected = render_families(collect_packages())
    assert TASK_FAMILIES.read_text(encoding="utf-8") == expected


def test_the_rendered_table_names_every_task_package() -> None:
    """A reader must map a result record back to its source project."""

    rendered = SOURCE_INVENTORY.read_text(encoding="utf-8")
    for row in collect_packages():
        assert row.task_id.replace("_", "\\_") in rendered
