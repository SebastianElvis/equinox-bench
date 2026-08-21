from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .dataset import PropertyName
from .io import dump_json
from .models import DatasetPropertyState
from .executor import (
    OFFICIAL_TOKEN_LIMIT,
    OFFICIAL_TOOL_CALL_LIMIT,
    OFFICIAL_WALL_TIME_SECONDS,
    REASONING_EFFORTS,
    REPOSITORY,
    AgentKind,
    AgentLimits,
)
from .report.agents import summarize_agent_runs
from .report.commands import add_commands as add_report_commands
from .report.findings import analyze_findings
from .report.pilot import REPORTED_K, format_pilot_summary, summarize_pilot
from .report.runs import export_saved_records
from .run import campaign, finalize, reconcile
from .run.stages import Stage, run_evaluation
from .scored_profile import SCORED_EVALUATOR_PROFILE
from .tla.probe import (
    DEFAULT_TIMEOUT_SECONDS,
    diagnose_task_candidate,
    pinned_toolchain,
)
from .run.batch import (
    DEFAULT_DATASET_METADATA,
    EvaluatorName,
    execute_task_batch,
    plan_task_batch,
)
from .run.records import EvalKind
from .run.diagnostic import run_task_agent
from .run.evaluate import evaluate_runs
from .run.scored import run_agent
from .tla.behavior import evaluate_task_behavior
from .evaluator import (
    ValidationFailure,
    lint_task_contract,
    redact_result,
    score_in_docker,
    score_task,
    validate_submission,
    validate_task_package,
)
from tla.toolchain import TlaToolchain, ToolchainUnavailable


def parse_seeds(value: str) -> list[int]:
    """Parse a deterministic, de-duplicated comma-separated seed schedule."""

    seeds: list[int] = []
    for raw in value.split(","):
        raw = raw.strip()
        if not raw:
            raise ValueError("--seeds must be a comma-separated list of integers")
        try:
            seed = int(raw)
        except ValueError as exc:
            raise ValueError(f"invalid run seed: {raw}") from exc
        if seed < 1:
            raise ValueError("run seeds must be positive integers")
        if seed not in seeds:
            seeds.append(seed)
    if not seeds:
        raise ValueError("at least one run seed is required")
    return seeds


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


def parse_property_requirements(
    values: list[str],
) -> dict[PropertyName, DatasetPropertyState]:
    """Parse repeated PROPERTY=STATE filters."""

    requirements: dict[PropertyName, DatasetPropertyState] = {}
    for value in values:
        name_text, separator, state_text = value.partition("=")
        if not separator:
            raise ValueError("--require must use PROPERTY=STATE")
        try:
            name = PropertyName(name_text)
        except ValueError as exc:
            raise ValueError(f"unknown dataset property: {name_text}") from exc
        try:
            state = DatasetPropertyState(state_text)
        except ValueError as exc:
            raise ValueError(f"unknown dataset property state: {state_text}") from exc
        if name in requirements and requirements[name] is not state:
            raise ValueError(f"conflicting --require values for {name.value}")
        requirements[name] = state
    return requirements


def _add_agent_selection(parser: argparse.ArgumentParser) -> None:
    """Add the executor selection options that every agent command shares."""

    parser.add_argument(
        "--agent",
        required=True,
        choices=[item.value for item in AgentKind],
    )
    parser.add_argument("--model")
    parser.add_argument(
        "--effort",
        choices=sorted(REASONING_EFFORTS),
        help="reasoning effort for the agent CLI (default: per agent)",
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tlabench")
    sub = parser.add_subparsers(dest="command", required=True)

    add_report_commands(sub)

    # A campaign command spans every result root of one campaign, so it does
    # not fit the single-root stage range of `run-evaluation`.
    for name, add, handler, summary in (
        (
            "reconcile-evaluation",
            reconcile.add_arguments,
            reconcile.run,
            "settle every planned run of a campaign",
        ),
        (
            "snapshot-generation",
            finalize.add_snapshot_arguments,
            finalize.run_snapshot,
            "write the three generation records that must agree",
        ),
        (
            "finalize-evaluation",
            finalize.add_arguments,
            finalize.run,
            "rebuild every public record of a campaign",
        ),
        (
            "finalize-campaign",
            campaign.add_arguments,
            campaign.run,
            "calibrate, rebuild, audit, and complete one campaign",
        ),
    ):
        command = sub.add_parser(name, help=summary)
        add(command)
        command.set_defaults(run=handler)

    validate_task = sub.add_parser("validate-task")
    validate_task.add_argument("task", type=Path)

    validate_sub = sub.add_parser("validate-submission")
    validate_sub.add_argument("task", type=Path)
    validate_sub.add_argument("submission", type=Path)

    lint_contract = sub.add_parser("lint-contract")
    lint_contract.add_argument("task", type=Path)

    score = sub.add_parser("score")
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

    diagnose_candidate = sub.add_parser("diagnose-task-candidate")
    diagnose_candidate.add_argument("manifest", type=Path)
    diagnose_candidate.add_argument("candidate", type=Path)
    diagnose_candidate.add_argument(
        "--root",
        type=Path,
        help="package root containing imported files (defaults to manifest directory)",
    )
    diagnose_candidate.add_argument(
        "--config",
        help="candidate-relative config (default: Solution.cfg when present)",
    )
    diagnose_candidate.add_argument("--jar", type=Path)
    diagnose_candidate.add_argument(
        "--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    diagnose_candidate.add_argument("--output", type=Path)

    behavior_task = sub.add_parser("evaluate-task-behavior")
    behavior_task.add_argument("manifest", type=Path)
    behavior_task.add_argument("wrapper", type=Path)
    behavior_task.add_argument("contract", type=Path)
    behavior_task.add_argument("config", type=Path)
    behavior_task.add_argument(
        "--root",
        type=Path,
        help="task package root (defaults to manifest directory)",
    )
    behavior_task.add_argument("--jar", type=Path)
    behavior_task.add_argument(
        "--timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    behavior_task.add_argument("--output", type=Path)

    run_task_cli_agent = sub.add_parser("run-task-agent")
    run_task_cli_agent.add_argument("manifest", type=Path)
    run_task_cli_agent.add_argument(
        "--root",
        type=Path,
        help="package root containing the prompt (defaults to manifest directory)",
    )
    _add_agent_selection(run_task_cli_agent)
    run_task_cli_agent.add_argument("--run-seed", type=int, default=1)
    run_task_cli_agent.add_argument(
        "--results",
        type=Path,
        default=Path("results/task-agents"),
    )
    run_task_cli_agent.add_argument(
        "--wall-time-seconds",
        type=int,
        default=OFFICIAL_WALL_TIME_SECONDS,
    )
    run_task_cli_agent.add_argument(
        "--token-limit",
        type=int,
        default=OFFICIAL_TOKEN_LIMIT,
    )
    run_task_cli_agent.add_argument(
        "--tool-call-limit",
        type=int,
        default=OFFICIAL_TOOL_CALL_LIMIT,
    )
    run_task_cli_agent.add_argument("--jar", type=Path)
    run_task_cli_agent.add_argument(
        "--evaluator-image",
        default="tla-agent-bench:local",
    )
    run_task_cli_agent.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )

    run_task_batch = sub.add_parser("run-task-batch")
    run_task_batch.add_argument(
        "--metadata",
        type=Path,
        default=REPOSITORY / DEFAULT_DATASET_METADATA,
        help="dataset metadata",
    )
    run_task_batch.add_argument(
        "--require",
        action="append",
        default=[],
        metavar="PROPERTY=STATE",
        help="repeat this option to require dataset property states",
    )
    _add_agent_selection(run_task_batch)
    run_task_batch.add_argument(
        "--seeds",
        default="1",
        help="comma-separated positive run seeds",
    )
    run_task_batch.add_argument("--limit", type=int)
    run_task_batch.add_argument(
        "--shard-count",
        type=int,
        default=1,
        help="split the filtered task list into this many deterministic shards",
    )
    run_task_batch.add_argument(
        "--shard-index",
        type=int,
        default=0,
        help="zero-based deterministic shard to run",
    )
    run_task_batch.add_argument(
        "--task-id",
        action="append",
        default=[],
        help=(
            "select one task from the filtered set; repeat as needed; "
            "--evaluator behavior requires the behavior contract and "
            "configuration files"
        ),
    )
    run_task_batch.add_argument(
        "--results",
        type=Path,
        default=Path("results/task-agents"),
    )
    run_task_batch.add_argument("--dry-run", action="store_true")
    run_task_batch.add_argument(
        "--evaluator",
        choices=[item.value for item in EvaluatorName],
        default=EvaluatorName.SIMPLE.value,
        help="post-generation evaluator profile (default: simple)",
    )
    run_task_batch.add_argument(
        "--wall-time-seconds",
        type=int,
        default=OFFICIAL_WALL_TIME_SECONDS,
    )
    run_task_batch.add_argument(
        "--token-limit",
        type=int,
        default=OFFICIAL_TOKEN_LIMIT,
    )
    run_task_batch.add_argument(
        "--tool-call-limit",
        type=int,
        default=OFFICIAL_TOOL_CALL_LIMIT,
    )
    run_task_batch.add_argument("--jar", type=Path)
    run_task_batch.add_argument(
        "--evaluator-image",
        default="tla-agent-bench:local",
    )
    run_task_batch.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    run_task_batch.add_argument(
        "--behavior-image",
        default="tla-agent-bench:behavior-current",
    )
    run_task_batch.add_argument(
        "--behavior-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    run_task_batch.add_argument("--output", type=Path)
    run_task_batch.add_argument(
        "--jobs",
        type=int,
        help=(
            "how many agents to run at once; agents wait on the network, so "
            "this costs little local CPU"
        ),
    )

    evaluate = sub.add_parser(
        "evaluate",
        help="apply evaluators to saved candidates in a result directory",
    )
    evaluate.add_argument("results", type=Path)
    evaluate.add_argument(
        "--evaluator",
        action="append",
        default=[],
        choices=[item.value for item in EvalKind],
        help="repeat this option to apply more evaluators (default: build-probe)",
    )
    evaluate.add_argument(
        "--metadata",
        type=Path,
        default=REPOSITORY / DEFAULT_DATASET_METADATA,
        help="dataset metadata, used to resolve a task manifest",
    )
    evaluate.add_argument(
        "--run-id",
        action="append",
        default=[],
        help="evaluate one run; repeat as needed (default: every run)",
    )
    evaluate.add_argument(
        "--jobs",
        type=int,
        help="how many evaluators to run at once",
    )
    evaluate.add_argument(
        "--refresh",
        action="store_true",
        help="re-run an evaluator that already wrote a record",
    )
    evaluate.add_argument("--jar", type=Path)
    evaluate.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    evaluate.add_argument(
        "--behavior-image",
        default="tla-agent-bench:behavior-current",
    )
    evaluate.add_argument(
        "--behavior-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    evaluate.add_argument("--output", type=Path)

    run_cli_agent = sub.add_parser("run-agent")
    run_cli_agent.add_argument("task", type=Path)
    _add_agent_selection(run_cli_agent)
    run_cli_agent.add_argument("--run-seed", type=int, default=1)
    run_cli_agent.add_argument("--results", type=Path, default=Path("results/baselines"))
    run_cli_agent.add_argument(
        "--wall-time-seconds", type=int, default=OFFICIAL_WALL_TIME_SECONDS
    )
    run_cli_agent.add_argument(
        "--token-limit", type=int, default=OFFICIAL_TOKEN_LIMIT
    )
    run_cli_agent.add_argument(
        "--tool-call-limit", type=int, default=OFFICIAL_TOOL_CALL_LIMIT
    )
    run_cli_agent.add_argument("--jar", type=Path)
    run_cli_agent.add_argument("--evaluator-image", default="tla-agent-bench:local")
    run_cli_agent.add_argument("--no-score", action="store_true")

    summarize_agents = sub.add_parser("summarize-agent-runs")
    summarize_agents.add_argument("results", type=Path)

    summarize_pilot_runs = sub.add_parser("summarize-evaluation")
    summarize_pilot_runs.add_argument(
        "results",
        type=Path,
        help="a result root of run.json records, or one saved record file",
    )
    summarize_pilot_runs.add_argument(
        "--json", action="store_true", help="emit the summary as JSON"
    )
    summarize_pilot_runs.add_argument(
        "--bootstrap-replicates", type=int, default=10_000
    )
    summarize_pilot_runs.add_argument(
        "--k", type=int, default=REPORTED_K, help="attempts required for pass@k"
    )

    analyze_evaluation = sub.add_parser("analyze-evaluation")
    analyze_evaluation.add_argument(
        "results",
        type=Path,
        help="a result root of run.json records, or one saved record file",
    )
    analyze_evaluation.add_argument(
        "--task-root", type=Path, default=Path("dataset/tasks")
    )
    analyze_evaluation.add_argument(
        "--expected-attempts",
        type=int,
        default=3,
        help="planned attempts for each model and task",
    )

    export_evaluation = sub.add_parser(
        "export-evaluation",
        help="export scored result roots as one public record",
    )
    export_evaluation.add_argument("output", type=Path)
    export_evaluation.add_argument("results", type=Path, nargs="+")

    run_eval = sub.add_parser(
        "run-evaluation",
        help="run a scored evaluation as resumable stages",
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

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        # A record-export command carries its own handler. See report/commands.py.
        if hasattr(args, "run"):
            return args.run(args)
        if args.command == "validate-task":
            task = validate_task_package(args.task)
            print(json.dumps({"valid": True, "task_id": task.task_id}, indent=2))
            return 0
        if args.command == "validate-submission":
            validate_task_package(args.task)
            validate_submission(args.task, args.submission)
            print(json.dumps({"valid": True}, indent=2))
            return 0
        if args.command == "lint-contract":
            result = lint_task_contract(args.task)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if result["valid"] else 2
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
        if args.command == "diagnose-task-candidate":
            result = diagnose_task_candidate(
                args.manifest,
                args.candidate,
                pinned_toolchain(args.jar),
                package_root=args.root,
                config=args.config,
                timeout_seconds=args.timeout_seconds,
            )
            text = dump_json(result, args.output)
            if args.output is None:
                print(text, end="")
            return 0 if result["diagnostic_passed"] else 2
        if args.command == "evaluate-task-behavior":
            result = evaluate_task_behavior(
                args.manifest,
                args.wrapper,
                args.contract,
                args.config,
                pinned_toolchain(args.jar),
                package_root=args.root,
                timeout_seconds=args.timeout_seconds,
            )
            text = dump_json(result)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(text, encoding="utf-8")
            else:
                print(text, end="")
            return 0 if result["behavior_pass"] is True else 2
        if args.command == "run-task-agent":
            result = run_task_agent(
                args.manifest,
                args.results,
                agent=AgentKind(args.agent),
                package_root=args.root,
                model=args.model,
                effort=args.effort,
                run_seed=args.run_seed,
                limits=AgentLimits(
                    wall_time_seconds=args.wall_time_seconds,
                    token_limit=args.token_limit,
                    tool_call_limit=args.tool_call_limit,
                ),
                tool_jar=args.jar,
                evaluator_image=args.evaluator_image,
                diagnostic_timeout_seconds=args.diagnostic_timeout_seconds,
            )
            print(dump_json(result), end="")
            passed = bool(
                result.diagnostic
                and result.diagnostic.get("diagnostic_passed")
            )
            return 0 if passed else 2
        if args.command == "run-task-batch":
            limits = AgentLimits(
                wall_time_seconds=args.wall_time_seconds,
                token_limit=args.token_limit,
                tool_call_limit=args.tool_call_limit,
            )
            plan = plan_task_batch(
                metadata_path=args.metadata,
                property_requirements=parse_property_requirements(args.require),
                result_root=args.results,
                agent=AgentKind(args.agent),
                model=args.model,
                seeds=parse_seeds(args.seeds),
                limit=args.limit,
                task_ids=args.task_id,
                evaluator=args.evaluator,
                shard_count=args.shard_count,
                shard_index=args.shard_index,
            )
            payload = (
                plan
                if args.dry_run
                else execute_task_batch(
                    plan,
                    result_root=args.results,
                    limits=limits,
                    effort=args.effort,
                    tool_jar=args.jar,
                    evaluator_image=args.evaluator_image,
                    diagnostic_timeout_seconds=args.diagnostic_timeout_seconds,
                    jobs=args.jobs,
                    )
            )
            text = dump_json(payload, args.output)
            if args.output is None:
                print(text, end="")
            if args.dry_run:
                return 0
            return 0 if payload.orchestration_error_count == 0 else 2
        if args.command == "evaluate":
            evaluation_batch = evaluate_runs(
                args.results,
                evaluators=[
                    EvalKind(name)
                    for name in (args.evaluator or [EvalKind.BUILD_PROBE.value])
                ],
                metadata_path=args.metadata,
                run_ids=args.run_id,
                jobs=args.jobs,
                tool_jar=args.jar,
                diagnostic_timeout_seconds=args.diagnostic_timeout_seconds,
                behavior_image=args.behavior_image,
                behavior_timeout_seconds=args.behavior_timeout_seconds,
                refresh=args.refresh,
            )
            text = dump_json(evaluation_batch, args.output)
            if args.output is None:
                print(text, end="")
            return 0 if evaluation_batch.evaluator_error_count == 0 else 2
        if args.command == "run-agent":
            result = run_agent(
                args.task,
                args.results,
                agent=AgentKind(args.agent),
                model=args.model,
                effort=args.effort,
                run_seed=args.run_seed,
                limits=AgentLimits(
                    wall_time_seconds=args.wall_time_seconds,
                    token_limit=args.token_limit,
                    tool_call_limit=args.tool_call_limit,
                ),
                tool_jar=args.jar,
                evaluator_image=args.evaluator_image,
                score=not args.no_score,
            )
            print(dump_json(result), end="")
            return 0 if result.official_pass else 2
        if args.command == "summarize-agent-runs":
            print(json.dumps(summarize_agent_runs(args.results), indent=2, sort_keys=True))
            return 0
        if args.command == "summarize-evaluation":
            summary = summarize_pilot(
                args.results,
                k=args.k,
                bootstrap_replicates=args.bootstrap_replicates,
            )
            if args.json:
                print(json.dumps(summary, indent=2, sort_keys=True))
            else:
                print(format_pilot_summary(summary))
            return 0
        if args.command == "analyze-evaluation":
            print(
                json.dumps(
                    analyze_findings(
                        args.results,
                        args.task_root,
                        expected_attempts=args.expected_attempts,
                    ),
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "export-evaluation":
            payload = export_saved_records(args.results, args.output)
            print(
                json.dumps(
                    {"output": str(args.output), "run_count": payload["run_count"]},
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "run-evaluation":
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
