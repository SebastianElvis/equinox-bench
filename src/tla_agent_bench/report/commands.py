"""Command-line commands that export the public record set.

One scored campaign leaves private result roots. These commands read those
roots and write the privacy-safe records that `tlaanalysis` then reads. The
parser sits beside the modules that it drives. Nothing here renders a figure
or a table.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .audit import audit_clean_evaluation
from .insights import analyze_agent_behavior
from .plan import add_arguments as add_plan_arguments, run as complete_plan
from .process import analyze_agent_process, complete_agent_process_aggregate
from .retries import export_generation_retries
from .runs import export_generation_checkpoint
from .submissions import export_agent_submissions


#: `audit-evaluation` reads one exported record for each of these options.
AUDIT_INPUTS = (
    "plan",
    "tasks",
    "generation-checkpoint",
    "runs",
    "submissions",
    "retries",
    "summary",
    "findings",
    "process",
    "insights",
    "positive-controls",
    "negative-controls",
)


def _read_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def _write(path: Path, payload: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return 0


def _short(payload: dict[str, Any], expected: int | None, noun: str) -> bool:
    """Report whether the export holds a run count other than the expected one."""

    if expected is None or payload["run_count"] == expected:
        return False
    print(f"expected {expected} {noun}, found {payload['run_count']}")
    return True


def _checkpoint(args: argparse.Namespace) -> int:
    payload = export_generation_checkpoint(args.results)
    if _short(payload, args.expected_runs, "generation records"):
        return 2
    if args.require_all_eligible and payload["eligible_run_count"] != payload["run_count"]:
        print(
            f"{payload['run_count'] - payload['eligible_run_count']} "
            "generation records are not eligible"
        )
        return 2
    return _write(args.output, payload)


def _submissions(args: argparse.Namespace) -> int:
    payload = export_agent_submissions(args.results)
    if _short(payload, args.expected_runs, "submissions"):
        return 2
    return _write(args.output, payload)


def _retries(args: argparse.Namespace) -> int:
    return _write(args.output, export_generation_retries(args.quarantine, args.results))


def _process(args: argparse.Namespace) -> int:
    if args.expected_runs is not None and not args.require_settled:
        raise ValueError("--expected-runs requires --require-settled")
    payload = analyze_agent_process(args.results)
    if args.output is None:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        _write(args.output, payload)
    if args.require_settled and not complete_agent_process_aggregate(
        payload, expected_runs=args.expected_runs
    ):
        return 2
    return 0


def _behavior(args: argparse.Namespace) -> int:
    return _write(
        args.output,
        analyze_agent_behavior(
            _read_object(args.runs),
            _read_object(args.process),
            expected_attempts=args.expected_attempts,
        ),
    )


def _audit(args: argparse.Namespace) -> int:
    try:
        result = audit_clean_evaluation(
            **{
                f"{name.replace('-', '_')}_path": getattr(args, name.replace("-", "_"))
                for name in AUDIT_INPUTS
            }
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        return 2
    return _write(args.output, result)


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def add_commands(sub: argparse._SubParsersAction) -> None:
    """Register every record-export command on the `tlabench` parser."""

    checkpoint = sub.add_parser(
        "export-generation-checkpoint",
        help="write a privacy-safe checkpoint for terminal generation attempts",
    )
    checkpoint.add_argument("results", type=Path, nargs="+")
    checkpoint.add_argument("--output", type=Path, required=True)
    checkpoint.add_argument("--expected-runs", type=_positive_int)
    checkpoint.add_argument("--require-all-eligible", action="store_true")
    checkpoint.set_defaults(run=_checkpoint)

    submissions = sub.add_parser(
        "export-agent-submissions",
        help="write exact agent submissions without trace or workspace content",
    )
    submissions.add_argument("results", type=Path, nargs="+")
    submissions.add_argument("--output", type=Path, required=True)
    submissions.add_argument("--expected-runs", type=_positive_int)
    submissions.set_defaults(run=_submissions)

    retries = sub.add_parser(
        "export-generation-retries",
        help="write privacy-safe records for replaced generation attempts",
    )
    retries.add_argument("results", type=Path, nargs="+")
    retries.add_argument("--quarantine", type=Path, required=True)
    retries.add_argument("--output", type=Path, required=True)
    retries.set_defaults(run=_retries)

    process = sub.add_parser(
        "export-agent-process",
        help="write privacy-safe per-run and aggregate trace features",
    )
    process.add_argument("results", type=Path, nargs="+")
    process.add_argument("--output", type=Path)
    process.add_argument("--require-settled", action="store_true")
    process.add_argument("--expected-runs", type=_positive_int)
    process.set_defaults(run=_process)

    behavior = sub.add_parser(
        "analyze-agent-behavior",
        help="write descriptive findings from public score and process evidence",
    )
    behavior.add_argument("--runs", type=Path, required=True)
    behavior.add_argument("--process", type=Path, required=True)
    behavior.add_argument("--output", type=Path, required=True)
    behavior.add_argument("--expected-attempts", type=_positive_int, default=3)
    behavior.set_defaults(run=_behavior)

    audit = sub.add_parser(
        "audit-evaluation",
        help="cross-check every public artifact of one scored campaign",
    )
    for name in AUDIT_INPUTS:
        audit.add_argument(f"--{name}", type=Path, required=True)
    audit.add_argument("--output", type=Path, required=True)
    audit.set_defaults(run=_audit)

    plan = sub.add_parser(
        "complete-evaluation-plan",
        help="mark the evaluation plan complete after its artifact audit passes",
    )
    add_plan_arguments(plan)
    plan.set_defaults(run=complete_plan)
