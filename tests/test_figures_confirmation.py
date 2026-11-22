from __future__ import annotations

from pathlib import Path

import pytest

from data_analysis.cli import _parser
from data_analysis.figures import ConfirmationFigureData, parse_confirmation, render_confirmation


def _record() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "rq3_repeat_experiment_results",
        "confirmation_attempts": 3,
        "tasks": [
            {
                "task": "alpha",
                "confirmation_outcomes": [
                    "invalid submission",
                    "build fails",
                    "execution fails",
                ],
            },
            {
                "task": "beta",
                "confirmation_outcomes": [
                    "extra-behavior check fails",
                    "required-behavior check fails",
                    "both behavior checks fail",
                ],
            },
            {
                "task": "gamma",
                "confirmation_outcomes": ["pass", "build fails", "pass"],
            },
        ],
    }


def test_parse_confirmation_reads_the_outcome_of_every_execution() -> None:
    assert parse_confirmation(_record()) == ConfirmationFigureData(
        tasks=("alpha", "beta", "gamma"),
        outcomes=(
            ("invalid submission", "build fails", "execution fails"),
            (
                "extra-behavior check fails",
                "required-behavior check fails",
                "both behavior checks fail",
            ),
            ("pass", "build fails", "pass"),
        ),
    )


def test_parse_confirmation_rejects_outcomes_that_do_not_cover_the_attempts() -> None:
    record = _record()
    record["tasks"][1]["confirmation_outcomes"] = ["pass"]

    with pytest.raises(ValueError, match="does not cover"):
        parse_confirmation(record)


def test_parse_confirmation_rejects_an_unknown_schema() -> None:
    record = _record()
    record["schema_version"] = "2.0"

    with pytest.raises(ValueError, match="schema version"):
        parse_confirmation(record)


def test_parse_confirmation_rejects_an_unknown_outcome_class() -> None:
    record = _record()
    record["tasks"][0]["confirmation_outcomes"][0] = "unknown gate"

    with pytest.raises(ValueError, match="unexpected confirmation outcome class"):
        parse_confirmation(record)


def test_render_confirmation_writes_a_pdf(tmp_path: Path) -> None:
    output = tmp_path / "confirmation.pdf"

    render_confirmation(parse_confirmation(_record()), output)

    assert output.read_bytes().startswith(b"%PDF")


def test_figure_confirmation_uses_the_focused_result_record_by_default() -> None:
    args = _parser().parse_args(["figure-confirmation", "--output", "result.pdf"])

    assert args.results == Path("paper/records/rq3-repeat-results.json")
