from __future__ import annotations

import argparse
import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tla_agent_bench.executor import AgentKind
from tla_agent_bench.run import reconcile
from tla_agent_bench.run.stages import Stage
from tla_agent_bench.scored_profile import scored_profile_sha256


def test_reconciliation_keeps_agent_limit_outcomes() -> None:
    for reason in ("token_limit", "tool_call_limit", "wall_time", "wall_time_limit"):
        assert reconcile.generation_is_eligible({"termination_reason": reason})
    assert reconcile.generation_is_eligible(
        {
            "termination_reason": "completed",
            "exit_code": 0,
            "agent_completed": True,
            "usage_verified": True,
        }
    )
    assert not reconcile.generation_is_eligible(
        {
            "termination_reason": "agent_error",
            "exit_code": 1,
            "agent_completed": False,
            "usage_verified": False,
        }
    )


def test_a_configuration_reads_its_four_fields() -> None:
    parsed = reconcile.Configuration.parse("results/opus=claude,claude-opus-5,high")
    assert parsed == reconcile.Configuration(
        Path("results/opus"), "claude", "claude-opus-5", "high"
    )
    with pytest.raises(argparse.ArgumentTypeError):
        reconcile.Configuration.parse("results/opus=claude,claude-opus-5")


def test_a_retry_reuses_the_exact_identity_and_pinned_image(monkeypatch) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(
        reconcile, "run_evaluation", lambda **kwargs: calls.append(kwargs)
    )
    configuration = reconcile.Configuration(
        Path("results/model-a"), "codex", "model-a", "high"
    )
    planned = {"run_seed": 3, "task_id": "task-a", "run_id": "task-a-seed3"}

    reconcile._settle(
        configuration,
        planned,
        stage=Stage.SCORE,
        evaluator_image="tla-agent-bench:local@sha256:abc",
        workers=8,
        behavior_timeout_seconds=600,
        rescore=True,
    )

    (call,) = calls
    assert call["seeds"] == [3]
    assert call["task_ids"] == ["task-a"]
    assert call["evaluator_image"] == "tla-agent-bench:local@sha256:abc"
    assert call["start"] is Stage.SCORE and call["through"] is Stage.SCORE
    assert call["rescore"] is True
    assert call["behavior_timeout_seconds"] == 600
    assert call["agent"] is AgentKind.CODEX
    assert call["write_plan"] is False


def test_a_failed_retry_reports_and_does_not_stop_the_loop(monkeypatch, capsys) -> None:
    def explode(**kwargs: Any) -> None:
        raise RuntimeError("provider outage")

    monkeypatch.setattr(reconcile, "run_evaluation", explode)
    reconcile._settle(
        reconcile.Configuration(Path("results/a"), "codex", "model-a", "high"),
        {"run_seed": 1, "task_id": "task-a", "run_id": "task-a-seed1"},
        stage=Stage.GENERATE,
        evaluator_image="image",
        workers=1,
    )
    assert "provider outage" in capsys.readouterr().out


def test_generation_reconciliation_stops_at_the_retry_limit(monkeypatch) -> None:
    configuration = reconcile.Configuration(
        Path("results/model-a"), "codex", "model-a", "high"
    )
    planned = {
        "run_seed": 1,
        "task_id": "task-a",
        "run_id": "task-a-seed1",
        "agent": "codex",
        "model": "model-a",
        "reasoning_effort": "high",
    }
    attempts: list[str] = []
    quarantines: list[str] = []
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])
    monkeypatch.setattr(
        reconcile,
        "quarantine_run",
        lambda configuration, run_id, quarantine: quarantines.append(run_id),
    )
    monkeypatch.setattr(
        reconcile,
        "_settle",
        lambda *args, **kwargs: attempts.append(str(args[1]["run_id"])),
    )
    monkeypatch.setattr(reconcile, "_sleep", lambda delay: delay)

    with pytest.raises(RuntimeError, match="generation retry limit of 2"):
        reconcile.reconcile_generation(
            [configuration],
            seeds=[1],
            quarantine=Path("quarantine"),
            evaluator_image="image",
            retry_limit=2,
        )

    assert attempts == ["task-a-seed1", "task-a-seed1"]
    assert quarantines == ["task-a-seed1"] * 3


def test_generation_reconciliation_stops_after_a_success(
    tmp_path: Path, monkeypatch
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    planned = {
        "run_seed": 1,
        "task_id": "task-a",
        "run_id": "task-a-seed1",
        "agent": "codex",
        "model": "model-a",
        "reasoning_effort": "high",
    }
    attempts: list[str] = []
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])
    monkeypatch.setattr(reconcile, "_sleep", lambda delay: delay)

    def succeed(*args: Any, **kwargs: Any) -> None:
        attempts.append(str(args[1]["run_id"]))
        run_root = configuration.root / "task-a-seed1"
        run_root.mkdir(parents=True)
        (run_root / "run.json").write_text(
            json.dumps(
                {
                    "task_id": "task-a",
                    "run_id": "task-a-seed1",
                    "run_seed": 1,
                    "agent": "codex",
                    "model": "model-a",
                    "reasoning_effort": "high",
                    "termination_reason": "completed",
                    "exit_code": 0,
                    "agent_completed": True,
                    "usage_verified": True,
                }
            ),
            encoding="utf-8",
        )

    monkeypatch.setattr(reconcile, "_settle", succeed)

    reconcile.reconcile_generation(
        [configuration],
        seeds=[1],
        quarantine=tmp_path / "quarantine",
        evaluator_image="image",
        retry_limit=2,
    )

    assert attempts == ["task-a-seed1"]


def test_generation_reconciliation_runs_retries_concurrently_when_jobs_allow(
    tmp_path: Path, monkeypatch
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    planned_runs_list = [
        {
            "run_seed": 1,
            "task_id": f"task-{index}",
            "run_id": f"task-{index}-seed1",
            "agent": "codex",
            "model": "model-a",
            "reasoning_effort": "high",
        }
        for index in range(6)
    ]
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: planned_runs_list)
    monkeypatch.setattr(reconcile, "_sleep", lambda delay: delay)

    lock = threading.Lock()
    state = {"held": 0, "peak": 0}

    def succeed(configuration: Any, planned: dict[str, Any], **kwargs: Any) -> None:
        with lock:
            state["held"] += 1
            state["peak"] = max(state["peak"], state["held"])
        time.sleep(0.02)
        with lock:
            state["held"] -= 1
        run_root = configuration.root / str(planned["run_id"])
        run_root.mkdir(parents=True)
        (run_root / "run.json").write_text(
            json.dumps(
                {
                    "task_id": planned["task_id"],
                    "run_id": planned["run_id"],
                    "run_seed": 1,
                    "agent": "codex",
                    "model": "model-a",
                    "reasoning_effort": "high",
                    "termination_reason": "completed",
                    "exit_code": 0,
                    "agent_completed": True,
                    "usage_verified": True,
                }
            ),
            encoding="utf-8",
        )

    monkeypatch.setattr(reconcile, "_settle", succeed)

    reconcile.reconcile_generation(
        [configuration],
        seeds=[1],
        quarantine=tmp_path / "quarantine",
        evaluator_image="image",
        retry_limit=2,
        jobs=3,
    )

    assert state["peak"] >= 2
    assert state["peak"] <= 3


def test_generation_retry_limit_must_be_positive() -> None:
    assert reconcile._positive_int("3") == 3
    with pytest.raises(argparse.ArgumentTypeError, match="must be positive"):
        reconcile._positive_int("0")


def test_retry_limit_arguments_have_finite_defaults() -> None:
    parser = argparse.ArgumentParser()
    reconcile.add_arguments(parser)

    arguments = parser.parse_args(["results/a=codex,model-a,high"])

    assert arguments.start == "generate"
    assert arguments.generation_retry_limit == 3
    assert arguments.scoring_retry_limit == 3
    score_arguments = parser.parse_args(
        ["results/a=codex,model-a,high", "--from", "score"]
    )
    assert score_arguments.start == "score"
    with pytest.raises(SystemExit):
        parser.parse_args(
            [
                "results/a=codex,model-a,high",
                "--scoring-retry-limit",
                "0",
            ]
        )


def test_score_reconciliation_stops_at_the_retry_limit(monkeypatch) -> None:
    configuration = reconcile.Configuration(
        Path("results/model-a"), "codex", "model-a", "high"
    )
    planned = {"run_seed": 1, "task_id": "task-a", "run_id": "task-a-seed1"}
    attempts: list[str] = []
    monkeypatch.setattr(reconcile, "resolve_evaluator_image", lambda image: image)
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])
    monkeypatch.setattr(
        reconcile,
        "_read_json",
        lambda path: {"score": None, "evaluator_error": "container failed"},
    )
    monkeypatch.setattr(
        reconcile,
        "_settle",
        lambda *args, **kwargs: attempts.append(str(args[1]["run_id"])),
    )
    monkeypatch.setattr(reconcile, "_sleep", lambda delay: delay)

    with pytest.raises(RuntimeError, match="scoring retry limit of 2") as error:
        reconcile.reconcile_scores(
            [configuration],
            seeds=[1],
            evaluator_image="image",
            workers=1,
            retry_limit=2,
        )

    assert attempts == ["task-a-seed1", "task-a-seed1"]
    assert "inspect the evaluator records" in str(error.value)
    assert "results/model-a/task-a-seed1" in str(error.value)


def test_score_reconciliation_stops_after_a_success(
    tmp_path: Path, monkeypatch
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    planned = {"run_seed": 1, "task_id": "task-a", "run_id": "task-a-seed1"}
    attempts: list[str] = []
    run_root = configuration.root / "task-a-seed1"
    run_root.mkdir(parents=True)
    record = run_root / "run.json"
    record.write_text('{"score": null, "evaluator_error": null}\n', encoding="utf-8")
    monkeypatch.setattr(reconcile, "resolve_evaluator_image", lambda image: image)
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])
    monkeypatch.setattr(reconcile, "_sleep", lambda delay: delay)

    def succeed(*args: Any, **kwargs: Any) -> None:
        attempts.append(str(args[1]["run_id"]))
        record.write_text(
            '{"score": {"verdict": "pass"}, "evaluator_image": "image"}\n',
            encoding="utf-8",
        )

    monkeypatch.setattr(reconcile, "_settle", succeed)

    reconcile.reconcile_scores(
        [configuration],
        seeds=[1],
        evaluator_image="image",
        workers=1,
        retry_limit=2,
    )

    assert attempts == ["task-a-seed1"]


def test_score_reconciliation_replaces_a_score_from_another_image(
    tmp_path: Path, monkeypatch
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    planned = {"run_seed": 1, "task_id": "task-a", "run_id": "task-a-seed1"}
    pinned = "bench:local@sha256:" + "a" * 64
    run_root = configuration.root / "task-a-seed1"
    run_root.mkdir(parents=True)
    record = run_root / "run.json"
    record.write_text(
        json.dumps(
            {
                "score": {"passed": True},
                "evaluator_error": None,
                "evaluator_image": "bench:local@sha256:" + "b" * 64,
            }
        ),
        encoding="utf-8",
    )
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])
    monkeypatch.setattr(
        reconcile, "resolve_evaluator_image", lambda image: pinned
    )
    monkeypatch.setattr(reconcile, "_sleep", lambda delay: delay)

    def rescore(*args: Any, **kwargs: Any) -> None:
        calls.append(kwargs)
        payload = json.loads(record.read_text(encoding="utf-8"))
        payload["evaluator_image"] = pinned
        record.write_text(json.dumps(payload), encoding="utf-8")

    monkeypatch.setattr(reconcile, "_settle", rescore)

    reconcile.reconcile_scores(
        [configuration],
        seeds=[1],
        evaluator_image="bench:local",
        workers=1,
        retry_limit=2,
    )

    assert len(calls) == 1
    assert calls[0]["rescore"] is True
    assert calls[0]["evaluator_image"] == pinned


def _write_strict_plan(
    root: Path,
    rootfs: str,
    runtime: str = "e" * 64,
    *,
    behavior_suitability_required: bool = True,
    profile: str | None = None,
) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "plan.json").write_text(
        json.dumps(
            {
                "schema_version": "4.0",
                "kind": "scored_evaluation_plan",
                "dataset_metadata_path": "dataset/metadata.yaml",
                "dataset_metadata_sha256": "a" * 64,
                "agent": "codex",
                "model": "model-a",
                "reasoning_effort": "high",
                "seeds": [1],
                "behavior_suitability_required": (
                    behavior_suitability_required
                ),
                "evaluator_profile_sha256": (
                    profile or scored_profile_sha256()
                ),
                "evaluator_rootfs_sha256": rootfs,
                "evaluator_runtime_sha256": runtime,
                "task_ids": [],
                "runs": [],
            }
        ),
        encoding="utf-8",
    )


def test_strict_reconciliation_attests_image_and_profile(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    rootfs = "b" * 64
    code = "c" * 64
    _write_strict_plan(configuration.root, rootfs)
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [])
    monkeypatch.setattr(
        reconcile,
        "resolve_control_image",
        lambda image: (
            "image@sha256:" + "d" * 64,
            code,
            rootfs,
            "e" * 64,
        ),
    )
    monkeypatch.setattr(
        reconcile, "evaluator_code_sha256", lambda repository: code
    )

    reconcile.reconcile_scores(
        [configuration],
        seeds=[1],
        evaluator_image="image",
        workers=8,
        behavior_timeout_seconds=600,
        preserve_existing_plans=True,
    )


def test_strict_reconciliation_rejects_a_nonprofile_worker_count(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    _write_strict_plan(configuration.root, "b" * 64)

    with pytest.raises(ValueError, match="scored resource profile"):
        reconcile.reconcile_scores(
            [configuration],
            seeds=[1],
            evaluator_image="image",
            workers=1,
            behavior_timeout_seconds=600,
            preserve_existing_plans=True,
        )


def test_bound_legacy_reconciliation_enforces_the_profile(
    tmp_path: Path,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    _write_strict_plan(
        configuration.root,
        "b" * 64,
        behavior_suitability_required=False,
        profile="a" * 64,
    )

    with pytest.raises(ValueError, match="profile differs"):
        reconcile.reconcile_scores(
            [configuration],
            seeds=[1],
            evaluator_image="image",
            workers=8,
            behavior_timeout_seconds=600,
            preserve_existing_plans=True,
        )


def test_reconciliation_restores_the_complete_plan(tmp_path: Path) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    configuration.root.mkdir(parents=True)
    (configuration.root / "plan.json").write_text(
        '{"runs": [{"run_id": "one-retry"}]}\n', encoding="utf-8"
    )

    runs = reconcile.planned_runs(configuration, [1])

    assert len(runs) == 115  # 115 scored tasks x 1 run label
    restored = json.loads((configuration.root / "plan.json").read_text())
    assert len(restored["runs"]) == 115
    assert restored["reasoning_effort"] == "high"
    assert {run["reasoning_effort"] for run in restored["runs"]} == {"high"}


def test_reconciliation_preserves_and_validates_a_frozen_plan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    configuration.root.mkdir(parents=True)
    plan = reconcile.plan_scored_evaluation(
        agent=AgentKind.CODEX,
        model="model-a",
        effort="high",
        seeds=[1],
        task_ids=["abstract-thread-barrier"],
    )
    plan_path = configuration.root / "plan.json"
    plan_path.write_text(
        plan.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    original = plan_path.read_bytes()
    monkeypatch.setattr(
        reconcile,
        "plan_scored_evaluation",
        lambda **kwargs: plan,
    )

    runs = reconcile.planned_runs(configuration, [1], True)

    assert [run["run_id"] for run in runs] == [
        "abstract-thread-barrier-codex-seed1"
    ]
    assert plan_path.read_bytes() == original


def test_reconciliation_rejects_an_extra_terminal_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    expected = {
        "task_id": "task-a",
        "run_id": "task-a-seed1",
        "run_seed": 1,
        "agent": "codex",
        "model": "model-a",
        "reasoning_effort": "high",
        "termination_reason": "completed",
        "exit_code": 0,
        "agent_completed": True,
        "usage_verified": True,
    }
    for run_id, payload in (
        ("task-a-seed1", expected),
        ("extra-seed1", {"run_id": "extra-seed1"}),
    ):
        directory = configuration.root / run_id
        directory.mkdir(parents=True)
        (directory / "run.json").write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
    planned = {
        name: expected[name]
        for name in (
            "task_id",
            "run_id",
            "run_seed",
            "agent",
            "model",
            "reasoning_effort",
        )
    }
    monkeypatch.setattr(
        reconcile,
        "planned_runs",
        lambda *args: [planned],
    )

    with pytest.raises(RuntimeError, match="runs outside the plan"):
        reconcile.reconcile_generation(
            [configuration],
            seeds=[1],
            quarantine=tmp_path / "quarantine",
            evaluator_image="image",
        )


def test_matrix_accepts_a_settled_evaluator_exclusion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    planned = {
        "task_id": "task-a",
        "run_id": "task-a-seed1",
        "run_seed": 1,
        "agent": "codex",
        "model": "model-a",
        "reasoning_effort": "high",
    }
    run_root = configuration.root / planned["run_id"]
    run_root.mkdir(parents=True)
    (run_root / "run.json").write_text(
        json.dumps(
            {
                **planned,
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "score": {"checks": []},
                "evaluator_error": "required_behavior: TLC timed out",
                "eligible_for_official_score": False,
                "official_pass": False,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])

    assert reconcile.audit_matrix([configuration], seeds=[1]) == 1


def test_matrix_rejects_a_provider_generation_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    planned = {
        "task_id": "task-a",
        "run_id": "task-a-seed1",
        "run_seed": 1,
        "agent": "codex",
        "model": "model-a",
        "reasoning_effort": "high",
    }
    run_root = configuration.root / planned["run_id"]
    run_root.mkdir(parents=True)
    (run_root / "run.json").write_text(
        json.dumps(
            {
                **planned,
                "termination_reason": "agent_error",
                "exit_code": 1,
                "agent_completed": False,
                "usage_verified": False,
                "score": {"checks": []},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(reconcile, "planned_runs", lambda *args: [planned])

    with pytest.raises(RuntimeError, match="matrix is not complete"):
        reconcile.audit_matrix([configuration], seeds=[1])


def test_reconciliation_can_stop_after_generation(monkeypatch) -> None:
    calls: list[str] = []

    def record_generation(*args: Any, **kwargs: Any) -> None:
        calls.append(f"generate:{kwargs['retry_limit']}")

    monkeypatch.setattr(
        reconcile,
        "reconcile_generation",
        record_generation,
    )
    monkeypatch.setattr(
        reconcile,
        "reconcile_scores",
        lambda *args, **kwargs: calls.append("score"),
    )
    monkeypatch.setattr(
        reconcile,
        "audit_matrix",
        lambda *args, **kwargs: calls.append("audit"),
    )
    arguments = argparse.Namespace(
        config=[],
        seeds=[1, 2, 3],
        through="generate",
        quarantine=Path("quarantine"),
        evaluator_image="image",
        workers=8,
        generation_retry_limit=4,
        scoring_retry_limit=5,
        behavior_timeout_seconds=600,
    )

    assert reconcile.run(arguments) == 0
    assert calls == ["generate:4"]


def test_reconciliation_passes_the_score_retry_limit(monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(reconcile, "reconcile_generation", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        reconcile,
        "reconcile_scores",
        lambda *args, **kwargs: calls.append(f"score:{kwargs['retry_limit']}"),
    )
    monkeypatch.setattr(reconcile, "audit_matrix", lambda *args, **kwargs: None)
    arguments = argparse.Namespace(
        config=[],
        seeds=[1, 2, 3],
        through="score",
        quarantine=Path("quarantine"),
        evaluator_image="image",
        workers=8,
        generation_retry_limit=4,
        scoring_retry_limit=5,
        behavior_timeout_seconds=600,
    )

    assert reconcile.run(arguments) == 0
    assert calls == ["score:5"]


def test_score_only_reconciliation_skips_generation(monkeypatch) -> None:
    configurations = [
        reconcile.Configuration(Path("results/sol"), "codex", "sol", "max"),
    ]
    calls: list[
        tuple[str, list[reconcile.Configuration], dict[str, object]]
    ] = []
    monkeypatch.setattr(
        reconcile,
        "reconcile_generation",
        lambda configs, **kwargs: calls.append(("generate", configs, kwargs)),
    )
    monkeypatch.setattr(
        reconcile,
        "reconcile_scores",
        lambda configs, **kwargs: calls.append(("score", configs, kwargs)),
    )
    monkeypatch.setattr(
        reconcile,
        "audit_matrix",
        lambda configs, **kwargs: calls.append(("audit", configs, kwargs)),
    )
    arguments = argparse.Namespace(
        config=configurations,
        seeds=[1, 2, 3],
        start="score",
        through="score",
        quarantine=Path("results/sol/quarantine"),
        evaluator_image="image",
        workers=8,
        generation_retry_limit=4,
        scoring_retry_limit=5,
        behavior_timeout_seconds=600,
        preserve_existing_plans=True,
    )

    assert reconcile.run(arguments) == 0
    assert [call[:2] for call in calls] == [
        ("score", configurations),
        ("audit", configurations),
    ]
    assert calls[0][2]["preserve_existing_plans"] is True
    assert calls[1][2]["preserve_existing_plans"] is True


def test_score_only_reconciliation_rejects_a_generation_end() -> None:
    arguments = argparse.Namespace(
        config=[],
        seeds=[1, 2, 3],
        start="score",
        through="generate",
        quarantine=Path("quarantine"),
        evaluator_image="image",
        workers=8,
        generation_retry_limit=4,
        scoring_retry_limit=5,
        behavior_timeout_seconds=600,
    )

    with pytest.raises(ValueError, match="--from score"):
        reconcile.run(arguments)
