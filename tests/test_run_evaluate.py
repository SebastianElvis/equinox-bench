from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tla_agent_bench.executor import AgentLimits, TokenEnforcement
from tla_agent_bench.report.checks import score_run
from tla_agent_bench.report.runs import load_run_records
from tla_agent_bench.run.records import (
    EvalKind,
    eval_record_path,
    read_eval_record,
    submission_digest,
)
from tla_agent_bench.run.diagnostic import TaskAgentRunResult
from tla_agent_bench.run.evaluate import discover_runs, evaluate_runs

TASK_ID = "abstract-thread-barrier"
MANIFEST = "dataset/tasks/abstract-thread-barrier/hidden-eval-data/manifest.yaml"

PASSING_CHECKS = {
    "package": True,
    "sany": True,
    "execution": True,
    "state_reached": True,
    "action_coverage_observed": True,
    "required_api": True,
    "required_action_reachability": True,
}

PASSING_VERDICT: dict[str, Any] = {
    "diagnostic_passed": True,
    "checks": PASSING_CHECKS,
    "required_api": {"available": True},
    "required_action_reachability": {"available": True},
}


def _run_record(run_id: str, *, task_manifest: str | None = MANIFEST) -> dict[str, Any]:
    record = TaskAgentRunResult(
        run_id=run_id,
        task_id=TASK_ID,
        agent="claude",
        model="fake-model",
        run_seed=1,
        started_at="2026-07-27T00:00:00+00:00",
        finished_at="2026-07-27T00:00:01+00:00",
        duration_seconds=1.0,
        exit_code=0,
        termination_reason="completed",
        tokens_used=10,
        token_enforcement=TokenEnforcement.UNRECORDED,
        tool_calls=1,
        usage_verified=True,
        agent_completed=True,
        budget_compliant=True,
        event_log="event_log.jsonl",
        stderr_log="stderr.log",
        workspace="workspace",
        limits=AgentLimits(),
        cli_version="fake",
        sandbox_profile="fake",
        task_manifest=task_manifest or MANIFEST,
    ).model_dump(mode="json")
    if task_manifest is None:
        del record["task_manifest"]
    return record


def _stage_run(
    root: Path,
    run_id: str,
    *,
    candidate: str = "---- MODULE Solution ----\n====\n",
    task_manifest: str | None = MANIFEST,
) -> Path:
    run_dir = root / run_id
    submission = run_dir / "workspace/submission"
    submission.mkdir(parents=True)
    if candidate:
        (submission / "Solution.tla").write_text(candidate, encoding="utf-8")
    (run_dir / "event_log.jsonl").write_text("", encoding="utf-8")
    (run_dir / "run.json").write_text(
        json.dumps(_run_record(run_id, task_manifest=task_manifest), indent=2),
        encoding="utf-8",
    )
    return run_dir


def _probe(verdict: dict[str, Any] | None = None):
    def runner(run: Any, **_: Any) -> dict[str, Any]:
        return dict(verdict or PASSING_VERDICT)

    return runner


def _evaluate_batch(results: Path, **overrides: Any):
    settings: dict[str, Any] = {
        "evaluators": [EvalKind.BUILD_PROBE],
        "jobs": 1,
        "build_probe_runner": _probe(),
    }
    settings.update(overrides)
    return evaluate_runs(results, **settings)


def test_discovery_reads_every_run_in_deterministic_order(tmp_path: Path) -> None:
    for name in ("run-c", "run-a", "run-b"):
        _stage_run(tmp_path, name)

    found, failures = discover_runs(tmp_path)

    assert failures == []
    assert [run.run_id for run in found] == ["run-a", "run-b", "run-c"]
    assert all(run.manifest_path == MANIFEST for run in found)


def test_discovery_ignores_an_auxiliary_run_json(tmp_path: Path) -> None:
    run_dir = _stage_run(tmp_path, "run-a")
    auxiliary = run_dir / "workspace/submission/run.json"
    auxiliary.parent.mkdir(parents=True, exist_ok=True)
    auxiliary.write_text('{"candidate": true}\n', encoding="utf-8")

    found, failures = discover_runs(tmp_path)

    assert failures == []
    assert [run.run_id for run in found] == ["run-a"]
    assert len(load_run_records(tmp_path)) == 1


def test_discovery_resolves_a_manifest_from_the_dataset_index(
    tmp_path: Path,
) -> None:
    # A record written before generation stamped its own manifest still
    # reaches an evaluator through the dataset index.
    _stage_run(tmp_path, "legacy", task_manifest=None)

    found, failures = discover_runs(tmp_path)

    assert found[0].manifest_path == MANIFEST


def test_discovery_rejects_an_unknown_run_id(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")

    with pytest.raises(ValueError, match="absent from the results"):
        discover_runs(tmp_path, run_ids=["run-z"])


def test_a_evaluate_batch_writes_one_record_for_each_run(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")
    _stage_run(tmp_path, "run-b")

    batch = _evaluate_batch(tmp_path)

    assert batch.run_count == 2
    assert batch.completed_count == 2
    assert batch.evaluator_error_count == 0
    for name in ("run-a", "run-b"):
        record = read_eval_record(tmp_path / name, EvalKind.BUILD_PROBE)
        assert record is not None
        assert record.verdict == PASSING_VERDICT
        assert record.official_pass is None
        assert record.submission_sha256 == submission_digest(
            tmp_path / name / "workspace/submission"
        )


def test_a_second_evaluate_batch_does_no_work(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")
    _evaluate_batch(tmp_path)
    calls: list[str] = []

    def counting(run: Any, **_: Any) -> dict[str, Any]:
        calls.append(run.run_id)
        return dict(PASSING_VERDICT)

    again = _evaluate_batch(tmp_path, build_probe_runner=counting)

    assert calls == []
    assert again.completed_count == 0
    assert again.skipped_count == 1


def test_refresh_reruns_a_terminal_evaluator(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")
    _evaluate_batch(tmp_path)

    again = _evaluate_batch(tmp_path, refresh=True)

    assert again.completed_count == 1


def test_a_record_for_a_different_candidate_fails_closed(tmp_path: Path) -> None:
    run_dir = _stage_run(tmp_path, "run-a")
    _evaluate_batch(tmp_path)
    (run_dir / "workspace/submission/Solution.tla").write_text(
        "---- MODULE Changed ----\n====\n", encoding="utf-8"
    )

    batch = _evaluate_batch(tmp_path)

    assert batch.evaluator_error_count == 1
    assert "scored a different candidate" in (batch.outcomes[0].error or "")


def test_a_missing_candidate_is_skipped_not_failed(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a", candidate="")
    (tmp_path / "run-a/workspace/submission").rmdir()

    batch = _evaluate_batch(tmp_path)

    assert batch.outcomes[0].status == "skipped_no_candidate"
    assert not eval_record_path(tmp_path / "run-a", EvalKind.BUILD_PROBE).exists()


def test_an_evaluator_failure_is_recorded_not_raised(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")

    def failing(run: Any, **_: Any) -> dict[str, Any]:
        raise RuntimeError("evaluator container did not start")

    batch = _evaluate_batch(tmp_path, build_probe_runner=failing)

    assert batch.evaluator_error_count == 1
    record = read_eval_record(tmp_path / "run-a", EvalKind.BUILD_PROBE)
    assert record is not None
    assert record.status == "evaluator_error"
    assert record.verdict is None
    assert "did not start" in (record.error or "")


def test_a_concurrent_evaluate_batch_records_the_serial_order(tmp_path: Path) -> None:
    names = [f"run-{index:02d}" for index in range(10)]
    for name in names:
        _stage_run(tmp_path, name)

    def slow(run: Any, **_: Any) -> dict[str, Any]:
        # Later runs finish first, so arrival order reverses input order.
        time.sleep(0.01 * (10 - int(run.run_id.split("-")[1])))
        return dict(PASSING_VERDICT)

    batch = _evaluate_batch(tmp_path, jobs=5, build_probe_runner=slow)

    assert [outcome.run_id for outcome in batch.outcomes] == names






def test_the_report_reader_joins_a_deferred_verdict(tmp_path: Path) -> None:
    # The run record carries no inline diagnostic. The verdict reaches the
    # aggregator through the evaluator record instead.
    _stage_run(tmp_path, "run-a")
    _evaluate_batch(tmp_path)

    records = load_run_records(tmp_path)

    probe = records[0]["evaluations"]["build-probe"]
    assert probe["status"] == "completed"
    assert probe["verdict"] == PASSING_VERDICT
    assert not probe.get("stale")


def test_the_milestone_scorer_reads_a_deferred_verdict(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")
    _evaluate_batch(tmp_path)

    run = score_run(tmp_path / "run-a/run.json")

    assert run.classification == "pass"


def test_an_inline_verdict_wins_over_a_later_record(tmp_path: Path) -> None:
    run_dir = _stage_run(tmp_path, "run-a")
    payload = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    payload["diagnostic"] = {"diagnostic_passed": False, "checks": {}}
    (run_dir / "run.json").write_text(json.dumps(payload), encoding="utf-8")
    _evaluate_batch(tmp_path)

    records = load_run_records(tmp_path)

    assert records[0]["diagnostic"] == {"diagnostic_passed": False, "checks": {}}


def test_a_failed_evaluator_reaches_the_scorer_as_infrastructure(
    tmp_path: Path,
) -> None:
    _stage_run(tmp_path, "run-a")

    def failing(run: Any, **_: Any) -> dict[str, Any]:
        raise RuntimeError("docker daemon is unreachable")

    _evaluate_batch(tmp_path, build_probe_runner=failing)
    run = score_run(tmp_path / "run-a/run.json")

    assert run.classification == "excluded"
    assert run.reason_code == "evaluator_infrastructure_error"


def test_an_evaluator_error_record_is_not_terminal(tmp_path: Path) -> None:
    # A Docker outage must not permanently suppress evaluation. The retry
    # has to run the evaluator again, and it must not report success.
    _stage_run(tmp_path, "run-a")

    def failing(run: Any, **_: Any) -> dict[str, Any]:
        raise RuntimeError("docker daemon is unreachable")

    first = _evaluate_batch(tmp_path, build_probe_runner=failing)
    assert first.evaluator_error_count == 1

    again = _evaluate_batch(tmp_path)

    assert again.completed_count == 1
    assert again.skipped_count == 0


def test_the_reader_refuses_a_verdict_for_a_different_candidate(
    tmp_path: Path,
) -> None:
    # The batch cannot see a candidate that changes after it ran, so the
    # reader that turns a verdict into a number checks the digest itself.
    run_dir = _stage_run(tmp_path, "run-a")
    _evaluate_batch(tmp_path)
    (run_dir / "workspace/submission/Solution.tla").write_text(
        "---- MODULE Changed ----\n====\n", encoding="utf-8"
    )

    records = load_run_records(tmp_path)
    run = score_run(run_dir / "run.json")

    assert records[0]["evaluations"]["build-probe"]["stale"] is True
    assert run.classification == "excluded"


def test_a_legacy_inline_verdict_still_scores(tmp_path: Path) -> None:
    # A record saved before the evaluation stage existed carries its verdict
    # inline. The check reader still accepts it.
    run_dir = _stage_run(tmp_path, "run-a")
    payload = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    payload["diagnostic"] = PASSING_VERDICT
    (run_dir / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    run = score_run(run_dir / "run.json")

    assert run.classification == "pass"



def test_discovery_rejects_a_task_manifest_that_escapes_the_repository(
    tmp_path: Path,
) -> None:
    # A result directory can come from another host, so the manifest name in
    # a run record is untrusted input.
    _stage_run(tmp_path, "run-a", task_manifest="../../../etc/passwd")

    found, failures = discover_runs(tmp_path)

    assert found == []
    assert len(failures) == 1
    assert "unsafe task manifest" in (failures[0].error or "")


def test_one_unreadable_record_does_not_discard_the_evaluate_batch(tmp_path: Path) -> None:
    # A batch that is still generating writes records while the walk reads
    # them. One truncated file must not throw away every other run.
    _stage_run(tmp_path, "run-a")
    broken = tmp_path / "run-broken"
    broken.mkdir()
    (broken / "run.json").write_text("{ truncated", encoding="utf-8")

    batch = _evaluate_batch(tmp_path)

    assert batch.completed_count == 1
    assert batch.evaluator_error_count == 1
    assert any("invalid JSON record" in (item.error or "") for item in batch.outcomes)


def test_a_run_record_without_a_workspace_is_an_error(tmp_path: Path) -> None:
    run_dir = _stage_run(tmp_path, "run-a")
    payload = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    del payload["workspace"]
    (run_dir / "run.json").write_text(json.dumps(payload), encoding="utf-8")

    found, failures = discover_runs(tmp_path)

    assert found == []
    assert "does not name a workspace" in (failures[0].error or "")


def test_the_evaluate_batch_record_names_no_host_path(tmp_path: Path) -> None:
    _stage_run(tmp_path, "run-a")

    batch = _evaluate_batch(tmp_path)

    assert str(Path.home()) not in batch.model_dump_json()
