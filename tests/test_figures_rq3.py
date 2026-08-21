from __future__ import annotations

import pytest

from data_analysis.figures import RQ3FigureData, _labelled_bar_limit, parse_rq3


def _row(
    *,
    tokens: int,
    passed: bool,
    required: str = "pass",
    extra: str = "pass",
) -> dict[str, object]:
    return {
        "tokens_used": tokens,
        "official_pass": passed,
        "submission_valid": True,
        "evaluator_error": None,
        "checks": {
            "package_build": "pass",
            "execution": "pass",
            "multiple_state": "pass",
            "required_behavior": required,
            "extra_behavior": extra,
        },
    }


def _record() -> dict[str, object]:
    return {
        "runs": [
            _row(tokens=10, passed=True),
            _row(tokens=30, passed=True),
            _row(
                tokens=40,
                passed=False,
                required="behavior_mismatch",
                extra="behavior_mismatch",
            ),
            _row(
                tokens=60,
                passed=False,
                extra="behavior_mismatch",
            ),
            _row(
                tokens=80,
                passed=False,
                required="behavior_mismatch",
            ),
        ]
    }


def test_parse_rq3_reads_token_use_and_behavior_failures() -> None:
    assert parse_rq3(_record()) == RQ3FigureData(
        passed_median_tokens=20,
        failed_median_tokens=60,
        both_mismatch=1,
        extra_only=1,
        missing_only=1,
    )


def test_parse_rq3_excludes_an_evaluator_error() -> None:
    record = _record()
    record["runs"].append(
        {
            **_row(tokens=10_000, passed=False),
            "eligible_for_official_score": False,
            "evaluator_error": "evaluator infrastructure error",
        }
    )

    assert parse_rq3(record).failed_median_tokens == 60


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
