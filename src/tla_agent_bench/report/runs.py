"""One reader for the `run.json` records that a run mode writes.

Two aggregators used to walk `run.json` with their own termination set and
their own eligibility rule. The rules disagreed, so the same result directory
could report two different eligible counts. The rule lives here now.

A run mode writes one `run.json` for each slot, but a frozen evaluation ships
one consolidated record file instead, because the raw result trees are large
and hold private evaluator output. `load_records` reads either shape. It
normalizes the consolidated shape into the `run.json` field names first, so
both paths reach `_settle_eligibility` and neither path can invent a second
eligibility rule.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..executor import LIMIT_TERMINATIONS

#: Terminations that stop the agent at a declared budget. `wall_time` is the
#: old spelling and stays readable for records that earlier runs wrote.
RESOURCE_TERMINATIONS = frozenset(LIMIT_TERMINATIONS | {"wall_time"})


def read_json(path: Path) -> dict[str, Any]:
    """Read one JSON object, or raise a message that names the file."""

    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON record {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def _settle_eligibility(payload: dict[str, Any]) -> dict[str, Any]:
    """Apply the one eligibility rule to one record, in place.

    A record that predates the eligibility fields gets them derived here. A
    run that ended for any other reason is ineligible and cannot claim a pass.
    """

    reason = payload.get("termination_reason")
    limit_termination = reason in RESOURCE_TERMINATIONS
    if "official_pass" not in payload:
        normal_eligible = (
            payload.get("exit_code") == 0
            and payload.get("agent_completed")
            and payload.get("usage_verified")
            and reason == "completed"
        )
        payload["eligible_for_official_score"] = bool(
            limit_termination or normal_eligible
        )
        score = payload.get("score")
        payload["official_pass"] = bool(
            normal_eligible
            and payload.get("budget_compliant")
            and payload.get("submission_valid")
            and isinstance(score, dict)
            and score.get("passed")
        )
    if reason != "completed" and not limit_termination:
        payload["eligible_for_official_score"] = False
        payload["official_pass"] = None
    return payload


def load_run_records(root: Path) -> list[dict[str, Any]]:
    """Read every `run.json` below `root` and settle its eligibility."""

    runs: list[dict[str, Any]] = []
    for path in sorted(root.rglob("run.json")):
        payload = _settle_eligibility(read_json(path))
        payload["_path"] = str(path)
        runs.append(payload)
    return runs


def _normalize_frozen_record(record: dict[str, Any], source: Path) -> dict[str, Any]:
    """Give one consolidated record the `run.json` field names.

    The consolidated shape records `scored` where a run mode records
    `submission_valid`. A run that reached no score shipped a package the
    validator rejected, so it is a failed attempt and not a missing
    measurement. Naming it here, and not in an aggregator, keeps the
    denominator the same on both paths.
    """

    gates = record.get("gates") or {}
    scored = bool(record.get("scored"))
    payload: dict[str, Any] = {
        "agent": record.get("agent", record.get("model")),
        "model": record.get("model"),
        "task_id": record.get("task"),
        "run_seed": record.get("seed"),
        "cohort": record.get("cohort"),
        "termination_reason": record.get("termination"),
        "exit_code": 0,
        "agent_completed": True,
        "usage_verified": True,
        "budget_compliant": True,
        "submission_valid": scored,
        "tool_calls": record.get("tool_calls"),
        "duration_seconds": record.get("duration_seconds"),
        "score": {"passed": bool(record.get("passed")), "gates": gates} if scored else None,
        "_path": str(source),
    }
    return _settle_eligibility(payload)


def load_frozen_records(path: Path) -> list[dict[str, Any]]:
    """Read one consolidated evaluation record file.

    The file holds a `runs` list. Every entry becomes a record with the same
    field names and the same settled eligibility as a `run.json` record.
    """

    payload = read_json(path)
    records = payload.get("runs")
    if not isinstance(records, list):
        raise ValueError(f"expected a 'runs' list: {path}")
    return [_normalize_frozen_record(record, path) for record in records]


def load_records(source: Path) -> list[dict[str, Any]]:
    """Read either a result root or one consolidated record file."""

    if source.is_dir():
        return load_run_records(source)
    if source.is_file():
        return load_frozen_records(source)
    raise ValueError(f"no run records at {source}")
