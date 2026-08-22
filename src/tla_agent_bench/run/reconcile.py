"""Settle every planned run of one campaign before public export.

A provider can drop a generation, and an evaluator container can fail. Both
leave a run that the plan opened but no record settles. This module derives
the plan again, quarantines each unsettled run, and runs the stage that
settles it. Circuit breakers limit generation and scoring retries for one
command. The retry interval grows after each pass, because an external failure
does not clear in one second. The final audit refuses a duplicate run identity
and any count other than the planned one.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..evaluator import resolve_control_image, resolve_evaluator_image
from ..executor import REPOSITORY, AgentKind
from ..scored_profile import (
    SCORED_EVALUATOR_PROFILE,
    evaluator_code_sha256,
    scored_profile_sha256,
)
from .scheduler import map_ordered
from .stages import (
    ScoredPlan,
    Stage,
    plan_scored_evaluation,
    run_evaluation,
    validate_frozen_plan,
)


#: A generation that stopped at a declared limit is a complete attempt. Every
#: other stop is a provider failure that the campaign must run again.
LIMIT_TERMINATIONS = {
    "token_limit",
    "tool_call_limit",
    "wall_time",
    "wall_time_limit",
}

#: The first retry pause, in seconds, and the cap that the growth reaches.
FIRST_DELAY = 30
MAX_DELAY = 300

#: Maximum paid generation retries for one run identity during one command.
DEFAULT_GENERATION_RETRY_LIMIT = 3

#: Maximum scoring retries for one run identity during one command.
DEFAULT_SCORING_RETRY_LIMIT = 3


@dataclass(frozen=True)
class Configuration:
    """One agent configuration and the result root that holds its runs."""

    root: Path
    agent: str
    model: str
    effort: str

    @classmethod
    def parse(cls, value: str) -> Configuration:
        """Read `<result-root>=<agent>,<model>,<effort>`."""

        root, separator, rest = value.partition("=")
        fields = rest.split(",")
        if not separator or len(fields) != 3 or not all(fields):
            raise argparse.ArgumentTypeError(
                "expected <result-root>=<agent>,<model>,<effort>"
            )
        return cls(Path(root), *fields)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def planned_runs(
    configuration: Configuration,
    seeds: list[int],
    preserve_existing: bool = False,
) -> list[dict[str, Any]]:
    """Derive the plan again and write it into the result root.

    The dataset decides the task count, so compare against tasks times seeds
    rather than a fixed number. A short plan stops the reconciliation.
    """

    if preserve_existing:
        plan_path = configuration.root / "plan.json"
        if not plan_path.is_file():
            raise RuntimeError(f"the frozen plan is missing: {plan_path}")
        plan = ScoredPlan.model_validate(_read_json(plan_path))
        try:
            validate_frozen_plan(
                plan,
                agent=AgentKind(configuration.agent),
                model=configuration.model,
                effort=configuration.effort,
                seeds=seeds,
            )
        except ValueError as exc:
            raise RuntimeError(
                f"the frozen plan is invalid for {configuration.root}: {exc}"
            ) from exc
        return [run.model_dump(mode="json") for run in plan.runs]

    plan = plan_scored_evaluation(
        agent=AgentKind(configuration.agent),
        model=configuration.model,
        effort=configuration.effort,
        seeds=seeds,
    )
    expected = len(plan.task_ids) * len(seeds)
    if not plan.runs or len(plan.runs) != expected:
        raise RuntimeError(
            f"the current dataset plan for {configuration.model} holds "
            f"{len(plan.runs)} runs, not the {expected} that "
            f"{len(plan.task_ids)} tasks and {len(seeds)} seeds open"
        )
    configuration.root.mkdir(parents=True, exist_ok=True)
    (configuration.root / "plan.json").write_text(
        plan.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    return [run.model_dump(mode="json") for run in plan.runs]


def quarantine_run(configuration: Configuration, run_id: str, quarantine: Path) -> None:
    """Move one unusable run aside, so a retry writes a clean record."""

    source = configuration.root / run_id
    if not source.is_dir():
        return
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    destination = quarantine / configuration.root.name / f"{run_id}-{stamp}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"quarantine {source} -> {destination}", flush=True)
    shutil.move(str(source), str(destination))


def generation_is_eligible(record: dict[str, Any]) -> bool:
    reason = record.get("termination_reason")
    if reason in LIMIT_TERMINATIONS:
        return True
    return bool(
        reason == "completed"
        and record.get("exit_code") == 0
        and record.get("agent_completed")
        and record.get("usage_verified")
    )


def generation_matches_plan(
    record: dict[str, Any],
    planned: dict[str, Any],
) -> bool:
    """Return whether a terminal generation has the exact planned identity."""

    expected = {
        "task_id": planned["task_id"],
        "run_id": planned["run_id"],
        "run_seed": planned["run_seed"],
        "agent": planned["agent"],
        "model": planned["model"],
        "reasoning_effort": planned["reasoning_effort"],
    }
    return all(record.get(name) == value for name, value in expected.items())


def _settle(
    configuration: Configuration,
    planned: dict[str, Any],
    *,
    stage: Stage,
    evaluator_image: str,
    workers: int,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
    rescore: bool = False,
) -> None:
    """Run one stage for one planned run, and report a failure rather than stop.

    A failed attempt leaves the run unsettled, so the next pass finds it again.
    """

    try:
        run_evaluation(
            result_root=configuration.root,
            agent=AgentKind(configuration.agent),
            model=configuration.model,
            effort=configuration.effort,
            seeds=[int(planned["run_seed"])],
            task_ids=[str(planned["task_id"])],
            start=stage,
            through=stage,
            evaluator_image=evaluator_image,
            workers=workers,
            behavior_timeout_seconds=behavior_timeout_seconds,
            rescore=rescore,
            write_plan=False,
        )
    except Exception as error:  # noqa: BLE001
        print(
            f"{planned['run_id']}: {stage} failed: {error}; "
            "the reconciliation loop will inspect the records and retry",
            flush=True,
        )


def _sleep(delay: int) -> int:
    time.sleep(delay)
    return min(delay * 2, MAX_DELAY)


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def _retry_limit_error(
    stage: str,
    retry_limit: int,
    exhausted: list[tuple[Configuration, dict[str, Any]]],
) -> RuntimeError:
    identities = [
        f"{configuration.root}/{planned['run_id']}"
        for configuration, planned in exhausted
    ]
    shown = ", ".join(identities[:10])
    if len(identities) > 10:
        shown += f", and {len(identities) - 10} more"
    action = (
        "inspect the quarantine and correct the failure"
        if stage == "generation"
        else "inspect the evaluator records and correct the failure"
    )
    return RuntimeError(
        f"the {stage} retry limit of {retry_limit} was reached for "
        f"{len(identities)} run(s): {shown}; {action} before you start a new "
        "reconciliation command"
    )


def reconcile_generation(
    configurations: list[Configuration],
    *,
    seeds: list[int],
    quarantine: Path,
    evaluator_image: str,
    retry_limit: int = DEFAULT_GENERATION_RETRY_LIMIT,
    preserve_existing_plans: bool = False,
    jobs: int = 1,
) -> None:
    """Retry each failed generation a bounded number of times.

    `jobs` runs several retries at once, the same way `run-evaluation
    --generate-jobs` parallelizes first-time generation. Each retry settles a
    distinct run directory and never writes the shared plan file
    (`_settle` passes `write_plan=False`), so concurrent retries do not race.
    """

    delay = FIRST_DELAY
    retry_counts: dict[tuple[Path, str], int] = {}
    while True:
        work: list[tuple[Configuration, dict[str, Any]]] = []
        exhausted: list[tuple[Configuration, dict[str, Any]]] = []
        expected_by_root: dict[Path, set[str]] = {}
        for configuration in configurations:
            planned_for_root = planned_runs(
                configuration,
                seeds,
                preserve_existing_plans,
            )
            expected_by_root[configuration.root] = {
                str(planned["run_id"]) for planned in planned_for_root
            }
            for planned in planned_for_root:
                run_id = str(planned["run_id"])
                record = configuration.root / run_id / "run.json"
                if record.is_file():
                    payload = _read_json(record)
                    if not generation_matches_plan(payload, planned):
                        raise RuntimeError(
                            "a terminal record differs from its planned "
                            f"identity: {record}"
                        )
                    if generation_is_eligible(payload):
                        continue
                quarantine_run(configuration, run_id, quarantine)
                identity = (configuration.root, run_id)
                if retry_counts.get(identity, 0) >= retry_limit:
                    exhausted.append((configuration, planned))
                else:
                    work.append((configuration, planned))
        if exhausted:
            raise _retry_limit_error("generation", retry_limit, exhausted)
        if not work:
            for configuration in configurations:
                actual = {
                    path.parent.name
                    for path in configuration.root.glob("*/run.json")
                }
                extra = sorted(actual - expected_by_root[configuration.root])
                if extra:
                    raise RuntimeError(
                        f"the result root has runs outside the plan: "
                        f"{configuration.root}: {', '.join(extra)}"
                    )
            return
        print(f"retrying {len(work)} incomplete or provider-failed runs", flush=True)
        for configuration, planned in work:
            identity = (configuration.root, str(planned["run_id"]))
            retry_counts[identity] = retry_counts.get(identity, 0) + 1

        def _retry_one(item: tuple[Configuration, dict[str, Any]]) -> None:
            configuration, planned = item
            _settle(
                configuration,
                planned,
                stage=Stage.GENERATE,
                evaluator_image=evaluator_image,
                workers=1,
            )

        map_ordered(work, _retry_one, jobs=jobs)
        delay = _sleep(delay)


def reconcile_scores(
    configurations: list[Configuration],
    *,
    seeds: list[int],
    evaluator_image: str,
    workers: int,
    behavior_timeout_seconds: int = (
        SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
    ),
    retry_limit: int = DEFAULT_SCORING_RETRY_LIMIT,
    preserve_existing_plans: bool = False,
) -> None:
    """Retry each unsettled score a bounded number of times."""

    score_bindings: set[tuple[str, str, str]] = set()
    if preserve_existing_plans:
        for configuration in configurations:
            plan = ScoredPlan.model_validate(
                _read_json(configuration.root / "plan.json")
            )
            if plan.evaluator_profile_sha256 is not None:
                assert plan.evaluator_rootfs_sha256 is not None
                assert plan.evaluator_runtime_sha256 is not None
                score_bindings.add(
                    (
                        plan.evaluator_profile_sha256,
                        plan.evaluator_rootfs_sha256,
                        plan.evaluator_runtime_sha256,
                    )
                )
    if len(score_bindings) > 1:
        raise RuntimeError(
            "preserved plans use different evaluator score bindings"
        )
    if score_bindings:
        profile_digest, expected_rootfs, expected_runtime = next(
            iter(score_bindings)
        )
        if profile_digest != scored_profile_sha256():
            raise ValueError(
                "the plan evaluator profile differs from the scored profile"
            )
        if (
            workers != SCORED_EVALUATOR_PROFILE.workers
            or behavior_timeout_seconds
            != SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds
        ):
            raise ValueError(
                "strict reconciliation requires the scored resource profile"
            )
        (
            resolved_evaluator_image,
            code_digest,
            rootfs_digest,
            runtime_digest,
        ) = resolve_control_image(evaluator_image)
        if code_digest != evaluator_code_sha256(REPOSITORY):
            raise ValueError(
                "the evaluator image code digest differs from the checkout"
            )
        if (rootfs_digest, runtime_digest) != (
            expected_rootfs,
            expected_runtime,
        ):
            raise ValueError(
                "the evaluator image differs from the plan score binding"
            )
    else:
        resolved_evaluator_image = resolve_evaluator_image(evaluator_image)
    delay = FIRST_DELAY
    retry_counts: dict[tuple[Path, str], int] = {}
    while True:
        work: list[tuple[Configuration, dict[str, Any], bool]] = []
        exhausted: list[tuple[Configuration, dict[str, Any]]] = []
        for configuration in configurations:
            for planned in planned_runs(
                configuration,
                seeds,
                preserve_existing_plans,
            ):
                record = _read_json(
                    configuration.root / str(planned["run_id"]) / "run.json"
                )
                evaluator_error = record.get("evaluator_error")
                image_mismatch = (
                    record.get("evaluator_image") != resolved_evaluator_image
                )
                pending = (
                    record.get("score") is None
                    and not record.get("submission_error")
                    and not evaluator_error
                )
                if pending or evaluator_error or image_mismatch:
                    identity = (configuration.root, str(planned["run_id"]))
                    if retry_counts.get(identity, 0) >= retry_limit:
                        exhausted.append((configuration, planned))
                    else:
                        work.append(
                            (
                                configuration,
                                planned,
                                bool(evaluator_error or image_mismatch),
                            )
                        )
        if exhausted:
            raise _retry_limit_error("scoring", retry_limit, exhausted)
        if not work:
            return
        print(f"settling {len(work)} pending evaluator records", flush=True)
        for configuration, planned, rescore in work:
            identity = (configuration.root, str(planned["run_id"]))
            retry_counts[identity] = retry_counts.get(identity, 0) + 1
            _settle(
                configuration,
                planned,
                stage=Stage.SCORE,
                evaluator_image=resolved_evaluator_image,
                workers=workers,
                behavior_timeout_seconds=behavior_timeout_seconds,
                rescore=rescore,
            )
        delay = _sleep(delay)


def audit_matrix(
    configurations: list[Configuration],
    *,
    seeds: list[int],
    preserve_existing_plans: bool = False,
) -> int:
    """Refuse a duplicate identity or a run that did not settle."""

    identities: set[tuple[str, str, str, int]] = set()
    terminal = eligible = settled = 0
    for configuration in configurations:
        planned_for_configuration = planned_runs(
            configuration,
            seeds,
            preserve_existing_plans,
        )
        for planned in planned_for_configuration:
            record = _read_json(
                configuration.root / str(planned["run_id"]) / "run.json"
            )
            if not generation_matches_plan(record, planned):
                raise RuntimeError(
                    "a terminal record differs from its planned identity: "
                    f"{configuration.root / str(planned['run_id'])}"
                )
            identity = (
                str(record["agent"]),
                str(record["model"]),
                str(record["task_id"]),
                int(record["run_seed"]),
            )
            if identity in identities:
                raise RuntimeError(f"duplicate run identity: {identity}")
            identities.add(identity)
            terminal += 1
            eligible += int(generation_is_eligible(record))
            settled += int(
                record.get("score") is not None or bool(record.get("submission_error"))
            )
        planned_ids = {str(run["run_id"]) for run in planned_for_configuration}
        actual_ids = {
            path.parent.name
            for path in configuration.root.glob("*/run.json")
        }
        extra = sorted(actual_ids - planned_ids)
        if extra:
            raise RuntimeError(
                f"the result root has runs outside the plan: "
                f"{configuration.root}: {', '.join(extra)}"
            )
    expected = len(identities)
    if not expected or (terminal, eligible, settled) != (expected,) * 3:
        raise RuntimeError(
            "the matrix is not complete: "
            f"terminal={terminal}, eligible={eligible}, "
            f"settled={settled}, identities={expected}"
        )
    print(
        f"matrix audit passed: {expected} terminal, eligible, "
        "scoring-settled, unique runs",
        flush=True,
    )
    return expected


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "config",
        type=Configuration.parse,
        nargs="+",
        metavar="ROOT=AGENT,MODEL,EFFORT",
    )
    parser.add_argument("--seed", type=int, action="append", dest="seeds")
    parser.add_argument(
        "--from",
        dest="start",
        choices=(Stage.GENERATE.value, Stage.SCORE.value),
        default=Stage.GENERATE.value,
        help="first reconciliation stage to run",
    )
    parser.add_argument(
        "--through",
        choices=(Stage.GENERATE.value, Stage.SCORE.value),
        default=Stage.SCORE.value,
        help="last reconciliation stage to run",
    )
    parser.add_argument(
        "--quarantine", type=Path, default=Path(".context/quarantine-clean-evaluation")
    )
    parser.add_argument("--evaluator-image", default="tla-agent-bench:local")
    parser.add_argument(
        "--workers", type=int, default=SCORED_EVALUATOR_PROFILE.workers
    )
    parser.add_argument(
        "--preserve-existing-plans",
        action="store_true",
        help="validate and use each existing plan without replacing its task set",
    )
    parser.add_argument(
        "--generation-retry-limit",
        type=_positive_int,
        default=DEFAULT_GENERATION_RETRY_LIMIT,
        help=(
            "maximum paid generation retries for one run during this command "
            f"(default: {DEFAULT_GENERATION_RETRY_LIMIT})"
        ),
    )
    parser.add_argument(
        "--generation-jobs",
        type=_positive_int,
        default=1,
        help="number of generation retries to run at once (default: 1)",
    )
    parser.add_argument(
        "--scoring-retry-limit",
        type=_positive_int,
        default=DEFAULT_SCORING_RETRY_LIMIT,
        help=(
            "maximum scoring retries for one run during this command "
            f"(default: {DEFAULT_SCORING_RETRY_LIMIT})"
        ),
    )
    parser.add_argument(
        "--behavior-timeout-seconds",
        type=int,
        default=SCORED_EVALUATOR_PROFILE.behavior_timeout_seconds,
        help="budget for one direction of the source comparison",
    )


def run(args: argparse.Namespace) -> int:
    seeds = args.seeds or [1]
    start = getattr(args, "start", Stage.GENERATE.value)
    if start == Stage.SCORE.value and args.through == Stage.GENERATE.value:
        raise ValueError("--from score cannot use --through generate")
    if start == Stage.GENERATE.value:
        for configuration in args.config:
            root = configuration.root.resolve()
            quarantine = args.quarantine.resolve()
            try:
                quarantine.relative_to(root)
            except ValueError:
                continue
            raise RuntimeError(
                f"the quarantine must stay outside the result root: {root}"
            )
        reconcile_generation(
            args.config,
            seeds=seeds,
            quarantine=args.quarantine,
            evaluator_image=args.evaluator_image,
            retry_limit=args.generation_retry_limit,
            preserve_existing_plans=getattr(
                args, "preserve_existing_plans", False
            ),
            jobs=getattr(args, "generation_jobs", 1),
        )
    if args.through == Stage.GENERATE.value:
        return 0
    reconcile_scores(
        args.config,
        seeds=seeds,
        evaluator_image=args.evaluator_image,
        workers=args.workers,
        behavior_timeout_seconds=args.behavior_timeout_seconds,
        retry_limit=args.scoring_retry_limit,
        preserve_existing_plans=getattr(
            args, "preserve_existing_plans", False
        ),
    )
    audit_matrix(
        args.config,
        seeds=seeds,
        preserve_existing_plans=getattr(
            args, "preserve_existing_plans", False
        ),
    )
    return 0
