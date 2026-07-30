"""One reader for the `run.json` records that a run mode writes.

Two aggregators used to walk `run.json` with their own termination set and
their own eligibility rule. The rules disagreed, so the same result directory
could report two different eligible counts. The rule lives here now.

A run mode writes one `run.json` for each run, but a saved evaluation ships
one consolidated record file instead, because the raw result trees are large
and hold private evaluator output. `load_records` reads either shape. It
normalizes the consolidated shape into the `run.json` field names first, so
both paths reach `_settle_eligibility` and neither path can invent a second
eligibility rule.

This reader also joins the evaluator records that the evaluation stage writes
beside `run.json`. A run mode that applies its evaluator inline still stores
the verdict in the run record, and a deferred batch stores it under `eval/`.
Both layouts reach an aggregator in one shape, so an aggregator never has to
know which stage produced the verdict.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..executor import LIMIT_TERMINATIONS
from ..run.records import read_eval_records, submission_dir, submission_digest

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


def attach_evaluations(run_dir: Path, payload: dict[str, Any]) -> dict[str, Any]:
    """Join the evaluator records beside one run record into that record.

    This reader checks the candidate digest itself. The batch that wrote a
    record cannot see a candidate that changed afterwards, so the check has
    to live at the point that turns a verdict into a number. A record that
    scored a different candidate is marked stale and reaches no score.
    """

    evaluations = read_eval_records(run_dir)
    try:
        digest = submission_digest(submission_dir(run_dir, payload))
    except (OSError, ValueError):
        # The reader cannot say which candidate these records scored, so it
        # scores none of them.
        digest = None
    for record in evaluations.values():
        if digest is None or record.get("submission_sha256") != digest:
            record["stale"] = True
    payload["evaluations"] = evaluations
    return payload


def _settle_eligibility(payload: dict[str, Any]) -> dict[str, Any]:
    """Apply the one eligibility rule to one record, in place.

    A record that predates the eligibility fields gets them derived here. A
    run that ended for any other reason is ineligible and cannot claim a pass.

    A run whose evaluator could not finish is ineligible too. An
    infrastructure failure is not a protocol failure, so that run leaves the
    denominator rather than counting against the candidate.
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
    if payload.get("evaluator_error") or (
        reason != "completed" and not limit_termination
    ):
        payload["eligible_for_official_score"] = False
        payload["official_pass"] = None
    return payload


def load_run_records(root: Path) -> list[dict[str, Any]]:
    """Read every `run.json` below `root` and settle its eligibility."""

    runs: list[dict[str, Any]] = []
    for path in sorted(root.rglob("run.json")):
        payload = _settle_eligibility(attach_evaluations(path.parent, read_json(path)))
        payload["_path"] = str(path)
        runs.append(payload)
    return runs


def _normalize_saved_record(record: dict[str, Any], source: Path) -> dict[str, Any]:
    """Give one consolidated record the `run.json` field names.

    The consolidated shape records `scored` where a run mode records
    `submission_valid`. A run that reached no score shipped a package the
    validator rejected, so it is a failed attempt and not a missing
    measurement. Naming it here, and not in an aggregator, keeps the
    denominator the same on both paths.
    """

    raw_checks = record.get("checks") or {}
    checks = {
        str(name): (
            value if isinstance(value, bool) else str(value).casefold() == "pass"
        )
        for name, value in raw_checks.items()
    }
    scored = bool(record.get("scored", record.get("submission_valid")))
    passed = bool(record.get("passed", record.get("official_pass")))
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
        "budget_compliant": bool(record.get("budget_compliant", True)),
        "submission_valid": scored,
        "evaluator_error": record.get("evaluator_error"),
        "tool_calls": record.get("tool_calls"),
        "duration_seconds": record.get("duration_seconds"),
        "score": {"passed": passed, "checks": checks}
        if scored
        else None,
        "_path": str(source),
    }
    return _settle_eligibility(payload)


def load_saved_records(path: Path) -> list[dict[str, Any]]:
    """Read one consolidated evaluation record file.

    The file holds a `runs` list. Every entry becomes a record with the same
    field names and the same settled eligibility as a `run.json` record.
    """

    payload = read_json(path)
    records = payload.get("runs")
    if not isinstance(records, list):
        raise ValueError(f"expected a 'runs' list: {path}")
    return [_normalize_saved_record(record, path) for record in records]


def load_records(source: Path) -> list[dict[str, Any]]:
    """Read either a result root or one consolidated record file."""

    if source.is_dir():
        return load_run_records(source)
    if source.is_file():
        return load_saved_records(source)
    raise ValueError(f"no run records at {source}")
