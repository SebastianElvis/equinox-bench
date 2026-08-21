"""Export privacy-safe evidence for replaced generation attempts.

The clean evaluation replaces an attempt only when the agent CLI does not
produce an eligible terminal record. The quarantine keeps the raw attempt.
This module publishes its identity, resource counts, and digests without
publishing prompts, event text, stderr, workspaces, or local paths.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from pathlib import Path
from typing import Any

from .runs import generation_eligible, read_json


RETRY_RECORD_KEYS = {
    "agent",
    "agent_completed",
    "attempt",
    "attempt_digest",
    "budget_compliant",
    "cli_version",
    "duration_seconds",
    "exit_code",
    "failure_category",
    "finished_at",
    "model",
    "run_record_digest",
    "seed",
    "task",
    "termination",
    "tokens_used",
    "tool_calls",
    "usage_verified",
}


def _identity(record: dict[str, Any]) -> tuple[str, str, str, int]:
    return (
        str(record.get("agent")),
        str(record.get("model")),
        str(record.get("task_id")),
        int(record.get("run_seed") or 0),
    )


def _file_digest(path: Path) -> str:
    return f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}"


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("quarantined attempt contains a symbolic link")
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def _failure_category(record: dict[str, Any] | None) -> str:
    if record is None:
        return "missing_terminal_record"
    if record.get("termination_reason") == "agent_error":
        return "provider_or_cli_error"
    return "noneligible_generation"


def _final_runs(
    result_roots: list[Path],
) -> dict[str, dict[str, dict[str, Any]]]:
    by_root: dict[str, dict[str, dict[str, Any]]] = {}
    identities: set[tuple[str, str, str, int]] = set()
    for root in result_roots:
        if root.name in by_root:
            raise ValueError("final result root names are not unique")
        runs: dict[str, dict[str, Any]] = {}
        for path in sorted(root.resolve().glob("*/run.json")):
            record = read_json(path)
            run_id = str(record.get("run_id"))
            identity = _identity(record)
            if run_id in runs or identity in identities:
                raise ValueError("final generation identities are not unique")
            if not generation_eligible(record):
                raise ValueError("final replacement generation is not eligible")
            runs[run_id] = record
            identities.add(identity)
        by_root[root.name] = runs
    return by_root


def _matching_run_id(directory_name: str, run_ids: set[str]) -> str:
    matches = [
        run_id
        for run_id in run_ids
        if directory_name == run_id
        or directory_name.startswith(f"{run_id}-")
    ]
    if not matches:
        raise ValueError(
            "quarantined attempt does not match one final run identity"
        )
    return max(matches, key=len)


def _quarantine_configurations(
    quarantine_root: Path,
    configuration_names: set[str],
) -> list[Path]:
    """Return configuration directories from direct or grouped layouts."""

    configurations: list[Path] = []
    for path in sorted(quarantine_root.resolve().iterdir()):
        if path.is_symlink():
            raise ValueError("quarantine contains a symbolic link")
        if not path.is_dir():
            raise ValueError("quarantine root contains an unexpected file")
        if path.name in configuration_names:
            configurations.append(path)
            continue

        category_paths = sorted(path.iterdir())
        if not category_paths:
            raise ValueError("quarantine contains an unknown configuration")
        for configuration_path in category_paths:
            if configuration_path.is_symlink():
                raise ValueError("quarantine contains a symbolic link")
            if not configuration_path.is_dir():
                raise ValueError(
                    "quarantine category contains an unexpected file"
                )
            if configuration_path.name not in configuration_names:
                raise ValueError(
                    "quarantine contains an unknown configuration"
                )
            configurations.append(configuration_path)
    return configurations


def export_generation_retries(
    quarantine_root: Path,
    result_roots: list[Path],
) -> dict[str, Any]:
    """Return deterministic public records for all quarantined attempts."""

    finals = _final_runs(result_roots)
    grouped: dict[
        tuple[str, str, str, int], list[tuple[str, dict[str, Any]]]
    ] = defaultdict(list)
    if quarantine_root.exists():
        for configuration_path in _quarantine_configurations(
            quarantine_root, set(finals)
        ):
            final_records = finals.get(configuration_path.name)
            assert final_records is not None
            for attempt_path in sorted(configuration_path.iterdir()):
                if attempt_path.is_symlink():
                    raise ValueError("quarantined attempt is a symbolic link")
                if not attempt_path.is_dir():
                    raise ValueError(
                        "quarantine configuration contains an unexpected file"
                    )
                run_id = _matching_run_id(
                    attempt_path.name, set(final_records)
                )
                final_record = final_records[run_id]
                record_path = attempt_path / "run.json"
                record = read_json(record_path) if record_path.is_file() else None
                if record is not None:
                    if _identity(record) != _identity(final_record):
                        raise ValueError(
                            "quarantined attempt identity does not match "
                            "its replacement"
                        )
                    if generation_eligible(record):
                        raise ValueError(
                            "quarantine contains an eligible generation"
                        )
                identity = _identity(final_record)
                public = {
                    "agent": identity[0],
                    "model": identity[1],
                    "task": identity[2],
                    "seed": identity[3],
                    "attempt": 0,
                    "failure_category": _failure_category(record),
                    "termination": (
                        record.get("termination_reason")
                        if record is not None
                        else None
                    ),
                    "exit_code": (
                        record.get("exit_code") if record is not None else None
                    ),
                    "agent_completed": (
                        record.get("agent_completed")
                        if record is not None
                        else None
                    ),
                    "usage_verified": (
                        record.get("usage_verified")
                        if record is not None
                        else None
                    ),
                    "budget_compliant": (
                        record.get("budget_compliant")
                        if record is not None
                        else None
                    ),
                    "tokens_used": (
                        record.get("tokens_used")
                        if record is not None
                        else None
                    ),
                    "tool_calls": (
                        record.get("tool_calls")
                        if record is not None
                        else None
                    ),
                    "duration_seconds": (
                        record.get("duration_seconds")
                        if record is not None
                        else None
                    ),
                    "finished_at": (
                        record.get("finished_at")
                        if record is not None
                        else None
                    ),
                    "cli_version": (
                        record.get("cli_version")
                        if record is not None
                        else None
                    ),
                    "attempt_digest": _tree_digest(attempt_path),
                    "run_record_digest": (
                        _file_digest(record_path)
                        if record is not None
                        else None
                    ),
                }
                order = str(public["finished_at"] or attempt_path.name)
                grouped[identity].append((order, public))

    records: list[dict[str, Any]] = []
    for _, attempts in sorted(grouped.items()):
        for number, (_, record) in enumerate(
            sorted(
                attempts,
                key=lambda item: (
                    item[0],
                    str(item[1]["attempt_digest"]),
                ),
            ),
            start=1,
        ):
            record["attempt"] = number
            records.append(record)
    return {
        "schema_version": "1.0",
        "kind": "clean_evaluation_generation_retries",
        "note": (
            "One privacy-safe record for each replaced generation attempt. "
            "Prompts, event text, stderr, workspaces, and paths are absent."
        ),
        "retry_count": len(records),
        "records": records,
    }
