"""One reader for the `run.json` records that a run mode writes.

Two aggregators used to walk `run.json` with their own termination set and
their own eligibility rule. The rules disagreed, so the same result directory
could report two different eligible counts. The rule lives here now.

This reader also joins the evaluator records that the evaluation stage writes
beside `run.json`. A run mode that applies its evaluator inline still stores
the verdict in the run record, and a deferred sweep stores it under `eval/`.
Both layouts reach an aggregator in one shape, so an aggregator never has to
know which stage produced the verdict.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..executor import LIMIT_TERMINATIONS
from ..run.artifacts import read_eval_records, submission_dir, submission_digest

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

    This reader checks the candidate digest itself. The sweep that wrote a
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


def load_run_records(root: Path) -> list[dict[str, Any]]:
    """Read every `run.json` below `root` and settle its eligibility.

    A record that predates the eligibility fields gets them derived here. A
    run that ended for any other reason is ineligible and cannot claim a pass.
    """

    runs: list[dict[str, Any]] = []
    for path in sorted(root.rglob("run.json")):
        payload = attach_evaluations(path.parent, read_json(path))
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
        payload["_path"] = str(path)
        runs.append(payload)
    return runs
