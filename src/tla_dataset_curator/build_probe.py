"""The build-probe commands that report whether a task builds and runs.

These commands moved here from `tlabench`. They ask a curation question, not a
benchmark question: does this task package build, execute, and reach the
actions that its interface declares? They derive no benchmark score. Every
record they write leaves `official_pass` and `behavior_score` empty.

Do not confuse the checks here with the five scored checks G1 to G5. Those
live in `tla_agent_bench.evaluator.schema` and only the scored evaluator
applies them.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from tla_agent_bench.executor import (
    OFFICIAL_TOKEN_LIMIT,
    OFFICIAL_TOOL_CALL_LIMIT,
    OFFICIAL_WALL_TIME_SECONDS,
    REASONING_EFFORTS,
    REPOSITORY,
    AgentKind,
    AgentLimits,
)
from tla_agent_bench.io import dump_json
from tla_agent_bench.run.batch import (
    DEFAULT_DATASET_METADATA,
    EvaluatorName,
    execute_task_batch,
    parse_property_requirements,
    parse_seeds,
    plan_task_batch,
)
from tla_agent_bench.run.evaluate import evaluate_runs
from tla_agent_bench.run.records import EvalKind
from tla_agent_bench.tla.behavior import evaluate_task_behavior
from tla_agent_bench.tla.probe import (
    DEFAULT_TIMEOUT_SECONDS,
    diagnose_task_candidate,
    pinned_toolchain,
)


def _print(payload: object, output: Path | None) -> str:
    text = dump_json(payload, output)
    if output is None:
        print(text, end="")
    return text


def _diagnose(args: argparse.Namespace) -> int:
    result = diagnose_task_candidate(
        args.manifest,
        args.candidate,
        pinned_toolchain(args.jar),
        package_root=args.root,
        config=args.config,
        timeout_seconds=args.timeout_seconds,
    )
    _print(result, args.output)
    return 0 if result["diagnostic_passed"] else 2


def _check_behavior(args: argparse.Namespace) -> int:
    result = evaluate_task_behavior(
        args.manifest,
        args.wrapper,
        args.contract,
        args.config,
        pinned_toolchain(args.jar),
        package_root=args.root,
        timeout_seconds=args.timeout_seconds,
    )
    _print(result, args.output)
    return 0 if result["behavior_pass"] is True else 2


def _run_batch(args: argparse.Namespace) -> int:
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
    if args.dry_run:
        _print(plan, args.output)
        return 0
    payload = execute_task_batch(
        plan,
        result_root=args.results,
        limits=limits,
        effort=args.effort,
        tool_jar=args.jar,
        evaluator_image=args.evaluator_image,
        diagnostic_timeout_seconds=args.diagnostic_timeout_seconds,
        jobs=args.jobs,
    )
    _print(payload, args.output)
    return 0 if payload.orchestration_error_count == 0 else 2


def _evaluate(args: argparse.Namespace) -> int:
    batch = evaluate_runs(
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
    _print(batch, args.output)
    return 0 if batch.evaluator_error_count == 0 else 2


def add_commands(sub: argparse._SubParsersAction) -> None:
    """Register every build-probe command on the `tlacurator` parser."""

    diagnose = sub.add_parser(
        "diagnose-candidate",
        help="report whether one candidate builds, executes, and covers its actions",
    )
    diagnose.add_argument("manifest", type=Path)
    diagnose.add_argument("candidate", type=Path)
    diagnose.add_argument(
        "--root",
        type=Path,
        help="package root with the imported files (default: manifest directory)",
    )
    diagnose.add_argument(
        "--config",
        help="candidate-relative config (default: Solution.cfg when present)",
    )
    diagnose.add_argument("--jar", type=Path)
    diagnose.add_argument(
        "--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    diagnose.add_argument("--output", type=Path)
    diagnose.set_defaults(run=_diagnose)

    behavior = sub.add_parser(
        "check-behavior",
        help="compare one wrapper against the source adapter of a task",
    )
    behavior.add_argument("manifest", type=Path)
    behavior.add_argument("wrapper", type=Path)
    behavior.add_argument("contract", type=Path)
    behavior.add_argument("config", type=Path)
    behavior.add_argument(
        "--root", type=Path, help="task package root (default: manifest directory)"
    )
    behavior.add_argument("--jar", type=Path)
    behavior.add_argument(
        "--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    behavior.add_argument("--output", type=Path)
    behavior.set_defaults(run=_check_behavior)

    batch = sub.add_parser(
        "run-batch",
        help="run agents over a filtered task set and apply the build probe",
    )
    batch.add_argument(
        "--metadata",
        type=Path,
        default=REPOSITORY / DEFAULT_DATASET_METADATA,
        help="dataset metadata",
    )
    batch.add_argument(
        "--require",
        action="append",
        default=[],
        metavar="PROPERTY=STATE",
        help="repeat this option to require dataset property states",
    )
    batch.add_argument(
        "--agent", required=True, choices=[item.value for item in AgentKind]
    )
    batch.add_argument("--model")
    batch.add_argument(
        "--effort",
        choices=sorted(REASONING_EFFORTS),
        help="reasoning effort for the agent CLI (default: per agent)",
    )
    batch.add_argument(
        "--seeds", default="1", help="comma-separated positive run seeds"
    )
    batch.add_argument("--limit", type=int)
    batch.add_argument(
        "--shard-count",
        type=int,
        default=1,
        help="split the filtered task list into this many deterministic shards",
    )
    batch.add_argument(
        "--shard-index",
        type=int,
        default=0,
        help="zero-based deterministic shard to run",
    )
    batch.add_argument(
        "--task-id",
        action="append",
        default=[],
        help="select one task from the filtered set; repeat as needed",
    )
    batch.add_argument("--results", type=Path, default=Path("results/task-agents"))
    batch.add_argument("--dry-run", action="store_true")
    batch.add_argument(
        "--evaluator",
        choices=[item.value for item in EvaluatorName],
        default=EvaluatorName.SIMPLE.value,
        help="post-generation evaluator profile (default: simple)",
    )
    batch.add_argument(
        "--wall-time-seconds", type=int, default=OFFICIAL_WALL_TIME_SECONDS
    )
    batch.add_argument("--token-limit", type=int, default=OFFICIAL_TOKEN_LIMIT)
    batch.add_argument(
        "--tool-call-limit", type=int, default=OFFICIAL_TOOL_CALL_LIMIT
    )
    batch.add_argument("--jar", type=Path)
    batch.add_argument("--evaluator-image", default="tla-agent-bench:local")
    batch.add_argument(
        "--diagnostic-timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    batch.add_argument("--output", type=Path)
    batch.add_argument(
        "--jobs",
        type=int,
        help=(
            "how many agents to run at once; agents wait on the network, so "
            "this costs little local CPU"
        ),
    )
    batch.set_defaults(run=_run_batch)

    evaluate = sub.add_parser(
        "evaluate",
        help="apply the build probe to saved candidates in a result directory",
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
        "--jobs", type=int, help="how many evaluators to run at once"
    )
    evaluate.add_argument(
        "--refresh",
        action="store_true",
        help="re-run an evaluator that already wrote a record",
    )
    evaluate.add_argument("--jar", type=Path)
    evaluate.add_argument(
        "--diagnostic-timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    evaluate.add_argument(
        "--behavior-image", default="tla-agent-bench:behavior-current"
    )
    evaluate.add_argument(
        "--behavior-timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    evaluate.add_argument("--output", type=Path)
    evaluate.set_defaults(run=_evaluate)
