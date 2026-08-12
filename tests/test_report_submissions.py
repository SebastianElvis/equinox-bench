from __future__ import annotations

import json
import base64
import hashlib
from pathlib import Path

import pytest

from tla_agent_bench.io import directory_digest
from tla_agent_bench.report import submissions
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
        "Solution.cfg",
        "Solution.tla",
        "submission.json",
    }
    assert record["binary_files"] == {}
    assert record["submission_digest"] == directory_digest(
        first / "workspace" / "submission"
    )
    assert record["archive_digest"] != record["submission_digest"]
    assert "/Users/private" not in json.dumps(payload)


def test_export_agent_submissions_preserves_a_binary_file(
    tmp_path: Path,
) -> None:
    run = _run(
        tmp_path / "root",
        agent="codex",
        model="model-a",
        task="task-a",
        seed=1,
    )
    data = b"\x00\xff\x01state"
    submission = run / "workspace" / "submission"
    (submission / "states.bin").write_bytes(data)
    manifest_path = submission / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = ["states.bin"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    payload = export_agent_submissions([tmp_path / "root"])

    record = payload["records"][0]
    assert record["binary_files"] == {}
    assert record["omitted_file_digests"] == {
        "states.bin": hashlib.sha256(data).hexdigest()
    }
    assert record["evidence_digest"].startswith("sha256:")
    assert record["submission_digest"] == directory_digest(
        run / "workspace" / "submission"
    )
    assert record["archive_digest"] != record["submission_digest"]


def test_export_agent_submissions_preserves_a_reserved_runtime_file(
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
    data = b"\x00\xffcandidate runtime artifact"
    (submission / "probe.pyc").write_bytes(data)
    manifest_path = submission / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = ["probe.pyc"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    payload = export_agent_submissions([tmp_path / "root"])

    record = payload["records"][0]
    assert record["binary_files"] == {}
    assert record["omitted_file_digests"] == {
        "probe.pyc": hashlib.sha256(data).hexdigest()
    }
    assert record["evidence_digest"].startswith("sha256:")
    assert record["archive_digest"] != directory_digest(
        submission,
        include_runtime_artifacts=True,
    )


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


def test_export_agent_submissions_archives_only_declared_oversize_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _run(
        tmp_path / "root",
        agent="codex",
        model="model-a",
        task="task-a",
        seed=1,
    )
    submission = run / "workspace" / "submission"
    (submission / "scratch.bin").write_bytes(b"scratch")
    full_digest = directory_digest(submission)
    run_record = json.loads((run / "run.json").read_text(encoding="utf-8"))
    run_record["submission_digest"] = full_digest
    (run / "run.json").write_text(
        json.dumps(run_record), encoding="utf-8"
    )
    monkeypatch.setattr(submissions, "MAX_SUBMISSION_FILES", 3)

    payload = export_agent_submissions([tmp_path / "root"])

    record = payload["records"][0]
    assert set(record["files"]) == {
        "Solution.cfg",
        "Solution.tla",
        "submission.json",
    }
    assert record["submission_digest"] == full_digest
    assert record["archive_digest"] != full_digest


def test_export_agent_submissions_falls_back_for_an_unsafe_declared_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _run(
        tmp_path / "root",
        agent="codex",
        model="model-a",
        task="task-a",
        seed=1,
    )
    submission = run / "workspace" / "submission"
    manifest = json.loads(
        (submission / "submission.json").read_text(encoding="utf-8")
    )
    manifest["configurations"] = ["../outside.cfg"]
    (submission / "submission.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    (submission / "scratch.bin").write_bytes(b"scratch")
    monkeypatch.setattr(submissions, "MAX_SUBMISSION_FILES", 3)

    payload = export_agent_submissions([tmp_path / "root"])

    assert set(payload["records"][0]["files"]) == {
        "Solution.tla",
        "submission.json",
    }


def test_export_agent_submissions_falls_back_for_a_non_text_path(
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
    manifest_path = submission / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = [42]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    payload = export_agent_submissions([tmp_path / "root"])

    assert set(payload["records"][0]["files"]) == {
        "Solution.tla",
        "submission.json",
    }


def test_export_agent_submissions_omits_a_private_auxiliary_json(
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
    private_data = b'{"token":"sk-secret","cwd":"/tmp/tlabench-agent-123"}'
    (submission / "probe.json").write_bytes(private_data)
    manifest_path = submission / "submission.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["auxiliary_files"] = ["probe.json"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    payload = export_agent_submissions([tmp_path / "root"])

    record = payload["records"][0]
    assert "probe.json" not in record["files"]
    assert record["omitted_file_digests"] == {
        "probe.json": hashlib.sha256(private_data).hexdigest()
    }
    assert "sk-secret" not in json.dumps(payload)
