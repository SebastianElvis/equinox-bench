from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from .io import dump_json
from .agents import (
    OFFICIAL_TOKEN_LIMIT,
    OFFICIAL_TOOL_CALL_LIMIT,
    OFFICIAL_WALL_TIME_SECONDS,
    AgentKind,
    AgentLimits,
    run_agent,
)
from .artifact_provenance import validate_artifact_provenance
from .baselines import summarize_agent_runs
from .breadth import import_breadth_task, validate_breadth_task
from .breadth_eval import (
    DEFAULT_TIMEOUT_SECONDS,
    diagnose_breadth_candidate,
    pinned_toolchain,
    smoke_breadth_task,
)
from .breadth_agents import run_breadth_agent
from .breadth_batch import (
    DEFAULT_SLATE,
    EvaluatorName,
    REPOSITORY,
    execute_breadth_batch,
    parse_seeds,
    plan_breadth_batch,
)
from .breadth_semantic import evaluate_breadth_semantics
from .curation import (
    audit_evaluator_api,
    audit_trace_corpus,
    record_mutant_audit,
)
from .contracts import lint_task_contract
from .models import SourceRegistry
from .registry import validate_allocation_registry
from .results import summarize_jsonl
from .sandbox import redact_result, score_in_docker
from .scoring import score_task
from .simple_milestone import score_simple_milestone
from .toolchain import TlaToolchain, ToolchainUnavailable
from .validation import ValidationFailure, validate_submission, validate_task_package


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tlabench")
    sub = parser.add_subparsers(dest="command", required=True)

    validate_task = sub.add_parser("validate-task")
    validate_task.add_argument("task", type=Path)
    validate_task.add_argument("--private", action="store_true")

    validate_sub = sub.add_parser("validate-submission")
    validate_sub.add_argument("task", type=Path)
    validate_sub.add_argument("submission", type=Path)

    lint_contract = sub.add_parser("lint-contract")
    lint_contract.add_argument("task", type=Path)

    score = sub.add_parser("score")
    score.add_argument("task", type=Path)
    score.add_argument("submission", type=Path)
    score.add_argument("--jar", type=Path)
    score.add_argument("--workers", type=int, default=1)
    score.add_argument("--output", type=Path)
    score.add_argument("--redacted", action="store_true")
    score.add_argument(
        "--docker",
        action="store_true",
        help="run the evaluator in the networkless sandbox container",
    )
    score.add_argument("--image", default="tla-agent-bench:local")
    score.add_argument(
        "--curation",
        action="store_true",
        help="allow unaudited evidence while generating curator-only audit results",
    )

    validate_registry = sub.add_parser("validate-registry")
    validate_registry.add_argument("registry", type=Path)

    validate_sources = sub.add_parser("validate-sources")
    validate_sources.add_argument("registry", type=Path)

    validate_provenance = sub.add_parser("validate-provenance")
    validate_provenance.add_argument("manifest", type=Path)
    validate_provenance.add_argument(
        "--root",
        type=Path,
        help="task root containing declared files (defaults to manifest directory)",
    )

    validate_breadth = sub.add_parser("validate-breadth-task")
    validate_breadth.add_argument("manifest", type=Path)
    validate_breadth.add_argument(
        "--root",
        type=Path,
        help="package root containing imported files (defaults to manifest directory)",
    )

    import_breadth = sub.add_parser("import-breadth-task")
    import_breadth.add_argument("manifest", type=Path)
    import_breadth.add_argument("--checkout", type=Path, required=True)
    import_breadth.add_argument(
        "--external-checkout",
        action="append",
        default=[],
        metavar="SOURCE_ID=PATH",
        help="checkout for a declared pinned external source; repeat as needed",
    )
    import_breadth.add_argument("--output", type=Path, required=True)

    smoke_breadth = sub.add_parser("smoke-breadth-task")
    smoke_breadth.add_argument("manifest", type=Path)
    smoke_breadth.add_argument(
        "--root",
        type=Path,
        help="package root containing imported files (defaults to manifest directory)",
    )
    smoke_breadth.add_argument(
        "--config",
        action="append",
        help="declared upstream config to run; repeat to select multiple (default: all)",
    )
    smoke_breadth.add_argument("--jar", type=Path)
    smoke_breadth.add_argument(
        "--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS
    )
    smoke_breadth.add_argument("--workers", type=int, default=1)
    smoke_breadth.add_argument("--max-heap-gb", type=int)
    smoke_breadth.add_argument("--output", type=Path)

    diagnose_candidate = sub.add_parser("diagnose-breadth-candidate")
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

    semantic_breadth = sub.add_parser("evaluate-breadth-semantics")
    semantic_breadth.add_argument("manifest", type=Path)
    semantic_breadth.add_argument("candidate", type=Path)
    semantic_breadth.add_argument("contract", type=Path)
    semantic_breadth.add_argument("config", type=Path)
    semantic_breadth.add_argument(
        "--root",
        type=Path,
        help="task package root (defaults to manifest directory)",
    )
    semantic_breadth.add_argument("--jar", type=Path)
    semantic_breadth.add_argument(
        "--timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    semantic_breadth.add_argument("--output", type=Path)

    run_breadth_cli_agent = sub.add_parser("run-breadth-agent")
    run_breadth_cli_agent.add_argument("manifest", type=Path)
    run_breadth_cli_agent.add_argument(
        "--root",
        type=Path,
        help="package root containing the prompt (defaults to manifest directory)",
    )
    run_breadth_cli_agent.add_argument(
        "--agent",
        required=True,
        choices=[item.value for item in AgentKind],
    )
    run_breadth_cli_agent.add_argument("--model")
    run_breadth_cli_agent.add_argument("--run-seed", type=int, default=1)
    run_breadth_cli_agent.add_argument(
        "--results",
        type=Path,
        default=Path("results/breadth-agents"),
    )
    run_breadth_cli_agent.add_argument(
        "--wall-time-seconds",
        type=int,
        default=OFFICIAL_WALL_TIME_SECONDS,
    )
    run_breadth_cli_agent.add_argument(
        "--token-limit",
        type=int,
        default=OFFICIAL_TOKEN_LIMIT,
    )
    run_breadth_cli_agent.add_argument(
        "--tool-call-limit",
        type=int,
        default=OFFICIAL_TOOL_CALL_LIMIT,
    )
    run_breadth_cli_agent.add_argument("--jar", type=Path)
    run_breadth_cli_agent.add_argument(
        "--evaluator-image",
        default="tla-agent-bench:local",
    )
    run_breadth_cli_agent.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )

    run_breadth_batch = sub.add_parser("run-breadth-batch")
    run_breadth_batch.add_argument(
        "--slate",
        type=Path,
        default=REPOSITORY / DEFAULT_SLATE,
        help="committed exact scored slate",
    )
    run_breadth_batch.add_argument(
        "--agent",
        required=True,
        choices=[item.value for item in AgentKind],
    )
    run_breadth_batch.add_argument("--model")
    run_breadth_batch.add_argument(
        "--seeds",
        default="1",
        help="comma-separated positive run seeds",
    )
    run_breadth_batch.add_argument("--limit", type=int)
    run_breadth_batch.add_argument(
        "--shard-count",
        type=int,
        default=1,
        help="split the filtered task list into this many deterministic shards",
    )
    run_breadth_batch.add_argument(
        "--shard-index",
        type=int,
        default=0,
        help="zero-based deterministic shard to run",
    )
    run_breadth_batch.add_argument(
        "--task-id",
        action="append",
        default=[],
        help=(
            "select one committed scored task; repeat as needed; --semantic "
            "requires committed contract/config sidecars"
        ),
    )
    run_breadth_batch.add_argument(
        "--results",
        type=Path,
        default=Path("results/breadth-agents"),
    )
    run_breadth_batch.add_argument("--dry-run", action="store_true")
    evaluator_group = run_breadth_batch.add_mutually_exclusive_group()
    evaluator_group.add_argument(
        "--evaluator",
        choices=[item.value for item in EvaluatorName],
        default=EvaluatorName.SIMPLE.value,
        help="post-generation evaluator profile (default: simple)",
    )
    evaluator_group.add_argument(
        "--semantic",
        action="store_true",
        help=(
            "backward-compatible alias for --evaluator semantic"
        ),
    )
    run_breadth_batch.add_argument(
        "--wall-time-seconds",
        type=int,
        default=OFFICIAL_WALL_TIME_SECONDS,
    )
    run_breadth_batch.add_argument(
        "--token-limit",
        type=int,
        default=OFFICIAL_TOKEN_LIMIT,
    )
    run_breadth_batch.add_argument(
        "--tool-call-limit",
        type=int,
        default=OFFICIAL_TOOL_CALL_LIMIT,
    )
    run_breadth_batch.add_argument("--jar", type=Path)
    run_breadth_batch.add_argument(
        "--evaluator-image",
        default="tla-agent-bench:local",
    )
    run_breadth_batch.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    run_breadth_batch.add_argument(
        "--semantic-image",
        default="tla-agent-bench:semantic-current",
    )
    run_breadth_batch.add_argument(
        "--semantic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    run_breadth_batch.add_argument("--output", type=Path)

    summarize = sub.add_parser("summarize")
    summarize.add_argument("results", type=Path)
    summarize.add_argument("--bootstrap-replicates", type=int, default=10_000)
    summarize.add_argument("--output", type=Path)

    run_cli_agent = sub.add_parser("run-agent")
    run_cli_agent.add_argument("task", type=Path)
    run_cli_agent.add_argument("--agent", required=True, choices=[item.value for item in AgentKind])
    run_cli_agent.add_argument("--model")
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

    score_simple = sub.add_parser("score-simple-milestone")
    score_simple.add_argument("results", type=Path)
    score_simple.add_argument(
        "--batch",
        action="append",
        type=Path,
        default=[],
        help="authoritative breadth batch execution; repeat for multiple batches",
    )
    score_simple.add_argument("--threshold", type=float, default=0.4)
    score_simple.add_argument("--output", type=Path)

    audit_traces = sub.add_parser("audit-traces")
    audit_traces.add_argument("task", type=Path)
    audit_traces.add_argument("oracle", type=Path)
    audit_traces.add_argument("--jar", type=Path)
    audit_traces.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="parallel TLC processes can contend for local liveness/RMI resources",
    )
    audit_traces.add_argument("--output", type=Path, required=True)

    audit_mutants = sub.add_parser("record-mutant-audit")
    audit_mutants.add_argument("task", type=Path)
    audit_mutants.add_argument("results", type=Path)
    audit_mutants.add_argument("--output", type=Path, required=True)

    audit_api = sub.add_parser("audit-evaluator-api")
    audit_api.add_argument("task", type=Path)
    audit_api.add_argument("--jar", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate-task":
            task = validate_task_package(args.task, require_private=args.private)
            print(json.dumps({"valid": True, "task_id": task.task_id}, indent=2))
            return 0
        if args.command == "validate-submission":
            task = validate_task_package(args.task)
            manifest = validate_submission(task, args.submission)
            print(json.dumps({"valid": True, "mode": manifest.mode}, indent=2))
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
                    curation=args.curation,
                    workers=args.workers,
                )
                payload = redact_result(result) if args.redacted else result
                text = dump_json(payload, args.output)
                if args.output is None:
                    print(text, end="")
                return 0 if result.get("passed") else 2
            toolchain = TlaToolchain(args.jar)
            result = score_task(
                args.task,
                args.submission,
                toolchain,
                workers=args.workers,
                validate_evidence=not args.curation,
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
        if args.command == "validate-registry":
            result = validate_allocation_registry(args.registry)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if result["valid"] else 2
        if args.command == "validate-sources":
            from .io import load_model

            registry = load_model(args.registry, SourceRegistry)
            print(json.dumps({"valid": True, "sources": len(registry.sources)}, indent=2))
            return 0
        if args.command == "validate-provenance":
            _, result = validate_artifact_provenance(
                args.manifest,
                task_root=args.root,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "validate-breadth-task":
            _, result = validate_breadth_task(args.manifest, package_root=args.root)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "import-breadth-task":
            external_checkouts: dict[str, Path] = {}
            for declaration in args.external_checkout:
                source_id, separator, raw_path = declaration.partition("=")
                if not separator or not source_id or not raw_path:
                    raise ValueError(
                        "--external-checkout must have form SOURCE_ID=PATH"
                    )
                if source_id in external_checkouts:
                    raise ValueError(
                        f"duplicate --external-checkout source ID: {source_id}"
                    )
                external_checkouts[source_id] = Path(raw_path)
            _, result = import_breadth_task(
                args.manifest,
                checkout=args.checkout,
                output=args.output,
                external_checkouts=external_checkouts,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "smoke-breadth-task":
            result = smoke_breadth_task(
                args.manifest,
                pinned_toolchain(args.jar, max_heap_gb=args.max_heap_gb),
                package_root=args.root,
                configs=args.config,
                timeout_seconds=args.timeout_seconds,
                workers=args.workers,
            )
            text = dump_json(result, args.output)
            if args.output is None:
                print(text, end="")
            return 0 if result["diagnostic_passed"] else 2
        if args.command == "diagnose-breadth-candidate":
            result = diagnose_breadth_candidate(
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
        if args.command == "evaluate-breadth-semantics":
            result = evaluate_breadth_semantics(
                args.manifest,
                args.candidate,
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
            return 0 if result["semantic_pass"] is True else 2
        if args.command == "run-breadth-agent":
            result = run_breadth_agent(
                args.manifest,
                args.results,
                agent=AgentKind(args.agent),
                package_root=args.root,
                model=args.model,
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
        if args.command == "run-breadth-batch":
            limits = AgentLimits(
                wall_time_seconds=args.wall_time_seconds,
                token_limit=args.token_limit,
                tool_call_limit=args.tool_call_limit,
            )
            plan = plan_breadth_batch(
                slate_path=args.slate,
                result_root=args.results,
                agent=AgentKind(args.agent),
                model=args.model,
                seeds=parse_seeds(args.seeds),
                limit=args.limit,
                task_ids=args.task_id,
                evaluator=(
                    EvaluatorName.SEMANTIC
                    if args.semantic
                    else args.evaluator
                ),
                shard_count=args.shard_count,
                shard_index=args.shard_index,
            )
            payload = (
                plan
                if args.dry_run
                else execute_breadth_batch(
                    plan,
                    result_root=args.results,
                    limits=limits,
                    tool_jar=args.jar,
                    evaluator_image=args.evaluator_image,
                    diagnostic_timeout_seconds=args.diagnostic_timeout_seconds,
                    semantic_image=args.semantic_image,
                    semantic_timeout_seconds=args.semantic_timeout_seconds,
                )
            )
            text = dump_json(payload, args.output)
            if args.output is None:
                print(text, end="")
            if args.dry_run:
                return 0
            return 0 if payload.orchestration_error_count == 0 else 2
        if args.command == "summarize":
            text = summarize_jsonl(args.results, args.bootstrap_replicates)
            if args.output:
                args.output.write_text(text, encoding="utf-8")
            else:
                print(text, end="")
            return 0
        if args.command == "run-agent":
            result = run_agent(
                args.task,
                args.results,
                agent=AgentKind(args.agent),
                model=args.model,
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
        if args.command == "score-simple-milestone":
            result = score_simple_milestone(
                args.results,
                batch_paths=args.batch,
                threshold=args.threshold,
            )
            text = dump_json(result, args.output)
            if args.output is None:
                print(text, end="")
            return 0 if result.under_40_percent is True else 2
        if args.command == "audit-traces":
            audit = audit_trace_corpus(
                args.task,
                args.oracle,
                TlaToolchain(args.jar),
                audit_output=args.output,
                jobs=args.jobs,
            )
            print(json.dumps(audit, indent=2, sort_keys=True))
            return 0
        if args.command == "record-mutant-audit":
            audit = record_mutant_audit(
                args.task,
                args.results,
                audit_output=args.output,
            )
            print(json.dumps(audit, indent=2, sort_keys=True))
            return 0
        if args.command == "audit-evaluator-api":
            audit = audit_evaluator_api(
                args.task,
                TlaToolchain(args.jar),
            )
            print(json.dumps(audit, indent=2, sort_keys=True))
            return 0
    except (ValidationFailure, ValidationError, ToolchainUnavailable, ValueError, OSError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
