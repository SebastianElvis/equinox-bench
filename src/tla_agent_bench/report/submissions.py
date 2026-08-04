"""Export the agent submissions that support public result analysis.

Raw result trees contain event logs, temporary paths, and tool requests.
Those files are not public evidence. This module preserves the exact declared
submission files. It also preserves the scorer digest of the full directory.
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from ..evaluator import MAX_SUBMISSION_BYTES, MAX_SUBMISSION_FILES
from ..io import DIGEST_IGNORED_NAMES
from ..run.records import submission_dir
from .runs import read_json

MAX_ARCHIVED_SUBMISSION_FILES = 1_024
MAX_ARCHIVED_SUBMISSION_BYTES = 5_000_000


def _safe_declared_path(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("saved submission manifest has a non-text path")
    path = PurePosixPath(value)
    if (
        not value
        or "\\" in value
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ValueError("saved submission manifest has an unsafe path")
    return value


def submission_files_digest(
    files: Mapping[str, str], binary_files: Mapping[str, str] | None = None
) -> str:
    """Return the standard submission digest for an in-memory file mapping."""

    encoded = {
        relative: text.encode() for relative, text in files.items()
    }
    for relative, data in (binary_files or {}).items():
        if relative in encoded:
            raise ValueError("submission file appears as text and binary")
        encoded[relative] = base64.b64decode(data, validate=True)
    digest = hashlib.sha256()
    for relative, data in sorted(encoded.items()):
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def _submission_files(root: Path) -> tuple[dict[str, str], dict[str, str]]:
    if not root.is_dir():
        raise ValueError(f"saved submission is missing: {root}")
    paths: list[Path] = []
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
        paths.append(path)
    byte_count = sum(path.stat().st_size for path in paths)
    if len(paths) > MAX_SUBMISSION_FILES or byte_count > MAX_SUBMISSION_BYTES:
        manifest_path = root / "submission.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, TypeError, UnicodeError, ValueError) as exc:
            raise ValueError(
                "oversize saved submission has no usable manifest"
            ) from exc
        if not isinstance(manifest, dict):
            raise ValueError("saved submission manifest is not an object")
        try:
            configurations = manifest["configurations"]
            auxiliary_files = manifest["auxiliary_files"]
        except KeyError as exc:
            raise ValueError(
                "oversize saved submission has no usable manifest"
            ) from exc
        if not isinstance(configurations, list) or not isinstance(
            auxiliary_files, list
        ):
            raise ValueError("saved submission manifest has no file list")
        declared = {
            _safe_declared_path(value)
            for value in [
                "Solution.tla",
                "submission.json",
                *configurations,
                *auxiliary_files,
            ]
        }
        paths = [root / relative for relative in sorted(declared)]
        if not all(path.is_file() for path in paths):
            raise ValueError("saved submission has a missing declared file")

    files: dict[str, str] = {}
    binary_files: dict[str, str] = {}
    byte_count = 0
    for path in paths:
        relative_path = path.relative_to(root)
        relative = relative_path.as_posix()
        data = path.read_bytes()
        byte_count += len(data)
        try:
            files[relative] = data.decode("utf-8")
        except UnicodeDecodeError:
            binary_files[relative] = base64.b64encode(data).decode("ascii")
    if len(files) + len(binary_files) > MAX_ARCHIVED_SUBMISSION_FILES:
        raise ValueError(
            "saved submission archive contains more than "
            f"{MAX_ARCHIVED_SUBMISSION_FILES} declared files"
        )
    if byte_count > MAX_ARCHIVED_SUBMISSION_BYTES:
        raise ValueError("saved submission archive exceeds 5 MB")
    return files, binary_files


def export_agent_submissions(result_roots: list[Path]) -> dict[str, Any]:
    """Return one deterministic declared-file record for each run."""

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
            files, binary_files = _submission_files(
                submission_dir(path.parent, run)
            )
            archive_digest = submission_files_digest(files, binary_files)
            full_digest = run.get("submission_digest") or archive_digest
            records.append(
                {
                    "agent": identity[0],
                    "model": identity[1],
                    "task": identity[2],
                    "seed": identity[3],
                    "submission_digest": full_digest,
                    "archive_digest": archive_digest,
                    "files": files,
                    "binary_files": binary_files,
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
        "schema_version": "1.1",
        "kind": "clean_evaluation_agent_submissions",
        "note": (
            "Exact declared files from each saved submission. UTF-8 files "
            "contain text. Other declared files use base64. An invalid "
            "submission can contain undeclared scratch files. The archive "
            "omits those files but keeps the full scorer digest. Raw event "
            "logs, tool requests, prompts, evaluator records, and local paths "
            "are absent."
        ),
        "run_count": len(records),
        "records": records,
    }
