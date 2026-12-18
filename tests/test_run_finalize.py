"""The campaign shape must come from the plans, and disagreement is an error."""

from __future__ import annotations

import json
import subprocess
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


def test_evaluator_identity_binds_the_image_id_and_commit(monkeypatch) -> None:
    from tla_agent_bench.run import finalize

    image_id = "sha256:" + "a" * 64
    commit = "b" * 40
    monkeypatch.setattr(
        finalize.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args[0], 0, f"{image_id} {commit}\n", ""
        ),
    )

    assert finalize.evaluator_image_identity("bench:local") == (
        f"bench:local@{image_id}",
        commit,
    )


@pytest.mark.parametrize(
    ("returncode", "output", "message"),
    [
        (1, "", "cannot resolve"),
        (0, "sha256:bad " + "b" * 40, "cannot resolve"),
        (0, "sha256:" + "a" * 64, "cannot resolve"),
        (0, "sha256:" + "a" * 64 + " bad", "source commit"),
    ],
)
def test_evaluator_identity_rejects_incomplete_provenance(
    monkeypatch, returncode: int, output: str, message: str
) -> None:
    from tla_agent_bench.run import finalize

    monkeypatch.setattr(
        finalize.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args[0], returncode, output, ""
        ),
    )

    with pytest.raises(ValueError, match=message):
        finalize.evaluator_image_identity("bench:local")


def test_final_runs_must_use_a_bound_image(monkeypatch) -> None:
    from tla_agent_bench.run import finalize

    image_id = "sha256:" + "a" * 64
    monkeypatch.setattr(
        finalize,
        "evaluator_image_identity",
        lambda image: (f"{image}@{image_id}", "b" * 40),
    )

    with pytest.raises(ValueError, match="unbound evaluator image"):
        finalize.evaluator_sources_for_runs(
            "bench:local",
            [{"evaluator_image": "bench:local@sha256:" + "c" * 64}],
            {},
        )

    assert finalize.evaluator_sources_for_runs(
        "bench:local",
        [{"evaluator_image": f"bench:local@{image_id}"}],
        {},
    ) == {f"bench:local@{image_id}": "b" * 40}


def test_prompt_rerun_can_reuse_a_previous_evaluator_binding(monkeypatch) -> None:
    from tla_agent_bench.run import finalize

    current_image = "bench:local@sha256:" + "a" * 64
    previous_image = "bench:local@sha256:" + "c" * 64
    monkeypatch.setattr(
        finalize,
        "evaluator_image_identity",
        lambda image: (current_image, "b" * 40),
    )

    sources = finalize.evaluator_sources_for_runs(
        "bench:local",
        [
            {"evaluator_image": current_image},
            {"evaluator_image": previous_image},
        ],
        {
            "compatible_evaluator_images": [
                {
                    "evaluator_image": previous_image,
                    "evaluator_source_commit": "d" * 40,
                }
            ],
        },
    )

    assert sources == {
        current_image: "b" * 40,
        previous_image: "d" * 40,
    }


def test_reused_controls_must_exist_and_hold_a_record(tmp_path: Path) -> None:
    from tla_agent_bench.run.campaign import calibrate_controls

    with pytest.raises(ValueError, match="control record is missing"):
        calibrate_controls([], tmp_path, evaluator_image="unused", reuse=True)

    for name in ("reference-calibration.json", "behavior-control-calibration.json"):
        (tmp_path / name).write_text("{}\n", encoding="utf-8")
    calibrate_controls([], tmp_path, evaluator_image="unused", reuse=True)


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
        (
            "tlaanalysis",
            "macros",
            "--audit",
            str(tmp_path / "records/clean-evaluation-audit.json"),
            "--findings",
            str(tmp_path / "records/clean-task-mix-findings.json"),
            "--insights",
            str(tmp_path / "records/clean-agent-behavior-insights.json"),
            "--runs",
            str(tmp_path / "records/clean-evaluation-runs.json"),
            "--process",
            str(tmp_path / "records/clean-agent-process.json"),
            "--structure",
            str(tmp_path / "records/clean-candidate-structure.json"),
            "--positive-controls",
            str(tmp_path / "records/reference-calibration.json"),
            "--negative-controls",
            str(tmp_path / "records/behavior-control-calibration.json"),
            "--output",
            str(tmp_path / "records/results-macros.tex"),
        ),
    ]
