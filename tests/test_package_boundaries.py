from __future__ import annotations

import ast
from pathlib import Path

from tla_agent_bench.cli import _parser as harness_parser
from tla_dataset_curator.cli import _parser as curator_parser
from tla_dataset_curator.sources.catalog import load_source_catalog


ROOT = Path(__file__).resolve().parents[1]


def _commands(parser) -> set[str]:
    subparsers = next(
        action for action in parser._actions if action.dest == "command"
    )
    return set(subparsers.choices)


def test_harness_does_not_import_curator_package() -> None:
    for path in sorted((ROOT / "src" / "tla_agent_bench").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        imports = [
            node.module
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
        ]
        imports.extend(
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        )
        assert not any(
            name == "tla_dataset_curator"
            or name.startswith("tla_dataset_curator.")
            for name in imports
        ), path


def test_curation_commands_are_not_harness_commands() -> None:
    curation_commands = {
        "validate-provenance",
        "import-task-source",
        "smoke-task",
        "audit-traces",
        "record-mutant-audit",
        "audit-evaluator-api",
    }
    assert curation_commands <= _commands(curator_parser())
    assert curation_commands.isdisjoint(_commands(harness_parser()))


def test_source_catalog_is_declarative_and_valid() -> None:
    catalog = load_source_catalog()
    assert len(catalog.sources) >= 10
    assert {source.source_id for source in catalog.sources} >= {
        "microsoft-ccf",
        "mongodb",
        "tla-examples",
    }
