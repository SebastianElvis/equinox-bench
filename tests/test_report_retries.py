from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.report.retries import export_generation_retries


def _write(path: Path, value: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _record(*, eligible: bool, finished_at: str) -> dict[str, object]:
    return {
        "agent": "claude",
        "model": "model-a",
        "task_id": "task-a",
        "run_seed": 1,
        "run_id": "task-a-claude-seed1",
        "termination_reason": "completed" if eligible else "agent_error",
        "exit_code": 0 if eligible else 1,
        "agent_completed": eligible,
        "usage_verified": True,
        "budget_compliant": True,
        "eligible_for_official_score": eligible,
        "tokens_used": 20,
        "tool_calls": 3,
        "duration_seconds": 4.5,
        "finished_at": finished_at,
        "cli_version": "1.0",
    }


def test_export_generation_retries_keeps_safe_attempt_evidence(
    tmp_path: Path,
) -> None:
    results = tmp_path / "model-a"
    _write(
        results / "task-a-claude-seed1/run.json",
        _record(eligible=True, finished_at="2026-01-01T00:02:00Z"),
    )
    quarantine = tmp_path / "quarantine"
    attempt = (
        quarantine
        / "model-a"
        / "task-a-claude-seed1-20260101T000100Z"
    )
    _write(
        attempt / "run.json",
        _record(eligible=False, finished_at="2026-01-01T00:01:00Z"),
    )
    (attempt / "event_log.jsonl").write_text(
        '{"private":"secret provider payload"}\n', encoding="utf-8"
    )

    payload = export_generation_retries(quarantine, [results])

    assert payload["retry_count"] == 1
    record = payload["records"][0]
    assert record == {
        "agent": "claude",
        "model": "model-a",
        "task": "task-a",
        "seed": 1,
        "attempt": 1,
        "failure_category": "provider_or_cli_error",
        "termination": "agent_error",
        "exit_code": 1,
        "agent_completed": False,
        "usage_verified": True,
        "budget_compliant": True,
        "tokens_used": 20,
        "tool_calls": 3,
        "duration_seconds": 4.5,
        "finished_at": "2026-01-01T00:01:00Z",
        "cli_version": "1.0",
        "attempt_digest": record["attempt_digest"],
        "run_record_digest": record["run_record_digest"],
    }
    for name in ("attempt_digest", "run_record_digest"):
        assert record[name].startswith("sha256:")
        assert len(record[name]) == 71
    assert "secret provider payload" not in json.dumps(payload)


def test_export_generation_retries_records_a_missing_terminal_record(
    tmp_path: Path,
) -> None:
    results = tmp_path / "model-a"
    _write(
        results / "task-a-claude-seed1/run.json",
        _record(eligible=True, finished_at="2026-01-01T00:02:00Z"),
    )
    quarantine = tmp_path / "quarantine"
    attempt = (
        quarantine
        / "model-a"
        / "task-a-claude-seed1-20260101T000100Z"
    )
    attempt.mkdir(parents=True)
    (attempt / "stderr.log").write_text("private error\n", encoding="utf-8")

    payload = export_generation_retries(quarantine, [results])

    record = payload["records"][0]
    assert record["failure_category"] == "missing_terminal_record"
    assert record["termination"] is None
    assert record["run_record_digest"] is None
    assert "private error" not in json.dumps(payload)


def test_export_generation_retries_accepts_grouped_and_direct_layouts(
    tmp_path: Path,
) -> None:
    results = tmp_path / "model-a"
    _write(
        results / "task-a-claude-seed1/run.json",
        _record(eligible=True, finished_at="2026-01-01T00:03:00Z"),
    )
    quarantine = tmp_path / "quarantine"
    _write(
        quarantine
        / "rate-limit"
        / "model-a"
        / "task-a-claude-seed1-20260101T000100Z"
        / "run.json",
        _record(eligible=False, finished_at="2026-01-01T00:01:00Z"),
    )
    _write(
        quarantine
        / "model-a"
        / "task-a-claude-seed1-20260101T000200Z"
        / "run.json",
        _record(eligible=False, finished_at="2026-01-01T00:02:00Z"),
    )

    payload = export_generation_retries(quarantine, [results])

    assert payload["retry_count"] == 2
    assert [record["attempt"] for record in payload["records"]] == [1, 2]
    assert [record["finished_at"] for record in payload["records"]] == [
        "2026-01-01T00:01:00Z",
        "2026-01-01T00:02:00Z",
    ]
    assert "rate-limit" not in json.dumps(payload)


def test_export_generation_retries_rejects_unknown_grouped_configuration(
    tmp_path: Path,
) -> None:
    results = tmp_path / "model-a"
    _write(
        results / "task-a-claude-seed1/run.json",
        _record(eligible=True, finished_at="2026-01-01T00:02:00Z"),
    )
    quarantine = tmp_path / "quarantine"
    (quarantine / "rate-limit" / "model-b").mkdir(parents=True)

    with pytest.raises(ValueError, match="unknown configuration"):
        export_generation_retries(quarantine, [results])


def test_export_generation_retries_accepts_an_evaluator_exclusion(
    tmp_path: Path,
) -> None:
    results = tmp_path / "model-a"
    final = _record(eligible=True, finished_at="2026-01-01T00:02:00Z")
    final.update(
        {
            "eligible_for_official_score": False,
            "evaluator_error": "required_behavior",
        }
    )
    _write(results / "task-a-claude-seed1/run.json", final)
    quarantine = tmp_path / "quarantine"
    attempt = (
        quarantine
        / "model-a"
        / "task-a-claude-seed1-20260101T000100Z"
    )
    _write(
        attempt / "run.json",
        _record(eligible=False, finished_at="2026-01-01T00:01:00Z"),
    )

    payload = export_generation_retries(quarantine, [results])

    assert payload["retry_count"] == 1


def test_export_generation_retries_rejects_an_eligible_quarantine(
    tmp_path: Path,
) -> None:
    results = tmp_path / "model-a"
    final = _record(eligible=True, finished_at="2026-01-01T00:02:00Z")
    _write(results / "task-a-claude-seed1/run.json", final)
    quarantine = tmp_path / "quarantine"
    _write(
        quarantine
        / "model-a"
        / "task-a-claude-seed1-20260101T000100Z"
        / "run.json",
        final,
    )

    with pytest.raises(ValueError, match="eligible generation"):
        export_generation_retries(quarantine, [results])
