"""Export the agent submissions that support public result analysis.

Raw result trees contain event logs, temporary paths, and tool requests.
Those files are not public evidence. The submission directory is the agent
deliverable. This module preserves its text files and their exact digest.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping

from ..evaluator import MAX_SUBMISSION_BYTES, MAX_SUBMISSION_FILES
from ..io import DIGEST_IGNORED_NAMES
from ..run.records import submission_dir
from .runs import read_json


def submission_files_digest(files: Mapping[str, str]) -> str:
    """Return the standard submission digest for an in-memory file mapping."""

    digest = hashlib.sha256()
    for relative, text in sorted(files.items()):
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(text.encode())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def _submission_files(root: Path) -> dict[str, str]:
    if not root.is_dir():
        raise ValueError(f"saved submission is missing: {root}")
    files: dict[str, str] = {}
    byte_count = 0
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("saved submission contains a symbolic link")
        if not path.is_file():
            continue
        relative_path = path.relative_to(root)
        if (
            any(part in DIGEST_IGNORED_NAMES for part in relative_path.parts)
            or path.suffix == ".pyc"
        ):
            continue
        relative = relative_path.as_posix()
        data = path.read_bytes()
        byte_count += len(data)
        try:
            files[relative] = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                f"saved submission file is not UTF-8 text: {relative}"
            ) from exc
    if len(files) > MAX_SUBMISSION_FILES:
        raise ValueError(
            f"saved submission contains more than {MAX_SUBMISSION_FILES} files"
        )
    if byte_count > MAX_SUBMISSION_BYTES:
        raise ValueError("saved submission exceeds 2 MB")
    return files


def export_agent_submissions(result_roots: list[Path]) -> dict[str, Any]:
    """Return one deterministic, exact submission record for each run."""

    records: list[dict[str, Any]] = []
    identities: set[tuple[str, str, str, int]] = set()
    for root in result_roots:
        for path in sorted(root.resolve().glob("*/run.json")):
            run = read_json(path)
            identity = (
                str(run.get("agent")),
                str(run.get("model")),
                str(run.get("task_id")),
                int(run.get("run_seed") or 0),
            )
            if identity in identities:
                raise ValueError(
                    "cannot export duplicate agent-model-task-seed submissions"
                )
            identities.add(identity)
            files = _submission_files(submission_dir(path.parent, run))
            records.append(
                {
                    "agent": identity[0],
                    "model": identity[1],
                    "task": identity[2],
                    "seed": identity[3],
                    "submission_digest": submission_files_digest(files),
                    "files": files,
                }
            )
    records.sort(
        key=lambda record: (
            record["agent"],
            record["model"],
            record["task"],
            record["seed"],
        )
    )
    return {
        "schema_version": "1.0",
        "kind": "clean_evaluation_agent_submissions",
        "note": (
            "Exact UTF-8 files from each saved submission. Raw event logs, "
            "tool requests, prompts, evaluator records, and paths are absent."
        ),
        "run_count": len(records),
        "records": records,
    }
