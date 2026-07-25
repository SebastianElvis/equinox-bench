"""One reader for the `run.json` records that a run mode writes.

Two aggregators used to walk `run.json` with their own termination set and
their own eligibility rule. The rules disagreed, so the same result directory
could report two different eligible counts. The rule lives here now.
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


def load_run_records(root: Path) -> list[dict[str, Any]]:
    """Read every `run.json` below `root` and settle its eligibility.

    A record that predates the eligibility fields gets them derived here. A
    run that ended for any other reason is ineligible and cannot claim a pass.
    """

    runs: list[dict[str, Any]] = []
    for path in sorted(root.rglob("run.json")):
        payload = read_json(path)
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
