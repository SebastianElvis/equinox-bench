"""Export the agent submissions that support public result analysis.

Raw result trees contain event logs, temporary paths, and tool requests.
Those files are not public evidence. This module preserves public-safe
declared submission files. It records a digest for each omitted declared file
and for the full directory.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from ..evaluator import MAX_SUBMISSION_BYTES, MAX_SUBMISSION_FILES
from ..io import directory_digest
from ..run.records import submission_dir
from .runs import read_json

MAX_ARCHIVED_SUBMISSION_FILES = 1_024
MAX_ARCHIVED_SUBMISSION_BYTES = 5_000_000
PRIVATE_TEXT_PATTERN = (
    r"(?:/Users/|/home/|/tmp/|/var/folders/|/private/(?:tmp|var)/|"
    r"[A-Za-z]:\\|file://|"
    r"event_log\.jsonl|hidden-eval-data|source-adapter|behavior\.cfg|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|Bearer\s+|"
    r"(?:api[_-]?key|auth[_-]?token|access[_-]?token|secret[_-]?access[_-]?key|"
    r"authorization|password|secret|token)\s*[\"']?\s*[:=])"
)
PRIVATE_TEXT = re.compile(
    PRIVATE_TEXT_PATTERN.encode(),
    re.IGNORECASE,
)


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


def submission_evidence_digest(
    archive_digest: str,
    omitted_files: Mapping[str, str],
) -> str:
    """Bind the public archive digest to each omitted declared file digest."""

    digest = hashlib.sha256()
    digest.update(archive_digest.encode())
    digest.update(b"\0")
    for relative, file_digest in sorted(omitted_files.items()):
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(file_digest.encode())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def _submission_files(
    root: Path,
) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    if not root.is_dir():
        raise ValueError(f"saved submission is missing: {root}")
    paths: list[Path] = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("saved submission contains a symbolic link")
        if not path.is_file():
            continue
        paths.append(path)
    manifest_path = root / "submission.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        configurations = manifest["configurations"]
        auxiliary_files = manifest["auxiliary_files"]
    except (KeyError, OSError, TypeError, UnicodeError, ValueError):
        declared = {"Solution.tla", "submission.json"}
    else:
        if not isinstance(configurations, list) or not isinstance(
            auxiliary_files, list
        ):
            declared = {"Solution.tla", "submission.json"}
        else:
            try:
                declared = {
                    _safe_declared_path(value)
                    for value in [
                        "Solution.tla",
                        "submission.json",
                        *configurations,
                        *auxiliary_files,
                    ]
                }
            except ValueError:
                declared = {"Solution.tla", "submission.json"}
    paths = [root / relative for relative in sorted(declared)]
    paths = [path for path in paths if path.is_file()]

    files: dict[str, str] = {}
    binary_files: dict[str, str] = {}
    omitted_files: dict[str, str] = {}
    byte_count = 0
    for path in paths:
        relative_path = path.relative_to(root)
        relative = relative_path.as_posix()
        data = path.read_bytes()
        byte_count += len(data)
        if (
            path.suffix.lower() not in {".tla", ".cfg", ".json"}
            or (path.suffix.lower() == ".json" and relative != "submission.json")
            or (
            PRIVATE_TEXT.search(data) is not None
            )
        ):
            omitted_files[relative] = hashlib.sha256(data).hexdigest()
            continue
        try:
            files[relative] = data.decode("utf-8")
        except UnicodeDecodeError:
            binary_files[relative] = base64.b64encode(data).decode("ascii")
    if (
        len(files) + len(binary_files) + len(omitted_files)
        > MAX_ARCHIVED_SUBMISSION_FILES
    ):
        raise ValueError(
            "saved submission archive contains more than "
            f"{MAX_ARCHIVED_SUBMISSION_FILES} declared files"
        )
    if byte_count > MAX_ARCHIVED_SUBMISSION_BYTES:
        raise ValueError("saved submission archive exceeds 5 MB")
    return files, binary_files, omitted_files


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
            saved_submission = submission_dir(path.parent, run)
            files, binary_files, omitted_files = _submission_files(
                saved_submission
            )
            archive_digest = submission_files_digest(files, binary_files)
            evidence_digest = submission_evidence_digest(
                archive_digest,
                omitted_files,
            )
            full_digest = run.get("submission_digest") or directory_digest(
                saved_submission,
                include_runtime_artifacts=True,
            )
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
                    "omitted_file_digests": omitted_files,
                    "evidence_digest": evidence_digest,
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
        "schema_version": "1.2",
        "kind": "clean_evaluation_agent_submissions",
        "note": (
            "Public-safe declared files from each saved submission. UTF-8 "
            "files contain text. Other declared files use base64. The record "
            "keeps a SHA-256 for each omitted declared file and the full "
            "scorer digest. The private raw repository keeps all bytes. "
            "Undeclared scratch files are absent. Raw event "
            "logs, tool requests, prompts, evaluator records, and local paths "
            "are absent."
        ),
        "run_count": len(records),
        "records": records,
    }
