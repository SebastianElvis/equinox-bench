"""The campaign shape must come from the plans, and disagreement is an error."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.run.finalize import CampaignShape, campaign_shape


def _root(path: Path, *, tasks: list[str], seeds: list[int]) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "plan.json").write_text(
        json.dumps(
            {
                "task_ids": tasks,
                "seeds": seeds,
                "runs": [
                    {"task_id": task, "run_seed": seed}
                    for task in tasks
                    for seed in seeds
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_the_shape_sums_the_runs_and_reads_one_task_set(tmp_path: Path) -> None:
    roots = [
        _root(tmp_path / "opus", tasks=["b", "a"], seeds=[1, 2]),
        _root(tmp_path / "sonnet", tasks=["a", "b"], seeds=[2, 1]),
    ]
    assert campaign_shape(roots) == CampaignShape(
        task_ids=["a", "b"], expected_runs=8, expected_attempts=2
    )


def test_two_seed_sets_are_an_error(tmp_path: Path) -> None:
    roots = [
        _root(tmp_path / "opus", tasks=["a"], seeds=[1]),
        _root(tmp_path / "sonnet", tasks=["a"], seeds=[1, 2]),
    ]
    with pytest.raises(ValueError, match="one common seed set"):
        campaign_shape(roots)


def test_two_task_sets_are_an_error(tmp_path: Path) -> None:
    roots = [
        _root(tmp_path / "opus", tasks=["a"], seeds=[1]),
        _root(tmp_path / "sonnet", tasks=["a", "b"], seeds=[1]),
    ]
    with pytest.raises(ValueError, match="one common task set"):
        campaign_shape(roots)


def test_reused_controls_must_exist_and_hold_a_record(tmp_path: Path) -> None:
    from tla_agent_bench.run.campaign import calibrate_controls

    with pytest.raises(ValueError, match="control record is missing"):
        calibrate_controls([], tmp_path, reuse=True)

    for name in ("reference-calibration.json", "behavior-control-calibration.json"):
        (tmp_path / name).write_text("{}\n", encoding="utf-8")
    calibrate_controls([], tmp_path, reuse=True)


def test_an_empty_campaign_is_an_error(tmp_path: Path) -> None:
    from tla_agent_bench.run.campaign import run_campaign

    with pytest.raises(ValueError, match="no result root"):
        run_campaign(
            [],
            records=tmp_path,
            quarantine=tmp_path,
            task_root=tmp_path,
            evaluator_image="image",
        )


def test_analysis_generates_candidate_structure_before_macros(
    tmp_path: Path, monkeypatch
) -> None:
    from tla_agent_bench.run import campaign

    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(
        campaign,
        "_command",
        lambda *arguments: calls.append(arguments) or 0,
    )

    campaign.generate_analysis_records(tmp_path / "records", tmp_path / "tasks")

    assert calls == [
        (
            "tlaanalysis",
            "candidate-structure",
            str(tmp_path / "records/clean-agent-submissions.json"),
            str(tmp_path / "records/clean-evaluation-runs.json"),
            "--task-root",
            str(tmp_path / "tasks"),
            "--output",
            str(tmp_path / "records/clean-candidate-structure.json"),
        ),
        ("tlaanalysis", "macros"),
    ]
