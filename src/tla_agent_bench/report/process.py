"""Extract privacy-safe process evidence from public generation traces.

The generation trace contains prompts, commands, candidate fragments, and
temporary paths. None of that text belongs in a public result. This module
counts a small set of declared events. It returns one count-only record for
each run and aggregates that are derived from those records.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import median
from typing import Any, Iterable

from ..evaluator import Check
from .runs import normalize_check_verdicts, read_json


_SANY = re.compile(r"(?:^|\W)run-sany(?:\W|$)")
_TLC = re.compile(r"(?:^|\W)run-tlc(?:\W|$)")
_ALTERNATE_CONFIG = re.compile(
    r"(?:^|[/\s])(?!(?:Solution)\.cfg(?:$|[\s'\";]))"
    r"[A-Za-z0-9_.-]+\.cfg(?:$|[\s'\";])"
)
_DIAGNOSTIC_VARIANT = re.compile(
    r"\b(?:probe|stress|negative|broken|bad)[A-Za-z0-9_.-]*\b",
    re.IGNORECASE,
)
_BACKGROUND_SHELL = re.compile(r"(?:^|[;\n])[^;\n]+&\s*(?:$|[;\n])")
_TOOL_TIMEOUT_MARKERS = (
    "TLA tool request service timed out",
    "TLA tool container timed out",
)


FEATURE_NAMES = (
    "shell_commands",
    "sany_calls",
    "tlc_calls",
    "alternate_config_tlc_calls",
    "diagnostic_variant_commands",
    "background_shell_commands",
    "parallel_tool_batches",
    "solution_change_events",
    "tool_timeout_events",
    "rate_limit_events",
    "permission_denials",
    "trace_parse_errors",
)
CHECK_ORDER = tuple(check.value for check in Check)
PROCESS_IDENTITY_KEYS = ("agent", "model", "task", "seed")
PROCESS_RECORD_KEYS = {
    *PROCESS_IDENTITY_KEYS,
    "outcome",
    "failure_signature",
    "submission_valid",
    "submission_error_category",
    "trace_complete",
    *FEATURE_NAMES,
}


def _commands_and_events(
    event_log: Path,
) -> tuple[list[str], dict[str, int]]:
    commands: list[str] = []
    counts = {name: 0 for name in FEATURE_NAMES}
    active_codex_commands = 0
    for line in event_log.read_text(
        encoding="utf-8", errors="replace"
    ).splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            counts["trace_parse_errors"] += 1
            continue
        if not isinstance(event, dict):
            counts["trace_parse_errors"] += 1
            continue
        event_type = event.get("type")
        tool_timeout_event = False
        if event_type == "rate_limit_event":
            counts["rate_limit_events"] += 1
        if event_type == "result":
            denials = event.get("permission_denials")
            if isinstance(denials, list):
                counts["permission_denials"] += len(denials)

        item = event.get("item")
        if (
            event_type == "item.started"
            and isinstance(item, dict)
            and item.get("type") == "command_execution"
        ):
            if active_codex_commands:
                counts["parallel_tool_batches"] += 1
            active_codex_commands += 1
        if (
            event_type == "item.completed"
            and isinstance(item, dict)
            and item.get("type") == "command_execution"
            and isinstance(item.get("command"), str)
        ):
            commands.append(item["command"])
            output = item.get("aggregated_output")
            tool_timeout_event = isinstance(output, str) and any(
                marker in output for marker in _TOOL_TIMEOUT_MARKERS
            )
            active_codex_commands = max(active_codex_commands - 1, 0)
        if (
            event_type == "item.completed"
            and isinstance(item, dict)
            and item.get("type") == "file_change"
        ):
            changes = item.get("changes")
            if isinstance(changes, list) and any(
                isinstance(change, dict)
                and Path(str(change.get("path", ""))).name == "Solution.tla"
                for change in changes
            ):
                counts["solution_change_events"] += 1

        message = event.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            counts["tool_timeout_events"] += int(tool_timeout_event)
            continue
        tool_timeout_event = tool_timeout_event or any(
            isinstance(block, dict)
            and block.get("type") == "tool_result"
            and any(
                marker in json.dumps(block.get("content"))
                for marker in _TOOL_TIMEOUT_MARKERS
            )
            for block in content
        )
        counts["tool_timeout_events"] += int(tool_timeout_event)
        tool_blocks = [
            block
            for block in content
            if isinstance(block, dict) and block.get("type") == "tool_use"
        ]
        if len(tool_blocks) > 1:
            counts["parallel_tool_batches"] += 1
        for block in tool_blocks:
            tool = block.get("name")
            inputs = block.get("input")
            if not isinstance(inputs, dict):
                continue
            if tool == "Bash" and isinstance(inputs.get("command"), str):
                commands.append(inputs["command"])
            if tool in {"Write", "Edit"}:
                path = inputs.get("file_path")
                if isinstance(path, str) and Path(path).name == "Solution.tla":
                    counts["solution_change_events"] += 1

    counts["shell_commands"] = len(commands)
    for command in commands:
        counts["sany_calls"] += int(bool(_SANY.search(command)))
        is_tlc = bool(_TLC.search(command))
        counts["tlc_calls"] += int(is_tlc)
        counts["alternate_config_tlc_calls"] += int(
            is_tlc and bool(_ALTERNATE_CONFIG.search(command))
        )
        counts["diagnostic_variant_commands"] += int(
            bool(_DIAGNOSTIC_VARIANT.search(command))
        )
        counts["background_shell_commands"] += int(
            bool(_BACKGROUND_SHELL.search(command))
        )
    return commands, counts


def trace_features(event_log: Path) -> dict[str, int]:
    """Return counts only. Discard all trace text before return."""

    _, counts = _commands_and_events(event_log)
    return counts


def _safe_event_log(run_dir: Path, record: dict[str, Any]) -> Path:
    value = record.get("event_log")
    if not isinstance(value, str) or not value:
        raise ValueError(f"run record does not name an event log: {run_dir.name}")
    path = Path(value)
    if path.is_absolute():
        raise ValueError(f"run event log is absolute: {run_dir.name}")
    resolved = (run_dir / path).resolve()
    try:
        resolved.relative_to(run_dir.resolve())
    except ValueError as exc:
        raise ValueError(
            f"run event log escapes its directory: {run_dir.name}"
        ) from exc
    if not resolved.is_file():
        raise ValueError(f"run event log is missing: {run_dir.name}")
    return resolved


def _outcome(record: dict[str, Any]) -> str:
    if record.get("eligible_for_official_score") is False:
        return "ineligible"
    if record.get("official_pass") is True:
        return "passed"
    if record.get("score") is not None or record.get("submission_error"):
        return "failed"
    return "pending_score"


def _failure_signature(record: dict[str, Any]) -> str:
    if record.get("eligible_for_official_score") is False:
        return "ineligible"
    if record.get("submission_error"):
        return "no_check_reached"
    score = record.get("score")
    if not isinstance(score, dict):
        return "pending_score"
    checks = normalize_check_verdicts(score.get("checks"))
    if not checks:
        return (
            "passed_every_check"
            if record.get("official_pass") is True
            else "no_check_reached"
        )
    failed = [name for name in CHECK_ORDER if not checks.get(name, False)]
    return "__".join(failed) if failed else "passed_every_check"


def _submission_error_category(record: dict[str, Any]) -> str | None:
    message = record.get("submission_error")
    if not isinstance(message, str) or not message:
        return None
    normalized = message.casefold()
    for marker, category in (
        ("undeclared files:", "undeclared_files"),
        ("unsupported submission files:", "unsupported_files"),
        ("missing", "missing_required_file"),
        ("symlink", "unsafe_symlink"),
        ("exceeds", "size_limit"),
    ):
        if marker in normalized:
            return category
    return "other_validation_error"


def _summary(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    values = list(records)
    summary: dict[str, Any] = {"runs": len(values)}
    for name in FEATURE_NAMES:
        feature_values = [int(record[name]) for record in values]
        summary[name] = {
            "total": sum(feature_values),
            "median_per_run": (
                float(median(feature_values)) if feature_values else None
            ),
            "runs_with_event": sum(value > 0 for value in feature_values),
        }
    summary["submission_invalid_runs"] = sum(
        record.get("submission_valid") is False for record in values
    )
    categories: dict[str, int] = defaultdict(int)
    for record in values:
        category = record.get("submission_error_category")
        if isinstance(category, str):
            categories[category] += 1
    summary["submission_error_categories"] = dict(sorted(categories.items()))
    return summary


def aggregate_process_records(
    records: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Return deterministic aggregates for privacy-safe per-run records."""

    values = list(records)
    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_outcome: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_model_outcome: dict[
        str, dict[str, list[dict[str, Any]]]
    ] = defaultdict(lambda: defaultdict(list))
    by_failure_signature: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_model_failure_signature: dict[
        str, dict[str, list[dict[str, Any]]]
    ] = defaultdict(lambda: defaultdict(list))
    for record in values:
        by_model[record["model"]].append(record)
        by_outcome[record["outcome"]].append(record)
        by_model_outcome[record["model"]][record["outcome"]].append(record)
        signature = record["failure_signature"]
        by_failure_signature[signature].append(record)
        by_model_failure_signature[record["model"]][signature].append(record)
    return {
        "overall": _summary(values),
        "by_model": {
            name: _summary(group)
            for name, group in sorted(by_model.items())
        },
        "by_outcome": {
            name: _summary(group)
            for name, group in sorted(by_outcome.items())
        },
        "by_model_outcome": {
            model: {
                outcome: _summary(group)
                for outcome, group in sorted(outcomes.items())
            }
            for model, outcomes in sorted(by_model_outcome.items())
        },
        "by_failure_signature": {
            signature: _summary(group)
            for signature, group in sorted(by_failure_signature.items())
        },
        "by_model_failure_signature": {
            model: {
                signature: _summary(group)
                for signature, group in sorted(signatures.items())
            }
            for model, signatures in sorted(
                by_model_failure_signature.items()
            )
        },
    }


def analyze_agent_process(result_roots: list[Path]) -> dict[str, Any]:
    """Return per-run counts and aggregates without raw event content."""

    records: list[dict[str, Any]] = []
    for root in result_roots:
        resolved = root.resolve()
        for path in sorted(resolved.glob("*/run.json")):
            record = read_json(path)
            features = trace_features(_safe_event_log(path.parent, record))
            records.append(
                {
                    **features,
                    "agent": str(record.get("agent")),
                    "model": str(record.get("model")),
                    "task": str(record.get("task_id")),
                    "seed": int(record.get("run_seed") or 0),
                    "outcome": _outcome(record),
                    "failure_signature": _failure_signature(record),
                    "submission_valid": record.get("submission_valid"),
                    "submission_error_category": (
                        _submission_error_category(record)
                    ),
                    "trace_complete": (
                        features["trace_parse_errors"] == 0
                    ),
                }
            )
    records.sort(
        key=lambda record: tuple(
            record[name] for name in PROCESS_IDENTITY_KEYS
        )
    )
    return {
        "schema_version": "1.3",
        "kind": "privacy_safe_agent_process_evidence",
        "note": (
            "The per-run records and aggregates contain counts only. They "
            "contain no prompt, command, candidate fragment, event text, "
            "or local path. A record with trace_complete=false contains "
            "lower-bound event counts and is excluded from process-feature "
            "contrasts."
        ),
        "feature_rules": {
            "sany_calls": "shell commands that invoke run-sany",
            "tlc_calls": "shell commands that invoke run-tlc",
            "alternate_config_tlc_calls": (
                "run-tlc commands that name a configuration other than "
                "Solution.cfg"
            ),
            "diagnostic_variant_commands": (
                "shell commands with a probe, stress, negative, broken, "
                "or bad marker"
            ),
            "background_shell_commands": (
                "shell commands that contain a background job"
            ),
            "parallel_tool_batches": (
                "provider events that start overlapping commands or request "
                "more than one tool in one assistant event"
            ),
            "solution_change_events": (
                "write or edit events that name Solution.tla"
            ),
            "tool_timeout_events": (
                "tool-result events that report the fixed agent tool "
                "request or container timeout"
            ),
        },
        "run_records": records,
        **aggregate_process_records(records),
    }


def complete_agent_process_aggregate(
    payload: dict[str, Any], *, expected_runs: int | None = None
) -> bool:
    """Return true only for complete, settled per-run process evidence."""

    overall = payload.get("overall")
    outcomes = payload.get("by_outcome")
    records = payload.get("run_records")
    if (
        not isinstance(overall, dict)
        or not isinstance(outcomes, dict)
        or not isinstance(records, list)
    ):
        return False
    if overall.get("runs") != len(records):
        return False
    if expected_runs is not None and len(records) != expected_runs:
        return False
    identities: set[tuple[Any, ...]] = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != PROCESS_RECORD_KEYS:
            return False
        identity = tuple(record.get(name) for name in PROCESS_IDENTITY_KEYS)
        if identity in identities:
            return False
        identities.add(identity)
    parse_errors = overall.get("trace_parse_errors")
    if not isinstance(parse_errors, dict):
        return False
    parse_error_total = 0
    for record in records:
        errors = record.get("trace_parse_errors")
        if isinstance(errors, bool) or not isinstance(errors, int) or errors < 0:
            return False
        if record.get("trace_complete") is not (errors == 0):
            return False
        parse_error_total += errors
    if parse_errors.get("total") != parse_error_total:
        return False
    return not any(
        isinstance(outcomes.get(name), dict)
        and outcomes[name].get("runs", 0)
        for name in ("pending_score", "ineligible")
    )
