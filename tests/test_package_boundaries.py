from __future__ import annotations

import ast
from pathlib import Path

from tla_agent_bench.cli import _parser as harness_parser
from tla_dataset_curator.cli import _parser as curator_parser
from tla_dataset_curator.sources.catalog import load_source_catalog


ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "src" / "tla_agent_bench"


def _imports_under(path: Path, package: str) -> list[str]:
    """Return the modules that one file imports from below `package`.

    Every harness module sits under `tla_agent_bench`, so a leading dot run
    and the package prefix name the same subpackage. Stripping both makes
    `from .evaluator.scoring` and `from tla_agent_bench.evaluator.scoring`
    match the same rule.
    """

    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names = [
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    ]
    names += [
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    ]
    prefix = f"{package}."
    return [
        name
        for name in (
            item.lstrip(".").removeprefix("tla_agent_bench.") for item in names
        )
        if name == package or name.startswith(prefix)
    ]


def _commands(parser) -> set[str]:
    subparsers = next(
        action for action in parser._actions if action.dest == "command"
    )
    return set(subparsers.choices)


def test_harness_does_not_import_curator_package() -> None:
    for path in sorted(HARNESS.rglob("*.py")):
        assert not _imports_under(path, "tla_dataset_curator"), path


def test_harness_uses_only_the_evaluator_facade() -> None:
    """Keep the private evaluator behind one narrow import surface.

    Modules inside `evaluator/` import their siblings. Every other harness
    module gets `tla_agent_bench.evaluator` and nothing deeper.

    `tla/probe.py` also runs on the agent side of the trust boundary. It
    gives the agent under test SANY and TLC feedback during generation, so
    it must not reach the evaluator at all.
    """

    for path in sorted(HARNESS.rglob("*.py")):
        if path.parent.name == "evaluator":
            continue
        allowed = () if path.parent.name == "tla" else ("evaluator",)
        reached = set(_imports_under(path, "evaluator")) - set(allowed)
        assert not reached, f"{path} reaches past the facade: {sorted(reached)}"


def test_public_task_schema_excludes_private_evaluator_schema() -> None:
    """Keep the private evaluator schema out of the public task schema.

    `models.py` describes the task package that a curator publishes. The
    schema for `dataset/tasks/<task_id>/evaluator/` belongs beside the code
    that reads it, so that a reader of the public schema cannot mistake a
    private check record for public task data.
    """

    private_names = {
        "CheckSpec",
        "ExpectedOutcome",
        "FairnessLassoCase",
        "FairnessLassoCorpus",
        "Gate",
        "GateResult",
        "PrivateTaskSpec",
        "TaskResult",
    }
    tree = ast.parse((HARNESS / "models.py").read_text(encoding="utf-8"))
    defined = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef))
    }
    assert not (defined & private_names)


def test_run_modes_share_one_spine() -> None:
    """Both run modes must build their record on the shared base.

    The two modes were near-duplicates. Each one repeated the run-id, the
    workspace, the freeze step, and 20 record fields. If a mode stops using
    the spine, that duplication returns.
    """

    for module in ("scored.py", "diagnostic.py"):
        source = (HARNESS / "run" / module).read_text(encoding="utf-8")
        assert "RunRecordBase" in source, module
        assert "open_run(" in source, module
        assert "freeze_workspace(" in source, module
        assert "budget_prose(" in source, module


def test_curation_commands_are_not_harness_commands() -> None:
    curation_commands = {
        "admit-source",
        "sync",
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
