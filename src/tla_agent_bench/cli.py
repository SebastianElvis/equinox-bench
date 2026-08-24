from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .io import dump_json
from .executor import (
    AgentKind,
)
from .report.agents import summarize_agent_runs
from .report.findings import analyze_findings
from .report.pilot import REPORTED_K, format_pilot_summary, summarize_pilot
from .report.runs import export_saved_records
from .run import campaign, finalize, reconcile
from .run.stages import Stage, run_evaluation
from .scored_profile import SCORED_EVALUATOR_PROFILE
from .evaluator import (
    ValidationFailure,
    lint_task_contract,
    redact_result,
    score_in_docker,
    score_task,
    validate_submission,
    validate_task_package,
)
from tla_toolkit.toolchain import TlaToolchain, ToolchainUnavailable


def read_task_set(path: Path) -> list[str]:
    """Read a task list or an experiment plan that contains a task list."""

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid task set {path}: {exc}") from exc
    raw_tasks = payload.get("task_ids") if isinstance(payload, dict) else payload
    if not isinstance(raw_tasks, list) or not raw_tasks:
        raise ValueError(f"expected a nonempty task_ids list in {path}")
    if any(not isinstance(task, str) or not task for task in raw_tasks):
        raise ValueError(f"task IDs must be nonempty strings in {path}")
    tasks = list(raw_tasks)
    if len(tasks) != len(set(tasks)):
        raise ValueError(f"task IDs must be nonempty and unique in {path}")
    return tasks


def _release(args: argparse.Namespace) -> int:
    """Run the release steps up to the one that `--through` names.

    `generation` writes the three generation records that must agree.
    `records` rebuilds every public record. `all` also calibrates the
    controls, renders the analysis records, and completes the plan.
    """

    if args.through == "generation":
        return finalize.run_snapshot(args)
    if args.through == "records":
        return finalize.run(args)
    return campaign.run(args)


#: Every former command name, and the argument list that replaces it.
#: `tlabench` accepts the old name, prints one notice, and runs the new
#: command. Remove this table after the artifact review.
RENAMED_COMMANDS: dict[str, list[str]] = {
    "validate-task": ["validate"],
    "validate-submission": ["validate"],
    "lint-contract": ["validate", "--contract-only"],
    "run-evaluation": ["run"],
    "reconcile-evaluation": ["resume"],
    "export-evaluation": ["export"],
    "summarize-evaluation": ["summarize"],
    "summarize-agent-runs": ["summarize", "--kind", "agents"],
    "analyze-evaluation": ["summarize", "--kind", "task-mix"],
    "finalize-campaign": ["release"],
    "finalize-evaluation": ["release", "--through", "records"],
    "snapshot-generation": ["release", "--through", "generation"],
}

#: Commands that moved to `tlacurator`, and the name they took there. Each one
#: reports whether a task builds, which is a curation question.
MOVED_COMMANDS: dict[str, str] = {
    "run-task-batch": "run-batch",
    "run-task-agent": "run-batch --task-id <id>",
    "evaluate": "evaluate",
    "diagnose-task-candidate": "diagnose-candidate",
    "evaluate-task-behavior": "check-behavior",
}

#: Commands that the pipeline now runs for you. `release` calls each step.
ABSORBED_COMMANDS: tuple[str, ...] = (
    "export-generation-checkpoint",
    "export-agent-submissions",
    "export-generation-retries",
    "export-agent-process",
    "analyze-agent-behavior",
    "audit-evaluation",
    "complete-evaluation-plan",
    "run-agent",
)


def rewrite_command(argv: list[str]) -> list[str]:
    """Replace a former command name, and report the name that replaced it."""

    if not argv:
        return argv
    name = argv[0]
    if name in RENAMED_COMMANDS:
        replacement = RENAMED_COMMANDS[name]
        print(
            f"tlabench: `{name}` is now `{' '.join(replacement)}`",
            file=sys.stderr,
        )
        return replacement + argv[1:]
    if name in MOVED_COMMANDS:
        raise SystemExit(
            f"tlabench: `{name}` moved to `tlacurator {MOVED_COMMANDS[name]}`"
        )
    if name in ABSORBED_COMMANDS:
        raise SystemExit(
            f"tlabench: `{name}` is now one step of `tlabench release`"
        )
    return argv


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tlabench",
        description=(
            "Run the benchmark and evaluate agent output. The commands follow "
            "the paper: validate a task, score one submission against the five "
            "checks G1 to G5, run an experiment, and release its evidence."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser(
        "validate",
        help="validate a task package, and a submission against it",
        description=(
            "Check that a task package is complete and self-consistent. Give a "
            "submission to check it against the task interface as well."
        ),
    )
    validate.add_argument("task", type=Path)
    validate.add_argument("submission", type=Path, nargs="?")
    validate.add_argument(
        "--contract-only",
        action="store_true",
        help="lint the task contract and check nothing else",
    )

    score = sub.add_parser(
        "score",
        help="apply the five checks G1 to G5 to one submission",
        description=(
            "Score one submission against the hidden source module. G1 builds "
            "the package, G2 executes it, G3 requires more than one state, G4 "
            "requires every source behaviour, and G5 forbids any other "
            "behaviour. A submission passes only when all five pass."
        ),
    )
    score.add_argument("task", type=Path)
    score.add_argument("submission", type=Path)
    score.add_argument("--jar", type=Path)
    score.add_argument(
        "--workers", type=int, default=SCORED_EVALUATOR_PROFILE.workers
    )
    score.add_argument(
        "--max-heap-gb",
        type=int,
        default=SCORED_EVALUATOR_PROFILE.java_heap_gb,
    )
    score.add_argument("--output", type=Path)
    score.add_argument("--redacted", action="store_true")
    score.add_argument(
        "--docker",
        action="store_true",
        help="run the evaluator in the network-disabled container",
    )
    score.add_argument("--image", default="tla-agent-bench:local")
    # The source comparison of one task can need more than the shared default.
    # `evaluate` and `run-task-batch` already take this budget, so `score`
    # takes it under the same name and the same default.
    score.add_argument(
        "--behavior-timeout-seconds",
        type=int,
        default=SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds,
    )

    run_eval = sub.add_parser(
        "run",
        help="run one experiment as resumable stages",
        description=(
            "Run an experiment as four stages: plan selects the tasks and "
            "seeds, generate runs the agent, score applies the evaluator, and "
            "report aggregates the measures. Each stage reads what is on disk, "
            "so --from score scores saved output without generating it again."
        ),
    )
    run_eval.add_argument("results", type=Path)
    run_eval.add_argument("--agent", type=AgentKind, choices=list(AgentKind), required=True)
    run_eval.add_argument("--model")
    run_eval.add_argument("--effort")
    run_eval.add_argument("--seed", type=int, action="append", default=[])
    run_eval.add_argument("--task-id", action="append", default=[])
    run_eval.add_argument(
        "--task-set",
        type=Path,
        help="read task IDs from a JSON list or an experiment plan",
    )
    run_eval.add_argument(
        "--k",
        type=int,
        default=REPORTED_K,
        help="attempts required for the report",
    )
    run_eval.add_argument(
        "--from",
        dest="start",
        type=Stage,
        choices=list(Stage),
        default=Stage.PLAN,
        help="first stage to run; earlier stages are skipped, not undone",
    )
    run_eval.add_argument(
        "--through",
        dest="through",
        type=Stage,
        choices=list(Stage),
        default=Stage.REPORT,
        help="last stage to run",
    )
    run_eval.add_argument(
        "--preflight",
        type=int,
        help="run an even sample of this many tasks instead of every task",
    )
    run_eval.add_argument(
        "--generate-jobs",
        type=int,
        help=(
            "agents to run at once; the default seats every run at its full "
            "processor allocation"
        ),
    )
    run_eval.add_argument(
        "--preserve-existing-plan",
        action="store_true",
        help="validate and use plan.json without replacing its task set",
    )
    run_eval.add_argument(
        "--require-behavior-suitability",
        action="store_true",
        help="select only tasks with passing scored-profile control evidence",
    )
    run_eval.add_argument(
        "--no-write-plan",
        action="store_true",
        help="run the selected stages without replacing plan.json",
    )
    run_eval.add_argument(
        "--rescore",
        action="store_true",
        help="run the evaluator again on records that already carry a score",
    )
    run_eval.add_argument("--jar", type=Path)
    run_eval.add_argument(
        "--workers", type=int, default=SCORED_EVALUATOR_PROFILE.workers
    )
    run_eval.add_argument(
        "--behavior-timeout-seconds",
        type=int,
        default=SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds,
        help=(
            "budget for one direction of the source comparison; the source "
            "state graph of a large task needs more than the default"
        ),
    )
    run_eval.add_argument("--evaluator-image", default="tla-agent-bench:local")

    resume = sub.add_parser(
        "resume",
        help="settle every planned run that no record settles yet",
        description=(
            "Read every result root of one experiment, quarantine each planned "
            "run that no record settles, and run the stage that settles it. "
            "Exit non-zero until the run matrix matches the plan."
        ),
    )
    reconcile.add_arguments(resume)
    resume.set_defaults(run=reconcile.run)

    summarize = sub.add_parser(
        "summarize",
        help="report the measures of a finished experiment",
        description=(
            "Read a result root, or one saved record file, and report the "
            "measures. `rates` reports pass@k with a bootstrap interval, "
            "`agents` reports one row for each agent run, and `task-mix` "
            "reports the task-characteristic split."
        ),
    )
    summarize.add_argument(
        "results",
        type=Path,
        help="a result root of run.json records, or one saved record file",
    )
    summarize.add_argument(
        "--kind",
        choices=("rates", "agents", "task-mix"),
        default="rates",
        help="which measure to report (default: rates)",
    )
    summarize.add_argument(
        "--json", action="store_true", help="emit the summary as JSON"
    )
    summarize.add_argument("--bootstrap-replicates", type=int, default=10_000)
    summarize.add_argument(
        "--k", type=int, default=REPORTED_K, help="attempts required for pass@k"
    )
    summarize.add_argument(
        "--task-root", type=Path, default=Path("dataset/tasks"),
        help="task packages, for --kind task-mix",
    )
    summarize.add_argument(
        "--expected-attempts",
        type=int,
        default=3,
        help="planned attempts for each agent and task, for --kind task-mix",
    )

    export_evaluation = sub.add_parser(
        "export",
        help="export result roots as one public record",
        description=(
            "Read every scored result root and write one privacy-safe record. "
            "The record keeps verdicts, counts, and digests. It removes TLC "
            "traces, hidden module names, and private evaluator paths."
        ),
    )
    export_evaluation.add_argument("output", type=Path)
    export_evaluation.add_argument("results", type=Path, nargs="+")

    release = sub.add_parser(
        "release",
        help="build and audit the public evidence for one set of result roots",
        description=(
            "Rebuild every public record from the result roots, calibrate the "
            "controls, audit the record set, and complete the plan. This is "
            "the released evidence that the paper reads."
        ),
    )
    campaign.add_arguments(release)
    release.add_argument(
        "--through",
        choices=("generation", "records", "all"),
        default="all",
        help="last step to run (default: all)",
    )
    # `--through generation` and `--through records` each need one option that
    # the shared campaign options do not carry.
    release.add_argument("--attempts", type=int, default=3)
    release.add_argument(
        "--tasks-only",
        action="store_true",
        help="write only the task set, so the controls can calibrate first",
    )
    release.set_defaults(run=_release)

    return parser


def main(argv: list[str] | None = None) -> int:
    argv = rewrite_command(list(sys.argv[1:] if argv is None else argv))
    args = _parser().parse_args(argv)
    try:
        # `resume` and `release` carry their own handler.
        if hasattr(args, "run"):
            return args.run(args)
        if args.command == "validate":
            if args.contract_only:
                result = lint_task_contract(args.task)
                print(json.dumps(result, indent=2, sort_keys=True))
                return 0 if result["valid"] else 2
            task = validate_task_package(args.task)
            payload = {"valid": True, "task_id": task.task_id}
            if args.submission is not None:
                validate_submission(args.task, args.submission)
                payload["submission"] = str(args.submission)
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "score":
            if args.docker:
                result = score_in_docker(
                    args.task,
                    args.submission,
                    image=args.image,
                    workers=args.workers,
                    behavior_timeout_seconds=args.behavior_timeout_seconds,
                )
                payload = redact_result(result) if args.redacted else result
                text = dump_json(payload, args.output)
                if args.output is None:
                    print(text, end="")
                return 0 if result.get("passed") else 2
            toolchain = TlaToolchain(
                args.jar,
                max_heap_mb=args.max_heap_gb * 1024,
            )
            result = score_task(
                args.task,
                args.submission,
                toolchain,
                workers=args.workers,
                behavior_timeout_seconds=args.behavior_timeout_seconds,
            )
            payload = (
                redact_result(result.model_dump(mode="json"))
                if args.redacted
                else result
            )
            text = dump_json(payload, args.output)
            if args.output is None:
                print(text, end="")
            return 0 if result.passed else 2
        if args.command == "summarize":
            if args.kind == "agents":
                payload = summarize_agent_runs(args.results)
            elif args.kind == "task-mix":
                payload = analyze_findings(
                    args.results,
                    args.task_root,
                    expected_attempts=args.expected_attempts,
                )
            else:
                payload = summarize_pilot(
                    args.results,
                    k=args.k,
                    bootstrap_replicates=args.bootstrap_replicates,
                )
                if not args.json:
                    print(format_pilot_summary(payload))
                    return 0
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "export":
            payload = export_saved_records(args.results, args.output)
            print(
                json.dumps(
                    {"output": str(args.output), "run_count": payload["run_count"]},
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "run":
            if args.task_set is not None and args.task_id:
                raise ValueError("--task-set cannot be combined with --task-id")
            summary = run_evaluation(
                result_root=args.results,
                agent=args.agent,
                model=args.model,
                effort=args.effort,
                seeds=args.seed or None,
                task_ids=(
                    read_task_set(args.task_set)
                    if args.task_set is not None
                    else args.task_id or None
                ),
                start=args.start,
                through=args.through,
                tool_jar=args.jar,
                workers=args.workers,
                evaluator_image=args.evaluator_image,
                rescore=args.rescore,
                behavior_timeout_seconds=args.behavior_timeout_seconds,
                preflight=args.preflight,
                generate_jobs=args.generate_jobs,
                preserve_existing_plan=args.preserve_existing_plan,
                require_behavior_suitability=(
                    args.require_behavior_suitability
                ),
                write_plan=not args.no_write_plan,
                reported_k=args.k,
            )
            print(json.dumps(summary, indent=2, sort_keys=True))
            return 0
    except (ValidationFailure, ValidationError, ToolchainUnavailable, ValueError, OSError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
