"""Run every step that turns one finished campaign into the public record set.

The steps span three commands. `tlabench` rebuilds and audits the records,
`tlacurator` calibrates the controls that the audit reads, and `tlaanalysis`
renders the macro file that the completed plan requires. This package must not
import the curator or the analysis package, so it starts those two as
subprocesses, the same way it starts the evaluator container.

The order is fixed. The task set comes first, because the controls calibrate
over it. The controls come next, because the audit reads their records. The
candidate-structure record comes after the audit, because it reads the fresh
run and submission records. The macros come last, because they read that
record and the completed plan lists the macro file as an expected artifact.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

from ..report.plan import complete_plan
from . import finalize


#: The control records, and the `tlacurator` command that writes each one.
CONTROLS = (
    ("positive_controls", "calibrate-references", "a built positive control did not pass"),
    ("negative_controls", "calibrate-controls", "a built negative control was not detected"),
)

#: The paper records that the macro generator reads. Keep this list here so
#: `finalize-campaign --records` does not fall back to `paper/records`.
MACRO_INPUTS = (
    ("audit", finalize.RECORD_NAMES["audit"]),
    ("findings", finalize.RECORD_NAMES["findings"]),
    ("insights", finalize.RECORD_NAMES["insights"]),
    ("runs", finalize.RECORD_NAMES["runs"]),
    ("process", finalize.RECORD_NAMES["process"]),
    ("structure", "clean-candidate-structure.json"),
    ("positive-controls", finalize.RECORD_NAMES["positive_controls"]),
    ("negative-controls", finalize.RECORD_NAMES["negative_controls"]),
)


def _command(*arguments: str) -> int:
    print("+", " ".join(arguments), flush=True)
    return subprocess.run(["uv", "run", *arguments], check=False).returncode


def calibrate_controls(
    task_paths: list[str],
    records: Path,
    *,
    evaluator_image: str,
    reuse: bool = False,
) -> None:
    """Write the control records, or check the records that already exist.

    A control is a diagnostic, not an admission gate. A source that the
    curator cannot copy records `buildable: false` and does not stop the
    campaign. A control that was built and then did not pass reports itself
    here and carries on, because the audit records which tasks failed. A
    command that writes no record stops the campaign. The negative controls
    use the evaluator image of the campaign.
    """

    for name, command, note in CONTROLS:
        output = records / finalize.RECORD_NAMES[name]
        if reuse:
            if not output.is_file() or not output.stat().st_size:
                raise ValueError(f"control record is missing: {output}")
            print(f"reuse the completed control record: {output}", flush=True)
            continue
        # An earlier record must not stand in for a calibration that failed.
        output.unlink(missing_ok=True)
        image = (
            ["--evaluator-image", evaluator_image]
            if name == "negative_controls"
            else []
        )
        code = _command(
            "tlacurator", command, *task_paths, *image, "--output", str(output)
        )
        if not output.is_file() or not output.stat().st_size:
            raise RuntimeError(f"{command} wrote no record")
        if code:
            print(f"note: {note}; see the audit", flush=True)


def generate_analysis_records(records: Path, task_root: Path) -> None:
    """Generate the analysis records in dependency order."""

    if _command(
        "tlaanalysis",
        "candidate-structure",
        str(records / finalize.RECORD_NAMES["submissions"]),
        str(records / finalize.RECORD_NAMES["runs"]),
        "--task-root",
        str(task_root),
        "--output",
        str(records / "clean-candidate-structure.json"),
    ):
        raise RuntimeError("the candidate-structure generator failed")
    macro_arguments = ["tlaanalysis", "macros"]
    for option, name in MACRO_INPUTS:
        macro_arguments.extend((f"--{option}", str(records / name)))
    macro_arguments.extend(
        ("--output", str(records / "results-macros.tex"))
    )
    if _command(*macro_arguments):
        raise RuntimeError("the paper macro generator failed")


def run_campaign(
    roots: list[Path],
    *,
    records: Path,
    quarantine: Path,
    task_root: Path,
    evaluator_image: str,
    bootstrap_replicates: int = 10_000,
    reuse_controls: bool = False,
) -> dict[str, Any]:
    """Rebuild every public record, then complete the campaign plan."""

    if not roots:
        raise ValueError("no result root to finalize")
    settings = {
        "records": records,
        "quarantine": quarantine,
        "task_root": task_root,
        "evaluator_image": evaluator_image,
        "bootstrap_replicates": bootstrap_replicates,
    }
    finalize.finalize_campaign(roots, **settings, tasks_only=True)

    tasks = json.loads(
        (records / finalize.RECORD_NAMES["tasks"]).read_text(encoding="utf-8")
    )
    calibrate_controls(
        [str(task_root / task) for task in tasks],
        records,
        evaluator_image=evaluator_image,
        reuse=reuse_controls,
    )

    audit = finalize.finalize_campaign(roots, **settings)
    generate_analysis_records(records, task_root)
    complete_plan(
        plan_path=records / finalize.RECORD_NAMES["plan"],
        audit_path=records / finalize.RECORD_NAMES["audit"],
        repository=Path("."),
    )
    return audit


def add_arguments(parser: argparse.ArgumentParser) -> None:
    finalize.add_campaign_arguments(parser)
    parser.add_argument(
        "--reuse-controls",
        action="store_true",
        help="check the committed control records instead of calibrating again",
    )


def run(args: argparse.Namespace) -> int:
    audit = run_campaign(
        args.results,
        records=args.records,
        quarantine=args.quarantine,
        task_root=args.task_root,
        evaluator_image=args.evaluator_image,
        bootstrap_replicates=args.bootstrap_replicates,
        reuse_controls=args.reuse_controls,
    )
    return 0 if audit.get("valid") is True else 2
