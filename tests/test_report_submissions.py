from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.io import directory_digest
from tla_agent_bench.report.submissions import export_agent_submissions


def _run(
    root: Path,
    *,
    agent: str,
    model: str,
    task: str,
    seed: int,
) -> Path:
    run = root / f"{task}-{seed}"
    submission = run / "workspace" / "submission"
    submission.mkdir(parents=True)
    (submission / "Solution.tla").write_text(
        "---- MODULE Solution ----\n====\n",
        encoding="utf-8",
    )
    (submission / "Solution.cfg").write_text(
        "SPECIFICATION Spec\n",
        encoding="utf-8",
    )
    (submission / "submission.json").write_text(
        json.dumps(
            {
                "entry_module": "Solution",
                "configurations": ["Solution.cfg"],
                "auxiliary_files": [],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (run / "run.json").write_text(
        json.dumps(
            {
                "agent": agent,
                "model": model,
                "task_id": task,
                "run_seed": seed,
                "workspace": "workspace",
            }
        ),
        encoding="utf-8",
    )
    return run


def test_export_agent_submissions_keeps_exact_candidate_files(
    tmp_path: Path,
) -> None:
    first = _run(
        tmp_path / "root-b",
        agent="codex",
        model="model-b",
        task="task-b",
        seed=2,
    )
    second = _run(
        tmp_path / "root-a",
        agent="claude",
        model="model-a",
        task="task-a",
        seed=1,
    )
    (first / "workspace" / "submission" / "Probe.cfg").write_text(
        "SPECIFICATION Probe\n",
        encoding="utf-8",
    )
    (first / "event_log.jsonl").write_text(
        "/Users/private raw command",
        encoding="utf-8",
    )

    payload = export_agent_submissions(
        [tmp_path / "root-b", tmp_path / "root-a"]
    )

    assert payload["run_count"] == 2
    assert [
        (record["agent"], record["model"], record["task"], record["seed"])
        for record in payload["records"]
    ] == [
        ("claude", "model-a", "task-a", 1),
        ("codex", "model-b", "task-b", 2),
    ]
    record = payload["records"][1]
    assert set(record["files"]) == {
        "Probe.cfg",
        "Solution.cfg",
        "Solution.tla",
        "submission.json",
    }
    assert record["submission_digest"] == directory_digest(
        first / "workspace" / "submission"
    )
    assert "/Users/private" not in json.dumps(payload)


def test_export_agent_submissions_rejects_a_symbolic_link(
    tmp_path: Path,
) -> None:
    run = _run(
        tmp_path / "root",
        agent="codex",
        model="model-a",
        task="task-a",
        seed=1,
    )
    submission = run / "workspace" / "submission"
    (submission / "linked.cfg").symlink_to(submission / "Solution.cfg")

    with pytest.raises(ValueError, match="symbolic link"):
        export_agent_submissions([tmp_path / "root"])
