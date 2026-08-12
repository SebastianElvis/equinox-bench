from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pytest

from tla_agent_bench.executor import AgentKind
from tla_agent_bench.run import reconcile
from tla_agent_bench.run.stages import Stage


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
    planned = {"run_seed": 1, "task_id": "task-a", "run_id": "task-a-seed1"}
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
    planned = {"run_seed": 1, "task_id": "task-a", "run_id": "task-a-seed1"}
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


def test_generation_retry_limit_must_be_positive() -> None:
    assert reconcile._positive_int("3") == 3
    with pytest.raises(argparse.ArgumentTypeError, match="must be positive"):
        reconcile._positive_int("0")


def test_reconciliation_restores_the_complete_plan(tmp_path: Path) -> None:
    configuration = reconcile.Configuration(
        tmp_path / "model-a", "codex", "model-a", "high"
    )
    configuration.root.mkdir(parents=True)
    (configuration.root / "plan.json").write_text(
        '{"runs": [{"run_id": "one-retry"}]}\n', encoding="utf-8"
    )

    runs = reconcile.planned_runs(configuration, [1])

    assert len(runs) == 118  # 118 scored tasks x 1 run label
    restored = json.loads((configuration.root / "plan.json").read_text())
    assert len(restored["runs"]) == 118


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
        behavior_timeout_seconds=600,
    )

    assert reconcile.run(arguments) == 0
    assert calls == ["generate:4"]
