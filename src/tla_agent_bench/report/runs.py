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

from ..executor import (
    LIMIT_TERMINATIONS,
    AgentLimits,
    accounting_budget_compliant,
)
from ..run.records import read_eval_records, submission_dir, submission_digest

#: Terminations that stop the agent at a declared budget. `wall_time` is the
#: old spelling and stays readable for records that earlier runs wrote.
RESOURCE_TERMINATIONS = frozenset(LIMIT_TERMINATIONS | {"wall_time"})


def normalize_check_verdicts(raw_checks: Any) -> dict[str, bool]:
    """Normalize archived and current redacted check shapes.

    Consolidated pilot records store a mapping from a public check name to a
    Boolean or verdict string. The current evaluator stores a list of redacted
    check records. Both formats are public, and both must produce the same
    aggregate.
    """

    if isinstance(raw_checks, dict):
        return {
            str(name): (
                value
                if isinstance(value, bool)
                else str(value).casefold() == "pass"
            )
            for name, value in raw_checks.items()
        }
    if isinstance(raw_checks, list):
        checks: dict[str, bool] = {}
        for item in raw_checks:
            if not isinstance(item, dict) or not isinstance(item.get("check"), str):
                continue
            passed = item.get("passed")
            checks[item["check"]] = (
                passed
                if isinstance(passed, bool)
                else str(item.get("verdict", "")).casefold() == "pass"
            )
        return checks
    return {}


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
    normal_eligible = (
        payload.get("exit_code") == 0
        and payload.get("agent_completed")
        and payload.get("usage_verified")
        and reason == "completed"
    )
    if isinstance(payload.get("limits"), dict):
        limits = AgentLimits.model_validate(payload["limits"])
        payload["budget_compliant"] = accounting_budget_compliant(
            duration_seconds=float(payload.get("duration_seconds") or 0),
            tokens_used=int(payload.get("tokens_used") or 0),
            tool_calls=int(payload.get("tool_calls") or 0),
            termination_reason=str(reason),
            limits=limits,
        )
    if "eligible_for_official_score" not in payload:
        payload["eligible_for_official_score"] = bool(
            limit_termination or normal_eligible
        )
    if "official_pass" not in payload:
        score = payload.get("score")
        payload["official_pass"] = bool(
            normal_eligible
            and payload.get("budget_compliant")
            and payload.get("submission_valid")
            and isinstance(score, dict)
            and score.get("passed")
        )
    if (
        "budget_compliant" in payload
        and not payload.get("budget_compliant")
        and payload.get("official_pass") is True
    ):
        payload["official_pass"] = False
    if payload.get("evaluator_error") or (
        reason != "completed" and not limit_termination
    ):
        payload["eligible_for_official_score"] = False
        payload["official_pass"] = None
    return payload


def generation_eligible(payload: dict[str, Any]) -> bool:
    """Return the eligibility result before the evaluator runs.

    The evaluator can later exclude a generated submission because of an
    infrastructure error. That exclusion does not change the generation
    checkpoint. The checkpoint records whether the agent produced a terminal
    attempt that the scoring stage could receive.
    """

    reason = payload.get("termination_reason")
    return bool(
        reason in RESOURCE_TERMINATIONS
        or (
            payload.get("exit_code") == 0
            and payload.get("agent_completed")
            and payload.get("usage_verified")
            and reason == "completed"
        )
    )


def load_run_records(root: Path) -> list[dict[str, Any]]:
    """Read each direct run record below `root` and settle eligibility."""

    runs: list[dict[str, Any]] = []
    for path in sorted(root.glob("*/run.json")):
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

    checks = normalize_check_verdicts(record.get("checks"))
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
        "submission_error": record.get("submission_error"),
        "tokens_used": record.get("tokens_used"),
        "tool_calls": record.get("tool_calls"),
        "duration_seconds": record.get("duration_seconds"),
        "score": {"passed": passed, "checks": checks}
        if scored
        else None,
        "_path": str(source),
    }
    for name in (
        "eligible_for_official_score",
        "reasoning_effort",
        "token_enforcement",
        "cli_version",
        "evaluator_image",
        "limits",
        "category",
        "difficulty",
        "domain",
        "has_liveness",
    ):
        if name in record:
            payload[name] = record[name]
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


def _public_saved_record(run: dict[str, Any]) -> dict[str, Any]:
    """Return the public, consolidated form of one scored run."""

    score = run.get("score")
    checks = (
        normalize_check_verdicts(score.get("checks"))
        if isinstance(score, dict)
        else {}
    )
    record: dict[str, Any] = {
        "model": run.get("model"),
        "agent": run.get("agent"),
        "task": run.get("task_id"),
        "seed": run.get("run_seed"),
        "termination": run.get("termination_reason"),
        "tokens_used": run.get("tokens_used"),
        "tool_calls": run.get("tool_calls"),
        "duration_seconds": run.get("duration_seconds"),
        "budget_compliant": run.get("budget_compliant"),
        "reasoning_effort": run.get("reasoning_effort"),
        "token_enforcement": run.get("token_enforcement"),
        "cli_version": run.get("cli_version"),
        "limits": run.get("limits"),
        "submission_valid": run.get("submission_valid"),
        "eligible_for_official_score": run.get("eligible_for_official_score"),
        "official_pass": run.get("official_pass"),
        "evaluator_error": (
            "evaluator infrastructure error" if run.get("evaluator_error") else None
        ),
        "evaluator_image": run.get("evaluator_image"),
        "submission_error": (
            "submission validation error" if run.get("submission_error") else None
        ),
        "checks": {
            name: "pass" if passed else "fail"
            for name, passed in sorted(checks.items())
        },
    }
    for name in ("category", "cohort", "difficulty", "domain", "has_liveness"):
        if name in run:
            record[name] = run[name]
    if isinstance(score, dict):
        for source, destination in (
            ("task_digest", "task_digest"),
            ("submission_digest", "submission_digest"),
            ("evaluator_version", "evaluator_version"),
        ):
            if score.get(source) is not None:
                record[destination] = score[source]
    return record


def export_generation_checkpoint(sources: list[Path]) -> dict[str, Any]:
    """Return privacy-safe generation records before official scoring.

    The checkpoint keeps the fields that support generation and resource-use
    analysis. It does not copy paths, event logs, prompts, stderr, tool output,
    submission text, or evaluator records.
    """

    runs = [
        run
        for source in sources
        for run in load_run_records(source.resolve())
    ]
    identities = [
        (
            str(run.get("agent")),
            str(run.get("model")),
            str(run.get("task_id")),
            int(run.get("run_seed") or 0),
        )
        for run in runs
    ]
    if len(identities) != len(set(identities)):
        raise ValueError(
            "cannot checkpoint duplicate agent-model-task-seed records"
        )

    records: list[dict[str, Any]] = []
    for identity, run in sorted(
        zip(identities, runs, strict=True), key=lambda item: item[0]
    ):
        record: dict[str, Any] = {
            "agent": identity[0],
            "model": identity[1],
            "task": identity[2],
            "seed": identity[3],
            "termination": run.get("termination_reason"),
            "exit_code": run.get("exit_code"),
            "agent_completed": run.get("agent_completed"),
            "usage_verified": run.get("usage_verified"),
            "tokens_used": run.get("tokens_used"),
            "tool_calls": run.get("tool_calls"),
            "duration_seconds": run.get("duration_seconds"),
            "budget_compliant": run.get("budget_compliant"),
            "submission_valid": run.get("submission_valid"),
            "eligible_for_official_score": generation_eligible(run),
            "submission_error": (
                "submission validation error"
                if run.get("submission_error")
                else None
            ),
        }
        for name in (
            "started_at",
            "finished_at",
            "reasoning_effort",
            "token_enforcement",
            "cli_version",
            "limits",
            "sandbox_profile",
            "category",
            "difficulty",
            "domain",
            "has_liveness",
        ):
            if name in run:
                record[name] = run[name]
        records.append(record)

    return {
        "schema_version": "1.0",
        "kind": "clean_evaluation_generation_checkpoint",
        "note": (
            "One privacy-safe generation record for each terminal attempt "
            "that is currently in a clean result root. Raw paths, prompts, "
            "event logs, stderr, tool output, submission text, and evaluator "
            "records are absent. Replaced attempts move to the separate "
            "generation retry artifact."
        ),
        "run_count": len(records),
        "eligible_run_count": sum(
            record["eligible_for_official_score"] is True
            for record in records
        ),
        "records": records,
    }


def export_saved_records(sources: list[Path], destination: Path) -> dict[str, Any]:
    """Write one deterministic public record from scored result roots.

    The command refuses a generation-only record. A missing score with no
    evaluator or submission error means that the official scoring stage has
    not processed that run.
    """

    runs = [
        run
        for source in sources
        for run in load_run_records(source.resolve())
    ]
    pending = [
        str(run.get("run_id") or run.get("_path"))
        for run in runs
        if run.get("score") is None
        and not run.get("evaluator_error")
        and not run.get("submission_error")
    ]
    if pending:
        raise ValueError(
            f"cannot export {len(pending)} generation-only run records"
        )

    identities = [
        (
            str(run.get("agent")),
            str(run.get("model")),
            str(run.get("task_id")),
            int(run.get("run_seed") or 0),
        )
        for run in runs
    ]
    if len(identities) != len(set(identities)):
        raise ValueError("cannot export duplicate agent-model-task-seed records")

    ordered = [
        _public_saved_record(run)
        for _, run in sorted(
            zip(identities, runs, strict=True), key=lambda item: item[0]
        )
    ]
    payload = {
        "schema_version": "1.1",
        "kind": "scored_evaluation_run_records",
        "note": (
            "One public record for each scored run. Raw workspaces, event logs, "
            "and private evaluator diagnostics are not redistributed."
        ),
        "run_count": len(ordered),
        "runs": ordered,
    }
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return payload
