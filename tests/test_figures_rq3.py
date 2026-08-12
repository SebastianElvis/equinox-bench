from __future__ import annotations

import json
from pathlib import Path

import pytest

from data_analysis.figures import RQ3FigureData, _labelled_bar_limit, parse_rq3


def _record() -> dict[str, object]:
    return json.loads(
        Path("paper/records/clean-evaluation-runs.json").read_text(encoding="utf-8")
    )


def test_parse_rq3_reads_token_use_and_behavior_failures() -> None:
    assert parse_rq3(_record()) == RQ3FigureData(
        passed_median_tokens=73_746,
        failed_median_tokens=155_124,
        both_mismatch=92,
        extra_only=11,
        missing_only=6,
    )


def test_parse_rq3_requires_both_outcomes() -> None:
    record = _record()
    record["runs"] = [
        row for row in record["runs"] if row.get("official_pass") is not True
    ]

    with pytest.raises(ValueError, match="both successful and failed"):
        parse_rq3(record)


def test_labelled_bar_limit_expands_for_pass_at_three_data() -> None:
    assert _labelled_bar_limit((84.0, 241.0), 3.0) > 260.0
    assert _labelled_bar_limit((280.0, 47.0, 16.0), 1.5) > 300.0
    assert _labelled_bar_limit((0.0,), 1.5) >= 3.0
