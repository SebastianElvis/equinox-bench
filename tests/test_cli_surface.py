"""The `tlabench` command set must stay small and follow the paper.

The command line grew to 26 commands, and 12 of them carried no help text. A
reader could not tell `evaluate` from `run-evaluation`, or `finalize-campaign`
from `finalize-evaluation`. These tests hold the smaller surface in place:
every command follows a step that the paper names, every command explains
itself, and every former name still reports where its work went.
"""

from __future__ import annotations

import pytest

from tla_agent_bench import cli
from tla_agent_bench.evaluator import PAPER_LABELS, Check


#: The commands that `tlabench` offers, in the order the paper runs them.
EXPECTED_COMMANDS = (
    "validate",
    "score",
    "run",
    "resume",
    "summarize",
    "export",
    "release",
)


def _subparsers() -> dict[str, object]:
    action = next(
        item
        for item in cli._parser()._actions
        if hasattr(item, "choices") and item.dest == "command"
    )
    return dict(action.choices)


def test_the_command_set_matches_the_paper_flow() -> None:
    assert tuple(_subparsers()) == EXPECTED_COMMANDS


def test_every_command_explains_itself() -> None:
    parser = cli._parser()
    action = next(item for item in parser._actions if item.dest == "command")
    described = {
        item.dest for item in action._choices_actions if (item.help or "").strip()
    }

    assert described == set(EXPECTED_COMMANDS)


def test_every_check_carries_its_paper_name() -> None:
    assert [check.label for check in Check] == ["G1", "G2", "G3", "G4", "G5"]
    assert set(PAPER_LABELS) == set(Check)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("run-evaluation", "run"),
        ("reconcile-evaluation", "resume"),
        ("finalize-campaign", "release"),
        ("validate-task", "validate"),
        ("summarize-agent-runs", "summarize"),
    ],
)
def test_a_renamed_command_still_runs_under_its_new_name(old: str, new: str) -> None:
    assert cli.rewrite_command([old, "results"])[0] == new


def test_lint_contract_becomes_one_validate_option() -> None:
    assert cli.rewrite_command(["lint-contract", "task"]) == [
        "validate",
        "--contract-only",
        "task",
    ]


@pytest.mark.parametrize(
    "command", ["run-task-batch", "evaluate", "diagnose-task-candidate"]
)
def test_a_moved_command_names_the_command_that_replaced_it(command: str) -> None:
    with pytest.raises(SystemExit, match="tlacurator"):
        cli.rewrite_command([command])


@pytest.mark.parametrize("command", ["audit-evaluation", "export-agent-process"])
def test_an_absorbed_command_names_the_step_that_runs_it(command: str) -> None:
    with pytest.raises(SystemExit, match="release"):
        cli.rewrite_command([command])


def test_validate_accepts_a_task_alone_and_a_task_with_a_submission() -> None:
    parser = cli._parser()

    assert parser.parse_args(["validate", "task"]).submission is None
    assert parser.parse_args(["validate", "task", "sub"]).submission.name == "sub"


def test_summarize_reports_one_measure_at_a_time() -> None:
    parser = cli._parser()

    assert parser.parse_args(["summarize", "results"]).kind == "rates"
    assert (
        parser.parse_args(["summarize", "results", "--kind", "agents"]).kind
        == "agents"
    )


def test_release_runs_up_to_the_step_that_through_names() -> None:
    parser = cli._parser()

    assert parser.parse_args(["release", "results"]).through == "all"
    assert (
        parser.parse_args(["release", "results", "--through", "records"]).through
        == "records"
    )
