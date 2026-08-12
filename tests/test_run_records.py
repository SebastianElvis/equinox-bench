from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.run.records import (
    EvalKind,
    EvalRecord,
    StaleEvaluation,
    eval_record_path,
    read_eval_record,
    read_eval_records,
    submission_digest,
    terminal_eval_record,
    write_eval_record,
)


def _record(digest: str, **overrides: object) -> EvalRecord:
    payload: dict[str, object] = {
        "evaluator": EvalKind.BUILD_PROBE,
        "run_id": "task-claude-seed1-task",
        "task_id": "task",
        "submission_sha256": digest,
        "started_at": "2026-07-27T00:00:00+00:00",
        "finished_at": "2026-07-27T00:00:01+00:00",
        "duration_seconds": 1.0,
        "status": "completed",
        "verdict": {"diagnostic_passed": True},
    }
    payload.update(overrides)
    return EvalRecord(**payload)  # type: ignore[arg-type]


def _submission(root: Path, body: str = "---- MODULE Solution ----\n") -> Path:
    submission = root / "workspace/submission"
    submission.mkdir(parents=True)
    (submission / "Solution.tla").write_text(body, encoding="utf-8")
    return submission


def test_submission_digest_changes_with_the_candidate(tmp_path: Path) -> None:
    first = _submission(tmp_path / "a")
    second = _submission(tmp_path / "b", "---- MODULE Other ----\n")

    assert submission_digest(first) != submission_digest(second)


def test_submission_digest_includes_a_runtime_artifact(tmp_path: Path) -> None:
    submission = _submission(tmp_path)
    first = submission_digest(submission)
    (submission / "probe.pyc").write_bytes(b"candidate bytes")

    assert submission_digest(submission) != first


def test_submission_digest_names_an_absent_candidate(tmp_path: Path) -> None:
    assert submission_digest(tmp_path / "missing") == "sha256:absent"


def test_write_leaves_no_partial_file_and_reads_back(tmp_path: Path) -> None:
    record = _record("sha256:abc")

    path = write_eval_record(tmp_path, record)

    assert path == eval_record_path(tmp_path, EvalKind.BUILD_PROBE)
    assert list(path.parent.glob("*.tmp")) == []
    assert read_eval_record(tmp_path, EvalKind.BUILD_PROBE) == record


def test_read_returns_none_when_no_evaluator_ran(tmp_path: Path) -> None:
    assert read_eval_record(tmp_path, EvalKind.BEHAVIOR) is None
    assert read_eval_records(tmp_path) == {}


def test_read_records_uses_a_stable_evaluator_order(tmp_path: Path) -> None:
    write_eval_record(tmp_path, _record("sha256:abc", evaluator=EvalKind.BEHAVIOR))
    write_eval_record(tmp_path, _record("sha256:abc"))

    assert list(read_eval_records(tmp_path)) == ["build-probe", "behavior"]


def test_a_matching_record_is_terminal(tmp_path: Path) -> None:
    write_eval_record(tmp_path, _record("sha256:abc"))

    kept = terminal_eval_record(
        tmp_path,
        EvalKind.BUILD_PROBE,
        submission_sha256="sha256:abc",
    )

    assert kept is not None
    assert kept.verdict == {"diagnostic_passed": True}


def test_a_record_for_a_different_candidate_is_stale(tmp_path: Path) -> None:
    write_eval_record(tmp_path, _record("sha256:abc"))

    with pytest.raises(StaleEvaluation):
        terminal_eval_record(
            tmp_path,
            EvalKind.BUILD_PROBE,
            submission_sha256="sha256:def",
        )


def test_an_unreadable_record_is_an_error(tmp_path: Path) -> None:
    path = eval_record_path(tmp_path, EvalKind.BUILD_PROBE)
    path.parent.mkdir(parents=True)
    path.write_text("not json", encoding="utf-8")

    with pytest.raises(ValueError, match="invalid evaluator record"):
        read_eval_record(tmp_path, EvalKind.BUILD_PROBE)


def test_a_record_that_claims_a_benchmark_score_is_rejected(tmp_path: Path) -> None:
    path = eval_record_path(tmp_path, EvalKind.BUILD_PROBE)
    path.parent.mkdir(parents=True)
    payload = _record("sha256:abc").model_dump(mode="json")
    payload["official_pass"] = True
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="invalid evaluator record schema"):
        read_eval_record(tmp_path, EvalKind.BUILD_PROBE)
