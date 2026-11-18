"""Command-line interface for the paper analysis.

`tlaanalysis` reads the audited public records and the committed task manifests,
then writes every generated artifact under `paper/`: the result macros, the
source tables, and the figures. No other package writes into `paper/`.
`tlabench` and `tlacurator` produce the records that this command reads.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
import sys
from pathlib import Path

import yaml

from tla_agent_bench.io import directory_digest, sha256_file
from tla_dataset_curator.source_inventory import collect_packages

from .inventory import (
    FAMILY_OUTPUT,
    GENERATOR,
    OUTPUT,
    render_families,
    render_inventory,
)
from .macros import RECORD_INPUTS, generate, load_record
from .pass3_checkpoint import render_macros as render_pass3_macros
from .pass3_checkpoint import summarize as summarize_pass3
from .rq3_repeat import analyze_rq3_repeat, plan_rq3_repeat
from .structure import analyze_candidate_structure


RECORDS = Path("paper/records")


def _records(path: Path, key: str) -> list[dict[str, object]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise SystemExit(f"expected a {key} list in {path}")
    return payload[key]


def _merge_run_records(primary: object, supplemental: object | None) -> object:
    """Return one run record with an optional supplemental campaign."""

    if supplemental is None:
        return primary
    if not isinstance(primary, dict) or not isinstance(primary.get("runs"), list):
        raise ValueError("the primary record must contain a runs list")
    if not isinstance(supplemental, dict) or not isinstance(
        supplemental.get("runs"), list
    ):
        raise ValueError("the supplemental record must contain a runs list")
    return {**primary, "runs": primary["runs"] + supplemental["runs"]}


def _figure_run_record(
    args: argparse.Namespace, read_json: Callable[[Path, str], object]
) -> object:
    """Read the primary and optional supplemental figure records."""

    primary = read_json(args.runs, "evaluation runs")
    supplemental = (
        read_json(args.supplemental_runs, "supplemental evaluation runs")
        if args.supplemental_runs is not None
        else None
    )
    return _merge_run_records(primary, supplemental)


def _macros(args: argparse.Namespace) -> int:
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        generate(
            **{name: load_record(getattr(args, name)) for name in RECORD_INPUTS},
            preview=args.preview,
        ),
        encoding="utf-8",
    )
    return 0


def _tables(args: argparse.Namespace) -> int:
    task_ids = None
    if args.task_set is not None:
        raw_task_ids = json.loads(args.task_set.read_text(encoding="utf-8"))
        if not isinstance(raw_task_ids, list):
            raise ValueError("the campaign task set must be a list")
        task_ids = {str(task_id) for task_id in raw_task_ids}
    inventory = render_inventory(campaign_task_ids=task_ids)
    families = render_families(collect_packages(), campaign_task_ids=task_ids)
    if args.check:
        for path, text in ((args.output, inventory), (args.family_output, families)):
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                print(f"stale paper table {path}: run `{GENERATOR}`", file=sys.stderr)
                return 1
        print(f"the paper source tables are current: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(inventory, encoding="utf-8")
    args.family_output.write_text(families, encoding="utf-8")
    print(f"wrote {args.output} and {args.family_output}")
    return 0


def _pass3_checkpoint(args: argparse.Namespace) -> int:
    runs = load_record(args.runs)
    task_set = json.loads(args.task_set.read_text(encoding="utf-8"))
    summary = summarize_pass3(runs, task_set)
    summary["inputs"] = {
        "evaluation_runs_sha256": sha256_file(args.runs),
        "task_set_sha256": sha256_file(args.task_set),
    }
    args.output_summary.parent.mkdir(parents=True, exist_ok=True)
    args.output_summary.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    args.output_macros.parent.mkdir(parents=True, exist_ok=True)
    args.output_macros.write_text(render_pass3_macros(summary), encoding="utf-8")
    return 0


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _rq3_plan(args: argparse.Namespace) -> int:
    baseline = load_record(args.baseline)
    eligible_task_ids = None
    task_digests = None
    metadata_sha256 = None
    if args.dataset_metadata is not None:
        metadata = yaml.safe_load(args.dataset_metadata.read_text(encoding="utf-8"))
        eligible_task_ids = {
            str(task_id)
            for task_id, task in metadata["tasks"].items()
            if task["properties"]["bounded_behavior_comparison"]
            == "satisfied"
        }
        metadata_sha256 = sha256_file(args.dataset_metadata)
        task_digests = {
            task_id: directory_digest(args.dataset_root / "tasks" / task_id)
            for task_id in eligible_task_ids
        }
    eligibility = None
    if args.positive_controls is not None:
        # A task is eligible when its source-derived control passes both
        # behaviour checks, so the evaluator can accept a correct submission.
        controls = load_record(args.positive_controls)
        eligible_task_ids = {
            str(record["task"])
            for record in controls["records"]
            if record.get("behavior_pass") is True
        }
        eligibility = {
            "positive_control": "behavior_pass",
            "reference_calibration_sha256": sha256_file(args.positive_controls),
        }
        task_digests = {
            task_id: directory_digest(args.dataset_root / "tasks" / task_id)
            for task_id in eligible_task_ids
        }
    plan = plan_rq3_repeat(
        baseline,
        baseline_sha256=sha256_file(args.baseline),
        model=args.model,
        stable_tasks=args.stable_tasks,
        mixed_tasks=args.mixed_tasks,
        confirmation_attempts=args.confirmation_attempts,
        selection_seed=args.selection_seed,
        eligible_task_ids=eligible_task_ids,
        dataset_metadata_sha256=metadata_sha256,
        eligibility=eligibility,
        confirmation_task_digests=task_digests,
        confirmation_evaluator_image=args.evaluator_image,
        confirmation_evaluator_version=args.evaluator_version,
        cli_version=args.cli_version,
    )
    _write_json(args.output, plan)
    return 0


def _rq3_results(args: argparse.Namespace) -> int:
    results = analyze_rq3_repeat(
        load_record(args.plan),
        load_record(args.baseline),
        load_record(args.confirmation),
        plan_sha256=sha256_file(args.plan),
        baseline_sha256=sha256_file(args.baseline),
        confirmation_sha256=sha256_file(args.confirmation),
    )
    _write_json(args.output, results)
    return 0


def _figure_effectiveness(args: argparse.Namespace) -> int:
    # `figures` needs matplotlib, which only the `paper` extra installs. Import
    # it here so every other command runs without that extra.
    from .figures import (
        add_draft_claude_placeholders,
        parse_effectiveness_runs,
        read_findings,
        read_json,
        render_effectiveness,
    )

    if args.runs is not None:
        payload = _figure_run_record(args, read_json)
        if args.draft_claude_placeholders:
            payload = add_draft_claude_placeholders(payload)
        points = parse_effectiveness_runs(payload)
    elif args.findings is not None:
        points = read_findings(args.findings, legacy_summary=args.legacy_summary)
    else:
        raise SystemExit("one of --runs or --findings is required")
    render_effectiveness(
        points, args.output, draft_claude=args.draft_claude_placeholders
    )
    return 0


def _figure_families(args: argparse.Namespace) -> int:
    from .families import protocol_families
    from .figures import (
        AGENT_STYLES,
        add_draft_claude_placeholders,
        read_json,
        render_families as render_figure,
    )

    payload = _figure_run_record(args, read_json)
    if args.draft_claude_placeholders:
        payload = add_draft_claude_placeholders(payload)
    if not isinstance(payload, dict) or not isinstance(payload.get("runs"), list):
        raise SystemExit(f"expected a runs list in {args.runs}")
    models = tuple(
        model
        for model in AGENT_STYLES
        if any(row.get("model") == model for row in payload["runs"])
    )
    render_figure(
        protocol_families(payload["runs"], models),
        args.output,
        draft_claude=args.draft_claude_placeholders,
    )
    return 0


def _figure_overlap(args: argparse.Namespace) -> int:
    from .figures import (
        add_draft_claude_placeholders,
        parse_overlap_runs,
        read_json,
        render_overlap,
    )

    payload = _figure_run_record(args, read_json)
    if args.draft_claude_placeholders:
        payload = add_draft_claude_placeholders(payload)
    render_overlap(
        parse_overlap_runs(payload),
        args.output,
        draft_claude=args.draft_claude_placeholders,
    )
    return 0


def _figure_check_survival(args: argparse.Namespace) -> int:
    from .figures import (
        add_draft_claude_placeholders,
        parse_check_survival,
        read_json,
        render_check_survival,
    )

    payload = _figure_run_record(args, read_json)
    if args.draft_claude_placeholders:
        payload = add_draft_claude_placeholders(payload)
    render_check_survival(
        parse_check_survival(payload),
        args.output,
        draft_claude=args.draft_claude_placeholders,
    )
    return 0


def _candidate_structure(args: argparse.Namespace) -> int:
    payload = analyze_candidate_structure(
        submissions=_records(args.submissions, "records"),
        runs=_records(args.runs, "runs"),
        task_root=args.task_root,
    )
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        args.output.write_text(text, encoding="utf-8")
    return 0


def _figure_rq3(args: argparse.Namespace) -> int:
    from .figures import parse_rq3, read_json, render_rq3

    render_rq3(parse_rq3(read_json(args.results, "RQ3 results")), args.output)
    return 0


def _figure_repeat_robustness(args: argparse.Namespace) -> int:
    from .figures import (
        add_draft_claude_placeholders,
        parse_repeat_robustness,
        read_json,
        render_repeat_robustness,
    )

    payload = read_json(args.runs, "evaluation runs")
    if args.draft_claude_placeholders:
        payload = add_draft_claude_placeholders(payload)
    render_repeat_robustness(
        parse_repeat_robustness(payload),
        args.output,
        draft_claude=args.draft_claude_placeholders,
    )
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tlaanalysis", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    macros = sub.add_parser("macros", help="write the paper result macros")
    for name, default in RECORD_INPUTS.items():
        macros.add_argument(
            f"--{name.replace('_', '-')}", type=Path, default=RECORDS / default
        )
    macros.add_argument("--output", type=Path, default=RECORDS / "results-macros.tex")
    macros.add_argument("--preview", action="store_true")
    macros.set_defaults(run=_macros)

    tables = sub.add_parser("tables", help="write the source and composition tables")
    tables.add_argument("--output", type=Path, default=OUTPUT)
    tables.add_argument("--family-output", type=Path, default=FAMILY_OUTPUT)
    tables.add_argument("--task-set", type=Path)
    tables.add_argument("--check", action="store_true")
    tables.set_defaults(run=_tables)

    checkpoint = sub.add_parser(
        "pass3-checkpoint",
        help="write the Codex pass@3 records",
    )
    checkpoint.add_argument("--runs", type=Path, required=True)
    checkpoint.add_argument("--task-set", type=Path, required=True)
    checkpoint.add_argument("--output-summary", type=Path, required=True)
    checkpoint.add_argument("--output-macros", type=Path, required=True)
    checkpoint.set_defaults(run=_pass3_checkpoint)

    rq3_plan = sub.add_parser(
        "rq3-plan",
        help="select and freeze the focused RQ3 experiment",
    )
    rq3_plan.add_argument("--baseline", type=Path, required=True)
    rq3_plan.add_argument("--output", type=Path, required=True)
    rq3_plan.add_argument("--model", default="gpt-5.6-sol")
    rq3_plan.add_argument("--stable-tasks", type=int, default=20)
    rq3_plan.add_argument("--mixed-tasks", type=int, default=10)
    rq3_plan.add_argument("--confirmation-attempts", type=int, default=10)
    rq3_plan.add_argument("--selection-seed", type=int, default=20260821)
    rq3_plan.add_argument("--dataset-metadata", type=Path)
    rq3_plan.add_argument(
        "--positive-controls",
        type=Path,
        help="select only tasks whose positive control passes",
    )
    rq3_plan.add_argument("--dataset-root", type=Path, default=Path("dataset"))
    rq3_plan.add_argument("--evaluator-image")
    rq3_plan.add_argument("--evaluator-version")
    rq3_plan.add_argument(
        "--cli-version",
        help="pin the confirmation CLI version when the baseline mixes versions",
    )
    rq3_plan.set_defaults(run=_rq3_plan)

    rq3_results = sub.add_parser(
        "rq3-results",
        help="analyze the focused RQ3 confirmation runs",
    )
    rq3_results.add_argument("--plan", type=Path, required=True)
    rq3_results.add_argument("--baseline", type=Path, required=True)
    rq3_results.add_argument("--confirmation", type=Path, required=True)
    rq3_results.add_argument("--output", type=Path, required=True)
    rq3_results.set_defaults(run=_rq3_results)

    effectiveness = sub.add_parser(
        "figure-effectiveness", help="write the effectiveness and efficiency figure"
    )
    effectiveness.add_argument("--findings", type=Path)
    effectiveness.add_argument("--runs", type=Path)
    effectiveness.add_argument("--supplemental-runs", type=Path)
    effectiveness.add_argument("--legacy-summary", type=Path)
    effectiveness.add_argument("--output", type=Path, required=True)
    effectiveness.add_argument("--draft-claude-placeholders", action="store_true")
    effectiveness.set_defaults(run=_figure_effectiveness)

    families = sub.add_parser(
        "figure-families", help="write the protocol-family figure"
    )
    families.add_argument("--runs", type=Path, required=True)
    families.add_argument("--supplemental-runs", type=Path)
    families.add_argument("--output", type=Path, required=True)
    families.add_argument("--draft-claude-placeholders", action="store_true")
    families.set_defaults(run=_figure_families)

    overlap = sub.add_parser(
        "figure-overlap", help="write the task-overlap figure"
    )
    overlap.add_argument("--runs", type=Path, required=True)
    overlap.add_argument("--supplemental-runs", type=Path)
    overlap.add_argument("--output", type=Path, required=True)
    overlap.add_argument("--draft-claude-placeholders", action="store_true")
    overlap.set_defaults(run=_figure_overlap)

    check_survival = sub.add_parser(
        "figure-check-survival", help="write the check-survival figure"
    )
    check_survival.add_argument("--runs", type=Path, required=True)
    check_survival.add_argument("--supplemental-runs", type=Path)
    check_survival.add_argument("--output", type=Path, required=True)
    check_survival.add_argument("--draft-claude-placeholders", action="store_true")
    check_survival.set_defaults(run=_figure_check_survival)

    rq3_figure = sub.add_parser(
        "figure-rq3", help="write the focused repeated-execution figure"
    )
    rq3_figure.add_argument(
        "--results",
        type=Path,
        default=RECORDS / "rq3-repeat-results.json",
    )
    rq3_figure.add_argument("--output", type=Path, required=True)
    rq3_figure.set_defaults(run=_figure_rq3)

    repeat_robustness = sub.add_parser(
        "figure-repeat-robustness",
        help="write the repeated-attempt robustness figure",
    )
    repeat_robustness.add_argument("--runs", type=Path, required=True)
    repeat_robustness.add_argument("--output", type=Path, required=True)
    repeat_robustness.add_argument(
        "--draft-claude-placeholders", action="store_true"
    )
    repeat_robustness.set_defaults(run=_figure_repeat_robustness)

    structure = sub.add_parser(
        "candidate-structure", help="write candidate surface-structure counts"
    )
    structure.add_argument("submissions", type=Path)
    structure.add_argument("runs", type=Path)
    structure.add_argument("--task-root", type=Path, default=Path("dataset/tasks"))
    structure.add_argument("--output", type=Path)
    structure.set_defaults(run=_candidate_structure)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
