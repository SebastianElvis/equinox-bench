"""Rebuild every public record for one scored campaign.

A campaign is a set of result roots, one for each agent configuration. Each
root carries the plan that opened it, so this module reads the task set, the
run count, and the attempt count from those plans instead of taking them
twice. The generation snapshot runs first, because a run that finishes between
two exports leaves records that disagree. The audit runs last.

Two steps belong to other packages and stay outside. `tlacurator calibrate-*`
writes the control records that the audit reads, and `tlaanalysis macros`
writes the macro file that `complete-evaluation-plan` requires.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..io import dump_json
from ..report.audit import audit_clean_evaluation
from ..report.findings import analyze_findings
from ..report.insights import analyze_agent_behavior
from ..report.pilot import format_pilot_summary, summarize_pilot
from ..report.process import analyze_agent_process, complete_agent_process_aggregate
from ..report.retries import export_generation_retries
from ..report.runs import export_generation_checkpoint, export_saved_records
from ..report.submissions import export_agent_submissions


#: The public record that each step writes, under the records directory.
RECORD_NAMES = {
    "tasks": "eval-task-set.json",
    "checkpoint": "clean-generation-checkpoint.json",
    "retries": "clean-generation-retries.json",
    "runs": "clean-evaluation-runs.json",
    "plan": "clean-evaluation-plan.json",
    "submissions": "clean-agent-submissions.json",
    "summary": "clean-evaluation-summary.json",
    "summary_text": "clean-evaluation-summary.txt",
    "findings": "clean-task-mix-findings.json",
    "process": "clean-agent-process.json",
    "insights": "clean-agent-behavior-insights.json",
    "audit": "clean-evaluation-audit.json",
    "positive_controls": "reference-calibration.json",
    "negative_controls": "behavior-control-calibration.json",
}

#: A full Git commit hash. The evaluator image carries one in this label.
COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")
IMAGE_ID_PATTERN = re.compile(r"sha256:[0-9a-f]{64}")
REVISION_LABEL = "org.opencontainers.image.revision"

#: The artifacts that a completed plan must list, beyond what it already names.
REQUIRED_ARTIFACTS = (
    "paper/records/eval-task-set.json",
    "paper/records/clean-candidate-structure.json",
    "paper/records/results-macros.tex",
)


@dataclass(frozen=True)
class CampaignShape:
    """What every result root of one campaign agrees on."""

    task_ids: list[str]
    expected_runs: int
    expected_attempts: int


def campaign_shape(roots: list[Path]) -> CampaignShape:
    """Read the task set, the run count, and the attempt count from the plans.

    Every root must open the same tasks with the same seeds. A campaign that
    mixes two task sets or two seed sets cannot report one aggregate.
    """

    tasks: set[str] = set()
    runs = 0
    seed_sets: set[tuple[int, ...]] = set()
    task_sets: set[tuple[str, ...]] = set()
    for root in roots:
        plan = json.loads((root / "plan.json").read_text(encoding="utf-8"))
        tasks.update(plan["task_ids"])
        runs += len(plan["runs"])
        seed_sets.add(tuple(sorted(int(seed) for seed in plan["seeds"])))
        task_sets.add(tuple(sorted(str(task) for task in plan["task_ids"])))
    if len(seed_sets) != 1:
        raise ValueError("result plans do not use one common seed set")
    if len(task_sets) != 1:
        raise ValueError("result plans do not use one common task set")
    return CampaignShape(
        task_ids=sorted(tasks),
        expected_runs=runs,
        expected_attempts=len(next(iter(seed_sets))),
    )


def evaluator_image_identity(image: str) -> tuple[str, str]:
    """Return the immutable image reference and its source commit.

    The final records pin an image ID. The source commit must come from that
    same image. Reading only the label from a mutable tag can bind the records
    to a different image when another build moves the tag.
    """

    try:
        completed = subprocess.run(
            [
                "docker",
                "image",
                "inspect",
                image,
                "--format",
                (
                    f'{{{{ .Id }}}} '
                    f'{{{{ index .Config.Labels "{REVISION_LABEL}" }}}}'
                ),
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("cannot inspect the evaluator image") from exc
    fields = completed.stdout.split()
    if (
        completed.returncode != 0
        or len(fields) != 2
        or IMAGE_ID_PATTERN.fullmatch(fields[0]) is None
    ):
        raise ValueError("cannot resolve the evaluator image to an image ID")
    image_id, commit = fields
    if COMMIT_PATTERN.fullmatch(commit) is None:
        raise ValueError("the evaluator image has no source commit label")
    image_name = image.split("@", maxsplit=1)[0]
    return f"{image_name}@{image_id}", commit


def evaluator_source_commit(image: str) -> str:
    """Return the source commit that the evaluator image records."""

    return evaluator_image_identity(image)[1]


def evaluator_sources_for_runs(
    image: str,
    runs: list[dict[str, Any]],
    plan: dict[str, Any],
) -> dict[str, str]:
    """Bind each recorded evaluator image to its source commit.

    A prompt-only rerun can reuse unchanged runs from the prior campaign. The
    plan supplies each approved prior image and source binding. The requested
    image supplies the binding for the rerun.
    """

    resolved_image, source_commit = evaluator_image_identity(image)
    sources = {resolved_image: source_commit}
    for value in plan.get("compatible_evaluator_images", []):
        if not isinstance(value, dict):
            raise ValueError("the evaluator compatibility record is invalid")
        compatible_image = value.get("evaluator_image")
        compatible_commit = value.get("evaluator_source_commit")
        if not isinstance(compatible_image, str) or not isinstance(
            compatible_commit, str
        ):
            raise ValueError("the evaluator compatibility record is invalid")
        sources[compatible_image] = compatible_commit

    recorded_images = {str(run.get("evaluator_image")) for run in runs}
    missing = recorded_images - set(sources)
    if missing:
        raise ValueError("the final runs use an unbound evaluator image")
    return {name: sources[name] for name in sorted(recorded_images)}


def snapshot_generation(
    roots: list[Path], records: Path, *, attempts: int = 3
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Export the three generation records that must agree with each other.

    A run that reaches a terminal state between two exports leaves records
    that report different run counts. Export all three, compare the counts,
    and write them only when they agree. Return the checkpoint and the
    process evidence, which the later steps read.
    """

    for _ in range(attempts):
        checkpoint = export_generation_checkpoint(roots)
        submissions = export_agent_submissions(roots)
        process = analyze_agent_process(roots)
        counts = {
            checkpoint["run_count"],
            submissions["run_count"],
            process["overall"]["runs"],
        }
        if len(counts) == 1:
            dump_json(checkpoint, records / RECORD_NAMES["checkpoint"])
            dump_json(submissions, records / RECORD_NAMES["submissions"])
            dump_json(process, records / RECORD_NAMES["process"])
            return checkpoint, process
    raise RuntimeError(f"generation changed during {attempts} checkpoint attempts")


def stamp_plan(
    *,
    plan_path: Path,
    runs_path: Path,
    evaluator_sources: dict[str, str],
    primary_evaluator_image: str,
) -> dict[str, Any]:
    """Refresh the plan constants from the records that the audit reads.

    A widened task set, a changed seed set, or a rebuilt evaluator image would
    otherwise leave a completed plan that states stale constants. The static
    campaign policy already sits in the plan, so this step rewrites only what
    the run records decide.
    """

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    runs = json.loads(runs_path.read_text(encoding="utf-8"))["runs"]
    if not runs:
        raise ValueError("the public evaluation record contains no runs")
    images = {str(run["evaluator_image"]) for run in runs}
    if images != set(evaluator_sources):
        raise ValueError("the final runs do not match the evaluator bindings")
    passes = sorted(
        (run for run in runs if run.get("official_pass") is True),
        key=lambda run: (
            str(run["agent"]),
            str(run["model"]),
            str(run["task"]),
            int(run["seed"]),
        ),
    )
    if not passes:
        raise ValueError("the final matrix contains no scoring smoke candidate")
    smoke = passes[0]

    artifacts = plan.get("expected_artifacts")
    if not isinstance(artifacts, list) or not all(
        isinstance(value, str) for value in artifacts
    ):
        raise ValueError("the campaign plan has an invalid artifact list")
    for value in REQUIRED_ARTIFACTS:
        if value not in artifacts:
            artifacts.append(value)

    plan.update(
        {
            "status": "running",
            "seeds": sorted({int(run["seed"]) for run in runs}),
            "configurations": [
                {"agent": agent, "model": model, "effort": effort}
                for agent, model, effort in sorted(
                    {
                        (
                            str(run["agent"]),
                            str(run["model"]),
                            str(run["reasoning_effort"]),
                        )
                        for run in runs
                    }
                )
            ],
            "run_count": len(runs),
            "expected_artifacts": artifacts,
            "validated_evaluator_image": primary_evaluator_image,
            "evaluator_source_commit": evaluator_sources[
                primary_evaluator_image
            ],
            "compatible_evaluator_images": [
                {
                    "evaluator_image": image,
                    "evaluator_source_commit": evaluator_sources[image],
                }
                for image in sorted(images - {primary_evaluator_image})
            ],
            "docker_scoring_smoke": {
                "agent": smoke["agent"],
                "task": smoke["task"],
                "model": smoke["model"],
                "seed": smoke["seed"],
                "all_five_checks": "pass",
                "evaluator_image": smoke["evaluator_image"],
                "evaluator_version": smoke["evaluator_version"],
                "task_digest": smoke["task_digest"],
                "submission_digest": smoke["submission_digest"],
            },
        }
    )
    plan.pop("completion_audit", None)
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return plan


def finalize_campaign(
    roots: list[Path],
    *,
    records: Path,
    quarantine: Path,
    task_root: Path,
    evaluator_image: str,
    bootstrap_replicates: int = 10_000,
    tasks_only: bool = False,
) -> dict[str, Any]:
    """Rebuild every public record, then audit the set that results.

    `tasks_only` stops after the task set. The control calibration reads that
    file, and the audit reads the control records, so a caller writes the task
    set, calibrates, and then finalizes.
    """

    path = {name: records / value for name, value in RECORD_NAMES.items()}
    shape = campaign_shape(roots)
    dump_json(shape.task_ids, path["tasks"])
    print(
        f"task set: {len(shape.task_ids)} tasks; "
        f"expected runs: {shape.expected_runs}; "
        f"attempts per model and task: {shape.expected_attempts}"
    )
    if tasks_only:
        return {"valid": True, "task_count": len(shape.task_ids)}

    checkpoint, process = snapshot_generation(roots, records)
    if checkpoint["run_count"] != shape.expected_runs:
        raise ValueError(
            f"expected {shape.expected_runs} generation records, "
            f"found {checkpoint['run_count']}"
        )
    if checkpoint["eligible_run_count"] != checkpoint["run_count"]:
        raise ValueError("some generation records are not eligible")
    if not complete_agent_process_aggregate(process, expected_runs=shape.expected_runs):
        raise ValueError("the generation process evidence is not settled")

    dump_json(export_generation_retries(quarantine, roots), path["retries"])
    run_records = export_saved_records(roots, path["runs"])
    plan = json.loads(path["plan"].read_text(encoding="utf-8"))
    resolved_image, _ = evaluator_image_identity(evaluator_image)
    stamp_plan(
        plan_path=path["plan"],
        runs_path=path["runs"],
        evaluator_sources=evaluator_sources_for_runs(
            evaluator_image, run_records["runs"], plan
        ),
        primary_evaluator_image=resolved_image,
    )

    summary = summarize_pilot(
        path["runs"],
        k=shape.expected_attempts,
        bootstrap_replicates=bootstrap_replicates,
    )
    dump_json(summary, path["summary"])
    path["summary_text"].write_text(
        format_pilot_summary(summary) + "\n", encoding="utf-8"
    )
    dump_json(
        analyze_findings(
            path["runs"], task_root, expected_attempts=shape.expected_attempts
        ),
        path["findings"],
    )

    dump_json(
        analyze_agent_behavior(
            json.loads(path["runs"].read_text(encoding="utf-8")),
            process,
            expected_attempts=shape.expected_attempts,
        ),
        path["insights"],
    )

    audit = audit_clean_evaluation(
        plan_path=path["plan"],
        tasks_path=path["tasks"],
        generation_checkpoint_path=path["checkpoint"],
        runs_path=path["runs"],
        submissions_path=path["submissions"],
        retries_path=path["retries"],
        summary_path=path["summary"],
        findings_path=path["findings"],
        process_path=path["process"],
        insights_path=path["insights"],
        positive_controls_path=path["positive_controls"],
        negative_controls_path=path["negative_controls"],
    )
    dump_json(audit, path["audit"])
    return audit


def add_snapshot_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--records", type=Path, default=Path("paper/records"))
    parser.add_argument("--attempts", type=int, default=3)


def run_snapshot(args: argparse.Namespace) -> int:
    snapshot_generation(args.results, args.records, attempts=args.attempts)
    return 0


def add_campaign_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the options that every campaign-wide command shares."""

    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--records", type=Path, default=Path("paper/records"))
    parser.add_argument(
        "--quarantine", type=Path, default=Path(".context/quarantine-clean-evaluation")
    )
    parser.add_argument("--task-root", type=Path, default=Path("dataset/tasks"))
    parser.add_argument("--evaluator-image", default="tla-agent-bench:local")
    parser.add_argument("--bootstrap-replicates", type=int, default=10_000)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    add_campaign_arguments(parser)
    parser.add_argument(
        "--tasks-only",
        action="store_true",
        help="write only the task set, so the controls can calibrate first",
    )


def run(args: argparse.Namespace) -> int:
    audit = finalize_campaign(
        args.results,
        records=args.records,
        quarantine=args.quarantine,
        task_root=args.task_root,
        evaluator_image=args.evaluator_image,
        bootstrap_replicates=args.bootstrap_replicates,
        tasks_only=args.tasks_only,
    )
    return 0 if audit.get("valid") is True else 2
