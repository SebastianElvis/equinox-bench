from __future__ import annotations

import ast
from pathlib import Path

from tla_agent_bench.cli import _parser as benchmark_parser
from tla_dataset_curator.cli import _parser as curator_parser
from tla_dataset_curator.derive_behavior_contract import _operator_pair


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = ROOT / "src" / "tla_agent_bench"


def _imports_under(path: Path, package: str) -> list[str]:
    """Return the modules that one file imports from below `package`.

    Every evaluation module sits under `tla_agent_bench`, so a leading dot run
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


def test_behavior_calibration_commands_accept_a_worker_count() -> None:
    for command in ("calibrate-references", "calibrate-controls"):
        args = curator_parser().parse_args(
            [command, "dataset/tasks/example", "--workers", "6"]
        )

        assert args.workers == 6


def test_evaluation_package_does_not_import_curator_package() -> None:
    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
        assert not _imports_under(path, "tla_dataset_curator"), path


def test_evaluation_package_uses_only_the_evaluator_facade() -> None:
    """Keep the private evaluator behind one narrow import interface.

    Modules inside `evaluator/` import their siblings. Every other evaluation system
    module gets `tla_agent_bench.evaluator` and nothing deeper.

    `tla/probe.py` also runs on the agent side of the trust boundary. It
    gives the agent under test SANY and TLC feedback during generation, so
    it must not reach the evaluator at all.
    """

    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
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
        "Check",
        "CheckResult",
        "TaskResult",
    }
    tree = ast.parse((PACKAGE_ROOT / "models.py").read_text(encoding="utf-8"))
    defined = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef))
    }
    assert not (defined & private_names)


def test_run_modes_share_one_workflow() -> None:
    """Both run modes must build their record on the shared base.

    The two modes were near-duplicates. Each one repeated the run-id, the
    workspace, the save step, and 20 record fields. If a mode stops using
    the common workflow, that duplication returns.
    """

    for module in ("scored.py", "diagnostic.py"):
        source = (PACKAGE_ROOT / "run" / module).read_text(encoding="utf-8")
        assert "RunRecordBase" in source, module
        assert "open_run(" in source, module
        assert "save_workspace(" in source, module
        assert "budget_prose(" in source, module


def test_curation_commands_are_not_evaluation_commands() -> None:
    curation_commands = {
        "validate-source",
        "sync",
    }
    assert curation_commands <= _commands(curator_parser())
    assert curation_commands.isdisjoint(_commands(benchmark_parser()))


def test_behavior_contract_command_has_no_operator_file_stage() -> None:
    commands = _commands(curator_parser())

    assert "derive-behavior-contract" in commands
    assert "derive-behavior-operators" not in commands
    args = curator_parser().parse_args(["derive-behavior-contract", "task"])
    assert not hasattr(args, "operators")


def test_behavior_contract_reads_operator_pair_from_configuration() -> None:
    module = """---- MODULE M ----
Init == TRUE
Next == TRUE
Spec == Init /\\ [][Next]_vars
====
"""

    assert _operator_pair(module, "SPECIFICATION Spec\n") == ("Init", "Next")
    assert _operator_pair(module, "INIT Start\nNEXT Step\n") == ("Start", "Step")
