from __future__ import annotations

import pytest

from data_analysis.pass3_checkpoint import render_macros, summarize


MODELS = ("gpt-5.6-sol", "gpt-5.6-terra")


def _runs() -> dict[str, object]:
    rows = []
    for model in MODELS:
        for task in ("task-a", "task-b"):
            for seed in (1, 2, 3):
                passed = task == "task-a" and seed == 3
                rows.append(
                    {
                        "model": model,
                        "task": task,
                        "seed": seed,
                        "category": "consensus_smr",
                        "domain": "distributed",
                        "submission_valid": True,
                        "evaluator_error": None,
                        "budget_compliant": True,
                        "official_pass": passed,
                        "tokens_used": 100,
                        "checks": {
                            "package_build": "pass",
                            "execution": "pass",
                            "multiple_state": "pass",
                            "required_behavior": "pass" if passed else "fail",
                            "extra_behavior": "pass" if passed else "fail",
                        },
                    }
                )
    return {"runs": rows}


def test_checkpoint_reports_codex_pass_at_three() -> None:
    record = summarize(_runs(), ["task-a", "task-b"])

    assert record["run_count"] == 12
    assert record["group_count"] == 4
    assert record["solved_groups"] == 2
    assert record["pass_at_3"] == pytest.approx(0.5)
    assert record["pass_multiplicity"] == {"0": 2, "1": 2, "2": 0, "3": 0}
    assert set(record["by_model"]) == set(MODELS)
    assert record["status"] == "complete"
    assert "attempt_success_rate" not in record
    assert all(
        "attempt_success_rate" not in model for model in record["by_model"].values()
    )
    macros = render_macros(record)
    assert "PassThreeCodexRate" in macros
    assert "AttemptRate" not in macros


def test_checkpoint_requires_three_fixed_seeds() -> None:
    payload = _runs()
    payload["runs"].pop()

    with pytest.raises(ValueError, match="seeds 1, 2, and 3"):
        summarize(payload, ["task-a", "task-b"])
